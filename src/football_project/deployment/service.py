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

from football_project.deployment.maintenance import Maintenance, read_duration, write_duration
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


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    logging.basicConfig(level=logging.INFO)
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

        current_etag = info["ETag"] if info else None
        api = frontend = worker = maintenance = None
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
                        next_check = now + RETRY_SECONDS
                        prefix = store.prefix(base)
                        try:
                            if result != 0:
                                raise RuntimeError(f"El pipeline terminó con código {result}")
                            write_duration(staging, now - started)
                            etag, prefix = store.publish(staging, base)
                            current, staging = staging, current
                            current_etag = etag
                            next_check = now + POLL_SECONDS
                            logger.info("Actualización publicada en R2")
                        except Exception:
                            logger.exception("No se pudo completar la actualización")
                        close_maintenance()
                        start_web(prefix)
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
                        if store.update_due(base, datetime.now(timezone.utc)):
                            shutil.rmtree(staging, ignore_errors=True)
                            shutil.copytree(current, staging)
                            # Libera la API y Streamlit antes de entrenar y sirve solo el aviso.
                            stop_web()
                            maintenance = Maintenance(port, read_duration(current))
                            worker = start(
                                "football_project.deployment.update", cwd=staging,
                                env={**data_env, "DATABASE_PROVIDER": "csv"},
                            )
                            started = time.monotonic()
                    except Exception:
                        logger.exception("No se pudo preparar la actualización")
                        next_check = now + RETRY_SECONDS
                        if worker is None and api is None:
                            close_maintenance()
                            start_web(store.prefix(base))
                time.sleep(2)
            raise RuntimeError("Se detuvo la API o el frontend")
        finally:
            stop(worker)
            close_maintenance()
            stop(frontend)
            stop(api)


if __name__ == "__main__":
    main()
