"""What to do with an assessment: the next best step, what looks wrong, and what all devices together make possible.

Everything is worked out from what the documents say and from config/platform.yaml. Nothing is guessed, and nothing talks to a device.
"""
from . import planner

STEPS = 3


def next_steps(checks, score):
    """The gaps to close first. Each step is the one that raises the score most once the steps before it are done."""
    now, left, out = [dict(c) for c in checks], {c["key"] for c in checks if c["state"] != "ok"}, []
    if any(c["key"] == "protocol" and c["state"] == "missing" for c in checks):
        left.discard("driver")                                             # nobody can write a driver for an unknown protocol
    while left and len(out) < STEPS:
        tries = []
        # Without the protocol and the commands every other question comes too early.
        first = next((k for k in ("protocol", "commands") if any(c["key"] == k and c["state"] == "missing" for c in now)), None)
        for key in [first] if first else left:
            after = [{**c, "state": "ok", "earned": c["points"]} if c["key"] == key else c for c in now]
            reached, raw, _ = planner.total(after)
            tries.append((reached, raw, key, after))
        # On a tie the points hidden under a limit decide, then the name, so the answer is always the same.
        reached, _, key, now = max(tries, key=lambda t: t[:3])
        left.remove(key)
        check = next(c for c in checks if c["key"] == key)
        out.append({"key": key, "title": check["title"], "ask": check["ask"] or f"{check['missing']}.", "who": "Đội nền tảng" if key == "driver" else "Bạn",
                    "gain": reached - score, "score": reached, "answerable": check["answerable"]})
        score = reached
    return out


def doubts(profile, platform, result, answers, form):
    """Places where the documents disagree with each other or with what the person typed. A person decides, never this code."""
    out = []

    def doubt(text, items=()):
        out.append({"text": text, "sources": planner._cite(items)})

    title = lambda name: platform["protocols"][name]["title"]
    said = answers.get("protocol") or form.get("protocol")
    named = [p for p in profile["protocols"] if p["name"] in platform["protocols"]]
    if said and named and said not in [p["name"] for p in named]:
        doubt(f"Bạn chọn {title(said)}, nhưng tài liệu chỉ nhắc {planner._list([title(p['name']) for p in named])}.", named)
    ports = [e for e in profile["endpoints"] if e["port"]]
    if form.get("port") and ports and form["port"] not in [e["port"] for e in ports]:
        doubt(f"Bạn nhập cổng {form['port']}, nhưng tài liệu ghi {planner._list([str(e['port']) for e in ports])}.", ports)
    elif not form.get("port") and len({e["port"] for e in ports}) > 1:
        doubt(f"Tài liệu ghi nhiều cổng mạng: {planner._list([str(e['port']) for e in ports])}. Hãy chọn cổng dùng để điều khiển trong phần Sửa thông tin.", ports)

    ranked = planner.rank_kinds(profile, platform)
    if not form.get("kind") and len(ranked) > 1 and not ranked[0][0] and ranked[1][1] >= 0.6 * ranked[0][1]:
        names = [platform["kinds"][k[2]]["title"] for k in ranked[:2]]
        doubt(f"Có thể là {names[0]}, cũng có thể là {names[1]}. Nếu nhận sai, hãy chọn lại loại trong phần Sửa thông tin.",
              [k for r in ranked[:2] for k in profile["kinds"] if k["name"] == r[2]])

    places = {}
    for f in profile["fields"]:
        if f.get("address") and f.get("access"):                           # without a known access it is an offset in a message, and those repeat
            places.setdefault((f["address"].lower(), f["access"]), {}).setdefault(f["name"].lower(), f)
    for (address, _), same in places.items():
        if len(same) > 1:
            doubt(f"Địa chỉ {address} có {len(same)} tên khác nhau: {planner._list([f['name'] for f in same.values()])}. Một trong số đó có thể bị đọc sai.", same.values())
    unsure = [c for c in result["capabilities"] if c["found"] and not c["sure"]]
    if unsure:
        out.append({"text": "Chưa chắc đã chọn đúng lệnh cho: " + "; ".join(f"{c['name'].lower()} ({c['found'][0]})" for c in unsure) + ".",
                    "sources": [s for c in unsure for s in c["sources"]][:3]})
    return out


def fleet(devices, platform):
    """All assessed devices together. devices: [(id, name, result)]."""
    drivers = {}
    for device_id, name, r in devices:
        check = next(c for c in r["checks"] if c["key"] == "driver")
        if not r["protocol"] or check["state"] == "ok":
            continue
        after = planner.total([{**c, "state": "ok", "earned": c["points"]} if c is check else c for c in r["checks"]])[0]
        d = drivers.setdefault(r["protocol"], {"protocol": r["protocol"], "title": r["protocol_title"], "gain": 0, "devices": []})
        d["devices"].append({"id": device_id, "name": name, "before": r["score"], "after": after})
        d["gain"] += after - r["score"]

    def able(kind, capability):
        """Devices of a kind, with the command that does it (None when the documents do not show one)."""
        for device_id, name, r in devices:
            if r["kind"] == kind:
                c = next((c for c in r["capabilities"] if c["name"] == capability), None)
                yield {"id": device_id, "name": name, "command": c["found"][0] if c and c["found"] else None, "sure": bool(c and c["sure"]), "does": capability,
                       "driver": None if next(k for k in r["checks"] if k["key"] == "driver")["state"] == "ok" else r["protocol_title"] or "chưa rõ giao thức"}

    scenes = []
    for s in platform.get("scenes") or []:
        for a in able(s["when"]["kind"], s["when"]["capability"]):
            for b in able(s["then"]["kind"], s["then"]["capability"]):
                if a["id"] != b["id"]:
                    scenes.append({"title": s["title"], "note": s.get("note"), "when": a, "then": b, "possible": bool(a["command"] and b["command"]),
                                   "drivers": [*dict.fromkeys(x["driver"] for x in (a, b) if x["driver"])],
                                   "moves": bool(platform["kinds"][s["then"]["kind"]].get("moves"))})
    return {"devices": len(devices), "drivers": sorted(drivers.values(), key=lambda d: (-d["gain"], d["title"])), "scenes": sorted(scenes, key=lambda s: not s["possible"])}
