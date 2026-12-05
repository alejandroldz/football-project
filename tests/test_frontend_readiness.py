import importlib.util
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace
import requests
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('frontend_common', ROOT / 'frontend/common.py')
common = importlib.util.module_from_spec(spec)
with pytest.MonkeyPatch.context() as monkeypatch:
    monkeypatch.syspath_prepend(str(ROOT / "frontend"))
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

@pytest.mark.parametrize('loader,args',[(common.load_overview,()),(common.load_seasons,()),(common.load_teams,()),(common.load_standings,('2026',)),(common.load_evolution,('2026',)),(common.load_team,('barcelona',)),(common.load_h2h,('a','b')),(common.load_model_info,()),(common.load_jornada,()),(common.load_goles,())])
def test_every_loader_drops_failures_and_keeps_success(monkeypatch,loader,args):
    request=Mock(side_effect=[requests.Timeout('start'),response({'ok':True})])
    monkeypatch.setattr(common.requests,'request',request)
    assert loader(*args)[1]
    assert loader(*args)[0] == {'ok':True}
    assert loader(*args)[0] == {'ok':True}
    assert request.call_count == 2

@pytest.fixture
def clock(monkeypatch):
    state = SimpleNamespace(now=0.0, sleeps=[])
    def sleep(seconds):
        state.sleeps.append(seconds)
        state.now += seconds
    monkeypatch.setattr(common, 'time', SimpleNamespace(monotonic=lambda: state.now, sleep=sleep))
    return state


def test_readiness_uses_health_only_until_success(monkeypatch, clock):
    request=Mock(side_effect=[response({'detail':'start'},503),response({'status':'ok'})])
    monkeypatch.setattr(common.requests,'request',request)
    assert common.wait_for_backend() == ({'status':'ok'},None)
    assert request.call_count == 2
    assert clock.now == 5
    assert all(c.args[1].endswith('/health') for c in request.call_args_list)

def test_health_never_uses_stale_success(monkeypatch):
    request=Mock(side_effect=[response({'status':'ok'}),response({'detail':'restart'},503)])
    monkeypatch.setattr(common.requests,'request',request)
    assert common.load_health()[0]
    assert common.load_health()[1] == 'restart'

def test_readiness_requires_http_200(monkeypatch, clock):
    monkeypatch.setattr(common.requests,'request',Mock(return_value=response({'status':'ok'},202)))
    assert common.wait_for_backend(max_wait=5)[0] is None

def test_readiness_fast_503_uses_full_time_budget(monkeypatch, clock):
    request=Mock(return_value=response({'detail':'starting'},503))
    monkeypatch.setattr(common.requests,'request',request)
    assert common.wait_for_backend()[0] is None
    assert clock.now == 240
    assert request.call_count == 48
    assert clock.sleeps == [5] * 48


@pytest.mark.parametrize('ready_at', [66, 180, 235])
def test_prolonged_cold_start_recovers_automatically(monkeypatch, clock, ready_at):
    def request(*args, **kwargs):
        return response({'status':'ok'}) if clock.now >= ready_at else response({'detail':'starting'},503)
    probe=Mock(side_effect=request)
    monkeypatch.setattr(common.requests,'request',probe)
    assert common.wait_for_backend() == ({'status':'ok'},None)
    assert ready_at <= clock.now < ready_at + 5
    assert all(c.args[1].endswith('/health') for c in probe.call_args_list)


def test_timeouts_and_last_probe_are_bounded(monkeypatch, clock):
    timeouts=[]
    def request(*args, **kwargs):
        timeouts.append(kwargs['timeout'])
        clock.now += kwargs['timeout']
        raise requests.Timeout('starting')
    monkeypatch.setattr(common.requests,'request',request)
    assert common.wait_for_backend(max_wait=32)[0] is None
    assert timeouts == [15, 12]
    assert clock.now == 32


def test_sleep_does_not_exceed_remaining_time(monkeypatch, clock):
    monkeypatch.setattr(common.requests,'request',Mock(return_value=response({},503)))
    assert common.wait_for_backend(max_wait=12)[0] is None
    assert clock.sleeps == [5,5,2]
    assert clock.now == 12


@pytest.mark.parametrize('max_wait,delay', [(0,5),(-1,5),(5,0),(5,-1)])
def test_invalid_wait_settings_are_rejected(max_wait,delay):
    with pytest.raises(ValueError):
        common.wait_for_backend(max_wait=max_wait,delay=delay)

def test_clear_cache_forces_new_data(monkeypatch):
    request=Mock(return_value=response({'ok':True}))
    monkeypatch.setattr(common.requests,'request',request)
    common.load_overview()
    common.clear_cache()
    common.load_overview()
    assert request.call_count == 2


def test_cache_pins_requests_to_health_version(monkeypatch):
    session = {"_data_version": "a"}
    monkeypatch.setattr(common.st, "session_state", session)
    request = Mock(side_effect=[response({"version": "a"}), response({"version": "b"})])
    monkeypatch.setattr(common.requests, "request", request)

    assert common.load_overview()[0] == {"version": "a"}
    assert common.load_overview()[0] == {"version": "a"}
    session["_data_version"] = "b"
    assert common.load_overview()[0] == {"version": "b"}
    assert [call.kwargs["headers"] for call in request.call_args_list] == [
        {"X-Data-Version": "a"}, {"X-Data-Version": "b"},
    ]


def test_retry_connection_runs_only_one_readiness_batch(monkeypatch, clock):
    import sys
    from streamlit.testing.v1 import AppTest

    monkeypatch.setitem(sys.modules, "common", common)
    request = Mock(return_value=response({"detail": "starting"}, 503))
    monkeypatch.setattr(common.requests, "request", request)
    app = AppTest.from_file(str(ROOT / "frontend/streamlit_app.py"))
    app.run(timeout=10)
    assert not app.exception
    assert request.call_count == 48
    request.reset_mock()
    next(button for button in app.button if button.label == "Reintentar conexión").click().run(timeout=10)
    assert not app.exception
    assert request.call_count == 48
    assert all(call.args[1].endswith("/health") for call in request.call_args_list)


def test_entrypoint_waits_through_long_503_then_runs_page_once(monkeypatch, clock):
    import sys
    from streamlit.testing.v1 import AppTest
    monkeypatch.setitem(sys.modules, "common", common)
    def request(*args, **kwargs):
        assert args[1].endswith('/health')
        return response({'status':'ok'}) if clock.now >= 70 else response({'detail':'starting'},503)
    probe=Mock(side_effect=request)
    monkeypatch.setattr(common.requests,'request',probe)
    navigation=Mock()
    monkeypatch.setattr(common.st, 'navigation', Mock(return_value=navigation))
    app=AppTest.from_file(str(ROOT / 'frontend/streamlit_app.py')).run(timeout=10)
    assert not app.exception
    assert clock.now == 70
    assert probe.call_count == 15
    navigation.run.assert_called_once()
    assert not app.info
    assert not any(button.label == 'Reintentar conexión' for button in app.button)
