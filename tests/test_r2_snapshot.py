from datetime import datetime, timedelta, timezone

import pandas as pd

from football_project.repositories import factory
from football_project.repositories.providers.r2_match_repository import R2MatchRepository
from football_project.repositories.providers.r2_next_matches_repository import R2NextMatchesRepository
from football_project.repositories.providers.r2_prediction_history_repository import R2PredictionHistoryRepository
from football_project.repositories.snapshot import SnapshotStore


class MemoryR2:
    def __init__(self):
        self.objects = {}

    def head(self, key):
        return self.objects.get(key, (None, None))[1]

    def upload(self, key, path, info):
        return self.put(key, path.read_bytes(), info)

    def put(self, key, body, info, **options):
        assert info == self.head(key)
        metadata = {
            "ETag": str(len(self.objects)),
            "LastModified": datetime.now(timezone.utc),
            "Metadata": options.get("Metadata", {}),
        }
        self.objects[key] = (body, metadata)
        return metadata

    def download(self, key, path):
        if key not in self.objects:
            return None
        body, info = self.objects[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return info

    def keys(self, prefix):
        return (key for key in self.objects if key.startswith(prefix))


def test_snapshot_round_trip_and_recovery_after_a_day(tmp_path):
    work = tmp_path / "work"
    artifacts = {
        "data/history/predictions.csv": b"local,prediction\nA,H\n",
        "models/model.joblib": b"model bytes",
    }
    for name, contents in artifacts.items():
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)

    repository = MemoryR2()
    store = SnapshotStore(repository)
    assert store.update_due(store.head(), datetime.now(timezone.utc))
    etag, prefix = store.publish(work, store.head())
    assert etag == store.head()["ETag"]
    assert prefix == store.prefix(store.head())

    restarted = SnapshotStore(repository)
    restored = tmp_path / "restored"
    restarted.download(restarted.head(), restored)
    for name, contents in artifacts.items():
        assert (restored / name).read_bytes() == contents

    last = restarted.head()["LastModified"]
    assert not restarted.update_due(restarted.head(), last + timedelta(hours=23))
    assert restarted.update_due(restarted.head(), last + timedelta(days=1))


def test_r2_repositories_use_the_csv_contracts():
    frame = pd.DataFrame({
        "fecha_partido": ["2026-12-05"],
        "equipo_local": ["A"],
        "equipo_visitante": ["B"],
    })
    storage = MemoryR2()
    matches = R2MatchRepository("data/matches.csv", storage)
    assert matches.save(frame).as_posix() == "data/matches.csv"
    pd.testing.assert_frame_equal(matches.get_all(), frame)
    assert matches.get_match("A", "B", "2026-12-05")["equipo_local"] == "A"

    upcoming = R2NextMatchesRepository("data/next", storage)
    assert not upcoming.exists(1)
    upcoming.save(frame, 1)
    assert upcoming.exists(1)
    pd.testing.assert_frame_equal(upcoming.get(1), frame)

    history = R2PredictionHistoryRepository("data/history", storage)
    assert history.get().empty
    history.save_goals([])
    assert not history.exists()
    history.save([])
    assert history.exists()
    assert history.get().empty


def test_factory_selects_r2_for_all_three_repositories(monkeypatch):
    monkeypatch.setattr(factory, "R2Repository", MemoryR2)
    monkeypatch.setattr(factory.DatabaseConfig, "PROVIDER", "r2")
    assert isinstance(factory.create_repository(), R2MatchRepository)
    assert isinstance(factory.create_next_matches_repository(), R2NextMatchesRepository)
    assert isinstance(factory.create_prediction_history_repository(), R2PredictionHistoryRepository)
