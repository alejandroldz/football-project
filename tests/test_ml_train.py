from football_project.ml_1x2.train import run


def test_train_run(monkeypatch, tmp_path):
    called = {}

    class FakeTrainer:
        def __init__(self, name, version):
            self.name = name
            self.version = version

        def train_from_repository(self, repository, **kwargs):
            called["train_from_repository"] = True
            return {
                "test_acc": 0.8,
                "test_logloss": 0.5,
                "model": object(),
            }

        def save_bundle(self, results, repository):
            called["save_bundle"] = repository

    monkeypatch.setattr("football_project.ml_1x2.train.Trainer", FakeTrainer)
    monkeypatch.setattr(
        "football_project.ml_1x2.train.create_repository",
        lambda path=None: object(),
    )

    import sys

    monkeypatch.setattr(
        "football_project.ml_1x2.train.create_model_repository", lambda modelo: modelo
    )
    monkeypatch.setattr(sys, "argv", ["train", "--name", "XGB"])
    try:
        run()
    except SystemExit:
        pass

    assert called["train_from_repository"] is True
    assert called["save_bundle"] == "1x2"

