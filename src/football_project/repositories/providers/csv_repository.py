from datetime import date
from pathlib import Path

import pandas as pd


class CsvMatchRepository:
    """Reads match data from a CSV file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def get_all(self) -> pd.DataFrame:
        if not self.path.is_file():
            raise FileNotFoundError(f"CSV file not found at {self.path}")
        df = pd.read_csv(self.path)
        if df.empty:
            raise ValueError(f"CSV file at {self.path} is empty")
        return df

    def save(self, df: pd.DataFrame, ruta: Path | str | None = None) -> Path:
        if ruta is None:
            ruta = self.path
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(
            ruta,
            index=False,
            encoding="utf-8-sig",
            date_format="%Y-%m-%d",
        )
        print(f"Archivo generado: {ruta}")
        return ruta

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
        matches = self.get_all()
        return matches.sample(n=1).iloc[0]
