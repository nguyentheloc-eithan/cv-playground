"""What the owner provides: profile, practice videos with the truth, score, and settings from the website."""
import json

import pytest

from pond_guard.config import ConfigError
from pond_guard.rules import IN_WATER
from pond_guard.teach import CAUTIOUS, TeachError, clean_truth, judge, score
from test_app import parts  # noqa: F401
from test_videos import movie, wait  # noqa: F401
from test_videos import parts as video_parts  # noqa: F401


def video(truth, *events, **more):
    return {"truth": truth, "events": [{"type": k, "t": t} for k, t in events], "state": "done", "seconds": 60, **more}


def test_judge_catches_misses_and_false_alarms():
    got = judge(video([{"kind": "water", "t": 20}, {"kind": "fish", "t": 40}],
                      ("person_fall", 5), ("person_at_edge", 6), ("person_vanished", 23), ("person_in_water", 55), ("fish_out", 51)))
    assert [(g["caught"], g["delay"]) for g in got["happened"]] == [(True, 3), (False, None)]
    # The second alarm for someone in the water is not false: they may still be there. A notice never is.
    assert [f["type"] for f in got["false"]] == ["person_fall", "fish_out"]


def test_wrong_name_at_the_right_time_is_a_miss_but_not_a_false_alarm():
    got = judge(video([{"kind": "water", "t": 20}], ("person_fall_pond", 21)))
    assert not got["happened"][0]["caught"] and got["false"] == []


def test_score_keeps_exam_apart_and_knows_old_settings():
    videos = [video([{"kind": "water", "t": 1}], ("person_in_water", 2), rules={"a": 1}), video([], ("person_fall", 2), exam=True, rules={"a": 2}),
              video(None, ("person_fall", 2))]
    got = score(videos, {"a": 2})
    assert got["practice"]["kinds"] == {"water": {"caught": 1, "total": 1}} and got["practice"]["false_people"] == 0
    assert got["exam"]["false_people"] == 1
    assert (got["practice"]["outdated"], got["exam"]["outdated"]) == (1, 0)
    assert IN_WATER >= {"person_vanished"}


@pytest.mark.parametrize("bad", ["x", [{"kind": "nope", "t": 1}], [{"kind": "water"}], [{"kind": "water", "t": 999}], [3]])
def test_bad_truth(bad):
    with pytest.raises(TeachError):
        clean_truth(bad, 60)


def test_profile_is_checked_private_and_kept(parts):  # noqa: F811
    store, client = parts[1], parts[3]
    good = {"pond": {"depth_cm": 60, "barrier": "none", "junk": 1}, "people": [{"name": "Bé", "group": "child", "height_cm": 95}]}
    assert client.put("/api/teach/profile", json=good).status_code == 200
    file = store.folder / "profile.json"
    assert file.stat().st_mode & 0o077 == 0
    assert "junk" not in json.loads(file.read_text())["pond"]
    assert client.put("/api/teach/profile", json={"pond": {"depth_cm": "deep"}}).status_code == 400
    assert client.get("/api/teach").json["profile"]["people"][0]["height_cm"] == 95


def test_sensitivity_changes_only_its_own_rules(parts):  # noqa: F811
    config, client = parts[0], parts[3]
    config.update("rules", {"rough_water": 0.4})
    assert client.post("/api/teach/sensitivity", json={"level": "cautious"}).json["sensitivity"] == "cautious"
    assert config.data["rules"]["vanished_seconds"] == CAUTIOUS["vanished_seconds"]
    assert client.post("/api/teach/sensitivity", json={"level": "normal"}).json["sensitivity"] == "normal"
    assert config.data["rules"]["vanished_seconds"] == 3 and config.data["rules"]["rough_water"] == 0.4
    assert client.post("/api/teach/sensitivity", json={"level": "off"}).status_code == 400


def test_alert_settings_never_show_secrets_or_take_a_command(parts):  # noqa: F811
    config, client = parts[0], parts[3]
    assert client.post("/api/teach/alerts", json={"telegram": True}).status_code == 400     # no token, nobody to tell
    got = client.post("/api/teach/alerts", json={"bot_token": "123:secret", "chats": [42], "telegram": True, "siren_command": ["rm"]})
    assert got.json["alerts"]["telegram"] and got.json["alerts"]["has_token"] and "secret" not in got.text
    assert config.data["alerts"]["siren_command"] == []
    client.post("/api/teach/alerts", json={"bot_token": ""})
    assert config.data["alerts"]["telegram"]["bot_token"] == "123:secret"       # an empty box keeps it
    got = client.post("/api/teach/camera", json={"host": "10.0.0.9", "password": "hidden"})
    assert got.json["camera"]["has_password"] and "hidden" not in got.text


def test_telegram_failure_hides_the_token(parts, monkeypatch):  # noqa: F811
    import requests
    config, client = parts[0], parts[3]
    config.update("alerts", {"telegram": {"bot_token": "123:secret"}})

    def fail(url, **_):
        raise requests.ConnectionError(url)
    monkeypatch.setattr("pond_guard.api.requests.get", fail)
    got = client.post("/api/teach/telegram-chats")
    assert got.status_code == 502 and "secret" not in got.text


def test_demo_cannot_write_settings(parts):  # noqa: F811
    config = parts[0]
    config.demo("x.mp4")
    with pytest.raises(ConfigError):
        config.update("rules", {})


def test_practice_video_is_silent_and_scored(video_parts, movie):  # noqa: F811
    _, store, _, client = video_parts
    item = client.post("/api/videos?name=a.mp4&lesson=things", data=movie).json
    assert client.post("/api/videos?lesson=nope", data=movie).status_code == 400
    assert len(wait(client, item["id"])["events"]) == 2
    assert store.list() == []                                           # no siren for staged videos
    url = f"/api/videos/{item['id']}/teach"
    assert client.post(url, json={"truth": [{"kind": "object", "t": 8.5}, {"kind": "water", "t": 30}]}).status_code == 200
    got = client.get("/api/teach").json
    assert got["score"]["practice"]["kinds"] == {"object": {"caught": 1, "total": 1}, "water": {"caught": 0, "total": 1}}
    assert got["score"]["practice"]["false_other"] == 1                 # the fish, which nobody said happened
    second = client.post("/api/videos?lesson=things", data=movie).json
    assert (item["exam"], second["exam"]) == (False, True)
    assert client.post("/api/teach/recheck").json == {"videos": 1}
    assert client.post(url, json={"lesson": None}).json["truth"] is None
