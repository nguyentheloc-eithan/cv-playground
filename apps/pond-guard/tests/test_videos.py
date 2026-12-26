"""Uploaded videos with stand-in engines: upload, analyze, result, cancel, limits."""
import time

import cv2
import numpy as np
import pytest

from pond_guard.alerts import Alerts
from pond_guard.api import create_app
from pond_guard.config import ConfigFile
from pond_guard.demo import make
from pond_guard.pipeline import Pipeline
from pond_guard.store import Store
from pond_guard.videos import Videos


class FakeEngines:
    working = True

    def look(self, frame, seq=0, t=0.0):
        return ([], [], []) if self.working else (None, None, None)

    def water(self, frame):
        """The demo pond."""
        h, w = frame.shape[:2]
        mask = np.zeros((round(640 * h / w), 640), np.uint8)
        return cv2.ellipse(mask, (320, 184), (160, 68), 0, 0, 360, 255, -1)


@pytest.fixture(scope="session")
def movie(tmp_path_factory):
    return make(tmp_path_factory.mktemp("demo") / "demo.mp4").read_bytes()


@pytest.fixture
def parts(tmp_path):
    config = ConfigFile(tmp_path / "config.json")
    store = Store(tmp_path / "data")
    alerts = Alerts(config, store)
    engines = FakeEngines()
    pipeline = Pipeline(config, store, alerts)
    videos = Videos(config, engines, tmp_path / "videos", pipeline.alarm)
    videos.start()
    client = create_app(config, store, pipeline, alerts, videos).test_client()
    assert client.post("/api/login", json={"token": config.data["server"]["token"]}).status_code == 200
    return config, store, engines, client


def wait(client, video_id, states=("done", "failed"), seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        item = client.get(f"/api/videos/{video_id}").json
        if item["state"] in states:
            return item
        time.sleep(0.05)
    raise AssertionError(item)


def test_upload_to_result(parts, movie):
    _, store, _, client = parts
    item = client.post("/api/videos?name=ao.mp4", data=movie).json
    assert (item["state"], item["width"], item["seconds"]) == ("queued", 1280, 40)
    assert client.get(f"/api/videos/{item['id']}/first.jpg").status_code == 200
    assert client.post(f"/api/videos/{item['id']}/analyze").status_code == 409
    done = wait(client, item["id"])
    assert [(e["type"], round(e["t"])) for e in done["events"]] == [("object_in_water", 9), ("fish_out", 26)]
    assert client.get(f"/api/videos/{item['id']}/result.mp4", headers={"Range": "bytes=0-9"}).status_code == 206
    assert done["water"] is True and done["warnings"] == []
    assert [e["type"] for e in store.list()] == ["fish_out", "object_in_water"]      # alarms, like from the camera
    assert store.list()[0]["detail"]["video"] == "ao.mp4" and store.list()[0]["snapshot"]
    assert client.delete(f"/api/videos/{item['id']}").status_code == 200
    assert client.get("/api/videos").json == []


def test_engine_failure_is_reported_not_hidden(parts, movie, monkeypatch):
    client = parts[3]
    parts[2].working = False
    monkeypatch.setattr("pond_guard.videos.time.sleep", lambda s: None)
    item = client.post("/api/videos", data=movie).json
    monkeypatch.undo()
    assert "AI" in wait(client, item["id"])["error"]


def test_cancel(parts, movie):
    client = parts[3]
    item = client.post("/api/videos", data=movie).json
    wait(client, item["id"], ("running",))
    assert client.post(f"/api/videos/{item['id']}/cancel").json["state"] == "uploaded"
    assert client.post(f"/api/videos/{item['id']}/analyze").json["state"] == "queued"


def test_bad_uploads(parts):
    config, _, _, client = parts
    assert client.post("/api/videos", data=b"not a video").status_code == 400
    config.data["uploads"]["max_mb"] = 0.001
    assert client.post("/api/videos", data=b"x" * 5000).status_code == 413
    assert client.get("/api/videos").json == []
    assert client.get("/api/videos/..%2F..%2Fconfig/first.jpg").status_code == 404


def test_login(parts):
    app = parts[3].application
    stranger = app.test_client()
    assert stranger.get("/").status_code in (200, 404)
    assert stranger.get("/api/videos").status_code == 401
    assert stranger.post("/api/login", json={"token": "x"}).status_code == 401
