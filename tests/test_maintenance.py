import urllib.request

from football_project.deployment import maintenance
from football_project.repositories.providers.csv_state_repository import CsvStateRepository


def test_duration_is_saved_and_read(tmp_path):
    estado = CsvStateRepository(tmp_path)
    assert maintenance.read_duration(estado) is None
    maintenance.write_duration(estado, 123.4)
    assert maintenance.read_duration(estado) == 123.4
    estado.write(maintenance.DURATION_FILE, "no es json")
    assert maintenance.read_duration(estado) is None


def test_page_shows_message_estimate_and_refreshes(monkeypatch):
    monkeypatch.setenv("MAINTENANCE_MESSAGE", "Mensaje <b>de prueba</b>")
    monkeypatch.setenv("MAINTENANCE_REFRESH_SECONDS", "7")
    config = maintenance.settings()
    page = maintenance.render(config, 600, 0).decode()
    assert "Mensaje &lt;b&gt;de prueba&lt;/b&gt;" in page
    assert "unos 10 min" in page
    assert 'http-equiv="refresh" content="7"' in page
    assert "menos de 1 min" in maintenance.render(config, 600, 570).decode()
    assert "más de lo habitual" in maintenance.render(config, 600, 700).decode()


def test_server_answers_200_on_every_path():
    server = maintenance.Maintenance(0, estimate=300)
    try:
        port = server.server.server_address[1]
        for path in ("/", "/_stcore/health", "/cualquier/ruta"):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
                assert response.status == 200
                assert "Analizando mercado" in response.read().decode()
    finally:
        server.close()
