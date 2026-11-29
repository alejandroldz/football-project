"""Actualización incremental aislada. Nada se publica hasta completar los pasos."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from football_project.cache_config import CACHE_VERSION_PATH

log = logging.getLogger(__name__)

PROXIMOS_PARTIDOS = 10


def update():
    from football_project.dataset.config import DatasetConfig
    from football_project.dataset.descargar_laliga import descargar_dataset
    from football_project.dataset.scripts.elo import calcular_elo
    from football_project.dataset.scripts.metricas_acumuladas import calcular_metricas
    from football_project.ml_1x2.trainer import Trainer
    from football_project.ml_1x2.predictor import Predictor
    from football_project.ml_goals import predictor as goals_predictor
    from football_project.ml_goals import trainer as goals_trainer
    from football_project.next_matches.factory import create_odds_provider
    from football_project.next_matches.next_matches_generator import generar_next_matches
    from football_project.repositories.factory import create_model_repository, create_repository

    raw = Path(DatasetConfig.OUTPUT_RAW)
    features = Path(DatasetConfig.OUTPUT_FEATURES)
    for path in (raw, features, Path(DatasetConfig.OUTPUT_ELO)):
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Las rutas del pipeline deben ser relativas al repositorio')
    if not raw.is_file() or not features.is_file():
        raise FileNotFoundError('Se requiere el histórico existente: no se permite descarga completa')
    repository = create_repository(path=features)
    old = create_repository(path=raw).get_all()
    log.info('1/4 Dataset incremental: %s partidos existentes', len(old))
    data, changed = descargar_dataset(incremental=True)
    keys = ['fecha_partido', 'equipo_local', 'equipo_visitante']
    import pandas as pd
    def match_keys(frame):
        values = frame[keys].copy()
        values['fecha_partido'] = pd.to_datetime(values['fecha_partido']).dt.strftime('%Y-%m-%d')
        return set(values.astype(str).itertuples(index=False, name=None))
    old_keys, new_keys = match_keys(old), match_keys(data)
    if len(data) < len(old) or data.duplicated(keys).any() or not old_keys <= new_keys:
        raise ValueError('Histórico reducido o con partidos duplicados')
    if changed:
        repository.save(data, raw)
        elo = calcular_elo(data)
        repository.save(elo, DatasetConfig.OUTPUT_ELO)
        repository.save(calcular_metricas(elo), features)
    model_dir = Path('models')
    # Modelo con cuotas (models/) y modelo sin cuotas (models/sin_cuotas/), que se
    # usa en los partidos sin cuotas. Se entrena también si aún no existe.
    modelos = [(True, model_dir), (False, model_dir / 'sin_cuotas')]
    pendientes = [(c, d) for c, d in modelos if changed or not (d / 'model.joblib').is_file()]
    if pendientes:
        log.info('2/4 Reentrenamiento con %s partidos', len(data))
        manifest = json.loads((model_dir / 'manifest.json').read_text())
        version = datetime.now(timezone.utc).strftime('%Y.%m.%d.%H%M%S%f')
        for con_cuotas, carpeta in pendientes:
            trainer = Trainer(name=manifest['name'], version=version, con_cuotas=con_cuotas)
            trainer.save_bundle(trainer.train_from_repository(repository), carpeta)
    else:
        log.info('2/4 Sin partidos nuevos: no se reentrena')
    # Modelo de goles (models/goals/ y models/goals/sin_cuotas/): mismo criterio.
    goals_dir = model_dir / 'goals'
    modelos_goles = [(True, goals_dir), (False, goals_dir / 'sin_cuotas')]
    pendientes_goles = [(c, d) for c, d in modelos_goles if changed or not create_model_repository(d).exists()]
    if pendientes_goles:
        log.info('2/4 Reentrenamiento del modelo de goles con %s partidos', len(data))
        version = datetime.now(timezone.utc).strftime('%Y.%m.%d.%H%M%S%f')
        for con_cuotas, carpeta in pendientes_goles:
            trainer = goals_trainer.Trainer(name='goles', version=version, con_cuotas=con_cuotas)
            trainer.save_bundle(trainer.train_from_repository(repository), create_model_repository(carpeta))
    log.info('3/4 Próximos partidos con histórico actualizado')

    despues_de = None

    if Path(DatasetConfig.OUTPUT_FEATURES).is_file():
        df_feat = pd.read_csv(DatasetConfig.OUTPUT_FEATURES)

        if "fecha_partido" in df_feat.columns:
            despues_de = pd.to_datetime(
                df_feat["fecha_partido"],
                errors="coerce",
            ).max()

    target = generar_next_matches(
        historico=raw,
        despues_de=despues_de,
        limite=PROXIMOS_PARTIDOS,
        guardar_como_defecto=True,
        proveedor_cuotas=create_odds_provider(),
    )
    fixtures = create_repository(path=target).get_all()
    model_dir = Path('models')
    predictor = Predictor(model_dir / 'model.joblib', model_dir / 'manifest.json')
    predictions = [predictor.predict(row) for _, row in fixtures.iterrows()]
    for prediction in predictions:
        probs = [prediction.probabilidad_local, prediction.probabilidad_empate, prediction.probabilidad_visitante]
        if not all(0 <= p <= 1 for p in probs) or abs(sum(probs) - 1) > 1e-5:
            raise ValueError('Probabilidades inválidas')
    predictor.guardar(predictions)
    goles = goals_predictor.Predictor(goals_dir)
    for _, row in fixtures.iterrows():
        prediction = goles.predict(row)
        probs = [prediction.probabilidad_ambos_marcan, *prediction.total_mas.values(),
                 *prediction.local_mas.values(), *prediction.visitante_mas.values()]
        if not all(0 <= p <= 1 for p in probs) or prediction.goles_esperados_local <= 0 or prediction.goles_esperados_visitante <= 0:
            raise ValueError('Predicción de goles inválida')
    log.info('4/4 Validado: %s próximos partidos', len(fixtures))


def run(root=Path.cwd(), timeout=1800):
    """Ejecuta en copia temporal; restaura bytes originales si la publicación falla."""
    root = Path(root).resolve()
    with tempfile.TemporaryDirectory(prefix='football-update-') as tmp:
        stage = Path(tmp)
        for folder in ('data', 'models'):
            shutil.copytree(root / folder, stage / folder)
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1])
        subprocess.run([sys.executable, '-m', 'football_project.pipeline', '--worker'],
                       cwd=stage, env=env, check=True, timeout=timeout)
        changes = [p.relative_to(stage) for folder in ('data', 'models')
                   for p in (stage / folder).rglob('*') if p.is_file()
                   and (not (root / p.relative_to(stage)).exists()
                        or p.read_bytes() != (root / p.relative_to(stage)).read_bytes())]
        if not changes:
            log.info('Sin cambios: no se publica nada')
            return []
        flag = CACHE_VERSION_PATH
        digest = hashlib.sha256()
        for p in sorted(changes):
            digest.update(str(p).encode())
            digest.update((stage / p).read_bytes())
        (stage / flag).write_text(json.dumps({'version': digest.hexdigest()}) + '\n')
        changes.append(flag)
        originals = {p: (root / p).read_bytes() if (root / p).exists() else None for p in changes}
        try:
            for p in changes:
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(stage / p, root / p)
        except BaseException:
            for p, content in originals.items():
                if content is None:
                    (root / p).unlink(missing_ok=True)
                else:
                    (root / p).write_bytes(content)
            raise
        log.info('Publicados %s archivos: %s', len(changes), ', '.join(map(str, changes)))
        return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--timeout', type=int, default=1800)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    try:
        update() if args.worker else run(timeout=args.timeout)
    except Exception:
        log.exception('Pipeline fallido. No se publican resultados parciales.')
        raise SystemExit(1)


if __name__ == '__main__':
    main()
