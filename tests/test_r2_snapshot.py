from datetime import datetime, timedelta, timezone

import pandas as pd

from football_project.repositories import factory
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


def test_factory_selects_r2_store(monkeypatch):
    from football_project.repositories.stores.r2 import R2Store

    monkeypatch.setattr(factory, "R2Repository", MemoryR2)
    monkeypatch.setattr(factory.DatabaseConfig, "PROVIDER", "r2")
    assert isinstance(factory.create_store(), R2Store)
    assert isinstance(factory.create_datos().raw.store, R2Store)
