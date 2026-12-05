import logging
import re
import unicodedata
import warnings

log = logging.getLogger(__name__)

EQUIVALENCIAS = {
    # Athletic Bilbao
    "ath bilbao": "athletic bilbao",
    "athletic": "athletic bilbao",
    "athletic club": "athletic bilbao",
    "athletic club bilbao": "athletic bilbao",
    "athletic de bilbao": "athletic bilbao",
    # Atletico Madrid
    "ath madrid": "atletico madrid",
    "atletico": "atletico madrid",
    "atletico de madrid": "atletico madrid",
    "club atletico de madrid": "atletico madrid",
    "atletico madrid": "atletico madrid",
    "atleti": "atletico madrid",
    # Barcelona
    "barca": "barcelona",
    "barcelona": "barcelona",
    "fc barcelona": "barcelona",
    "fc barca": "barcelona",
    # Real Madrid
    "madrid": "real madrid",
    "real madrid": "real madrid",
    "real madrid cf": "real madrid",
    "real madrid club de futbol": "real madrid",
    # Valencia
    "valencia": "valencia",
    "valencia cf": "valencia",
    "valencia club de futbol": "valencia",
    # Sevilla
    "sevilla": "sevilla",
    "sevilla fc": "sevilla",
    "sevilla club de futbol": "sevilla",
    # Villarreal
    "villarreal": "villarreal",
    "villarreal cf": "villarreal",
    "villarreal club de futbol": "villarreal",
    "submarino amarillo": "villarreal",
    # Real Sociedad
    "sociedad": "real sociedad",
    "real sociedad": "real sociedad",
    "real sociedad de futbol": "real sociedad",
    "la real": "real sociedad",
    # Real Betis
    "betis": "real betis",
    "real betis": "real betis",
    "real betis balompie": "real betis",
    "real betis balompi": "real betis",
    # Celta
    "celta": "celta",
    "celta vigo": "celta",
    "celta de vigo": "celta",
    "rc celta": "celta",
    "rc celta de vigo": "celta",
    # Espanyol
    "espanol": "espanyol",
    "espanyol": "espanyol",
    "rcd espanyol": "espanyol",
    "rcd espanyol de barcelona": "espanyol",
    "espanyol de barcelona": "espanyol",
    # Getafe
    "getafe": "getafe",
    "getafe cf": "getafe",
    "getafe club de futbol": "getafe",
    # Osasuna
    "osasuna": "osasuna",
    "ca osasuna": "osasuna",
    "club atletico osasuna": "osasuna",
    # Mallorca
    "mallorca": "mallorca",
    "rcd mallorca": "mallorca",
    "real mallorca": "mallorca",
    # Granada
    "granada": "granada",
    "granada cf": "granada",
    "granada club de futbol": "granada",
    # Levante
    "levante": "levante",
    "levante ud": "levante",
    "levante union deportiva": "levante",
    # Elche
    "elche": "elche",
    "elche cf": "elche",
    "elche club de futbol": "elche",
    # Almeria
    "almeria": "almeria",
    "ud almeria": "almeria",
    "union deportiva almeria": "almeria",
    # Cadiz
    "cadiz": "cadiz",
    "cadiz cf": "cadiz",
    "cadiz club de futbol": "cadiz",
    # Girona
    "girona": "girona",
    "girona fc": "girona",
    "girona futbol club": "girona",
    # Leganes
    "leganes": "leganes",
    "cd leganes": "leganes",
    "club deportivo leganes": "leganes",
    # Huesca
    "huesca": "huesca",
    "sd huesca": "huesca",
    "sociedad deportiva huesca": "huesca",
    # Eibar
    "eibar": "eibar",
    "sd eibar": "eibar",
    "sociedad deportiva eibar": "eibar",
    # Las Palmas
    "las palmas": "las palmas",
    "ud las palmas": "las palmas",
    "union deportiva las palmas": "las palmas",
    # Deportivo La Coruna
    "deportivo": "deportivo la coruna",
    "deportivo la coruna": "deportivo la coruna",
    "deportivo de la coruna": "deportivo la coruna",
    "la coruna": "deportivo la coruna",
    "rc deportivo": "deportivo la coruna",
    "rc deportivo la coruna": "deportivo la coruna",
    "rc deportivo de la coruna": "deportivo la coruna",
    "rcd la coruna": "deportivo la coruna",
    # Sporting Gijon
    "sporting": "sporting gijon",
    "sporting gijon": "sporting gijon",
    "sp gijon": "sporting gijon",
    "sporting de gijon": "sporting gijon",
    "real sporting de gijon": "sporting gijon",
    # Cordoba
    "cordoba": "cordoba",
    "cordoba cf": "cordoba",
    "cordoba club de futbol": "cordoba",
    # Malaga
    "malaga": "malaga",
    "malaga cf": "malaga",
    "malaga club de futbol": "malaga",
    # Racing Santander
    "santander": "racing santander",
    "racing": "racing santander",
    "racing santander": "racing santander",
    "real racing club": "racing santander",
    "r racing club": "racing santander",
    "real racing club de santander": "racing santander",
    "racing club de santander": "racing santander",
    "racing de santander": "racing santander",
    # Rayo Vallecano
    "rayo": "rayo vallecano",
    "rayo vallecano": "rayo vallecano",
    "vallecano": "rayo vallecano",
    "rayo vallecano de madrid": "rayo vallecano",
    # Alaves
    "alaves": "alaves",
    "deportivo alaves": "alaves",
    "alaves": "alaves",
    # Valladolid
    "valladolid": "valladolid",
    "real valladolid": "valladolid",
    "real valladolid cf": "valladolid",
    "real valladolid club de futbol": "valladolid",
    # Oviedo
    "oviedo": "oviedo",
    "real oviedo": "oviedo",
    # Numancia
    "numancia": "numancia",
    "cd numancia": "numancia",
    "club deportivo numancia": "numancia",
    # Zaragoza
    "zaragoza": "zaragoza",
    "real zaragoza": "zaragoza",
    # Tenerife
    "tenerife": "tenerife",
    "cd tenerife": "tenerife",
    "club deportivo tenerife": "tenerife",
    # Hercules
    "hercules": "hercules",
    "hercules cf": "hercules",
    "hercules club de futbol": "hercules",
    # Recreativo
    "recreativo": "recreativo huelva",
    "recreativo huelva": "recreativo huelva",
    "rc recreativo de huelva": "recreativo huelva",
    # Xerez
    "xerez": "xerez",
    "xerez cd": "xerez",
    # Tarragona / Gimnastic
    "gimnastic": "gimnastic tarragona",
    "gimnastic tarragona": "gimnastic tarragona",
    "nastic": "gimnastic tarragona",
}

# Asegurar que todos los nombres canónicos se reconocen (identidad).
for _canonico in set(EQUIVALENCIAS.values()):
    EQUIVALENCIAS.setdefault(_canonico, _canonico)

# Conjunto de nombres reconocidos: alias (claves) y canónicos (valores).
EQUIPOS_CONOCIDOS = set(EQUIVALENCIAS.keys()) | set(EQUIVALENCIAS.values())


def normalizar_equipo(nombre: object) -> str:
    """Convierte el nombre del equipo a minúsculas y sin acentos."""
    nombre = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode()
    nombre = re.sub(r"[^a-z0-9]+", " ", nombre.lower()).strip()
    return EQUIVALENCIAS.get(nombre, nombre)


def es_equipo_conocido(nombre: object) -> bool:
    """Indica si el nombre (ya normalizado o no) corresponde a un equipo conocido."""
    return normalizar_equipo(nombre) in EQUIPOS_CONOCIDOS


def validar_equipo(nombre: object) -> tuple[str, bool]:
    """Devuelve (nombre_normalizado, es_conocido).

    No lanza excepciones: la decisión de filtrar/abortar se deja al llamador.
    """
    normalizado = normalizar_equipo(nombre)
    return normalizado, normalizado in EQUIPOS_CONOCIDOS


def equipos_desconocidos(nombres) -> set[str]:
    """Devuelve el conjunto de nombres de entrada que no están reconocidos."""
    desconocidos: set[str] = set()
    for nombre in nombres:
        normalizado = normalizar_equipo(nombre)
        if normalizado not in EQUIPOS_CONOCIDOS:
            desconocidos.add(str(nombre).strip())
    return desconocidos


def mascara_conocidos(locales, visitantes, origen: str) -> list[bool]:
    """True por cada partido cuyos dos equipos reconocemos. Avisa de los que no."""
    locales, visitantes = list(locales), list(visitantes)
    desconocidos = equipos_desconocidos(locales + visitantes)
    if desconocidos:
        log.warning(
            "Equipos no reconocidos de %s (se omiten sus partidos): %s", origen, sorted(desconocidos)
        )
    return [es_equipo_conocido(l) and es_equipo_conocido(v) for l, v in zip(locales, visitantes)]
