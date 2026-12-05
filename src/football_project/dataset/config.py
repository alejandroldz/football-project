import os

from dotenv import load_dotenv

load_dotenv()


class DatasetConfig:
    ANIO_INICIO = int(os.getenv("ANIO_INICIO", "2014"))
    # DATASET_PROVIVER (con la errata) se sigue aceptando como alias.
    PROVEEDOR = os.getenv("DATASET_PROVIDER") or os.getenv("DATASET_PROVIVER") or "football_data"
    OUTPUT_RAW = os.getenv("DATASET_OUTPUT_RAW", "data/raw/laliga.csv")
    OUTPUT_ELO = os.getenv("DATASET_OUTPUT_ELO", "data/raw/laliga_elo.csv")
    OUTPUT_FEATURES = os.getenv("DATASET_OUTPUT_FEATURES", "data/processed/laliga_features.csv")
    INCREMENTAL = os.getenv("DATASET_INCREMENTAL", "true").lower() == "true"
    DEVIG = os.getenv("DEVIG_METHOD", "proporcional").strip().lower()
