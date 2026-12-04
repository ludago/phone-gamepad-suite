import asyncio
import json

import pytest
from aiohttp.test_utils import TestClient, TestServer

from volante_telemetria import APP_TITLE
from volante_telemetria.app import VolanteApp, log_paths
from volante_telemetria.config import Config


def test_log_paths_follow_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("VOLANTE_DATA_DIR", str(tmp_path / "otra"))
    log_dir, log_file = log_paths()
    assert log_dir == tmp_path / "otra" / "logs"
    assert log_file == log_dir / "volante.log"


@pytest.fixture
def app(tmp_path):
    config = Config(tmp_path / "config.json")
    config.data["controller"]["backend"] = "mock"
    config.data["controller"]["deadzone"] = 0.0
    config.data["controller"]["trigger_deadzone"] = 0.0
    return VolanteApp(config, open_browser=False, use_tray=False)


@pytest.fixture
async def client(app):
    app._loop = asyncio.get_running_loop()
    app._apply_task = asyncio.create_task(app._apply_loop())
    server = TestServer(app._make_web_app())
    test_client = TestClient(server)
    await test_client.start_server()
    yield test_client
    await test_client.close()
    app._stop.set()
    app._apply_task.cancel()
    try:
        await app._apply_task
    except asyncio.CancelledError:
        pass


async def test_pages(client):
    for path in ("/", "/wheel", "/dashboard", "/settings", "/test"):
        response = await client.get(path)
        assert response.status == 200, path
        assert "text/html" in response.headers["Content-Type"]


async def test_static_and_no_cache(client):
    response = await client.get("/static/common.js")
    assert response.status == 200
    assert response.headers["Cache-Control"] == "no-store"


async def test_health(client):
    response = await client.get("/api/health")
    assert response.status == 200
    data = await response.json()
    assert data["ok"] is True
    assert "version" in data


async def test_status(client):
    response = await client.get("/api/status")
    data = await response.json()
    assert data["app"] == APP_TITLE
    assert data["backend"]["name"] == "mock"
    assert data["clients"]["control"] == 0
    assert "network" in data
    assert "state" in data


async def test_get_and_update_config(client):
    response = await client.get("/api/config")
    config = await response.json()
    assert config["http_port"] == 8766

    response = await client.post(
        "/api/config", json={"controller": {"deadzone": 0.2}}
    )
    data = await response.json()
    assert data["ok"] is True
    assert data["config"]["controller"]["deadzone"] == 0.2
    assert data["restart_required"] is False

    response = await client.post("/api/config", json={"http_port": 9999})
    data = await response.json()
    assert data["restart_required"] is True

    response = await client.post("/api/config", json={"http_port": 70000})
    assert response.status == 400


async def test_reset_config(client):
    await client.post("/api/config", json={"http_port": 9999})
    response = await client.post("/api/config/reset", json={})
    data = await response.json()
    assert data["config"]["http_port"] == 8766
    assert data["restart_required"] is True


async def test_qr(client):
    response = await client.get("/api/qr?target=http")
    assert response.status == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Content-Type"].startswith(("image/svg+xml", "text/plain"))


async def test_logs(client):
    response = await client.get("/api/logs?lines=20")
    data = await response.json()
    assert "file" in data
    assert isinstance(data["lines"], list)
    assert len(data["lines"]) <= 20


async def test_control_websocket_updates_state(client, app):
    ws = await client.ws_connect("/ws/control?client=test-phone")
    hello = await ws.receive_json()
    assert hello["t"] == "hello"
    assert hello["client"] == "test-phone"
    assert "config" in hello

    await ws.send_json(
        {
            "t": "control",
            "steer": -0.7,
            "throttle": 0.5,
            "brake": 0,
            "buttons": {"drs": True},
            "seq": 7,
        }
    )
    response = await client.get("/api/status")
    status = await response.json()
    assert status["clients"]["control"] == 1
    assert status["state"]["steer"] == -0.7
    assert status["state"]["throttle"] == 0.5
    assert status["state"]["buttons"]["drs"] is True
    assert status["state"]["seq"] == 7

    await ws.send_str("ping")
    pong = await ws.receive_json()
    assert pong["t"] == "pong"

    await ws.send_str("no es json")
    error = await ws.receive_json()
    assert error["t"] == "error"

    await ws.close()
    response = await client.get("/api/status")
    status = await response.json()
    assert status["clients"]["control"] == 0
    assert status["state"]["active"] is False


async def test_dashboard_websocket_receives_state(client):
    control = await client.ws_connect("/ws/control?client=test-phone")
    await control.receive_json()
    dashboard = await client.ws_connect("/ws/dashboard")
    first = await dashboard.receive_json()
    assert first["t"] == "state"
    assert "state" in first

    await control.send_json({"t": "control", "steer": 0.4})
    message = await dashboard.receive_json()
    assert message["t"] == "state"
    assert message["state"]["steer"] == 0.4

    await dashboard.send_str(json.dumps({"t": "ping", "id": 3}))
    pong = await dashboard.receive_json()
    assert pong["t"] == "pong"
    assert pong["id"] == 3

    await dashboard.close()
    await control.close()


async def test_shutdown_from_localhost(client):
    response = await client.post("/api/shutdown", json={})
    data = await response.json()
    assert data["ok"] is True
