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


def liberar_memoria():
    """Devuelve al sistema la memoria que Python ya no usa (el servicio tiene solo 512 MB)."""
    import ctypes
    import gc
    gc.collect()
    try:
        ctypes.CDLL('libc.so.6').malloc_trim(0)
    except (OSError, AttributeError):
        pass


class _CuotasGuardadas:
    """Cuotas 1X2 del último archivo de próximos partidos publicado.

    La actualización ligera no llama a football-data: reutiliza las cuotas ya
    guardadas; los partidos sin cuota predicen con el modelo sin_cuotas.
    """

    def __init__(self, cuotas):
        self._cuotas = cuotas

    def obtener_cuotas(self):
        return self._cuotas


def _cuotas_guardadas(upcoming):
    import pandas as pd
    from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS
    try:
        guardados = upcoming.get()
    except FileNotFoundError:
        guardados = pd.DataFrame()
    basicas = ["cuota_local", "cuota_empate", "cuota_visitante"]
    if not set(basicas) <= set(guardados.columns):
        return _CuotasGuardadas(guardados)
    columnas = [c for c in COLUMNAS_CUOTAS if c in guardados.columns]
    cuotas = guardados[columnas].dropna(subset=basicas)
    return _CuotasGuardadas(cuotas)


def update(completo: bool = True):
    """Actualización diaria.

    completo=True (semanal): descarga la temporada actual de football-data,
    completa estadísticas y xG, reentrena los modelos y renueva las cuotas.
    completo=False (ligero): solo resultados con marcador de la cadena de
    resultados (football-data.org y, si falla, fixturedownload), Elo y métricas
    al día y predicciones con los
    modelos ya entrenados. No llama a football-data ni reentrena.
    """
    from football_project.dataset.config import DatasetConfig
    from football_project.dataset.descargar_laliga import actualizar_resultados, descargar_dataset
    from football_project.dataset.scripts.elo import calcular_elo
    from football_project.dataset.scripts.metricas_acumuladas import calcular_metricas
    from football_project.ml_1x2.trainer import Trainer
    from football_project.ml_1x2.predictor import Predictor
    from football_project.next_matches.factory import create_odds_provider
    from football_project.next_matches.next_matches_generator import generar_next_matches
    from football_project.repositories.factory import (
        create_model_repository, create_next_matches_repository, create_repository,
    )

    raw = Path(DatasetConfig.OUTPUT_RAW)
    features = Path(DatasetConfig.OUTPUT_FEATURES)
    for path in (raw, features, Path(DatasetConfig.OUTPUT_ELO)):
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Las rutas del pipeline deben ser relativas al repositorio')
    repository = create_repository(path=features)
    raw_repository = create_repository(path=raw)
    try:
        old = raw_repository.get_all()
        features_data = repository.get_all()
    except FileNotFoundError as error:
        raise FileNotFoundError("Se requiere el histórico existente: no se permite descarga completa") from error
    log.info('1/4 Dataset incremental: %s partidos existentes', len(old))
    if completo:
        data, changed = descargar_dataset(incremental=True)
    else:
        data, changed = actualizar_resultados()
    keys = ['fecha_partido', 'equipo_local', 'equipo_visitante']
    import pandas as pd
    def match_keys(frame):
        values = frame[keys].copy()
        values['fecha_partido'] = pd.to_datetime(values['fecha_partido']).dt.strftime('%Y-%m-%d')
        return set(values.astype(str).itertuples(index=False, name=None))
    old_keys, new_keys = match_keys(old), match_keys(data)
    if len(data) < len(old) or data.duplicated(keys).any() or not old_keys <= new_keys:
        for fila in data[data.duplicated(keys, keep=False)].itertuples(index=False):
            log.error(
                'Partido duplicado: %s %s-%s',
                fila.fecha_partido, fila.equipo_local, fila.equipo_visitante,
            )
        raise ValueError('Histórico reducido o con partidos duplicados')
    if changed:
        raw_repository.save(data)
        elo = calcular_elo(data)
        repository.save(elo, DatasetConfig.OUTPUT_ELO)
        features_data = calcular_metricas(elo)
        repository.save(features_data)
        del elo
        liberar_memoria()
    model_dir = Path('models')
    # Modelo con cuotas (models/) y modelo sin cuotas (models/sin_cuotas/), que se
    # usa en los partidos sin cuotas. Se entrena también si aún no existe.
    modelos = [(True, model_dir), (False, model_dir / 'sin_cuotas')]
    pendientes = [(c, d) for c, d in modelos
                  if (completo and changed) or not create_model_repository(d).model_exists()]
    if pendientes:
        log.info('2/4 Reentrenamiento con %s partidos', len(data))
        manifest = create_model_repository(model_dir).load_manifest()
        version = datetime.now(timezone.utc).strftime('%Y.%m.%d.%H%M%S%f')
        for con_cuotas, carpeta in pendientes:
            trainer = Trainer(name=manifest['name'], version=version, con_cuotas=con_cuotas)
            trainer.save_bundle(trainer.train_from_repository(repository), carpeta)
    elif not completo:
        log.info('2/4 Actualización ligera: no se reentrena')
    else:
        log.info('2/4 Sin partidos nuevos: no se reentrena')
    _entrenar_goles(repository, changed and completo, len(data), model_dir)
    log.info('3/4 Próximos partidos con histórico actualizado')

    despues_de = None

    if "fecha_partido" in features_data.columns:
        despues_de = pd.to_datetime(features_data["fecha_partido"], errors="coerce").max()

    upcoming = create_next_matches_repository()
    proveedor_cuotas = create_odds_provider() if completo else _cuotas_guardadas(upcoming)
    generar_next_matches(
        repositorio=upcoming,
        historico=raw,
        despues_de=despues_de,
        limite=PROXIMOS_PARTIDOS,
        guardar_como_defecto=True,
        proveedor_cuotas=proveedor_cuotas,
    )
    fixtures = upcoming.get()
    model_dir = Path('models')
    predictor = Predictor(model_dir / 'model.joblib', model_dir / 'manifest.json')
    predictions = [predictor.predict(row) for _, row in fixtures.iterrows()]
    for prediction in predictions:
        probs = [prediction.probabilidad_local, prediction.probabilidad_empate, prediction.probabilidad_visitante]
        if not all(0 <= p <= 1 for p in probs) or abs(sum(probs) - 1) > 1e-5:
            raise ValueError('Probabilidades inválidas')
    predictor.guardar(predictions)
    _guardar_goles(fixtures, model_dir)
    log.info('4/4 Validado: %s próximos partidos', len(fixtures))


def _entrenar_goles(repository, changed, n_partidos, model_dir):
    """Entrena el modelo de goles (con y sin cuotas). Aislado: si falla se registra y
    el 1X2 sigue publicando; los ficheros de goles quedan como estaban."""
    from football_project.ml_goals.config import MODEL_NAME, MODELS_DIR, SIN_CUOTAS_DIRNAME
    from football_project.ml_goals.trainer import Trainer
    from football_project.repositories.factory import create_model_repository

    goals_dir = model_dir / MODELS_DIR.name
    modelos = [(True, goals_dir), (False, goals_dir / SIN_CUOTAS_DIRNAME)]
    try:
        pendientes = [(c, create_model_repository(d)) for c, d in modelos
                      if changed or not create_model_repository(d).exists()]
        if pendientes:
            log.info('2/4 Reentrenamiento del modelo de goles con %s partidos', n_partidos)
            version = datetime.now(timezone.utc).strftime('%Y.%m.%d.%H%M%S%f')
            entrenados = []
            for con_cuotas, destino in pendientes:
                trainer = Trainer(name=MODEL_NAME, version=version, con_cuotas=con_cuotas)
                entrenados.append((trainer, trainer.train_from_repository(repository), destino))
            for trainer, results, destino in entrenados:  # solo se guarda si todo entrenó bien
                trainer.save_bundle(results, destino)
    except Exception:
        log.exception('Modelo de goles: el entrenamiento falló; se conserva el anterior y el 1X2 sigue')


def _guardar_goles(fixtures, model_dir):
    """Valida las predicciones de goles de los próximos partidos y las guarda en el
    historial (misma clave que el 1X2). Aislado como el entrenamiento: si falla se
    registra, se conserva el historial como estaba y el 1X2 sigue publicando."""
    from football_project.ml_goals import scoreline
    from football_project.ml_goals.config import MODELS_DIR
    from football_project.ml_goals.predictor import Predictor
    from football_project.repositories.factory import create_prediction_history_repository

    try:
        goles = Predictor(model_dir / MODELS_DIR.name)
        predictions = []
        for _, row in fixtures.iterrows():
            try:
                prediction = goles.predict(row)
            except Exception:
                log.warning('Modelo de goles: partido sin predicción válida, se omite', exc_info=True)
                continue  # un partido incompleto no rompe el resto
            totales = [prediction.total_mas[str(l)] for l in scoreline.LINEAS_TOTAL]
            probs = [*totales, *prediction.local_mas.values(), *prediction.visitante_mas.values(),
                     *prediction.marcadores_probables.values()]
            if (not all(0 <= p <= 1 for p in probs) or prediction.goles_esperados_local <= 0
                    or prediction.goles_esperados_visitante <= 0
                    or any(a < b for a, b in zip(totales, totales[1:]))):
                raise ValueError('Predicción de goles inválida')
            predictions.append(prediction)
        create_prediction_history_repository().save_goals(predictions)
    except Exception:
        log.exception('Modelo de goles: la validación o el guardado falló; el 1X2 sigue publicando')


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
