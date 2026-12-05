from datetime import date
from io import BytesIO

import pandas as pd

from football_project.repositories.interfaces.blob_store import BlobStore
from football_project.repositories.interfaces.match_repository import MatchRepository


class BaseMatchRepository(MatchRepository):
    """Toda la lógica de los partidos (CSV sobre un almacén). Los medios solo eligen el almacén."""

    def __init__(self, store: BlobStore, key: str):
        self.store = store
        self.key = str(key)

    def stamp(self):
        return self.key, self.store.stamp(self.key)

    def get_all(self) -> pd.DataFrame:
        data = self.store.read(self.key)
        if data is None:
            raise FileNotFoundError(f"CSV file not found at {self.key}")
        try:
            df = pd.read_csv(BytesIO(data), encoding="utf-8-sig")
        except pd.errors.EmptyDataError:
            df = pd.DataFrame()
        if df.empty:  # vacío = sin datos, igual que ausente, en cualquier almacén
            raise FileNotFoundError(f"CSV file at {self.key} has no data")
        return df

    def save(self, df: pd.DataFrame) -> None:
        csv = df.to_csv(index=False, date_format="%Y-%m-%d")
        self.store.write(self.key, csv.encode("utf-8-sig"))

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        matches = self.get_all()
        fecha_value = fecha.isoformat() if isinstance(fecha, date) else fecha
        match = matches[
            (matches["equipo_local"] == local)
            & (matches["equipo_visitante"] == visitante)
            & (matches["fecha_partido"].astype(str) == fecha_value)
        ]
        if match.empty:
            raise Exception(f"No match found for local={local}, visitante={visitante}, fecha={fecha_value}")
        return match.iloc[0]

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]
