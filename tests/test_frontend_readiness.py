import importlib.util
from pathlib import Path
from unittest.mock import Mock
import requests
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('frontend_common', ROOT / 'frontend/common.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)

@pytest.fixture(autouse=True)
def reset():
    common.clear_cache()
    yield
    common.clear_cache()

def response(data, status=200):
    reply = Mock(status_code=status)
    reply.json.return_value = data
    if status >= 400:
        reply.raise_for_status.side_effect = requests.HTTPError(response=reply)
    return reply

@pytest.mark.parametrize('failure', [requests.Timeout('cold start'), requests.ConnectionError('offline'), response({'detail':'starting'},503)])
def test_failed_result_is_not_cached(monkeypatch, failure):
    request=Mock(side_effect=[failure, response({'ready':True})])
    monkeypatch.setattr(common.requests, 'request', request)
    assert common.load_overview()[1]
    assert common.load_overview() == ({'ready':True},None)
    assert common.load_overview() == ({'ready':True},None)
    assert request.call_count == 2

@pytest.mark.parametrize('empty', [None,{},[]])
def test_empty_json_is_not_cached(monkeypatch,empty):
    request=Mock(side_effect=[response(empty),response({'ready':True})])
    monkeypatch.setattr(common.requests,'request',request)
    assert common.load_overview() == (empty,None)
    assert common.load_overview() == ({'ready':True},None)
    assert request.call_count == 2

def test_invalid_json_not_cached(monkeypatch):
    bad=response(None)
    bad.json.side_effect=requests.exceptions.JSONDecodeError('bad','',0)
    request=Mock(side_effect=[bad,response({'ready':True})])
    monkeypatch.setattr(common.requests,'request',request)
    assert common.load_overview()[1]
    assert common.load_overview()[0] == {'ready':True}

@pytest.mark.parametrize('loader,args',[(common.load_overview,()),(common.load_seasons,()),(common.load_teams,()),(common.load_standings,('2026',)),(common.load_evolution,('2026',)),(common.load_team,('barcelona',)),(common.load_h2h,('a','b')),(common.load_model_info,()),(common.load_jornada,())])
def test_every_loader_drops_failures_and_keeps_success(monkeypatch,loader,args):
    request=Mock(side_effect=[requests.Timeout('start'),response({'ok':True})])
    monkeypatch.setattr(common.requests,'request',request)
    assert loader(*args)[1]
    assert loader(*args)[0] == {'ok':True}
    assert loader(*args)[0] == {'ok':True}
    assert request.call_count == 2

def test_readiness_uses_health_only_until_success(monkeypatch):
    request=Mock(side_effect=[response({'detail':'start'},503),response({'status':'ok'})])
    monkeypatch.setattr(common.requests,'request',request)
    monkeypatch.setattr(common.time,'sleep',Mock())
    assert common.wait_for_backend() == ({'status':'ok'},None)
    assert request.call_count == 2
    assert all(c.args[1].endswith('/health') for c in request.call_args_list)

def test_health_never_uses_stale_success(monkeypatch):
    request=Mock(side_effect=[response({'status':'ok'}),response({'detail':'restart'},503)])
    monkeypatch.setattr(common.requests,'request',request)
    assert common.load_health()[0]
    assert common.load_health()[1] == 'restart'

def test_readiness_requires_http_200(monkeypatch):
    monkeypatch.setattr(common.requests,'request',Mock(return_value=response({'status':'ok'},202)))
    assert common.wait_for_backend(attempts=1)[0] is None

def test_readiness_stops_after_three_failures(monkeypatch):
    request=Mock(side_effect=requests.Timeout('still starting'))
    monkeypatch.setattr(common.requests,'request',request)
    sleep=Mock()
    monkeypatch.setattr(common.time,'sleep',sleep)
    assert common.wait_for_backend()[0] is None
    assert request.call_count == 3
    assert sleep.call_count == 2

def test_clear_cache_forces_new_data(monkeypatch):
    request=Mock(return_value=response({'ok':True}))
    monkeypatch.setattr(common.requests,'request',request)
    common.load_overview()
    common.clear_cache()
    common.load_overview()
    assert request.call_count == 2


@pytest.mark.parametrize("button_label", ["Reintentar conexión", "Actualizar datos"])
def test_click_runs_only_one_readiness_batch(monkeypatch, button_label):
    import sys
    from streamlit.testing.v1 import AppTest

    monkeypatch.setitem(sys.modules, "common", common)
    request = Mock(return_value=response({"detail": "starting"}, 503))
    monkeypatch.setattr(common.requests, "request", request)
    monkeypatch.setattr(common.time, "sleep", Mock())
    app = AppTest.from_file(str(ROOT / "frontend/streamlit_app.py"))
    app.run(timeout=10)
    assert not app.exception
    assert request.call_count == 3
    request.reset_mock()
    next(button for button in app.button if button.label == button_label).click().run(timeout=10)
    assert not app.exception
    assert request.call_count == 3
    assert all(call.args[1].endswith("/health") for call in request.call_args_list)
