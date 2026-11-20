import re
import unicodedata

EQUIVALENCIAS = {
    "ath bilbao": "athletic bilbao",
    "athletic club": "athletic bilbao",
    "athletic club bilbao": "athletic bilbao",
    "ath madrid": "atletico madrid",
    "atletico de madrid": "atletico madrid",
    "sociedad": "real sociedad",
    "la coruna": "deportivo la coruna",
    "deportivo de la coruna": "deportivo la coruna",
    "sp gijon": "sporting gijon",
    "sporting de gijon": "sporting gijon",
    "espanol": "espanyol",
    "rcd espanyol": "espanyol",
    "vallecano": "rayo vallecano",
    "betis": "real betis",
    "real betis balompie": "real betis",
    "celta vigo": "celta",
    "celta de vigo": "celta",
    "deportivo alaves": "alaves",
    "real valladolid": "valladolid",
    "ud las palmas": "las palmas",
    "sd eibar": "eibar",
    "sd huesca": "huesca",
    "real oviedo": "oviedo",
    "rcd mallorca": "mallorca",
    "sevilla fc": "sevilla",
    "fc barcelona": "barcelona",
}


def normalizar_equipo(nombre: object) -> str:
    """Convierte el nombre del equipo a minúsculas y sin acentos."""
    nombre = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode()
    nombre = re.sub(r"[^a-z0-9]+", " ", nombre.lower()).strip()
    return EQUIVALENCIAS.get(nombre, nombre)
