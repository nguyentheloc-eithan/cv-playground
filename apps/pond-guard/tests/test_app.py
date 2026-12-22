"""Config file and HTTP API, without a camera or engines."""
import json

import pytest

from pond_guard.alerts import Alerts
from pond_guard.api import create_app
from pond_guard.config import ConfigError, ConfigFile, rtsp_url
from pond_guard.pipeline import Pipeline
from pond_guard.store import Store
from pond_guard.videos import Videos


@pytest.fixture
def parts(tmp_path):
    config = ConfigFile(tmp_path / "config.json")
    store = Store(tmp_path / "data")
    alerts = Alerts(config, store)
    pipeline = Pipeline(config, store, alerts)
    app = create_app(config, store, pipeline, alerts, Videos(config, pipeline.engines, tmp_path / "videos"))
    client = app.test_client()
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {config.data['server']['token']}"
    return config, store, alerts, client


def test_first_start_creates_a_private_file_with_a_token(tmp_path):
    config = ConfigFile(tmp_path / "config.json")
    assert len(config.data["server"]["token"]) >= 12
    assert (tmp_path / "config.json").stat().st_mode & 0o077 == 0
    assert ConfigFile(tmp_path / "config.json").data["server"]["token"] == config.data["server"]["token"]


@pytest.mark.parametrize("change, message", [
    ({"camera": {"pasword": "x"}}, "unknown setting: camera.pasword"),
    ({"camera": {"port": "554"}}, "camera.port must be a number"),
    ({"camera": {"url": "http://x"}}, "rtsp://"),
    ({"zones": {"water": [[0, 0], [1, 1]]}}, "at least 3 points"),
    ({"alerts": {"telegram": {"enabled": True}}}, "bot_token"),
])
def test_mistakes_are_explained(tmp_path, change, message):
    (tmp_path / "config.json").write_text(json.dumps(change))
    with pytest.raises(ConfigError, match=message):
        ConfigFile(tmp_path / "config.json")


def test_password_is_escaped_in_the_address(tmp_path):
    cam = {**ConfigFile(tmp_path / "config.json").data["camera"], "password": "p@ss/1"}
    assert rtsp_url(cam) == "rtsp://admin:p%40ss%2F1@192.168.1.100:554/Streaming/Channels/101"


def test_broken_edit_keeps_the_last_good_settings(parts):
    config = parts[0]
    config.path.write_text("{ broken")
    assert config.reload() is False
    assert "not valid JSON" in config.error and config.data["server"]["port"] == 8320


def test_token_is_required(parts):
    client = parts[3]
    assert client.get("/healthz", headers={"Authorization": ""}).status_code == 200
    for path in ("/api/status", "/api/live.mjpg", "/api/events", "/api/events/1/clip.mp4"):
        assert client.get(path, headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_zones_are_saved_to_the_file(parts):
    config, _, _, client = parts
    zones = {"water": [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5]], "bank": [[0, 0], [1, 0], [1, 1]]}
    assert client.put("/api/zones", json=zones).json == zones
    assert json.loads(config.path.read_text())["zones"] == zones
    assert client.put("/api/zones", json={**zones, "water": [[2, 0], [1, 0], [1, 1]]}).status_code == 400


def test_event_flow(parts):
    _, store, _, client = parts
    event = client.post("/api/test-alert").json
    assert client.get("/api/status").json["urgent"][0]["id"] == event["id"]
    assert client.post(f"/api/events/{event['id']}/ack", json={"name": "Lộc"}).json["acked_by"] == "Lộc"
    assert client.get("/api/status").json["urgent"] == []
    assert client.post(f"/api/events/{event['id']}/review", json={"correct": False}).json["correct"] is False
    assert client.get("/api/events").json[0]["id"] == event["id"]
    assert client.get(f"/api/events/{event['id']}/clip.mp4").status_code == 404
    assert client.post("/api/events/999/ack", json={}).status_code == 404


def test_urgent_repeats_until_accepted(parts):
    _, store, alerts, _ = parts
    event = store.add("person_fall", "urgent", {})
    alerts._deliver([0, 0, event])
    assert len(alerts.queue) == 1                # waiting to repeat
    item = alerts.queue.pop()
    store.ack(event["id"], "A")
    alerts._deliver(item)
    assert alerts.queue == []


def test_status_has_no_secrets(parts):
    config, _, _, client = parts
    config.data["camera"]["password"] = "hidden-pass"
    text = client.get("/api/status").text
    assert "hidden-pass" not in text and config.data["server"]["token"] not in text
