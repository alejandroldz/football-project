from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from football_project.repositories import factory
from football_project.repositories.implementations.r2.cliente import R2Client
from football_project.repositories.snapshot import CURRENT, SnapshotStore


class MemoryR2:
    def __init__(self):
        self.objects = {}
        self.revision = 0

    def head(self, key):
        return self.objects.get(key, (None, None))[1]

    def upload(self, key, path, info):
        return self.put(key, path.read_bytes(), info)

    def put(self, key, body, info, **options):
        assert info == self.head(key)
        self.revision += 1
        metadata = {
            "ETag": str(self.revision),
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

    def delete_keys(self, keys):
        for key in keys:
            self.objects.pop(key, None)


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
    from football_project.repositories.implementations.r2 import R2MatchRepository

    monkeypatch.setattr(factory, "R2Client", MemoryR2)
    monkeypatch.setattr(factory.DatabaseConfig, "PROVIDER", "r2")
    assert isinstance(factory.create_datos().raw, R2MatchRepository)


def test_publish_keeps_current_and_previous_versions(tmp_path):
    repository = MemoryR2()
    store = SnapshotStore(repository)
    path = tmp_path / "data" / "partidos.csv"
    path.parent.mkdir()
    unrelated = "football/versions/manual/no-borrar"
    repository.put(unrelated, b"manual", None)
    prefixes = []
    for data in (b"primera", b"segunda", b"tercera"):
        path.write_bytes(data)
        _, prefix = store.publish(tmp_path, store.head())
        prefixes.append(prefix)

    first, previous, current = prefixes
    assert store.head()["Metadata"] == {"prefix": current, "previous-prefix": previous}
    assert not list(repository.keys(first))
    assert repository.objects[previous + "data/partidos.csv"][0] == b"segunda"
    assert repository.objects[current + "data/partidos.csv"][0] == b"tercera"
    assert repository.objects[unrelated][0] == b"manual"


def test_publish_conflict_does_not_delete_other_versions(tmp_path):
    repository = MemoryR2()
    store = SnapshotStore(repository)
    path = tmp_path / "data" / "partidos.csv"
    path.parent.mkdir()
    path.write_bytes(b"partidos")
    _, first = store.publish(tmp_path, None)
    outdated = store.head()
    _, winner = store.publish(tmp_path, outdated)

    with pytest.raises(AssertionError):
        store.publish(tmp_path, outdated)

    assert store.prefix(repository.head(CURRENT)) == winner
    assert list(repository.keys(first))
    assert list(repository.keys(winner))


def test_cleanup_failure_does_not_fail_publication(tmp_path, monkeypatch, caplog):
    repository = MemoryR2()
    store = SnapshotStore(repository)
    path = tmp_path / "data" / "partidos.csv"
    path.parent.mkdir()
    path.write_bytes(b"partidos")
    _, first = store.publish(tmp_path, None)
    _, second = store.publish(tmp_path, store.head())

    def fail_delete(keys):
        raise OSError("borrado no disponible")

    with monkeypatch.context() as patch:
        patch.setattr(repository, "delete_keys", fail_delete)
        etag, third = store.publish(tmp_path, store.head())

    assert "Versión publicada, pero falló la limpieza de R2" in caplog.text
    assert store.head()["ETag"] == etag
    assert list(repository.keys(first))
    assert list(repository.keys(second))
    assert list(repository.keys(third))

    _, fourth = store.publish(tmp_path, store.head())
    assert not list(repository.keys(first))
    assert not list(repository.keys(second))
    assert list(repository.keys(third))
    assert list(repository.keys(fourth))


def test_r2_client_detects_partial_deletion_errors():
    client = R2Client.__new__(R2Client)
    client.prefix = "namespace/"
    client.bucket = "bucket"
    client.s3 = Mock()
    client.s3.delete_objects.return_value = {"Errors": [{"Key": "namespace/old", "Code": "AccessDenied"}]}

    with pytest.raises(RuntimeError, match="AccessDenied"):
        client.delete_keys(["old"])

    client.s3.delete_objects.assert_called_once_with(
        Bucket="bucket", Delete={"Objects": [{"Key": "namespace/old"}], "Quiet": True}
    )
