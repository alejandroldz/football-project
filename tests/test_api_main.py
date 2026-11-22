from football_project.api.main import main


def test_api_main(monkeypatch):
    called = {}

    def fake_run(*args, **kwargs):
        called["run"] = True
        called["kwargs"] = kwargs

    monkeypatch.setattr("uvicorn.run", fake_run)
    main()
    assert called["run"] is True
    assert called["kwargs"]["host"] == "0.0.0.0"
    assert called["kwargs"]["port"] == 8000

