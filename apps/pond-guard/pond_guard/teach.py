"""What the owner tells the system: who uses the garden, the pond, practice videos and what really happened in them.

The videos with a truth are also the test set: `score` compares what was reported with what happened.
"""
import json
import os

from .rules import IN_WATER

# Practice videos asked for: clips and seconds wanted of each. The website explains how to film them.
LESSONS = {
    "empty": (1, 300), "walk": (2, 120), "family": (2, 60), "hide": (3, 30), "fall": (5, 30),
    "doll": (5, 30), "things": (5, 30), "night_empty": (1, 300), "night_walk": (2, 60),
    "found": (0, 0),            # recordings of something that really happened; not asked for
}
# What can really happen, and the alerts that count as noticing it.
KINDS = {
    "water": IN_WATER,
    "fall": {"person_fall", "person_fall_pond", "person_down"},
    "edge": {"person_at_edge", "child_near_water"},
    "animal": {"animal_in_water"},
    "object": {"object_in_water"},
    "fish": {"fish_out"},
}
PEOPLE = KINDS["water"] | KINDS["fall"]
EARLY, LATE = 2, 10             # an alert belongs to what happened this many seconds after or before it

# Cautious: reports sooner and on weaker signs. More is caught, and there are more false alarms.
CAUTIOUS = {"person_confidence": 0.3, "edge_seconds": 0.5, "lying_seconds": 5, "vanished_seconds": 2}

CHOICES = {"barrier": ("", "none", "net", "fence", "both"), "moving_water": ("", "none", "pump", "waterfall")}
NUMBERS = {"length_m": (0.3, 50), "width_m": (0.3, 50), "depth_cm": (5, 500), "fish_cm": (1, 200), "camera_m": (0.5, 10)}
GROUPS = ("child", "adult", "older")


class TeachError(ValueError):
    pass


def number(value, low, high, name):
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise TeachError(f"{name}: {low:g} - {high:g}")
    return value


def text(value, most):
    return value.strip()[:most] if isinstance(value, str) else ""


def clean_profile(given):
    """Only known fields, each checked."""
    given = given if isinstance(given, dict) else {}
    pond = given.get("pond") if isinstance(given.get("pond"), dict) else {}
    people = given.get("people") if isinstance(given.get("people"), list) else []
    out = {"pond": {k: number(pond.get(k), *limits, k) for k, limits in NUMBERS.items()}, "people": []}
    for name, allowed in CHOICES.items():
        if pond.get(name, "") not in allowed:
            raise TeachError(f"{name}: {', '.join(allowed[1:])}")
        out["pond"][name] = pond.get(name, "")
    out["pond"]["notes"] = text(pond.get("notes"), 2000)
    for p in people[:20]:
        if not isinstance(p, dict) or p.get("group") not in GROUPS:
            raise TeachError(f"group: {', '.join(GROUPS)}")
        out["people"].append({"name": text(p.get("name"), 40), "group": p["group"],
                              "height_cm": number(p.get("height_cm"), 40, 230, "height_cm"),
                              "notes": text(p.get("notes"), 300)})
    return out


class Profile:
    """profile.json: about the family, so only this user of the computer can read it."""

    def __init__(self, file):
        self.file = file
        self.data = clean_profile(json.loads(file.read_text(encoding="utf-8")) if file.exists() else {})

    def save(self, given):
        data = clean_profile(given)
        part = self.file.with_suffix(".part")
        with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        part.replace(self.file)
        self.data = data
        return data


def clean_truth(given, seconds):
    """None: not said yet. []: nothing happened. Otherwise what happened and when it began."""
    if given is None:
        return None
    if not isinstance(given, list) or len(given) > 100:
        raise TeachError("truth must be a list")
    out = []
    for g in given:
        t = g.get("t") if isinstance(g, dict) else None
        if t is None or g.get("kind") not in KINDS:
            raise TeachError(f"kind: {', '.join(KINDS)}")
        out.append({"kind": g["kind"], "t": round(number(t, 0, seconds + 1, "t"), 2)})
    return sorted(out, key=lambda g: g["t"])


def judge(video):
    """One video: which happenings were reported, how late, and which alerts were false."""
    truth, events = video["truth"], video["events"]
    happened = []
    for g in truth:
        hits = [e["t"] for e in events if e["type"] in KINDS[g["kind"]] and -EARLY <= e["t"] - g["t"] <= LATE]
        happened.append({**g, "caught": bool(hits), "delay": round(max(0.0, min(hits) - g["t"]), 2) if hits else None})

    def explained(e):
        for g in truth:
            late = e["t"] - g["t"]
            if e["type"] in PEOPLE and g["kind"] in ("water", "fall"):
                # The right alarm at the right time under another name; and someone in the water may stay there.
                if -EARLY <= late <= LATE or (g["kind"] == "water" and late > 0):
                    return True
            elif e["type"] in KINDS[g["kind"]] and -EARLY <= late <= LATE:
                return True
        return False
    # A notice that someone is at the edge, or that the water is rough, is information and not a false alarm.
    judged = PEOPLE | KINDS["animal"] | KINDS["object"] | KINDS["fish"]
    false = [{"type": e["type"], "t": e["t"]} for e in events if e["type"] in judged and not explained(e)]
    return {"happened": happened, "false": false}


def score(videos, rules):
    """Practice and exam apart: the exam videos are never used to change anything."""
    out = {}
    for name, exam in (("practice", False), ("exam", True)):
        chosen = [v for v in videos if v.get("truth") is not None and v["state"] == "done" and bool(v.get("exam")) == exam]
        kinds = {k: {"caught": 0, "total": 0} for k in KINDS}
        delays, people, other = [], 0, 0
        for v in chosen:
            result = judge(v)
            for g in result["happened"]:
                kinds[g["kind"]]["total"] += 1
                kinds[g["kind"]]["caught"] += g["caught"]
                if g["caught"] and g["kind"] in ("water", "fall"):
                    delays.append(g["delay"])
            wrong = sum(f["type"] in PEOPLE for f in result["false"])
            people, other = people + wrong, other + len(result["false"]) - wrong
        out[name] = {"videos": len(chosen), "minutes": round(sum(v["seconds"] for v in chosen) / 60, 1),
                     "kinds": {k: n for k, n in kinds.items() if n["total"]},
                     "false_people": people, "false_other": other,
                     "slowest": max(delays, default=None),
                     "outdated": sum(v.get("rules") != rules for v in chosen)}
    return out


def lessons(videos):
    out = []
    for name, (clips, seconds) in LESSONS.items():
        mine = [v for v in videos if v.get("lesson") == name]
        total = round(sum(v["seconds"] for v in mine))
        out.append({"id": name, "clips": len(mine), "seconds": total, "want_clips": clips, "want_seconds": seconds,
                    "done": bool(clips) and len(mine) >= clips and total >= seconds,
                    "labelled": sum(v.get("truth") is not None for v in mine)})
    return out


def sensitivity(rules, normal):
    if all(rules[k] == v for k, v in CAUTIOUS.items()):
        return "cautious"
    return "normal" if all(rules[k] == normal[k] for k in CAUTIOUS) else "custom"


def overview(config, profile, videos):
    """Everything on the page. Secrets are only reported as present or not."""
    cfg = config.data
    telegram, cam = cfg["alerts"]["telegram"], cfg["camera"]
    return {
        "profile": profile.data, "lessons": lessons(videos), "score": score(videos, cfg["rules"]),
        "sensitivity": sensitivity(cfg["rules"], config.example["rules"]),
        "alerts": {"telegram": telegram["enabled"], "has_token": bool(telegram["bot_token"]), "chats": telegram["chat_ids"],
                   "send_photo": telegram["send_photo"], "siren": bool(cfg["alerts"]["siren_command"]),
                   "heartbeat": bool(cfg["alerts"]["heartbeat_url"])},
        "camera": {"source": cam["source"], "host": cam["host"], "port": cam["port"], "path": cam["path"],
                   "username": cam["username"], "has_password": bool(cam["password"])},
    }
