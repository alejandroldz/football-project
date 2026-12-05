"""Arranca la web y actualiza sus datos en un proceso separado."""
import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import requests
from dotenv import load_dotenv

from football_project.composicion import ahora_utc, crear_proveedores
from football_project.dataset.config import DatasetConfig
from football_project.dataset.descargar_laliga import hay_resultados_nuevos
from football_project.deployment.maintenance import Maintenance, read_duration, write_duration
from football_project.deployment.update import toca_completo
from football_project.repositories.factory import create_datos
from football_project.repositories.modelos import MODELO_1X2
from football_project.repositories.providers.r2 import R2Repository
from football_project.repositories.snapshot import SnapshotStore

logger = logging.getLogger(__name__)
APP = Path(__file__).resolve().parents[3]
API_PORT = "8000"
POLL_SECONDS = 60
RETRY_SECONDS = 3600
PIPELINE_TIMEOUT = 1800


def start(*args, cwd=APP, env=None):
    return subprocess.Popen([sys.executable, "-m", *args], cwd=cwd, env=env)


def _datos(root: Path):
    """Repositorios (CSV) de una copia de trabajo local del servicio."""
    return create_datos("csv", root)


def _cambios(nuevo: Path, viejo: Path) -> list:
    """Archivos de data/ y models/ que difieren entre dos copias de trabajo."""
    cambios = []
    for folder in ("data", "models"):
        for path in (nuevo / folder).rglob("*"):
            if path.is_file():
                rel = path.relative_to(nuevo)
                destino = viejo / rel
                if not destino.exists() or destino.read_bytes() != path.read_bytes():
                    cambios.append(rel)
    for folder in ("data", "models"):
        for path in (viejo / folder).rglob("*"):
            if path.is_file() and not (nuevo / path.relative_to(viejo)).exists():
                cambios.append(path.relative_to(viejo))
    return cambios


def _hay_que_actualizar(root: Path, completa: bool) -> bool:
    """Pre-chequeo barato de la ligera (1 llamada): sin marcadores nuevos no
    se copia nada, no se para la API ni se lanza el worker. Si el chequeo
    falla se considera que no hay novedades y se reintenta en el próximo
    ciclo: la API nunca se para por un error del chequeo."""
    if completa:
        return True
    try:
        datos = _datos(root)
        proveedores = crear_proveedores(datos, False, os.environ, requests.Session(), ahora_utc)
        return hay_resultados_nuevos(datos.raw, proveedores.resultados)
    except Exception:
        logger.exception("No se pudo comprobar si hay resultados nuevos")
        return False


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    intervalo_ligero = int(os.getenv("MINUTOS_ENTRE_LIGERAS", "30")) * 60
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    store = SnapshotStore(R2Repository(prefix="")) if os.getenv("R2_BUCKET") or os.getenv("RENDER") else None
    data_env = {key: value for key, value in os.environ.items() if not key.startswith("R2_")}
    data_env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")

    def start_api(snapshot, prefix=""):
        api_env = data_env
        if prefix:
            api_env = {
                **data_env,
                **{key: value for key, value in os.environ.items() if key.startswith("R2_")},
                "R2_PREFIX": prefix,
                "DATABASE_PROVIDER": "r2",
            }
        return start("uvicorn", "football_project.api.app:create_app", "--factory",
                     "--host", "127.0.0.1", "--port", API_PORT, cwd=snapshot, env=api_env)

    with TemporaryDirectory(prefix="football-") as directory:
        current, staging = Path(directory) / "current", Path(directory) / "staging"
        info = store.head() if store else None
        if store is None:
            current = APP
        elif info:
            current.mkdir()
            store.download(info, current)
        else:
            shutil.copytree(APP / "seed", current)

        base = info
        current_etag = info["ETag"] if info else None
        api = frontend = worker = maintenance = None
        proxima_actualizacion = 0  # actualiza nada más arrancar
        completa_en_curso = False
        port = os.getenv("PORT", "8501")

        def start_web(prefix):
            nonlocal api, frontend
            api = start_api(current, prefix)
            frontend = start(
                "streamlit", "run", "frontend/streamlit_app.py", "--server.address=0.0.0.0",
                f"--server.port={port}", "--server.headless=true",
                "--server.fileWatcherType=none",
                env={**data_env, "API_URL": f"http://127.0.0.1:{API_PORT}"},
            )

        def stop_web():
            nonlocal api, frontend
            stop(frontend)
            stop(api)
            api = frontend = None

        def close_maintenance():
            nonlocal maintenance
            if maintenance:
                maintenance.close()
                maintenance = None

        try:
            start_web(store.prefix(info) if store else "")
            next_check = 0
            while worker is not None or (api.poll() is None and frontend.poll() is None):
                now = time.monotonic()
                if worker is not None:
                    result = worker.poll()
                    if result is None and now - started > PIPELINE_TIMEOUT:
                        logger.error("El pipeline superó su tiempo máximo")
                        stop(worker)
                        result = worker.returncode
                    if result is not None:
                        worker = None
                        prefix = store.prefix(base)
                        cambios = []
                        try:
                            if result != 0:
                                raise RuntimeError(f"El pipeline terminó con código {result}")
                            if completa_en_curso:
                                write_duration(_datos(staging).estado, now - started)
                            cambios = _cambios(staging, current)
                            if cambios:
                                etag, prefix = store.publish(staging, base)
                                current, staging = staging, current
                                current_etag = etag
                                logger.info("Actualización publicada en R2 (%s archivos)", len(cambios))
                            else:
                                logger.info("Actualización sin cambios: no se publica nada")
                            proxima_actualizacion = now + intervalo_ligero
                        except Exception:
                            logger.exception("No se pudo completar la actualización")
                            proxima_actualizacion = now + RETRY_SECONDS
                            cambios = []
                        if completa_en_curso:
                            close_maintenance()
                            start_web(prefix)
                        else:
                            # La API se paró al empezar la ligera: se arranca
                            # siempre, haya cambios o no.
                            api = start_api(current, prefix)
                elif store and now >= next_check:
                    next_check = now + POLL_SECONDS
                    try:
                        base = store.head()
                        etag = base["ETag"] if base else None
                        if base and etag != current_etag:
                            shutil.rmtree(staging, ignore_errors=True)
                            staging.mkdir()
                            store.download(base, staging)
                            stop(api)
                            current, staging = staging, current
                            api = start_api(current, store.prefix(base))
                            current_etag = etag
                        if now >= proxima_actualizacion:
                            completa_en_curso = (
                                os.getenv("FORCE_FULL", "").lower() == "true"
                                or toca_completo(_datos(current).estado, _datos(current).modelos(MODELO_1X2))
                            )
                            if not _hay_que_actualizar(current, completa_en_curso):
                                proxima_actualizacion = now + intervalo_ligero
                                continue
                            shutil.rmtree(staging, ignore_errors=True)
                            shutil.copytree(current, staging)
                            if completa_en_curso:
                                # Solo la completa (reentrena) libera la web y sirve el aviso.
                                stop_web()
                                maintenance = Maintenance(port, read_duration(_datos(current).estado))
                            else:
                                # Ligera: Streamlit sigue vivo; se para solo la
                                # API para que el worker quepa en los 512 MB.
                                stop(api)
                                api = None
                            worker = start(
                                "football_project.deployment.update", cwd=staging,
                                env={
                                    **data_env,
                                    "DATABASE_PROVIDER": "csv",
                                    "UPDATE_COMPLETO": "true" if completa_en_curso else "false",
                                },
                            )
                            started = time.monotonic()
                    except Exception:
                        logger.exception("No se pudo preparar la actualización")
                        next_check = now + RETRY_SECONDS
                        proxima_actualizacion = now + RETRY_SECONDS
                        if worker is None and api is None:
                            close_maintenance()
                            if frontend is None:
                                start_web(store.prefix(base))
                            else:
                                api = start_api(current, store.prefix(base))
                time.sleep(2)
            raise RuntimeError("Se detuvo la API o el frontend")
        finally:
            stop(worker)
            close_maintenance()
            stop(frontend)
            stop(api)


if __name__ == "__main__":
    main()
