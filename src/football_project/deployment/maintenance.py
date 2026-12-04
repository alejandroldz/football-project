"""Página mínima que se sirve mientras el modelo se reentrena."""
import json
import os
import threading
import time
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DURATION_FILE = Path("data/last-update.json")


def settings():
    return {
        "title": os.getenv("MAINTENANCE_TITLE", "Actualizando datos"),
        "message": os.getenv("MAINTENANCE_MESSAGE", "Analizando mercado y realizando estimaciones"),
        "default_seconds": float(os.getenv("MAINTENANCE_DEFAULT_SECONDS", "600")),
        "refresh_seconds": int(os.getenv("MAINTENANCE_REFRESH_SECONDS", "15")),
    }


def read_duration(folder):
    """Segundos que tardó la última actualización, o None si no hay registro."""
    try:
        seconds = float(json.loads((Path(folder) / DURATION_FILE).read_text(encoding="utf-8"))["seconds"])
        return seconds if seconds > 0 else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def write_duration(folder, seconds):
    path = Path(folder) / DURATION_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"seconds": round(seconds, 1)}), encoding="utf-8")


def render(config, estimate, elapsed):
    remaining = estimate - elapsed
    if remaining > 60:
        eta = f"Tiempo estimado: unos {round(remaining / 60)} min"
    elif remaining > 0:
        eta = "Tiempo estimado: menos de 1 min"
    else:
        eta = "Está tardando un poco más de lo habitual"
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="{config['refresh_seconds']}">
<title>{escape(config['title'])}</title>
<style>body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
background:#060b08;color:#f3faf4;font-family:sans-serif;text-align:center}}
h1{{font-size:1.6rem}}p{{color:#a3d99e}}</style></head>
<body><main><h1>{escape(config['message'])}</h1><p>{escape(eta)}</p></main></body></html>""".encode("utf-8")


class Maintenance:
    """Servidor HTTP ligero: responde 200 a cualquier ruta, también a la comprobación de salud."""

    def __init__(self, port, estimate=None):
        config = settings()
        estimate = estimate or config["default_seconds"]
        started = time.monotonic()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = render(config, estimate, time.monotonic() - started)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            do_HEAD = do_GET

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("0.0.0.0", int(port)), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
