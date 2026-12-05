"""Repositorios sobre Cloudflare R2. Cada clase solo elige el almacén: la lógica vive en `base/`."""
from football_project.repositories.stores.r2 import R2Store
from football_project.repositories.stores.r2_client import R2Client

from football_project.repositories.base.match_repository import BaseMatchRepository
from football_project.repositories.base.model_repository import BaseModelRepository
from football_project.repositories.base.next_matches_repository import (
    BaseNextMatchesRepository,
)
from football_project.repositories.base.prediction_history_repository import (
    BasePredictionHistoryRepository,
)
from football_project.repositories.base.state_repository import BaseStateRepository


class R2MatchRepository(BaseMatchRepository):
    def __init__(self, key: str, client: R2Client):
        super().__init__(R2Store(client), key)


class R2NextMatchesRepository(BaseNextMatchesRepository):
    def __init__(self, key: str, client: R2Client):
        super().__init__(R2Store(client), key)


class R2PredictionHistoryRepository(BasePredictionHistoryRepository):
    def __init__(self, key: str, client: R2Client, **opciones):
        super().__init__(R2Store(client), key, **opciones)


class R2StateRepository(BaseStateRepository):
    def __init__(self, key: str, client: R2Client):
        super().__init__(R2Store(client), key)


class R2ModelRepository(BaseModelRepository):
    def __init__(self, key: str, client: R2Client):
        super().__init__(R2Store(client), key)
