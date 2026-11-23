import os

from dotenv import load_dotenv

load_dotenv()


class DatabaseConfig:
    PROVIDER = os.getenv("DATABASE_PROVIDER", "csv")
    PATH = os.getenv("DATABASE_PATH", "data/processed/laliga_features.csv")