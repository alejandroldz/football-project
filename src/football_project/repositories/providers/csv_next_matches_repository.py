from pathlib import Path

import pandas as pd

from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)


class CsvNextMatchesRepository(NextMatchesRepository):
    """Guarda/lee próximos partidos en data/next/next_matches_l{n}.csv o next_matches.csv."""

    def __init__(self, base_dir: str | Path = "data/next") -> None:
        self.base_dir = Path(base_dir)

    def _ruta(self, limite: int | None) -> Path:
        if limite is not None:
            return self.base_dir / f"next_matches_l{limite}.csv"
        return self.base_dir / "next_matches.csv"

    def save(self, df: pd.DataFrame, limite: int | None = None) -> Path:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        ruta = self._ruta(limite)
        df.to_csv(
            ruta,
            index=False,
            encoding="utf-8-sig",
            date_format="%Y-%m-%d",
        )
        print(f"Archivo generado: {ruta} ({len(df)} partidos)")
        return ruta

    def get(self, limite: int | None = None) -> pd.DataFrame:
        ruta = self._ruta(limite)
        if not ruta.is_file():
            raise FileNotFoundError(
                f"No hay próximos partidos guardados para límite={limite} en {ruta}"
            )
        return pd.read_csv(ruta, encoding="utf-8-sig")

    def exists(self, limite: int | None = None) -> bool:
        return self._ruta(limite).is_file()
