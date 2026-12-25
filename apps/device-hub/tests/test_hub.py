import copy
import io
import json
import time
from pathlib import Path

import pytest
import yaml

from device_hub import insights, planner, reader as reader_module, thing
from device_hub.reader import Reader
from device_hub.server import create_app
from device_hub.store import Store

APP = Path(__file__).parent.parent
PLATFORM = yaml.safe_load((APP / "config" / "platform.yaml").read_text())
SRC = {"document": "a.md", "page": 2, "line": None, "quote": "q"}
OURS = {"X-Device-Hub": "1"}


def profile(protocol="modbus_tcp", kind="meter", **more):
    op = lambda name, access="read": {"kind": "command", "name": name, "address": name, "access": access, "params": ["x"], "description": None, "source": SRC}
    value = lambda name, unit, address: {"name": name, "type": "float", "unit": unit, "address": address, "access": "read", "range": None, "description": None, "source": SRC}
    base = {"device": {"name": "Meter 1", "vendor": "Acme"}, "kinds": [{"name": kind, "mentions": 3, "source": SRC}], "interfaces": [],
            "protocols": [{"name": protocol, "mentions": 3, "source": SRC}] if protocol else [], "endpoints": [{"host": None, "port": 502, "transport": "tcp", "source": SRC}],
            "settings": [], "auth": [{"name": "none", "mentions": 1, "source": SRC}], "operations": [op("read energy total"), op("reset", "write")],
            "fields": [value("Voltage", "V", "0x00"), value("Energy", "kWh", "0x02"), value("Loose", "", None)],
            "topics": {"errors": {"value": "error codes", "source": SRC}, "timeout": {"value": "500 ms", "source": SRC}}, "documents": [], "warnings": []}
    return {**base, **more}


def checks(result):
    return {c["key"]: c for c in result["checks"]}


def test_points_add_up_and_every_gap_has_a_question():
    r = planner.assess(profile(), PLATFORM)
    assert r["score"] == round(100 * sum(c["earned"] for c in r["checks"]) / sum(c["points"] for c in r["checks"]))
    assert r["score"] >= 90 and all(c["ask"] for c in r["missing"])


@pytest.mark.parametrize("change,limit", [({"protocols": []}, 25), ({"operations": [], "fields": []}, 40)])
def test_a_gap_that_blocks_everything_limits_the_score(change, limit):
    r = planner.assess(profile(**change), PLATFORM)
    assert r["score"] <= limit


def test_unsupported_protocol_is_limited_and_never_called_ready():
    r = planner.assess(profile("opcua"), PLATFORM)
    assert r["score"] <= 55 and r["level"] != "ready"
    assert planner.assess(profile("modbus_rtu"), PLATFORM)["level"] != "ready"


def test_a_device_that_moves_needs_a_safe_stop():
    ops = profile()["operations"]
    r = planner.assess(profile("http", "lock", operations=ops), PLATFORM)
    assert checks(r)["safety"]["state"] == "missing" and r["score"] <= 75
    assert "safety" not in checks(planner.assess(profile(), PLATFORM))


def test_an_answer_raises_the_score_and_says_who_said_it():
    p = profile("http", "lock")
    before = planner.assess(p, PLATFORM)
    after = planner.assess(p, PLATFORM, {"safety": "Mất điện thì tự mở"})
    assert after["score"] > before["score"] and checks(after)["safety"]["by_user"] and "Bạn đã nhập" in checks(after)["safety"]["found"]


def test_unknown_kind_is_a_gap():
    r = planner.assess(profile(kinds=[]), PLATFORM)
    assert checks(r)["coverage"]["state"] == "missing"


def test_every_kind_and_protocol_gives_a_whole_report():
    for kind in PLATFORM["kinds"]:
        for protocol in [*PLATFORM["protocols"], None]:
            r = planner.assess(profile(protocol, kind), PLATFORM)
            assert 0 <= r["score"] <= 100 and len(r["plan"]) == 5
            assert "None" not in planner.markdown({"name": "x"}, r)


def test_thing_description_invents_no_address():
    project = {"id": "a" * 12, "name": "x", "form": {}}
    p = profile()
    t = thing.describe(project, planner.assess(p, PLATFORM), p)
    assert t["properties"]["Voltage"]["forms"][0] == {"op": "readproperty", "href": "0x00", "hub:protocol": "modbus_tcp"}
    assert "Loose" not in t["properties"] and t["hub:dataFields"][0]["name"] == "Loose"
    assert "base" not in t and list(t["actions"]) == ["reset"]
    assert all(set(x["security"]) <= set(x["securityDefinitions"]) for x in [t])


def op(name, access="write", kind="command"):
    return {"kind": kind, "name": name, "address": name, "access": access, "params": [], "description": None, "source": SRC}


def value(name, unit=None, address=None, access=None):
    return {"name": name, "type": "int", "unit": unit, "address": address, "access": access, "range": None, "description": None, "source": SRC}


def found(kind, name, **more):
    return next(c for c in planner.capabilities(profile(**{"operations": [], "fields": [], **more}), PLATFORM["kinds"][kind]) if c["name"] == name)


def test_a_command_is_chosen_by_what_it_does_not_only_by_its_name():
    assert found("gateway", "Ghi lệnh", operations=[op("GET /reset output", "read", "http")])["found"] == []
    assert found("light", "Bật và tắt", fields=[value("power_source")])["found"] == []
    assert found("meter", "Đọc tổng tích lũy", fields=[value("Total power", "W"), value("Total active energy", "kWh")])["found"] == ["Total active energy"]
    assert found("meter", "Đọc giá trị tức thời", fields=[value("Voltage", "Volts")])["found"] == ["Voltage"]
    assert found("pan_tilt", "Dừng", operations=[op("Set stop bit of port 2"), op("STOP")])["found"][0] == "STOP"


def test_a_control_whose_access_is_unknown_is_not_called_sure():
    assert not found("light", "Bật và tắt", fields=[value("on")])["sure"]
    assert found("light", "Bật và tắt", operations=[op("turn on")])["sure"] and found("sensor", "Đọc giá trị đo", fields=[value("temperature")])["sure"]


def test_a_motor_with_a_status_led_is_a_motor():
    kinds = [{"name": "light", "mentions": 24, "source": SRC}, {"name": "motor", "mentions": 21, "source": SRC}]
    p = profile(kinds=kinds, operations=[op("Goal Velocity"), op("stop")], fields=[value("Moving Status", None, "1", "read")])
    assert planner.choose_kind(p, PLATFORM) == "motor"
    assert planner.choose_kind({**p, "kinds": [{**kinds[0], "defined": True}, kinds[1]]}, PLATFORM) == "light"


def test_next_steps_promise_the_score_that_the_answers_really_give():
    p = profile("http", "lock", auth=[], topics={}, operations=[op("unlock"), op("lock"), op("get state", "read")])
    r = planner.assess(p, PLATFORM)
    assert r["next"][0]["key"] == "safety"
    answers = {}
    for n in r["next"]:
        answers[n["key"]] = "x"
        assert n["answerable"] and planner.assess(p, PLATFORM, answers)["score"] == n["score"]


def test_next_steps_start_with_the_protocol_and_the_commands():
    steps = planner.assess(profile(None, "sensor", operations=[], fields=[]), PLATFORM)["next"]
    assert [n["key"] for n in steps[:2]] == ["protocol", "commands"] and "driver" not in [n["key"] for n in steps]


def test_contradictions_are_shown_and_a_clean_profile_has_none():
    assert planner.assess(profile(), PLATFORM)["doubts"] == []
    p = profile(fields=[value("Power", "W", "0x0E", "read"), value("Password lock", None, "0x0E", "read")])
    texts = " ".join(d["text"] for d in planner.assess(p, PLATFORM, {}, {"port": 503, "protocol": "http"})["doubts"])
    assert "503" in texts and "0x0e" in texts and "HTTP / REST" in texts


def test_fleet_ranks_drivers_and_only_offers_scenes_with_both_commands():
    sensor = planner.assess(profile("zigbee", "sensor", fields=[value("temperature", "C")]), PLATFORM)
    switch = planner.assess(profile("mqtt", "switch", operations=[op("relay on"), op("state", "read")]), PLATFORM)
    mute = planner.assess(profile("mqtt", "switch", operations=[], fields=[]), PLATFORM)
    f = insights.fleet([("1", "S", sensor), ("2", "R", switch), ("3", "M", mute)], PLATFORM)
    assert [d["protocol"] for d in f["drivers"]] == ["zigbee"] and f["drivers"][0]["gain"] > 0
    assert [(s["then"]["name"], s["possible"], s["moves"]) for s in f["scenes"]] == [("R", True, True), ("M", False, True)]
    assert f["scenes"][0]["drivers"] == ["Zigbee"]


def test_every_scene_names_things_that_exist():
    for s in PLATFORM["scenes"]:
        for end in (s["when"], s["then"]):
            assert end["capability"] in [c["name"] for c in PLATFORM["kinds"][end["kind"]]["capabilities"]]


# The website's API, with the reader core replaced by a stand-in.

class Answer:
    def __init__(self, body, status=200):
        self.body, self.status_code, self.ok = body, status, status < 400

    def json(self):
        return self.body


@pytest.fixture
def hub(tmp_path, monkeypatch):
    replies = {"analyze": Answer(profile())}
    monkeypatch.setattr(reader_module.requests, "get", lambda *a, **k: Answer({"status": "ok", "assistant": False}))
    monkeypatch.setattr(reader_module.requests, "post", lambda *a, **k: replies["analyze"])
    store = Store(tmp_path / "data")
    reader = Reader(store, "http://core")
    reader.start()
    client = create_app(store, reader, PLATFORM).test_client()

    def upload(name="a.md", data=b"x", **form):
        r = client.post("/api/projects", data={"document": (io.BytesIO(data), name), **form}, headers=OURS)
        for _ in range(100):
            if r.status_code != 201 or client.get(f"/api/projects/{r.json['id']}").json["status"] in ("ready", "failed"):
                break
            time.sleep(0.02)
        return r.status_code, client.get(f"/api/projects/{r.json['id']}").json if r.status_code == 201 else r.json
    return client, upload, replies


def test_upload_read_answer_export_delete(hub):
    client, upload, _ = hub
    status, p = upload()
    assert status == 201 and p["status"] == "ready" and p["result"]["name"] == "Meter 1"
    url = f"/api/projects/{p['id']}"
    assert client.patch(url, json={"answers": {"test": "Có máy mẫu", "bad": "x"}}, headers=OURS).json["answers"] == {"test": "Có máy mẫu"}
    assert client.patch(url, json={"answers": {"test": ""}}, headers=OURS).json["answers"] == {}
    assert client.patch(url, json={"form": {"port": "99999"}}, headers=OURS).status_code == 400
    assert "Meter 1" in client.get(f"{url}/report.md").text and client.get(f"{url}/thing.json").json["title"] == "Meter 1"
    assert client.get("/api/fleet").json["devices"] == 1
    assert client.get("/api/projects").json[0]["summary"]["score"] == p["result"]["score"]
    assert client.delete(url, headers=OURS).status_code == 204 and client.get(url).status_code == 404


def test_requests_from_other_pages_are_refused(hub):
    client, _, _ = hub
    assert client.post("/api/projects", data={"text": "x"}).status_code == 403
    assert client.get("/api/projects", headers={"Host": "evil.example"}).status_code == 403


def test_uploaded_page_is_never_served_as_html_and_names_never_become_paths(hub, tmp_path):
    client, upload, _ = hub
    _, p = upload("../../evil.html", b"<script>alert(1)</script>")
    assert p["files"][0]["name"] == "evil.html"
    r = client.get(f"/api/projects/{p['id']}/documents/0")
    assert r.mimetype == "text/plain" and "sandbox" in r.headers["Content-Security-Policy"] and r.headers["X-Content-Type-Options"] == "nosniff"
    assert {f.name for f in (tmp_path / "data" / p["id"]).iterdir()} == {"doc1", "project.json"}
    for path in ("/api/projects/..%2f..%2fetc", "/../server.py", "/api/samples/..%2fREADME.md"):
        assert client.get(path).status_code == 404


def test_problems_are_told_in_vietnamese(hub):
    client, upload, replies = hub
    replies["analyze"] = Answer({"error": "locked", "code": "locked", "document": "a.pdf"}, 422)
    assert upload("a.pdf")[1]["error"].startswith("a.pdf: PDF có mật khẩu")
    assert client.post("/api/projects", data={}, headers=OURS).status_code == 400


def test_project_left_half_read_is_read_after_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(reader_module.requests, "get", lambda *a, **k: Answer({}))
    monkeypatch.setattr(reader_module.requests, "post", lambda *a, **k: Answer(copy.deepcopy(profile())))
    store = Store(tmp_path)
    p = store.create("x", {}, [("a.md", b"x")])
    store.update(p["id"], status="reading")
    Reader(store, "http://core").start()
    for _ in range(100):
        if store.get(p["id"])["status"] == "ready":
            break
        time.sleep(0.02)
    assert store.get(p["id"])["profile"]["device"]["name"] == "Meter 1"


def test_every_sample_is_listed():
    text = (APP / "samples" / "README.md").read_text()
    assert all(f.name in text for f in (APP / "samples").iterdir() if f.name != "README.md")
    json.dumps(PLATFORM)
