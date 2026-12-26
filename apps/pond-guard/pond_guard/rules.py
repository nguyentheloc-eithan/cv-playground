"""Event rules. Time comes in as an argument and nothing here touches a camera or a clock, so tests are exact.

Points are pixels. `size` thresholds are shares of the frame width, `area` thresholds shares of the frame area.
"""
import math
from collections import deque
from dataclasses import dataclass, field

import cv2
import numpy as np

ANIMALS = {"bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"}
SHOULDERS, HIPS, ANKLES = (5, 6), (11, 12), (15, 16)
NEAR = 0.6                  # by the pond: closer to the water than this many standing body heights (about 1 m)
ALWAYS = {"person_fall", "person_fall_pond", "person_down", "child_near_water"}     # reported during maintenance too
IN_WATER = {"person_in_water", "person_vanished", "unknown_in_water", "struggle_in_water"}      # someone may be under water: see Incident
WINDOW = 1.2                # seconds in which two looks at a person must agree
EDGE = 0.04                 # "near the edge", and the radius looked at around a point
POINT = 0.3                 # keypoints below this confidence are ignored


@dataclass
class Event:
    type: str
    level: str              # urgent | normal
    t: float
    box: list | None = None
    detail: dict = field(default_factory=dict)


@dataclass
class Person:
    box: list
    seen: float
    feet: tuple
    posture: str = "unknown"
    heights: deque = field(default_factory=lambda: deque(maxlen=15))
    last_up: float | None = None
    ups: int = 0
    down_since: float | None = None
    downs: int = 0
    fall_sent: bool = False
    hips: deque = field(default_factory=lambda: deque(maxlen=60))   # (t, height in the picture)
    drop: float = 0.0       # largest fall of the hips within a second, in standing body heights
    looks: int = 0
    flat_since: float | None = None
    down_sent: bool = False
    vanished_sent: bool = False
    wet: int = 0
    dry_since: float | None = None
    water_sent: bool = False


@dataclass
class Incident:
    """Someone went into the water. It never ends by itself: a drowning person is out of sight most of the time, and
    someone else on the bank can look like the one who was saved. Only a person can say that everyone is out."""
    since: float
    seen: float             # last time something was seen of them
    box: list | None        # where that was


@dataclass
class Track:
    points: deque           # latest (t, x, y of the lowest point, area)
    began: float            # depth of its first point
    length: int = 1
    outside: deque = field(default_factory=lambda: deque(maxlen=25))    # areas while outside the water
    fast: bool = False
    done: bool = False


@dataclass
class Entry:
    t: float
    x: float
    y: float
    area: float
    splash: float = 0.0
    already: set = field(default_factory=set)       # classes in the water before this, so not what fell in
    animal: str | None = None
    thing: str | None = None


@dataclass
class Landing:
    t: float
    x: float
    y: float
    frames: int = 0
    present: int = 0


def middle(points, ids):
    good = [points[i] for i in ids if points[i][2] >= POINT]
    return (sum(p[0] for p in good) / len(good), sum(p[1] for p in good) / len(good)) if good else None


def feet_of(box, points):
    return (middle(points, ANKLES) if points else None) or (box[0] + box[2] / 2, box[1] + box[3])


def overlap(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    return w * h / (a[2] * a[3] + b[2] * b[3] - w * h)


def near(box, x, y, grow=0.15):
    dx, dy = box[2] * grow, box[3] * grow
    return box[0] - dx <= x <= box[0] + box[2] + dx and box[1] - dy <= y <= box[1] + box[3] + dy


class Rules:
    def __init__(self, cfg, water, width, height):
        self.cfg, self.w, self.h = cfg, width, height
        self.moving = False                     # a moving camera: places in the picture mean nothing a second later
        self.children = deque(maxlen=60)        # (t, box)
        self.adults = deque(maxlen=60)          # (t, box)
        self.child_told = -1e9
        self.edge = deque(maxlen=60)            # times someone was seen at the edge
        self.edge_told = False
        self.had_water = False
        self.seen_water = deque(maxlen=8)       # latest maps: rough water is easily missed in a single one
        self.set_water(water)
        self.people, self.tracks, self.entries, self.landings = [], [], [], []
        self.objects, self.objects_t = [], -1e9
        self.hits = {}
        self.swimming = {}                      # class -> (first, last) time seen in the water
        self.ashore = {}                        # class -> last time seen out of the water
        self.last = {}
        self.fish = deque(maxlen=60)            # (thing, t, out of the water?)
        self.named_people = deque(maxlen=60)    # (t, box), also the unsure ones
        self.turtles = deque(maxlen=60)         # (t, box)
        self.first_look = None                  # when looking for things by name began
        self.dry_before = -1e9                  # last time a fish was already lying there when we began
        self.floating = deque(maxlen=60)        # times a person was found surrounded by water
        self.last_splash = -1e9
        self.maintenance_until = -1e9
        self.incident = None
        self.rough = deque(maxlen=60)           # (t, share of the water that moves)
        self.usual = deque(maxlen=300)          # the same, one every 2 s: what is normal for this pond
        self.usual_t = -1e9
        self.someone = -1e9                     # last time anyone was seen, on the bank or in the water

    # ---- helpers
    def set_water(self, mask):
        """`mask`: non-zero where there is water, any size with the shape of the frame; None when there is none."""
        self.water, self.depths = mask, None
        if mask is None or not mask.any():
            self.water = None
            return
        self.had_water = True
        self.seen_water.append(self.water)
        wet = cv2.resize((mask > 0).astype(np.uint8), (640, max(1, round(640 * self.h / self.w))), interpolation=cv2.INTER_NEAREST)
        inside = cv2.distanceTransform(wet, cv2.DIST_L2, 5)
        outside = cv2.distanceTransform(1 - wet, cv2.DIST_L2, 5) if not wet.all() else 0
        self.depths = (inside - outside) / 640

    def search_area(self):
        """All water seen lately. Rather too large than leaving out the place where someone is."""
        return np.max([m for m in self.seen_water if m.shape == self.seen_water[-1].shape], axis=0) if self.seen_water else None

    def depth(self, x, y):
        """Distance inside the water (positive) or outside it (negative), as a share of the frame width."""
        if self.depths is None:
            return -9.0
        h, w = self.depths.shape
        col, row = int(x * w / self.w), int(y * h / self.h)
        return float(self.depths[min(max(row, 0), h - 1), min(max(col, 0), w - 1)])

    def by_the_pond(self, p):
        """Is any part of where this person lies in the water or within about a metre of it?"""
        x, y, w, h = p.box
        reach = NEAR * (float(np.median(p.heights)) if p.heights else max(w, h)) / self.w
        spots = [p.feet, (x, y + h), (x + w / 2, y + h), (x + w, y + h)]
        return any(self.depth(*s) >= -reach for s in spots)

    def in_water(self, p, points):
        # Cut off by the bottom of the picture: where they stand cannot be seen, so do not guess.
        if p.box[1] + p.box[3] > 0.98 * self.h and p.posture != "flat" and not (points and middle(points, ANKLES)):
            return False
        if self.depth(*p.feet) > 0.005:
            # Feet hidden by a plant or a rock are only guessed from the box, so there must be water around them too.
            x, y, w, h = p.box
            return bool(points and middle(points, ANKLES)) or self.surrounded(x, y + 0.6 * h, w, 0.4 * h, 0.25) > 0.4
        # Someone who is in the water hides it, so look at both sides of them too.
        x, y, w, h = p.box
        if all(self.depth(sx, y + 0.9 * h) > 0.005 for sx in (x - 0.15 * w, x + 1.15 * w)):
            return True
        # Fell in head first: the feet may still be on the bank. Only when lying, because the body of someone
        # standing in front of the pond covers the water in the picture.
        body = [middle(points, SHOULDERS), middle(points, HIPS)] if points and p.posture == "flat" else [None]
        return all(b and self.depth(*b) > 0.005 for b in body)

    def emit(self, out, event, key=None):
        """Add an event unless the same thing was reported moments ago or the pond is being cleaned."""
        if event.t < self.maintenance_until and event.type not in ALWAYS:
            return
        key = key or event.type
        if event.t - self.last.get(key, -1e9) < self.cfg["cooldown_seconds"]:
            return
        self.last[key] = event.t
        if event.type in IN_WATER:
            if self.incident is None:
                self.incident = Incident(event.t, event.t, event.box)
            else:
                self.sighted(event.t, event.box)
        out.append(event)

    def sighted(self, t, box):
        if self.incident:
            self.incident.seen, self.incident.box = t, box or self.incident.box

    # ---- people
    def posture(self, person, box, points):
        ratio = box[2] / max(box[3], 1)
        shoulders, hips = (middle(points, SHOULDERS), middle(points, HIPS)) if points else (None, None)
        if shoulders and hips:
            angle = math.degrees(math.atan2(abs(hips[0] - shoulders[0]), hips[1] - shoulders[1]))
            if angle > 55:
                return "flat"
        elif ratio > 1.2:
            return "flat"
        # Falling towards the camera keeps the torso "vertical" but the body suddenly becomes short and wide.
        if person.heights and ratio > 0.85 and box[3] < 0.55 * float(np.median(person.heights)):
            return "flat"
        return "up" if ratio < 0.75 else "between"

    def on_people(self, t, people):
        out = []
        people = [p for p in people if p["confidence"] >= self.cfg["person_confidence"]]
        if people:
            self.someone = t
        free = list(self.people)
        for p in sorted(people, key=lambda p: -p["confidence"]):
            box, points = p["bbox"], p.get("keypoints")
            cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2

            def cost(known):
                kx, ky = known.box[0] + known.box[2] / 2, known.box[1] + known.box[3] / 2
                far = math.hypot(cx - kx, cy - ky) / max(known.box[2], known.box[3], 1)
                return far - overlap(box, known.box) if far < 0.9 else 9
            recent = [k for k in free if t - k.seen < (12 if k.down_since or k.flat_since is not None else 2)]
            best = min(recent, key=cost, default=None)
            if best is None or cost(best) >= 9:
                best = Person(box, t, feet_of(box, points))
                self.people.append(best)
            else:
                free.remove(best)
            self._follow(out, t, best, box, points)
        for person in free:
            self._missing(out, t, person)
        self.people = [p for p in self.people if t - p.seen < (12 if p.down_since or p.flat_since is not None else 8)]
        return out

    def _follow(self, out, t, p, box, points):
        p.posture = self.posture(p, box, points)
        p.box, p.seen, p.feet = box, t, feet_of(box, points)
        p.looks += 1
        p.vanished_sent = False
        # Water entry comes first: no waiting time beyond two detections in a row.
        if self.in_water(p, points):
            p.wet, p.dry_since = p.wet + 1, None
            if p.wet >= 2:
                self.sighted(t, box)
            if p.wet >= 2 and not p.water_sent:
                p.water_sent = True
                self.emit(out, Event("person_in_water", "urgent", t, box))
            return
        hip = middle(points, HIPS) if points else None
        p.hips.append((t, hip[1] if hip else box[1] + box[3] / 2))
        p.wet = 0
        p.dry_since = p.dry_since or t
        if t - p.dry_since > 5:
            p.water_sent = False

        if p.posture == "up":
            p.heights.append(box[3])
            p.last_up, p.ups = t, p.ups + 1
            if p.ups >= 2:
                p.flat_since, p.down_sent = None, False
                p.down_since, p.downs, p.fall_sent, p.drop = None, 0, False, 0.0
            return
        p.ups = 0
        if p.posture == "flat":
            p.flat_since = t if p.flat_since is None else p.flat_since
            if p.down_since is None and p.last_up is not None and t - p.last_up <= self.cfg["fall_seconds"]:
                p.down_since = t
            p.downs += p.down_since is not None
        if p.down_since is not None and t - p.down_since <= 1 and p.heights:
            tall = float(np.median(p.heights))
            p.drop = max([p.drop] + [(p.hips[-1][1] - y) / tall for s, y in p.hips if t - s <= 1])
        self._check_down(out, t, p)
        # Lying by the water, however they got there: the fall itself may have been hidden by a rock.
        if p.flat_since is not None and p.posture == "flat" and t - p.flat_since >= self.cfg["lying_seconds"] \
                and not p.down_sent and not p.fall_sent and self.by_the_pond(p):
            p.down_sent = True
            self.emit(out, Event("person_down", "urgent", t, p.box, {"seconds": round(t - p.flat_since)}))

    def _vanished(self, out, t, p):
        """Was at the edge of the water and is suddenly nowhere to be seen: may have gone under without a splash."""
        if self.moving or p.vanished_sent or p.water_sent or p.fall_sent or p.looks < 5 or not p.heights:
            return
        x, y, w, h = p.box
        if x < 0.03 * self.w or x + w > 0.97 * self.w or y < 0.02 * self.h or y + h > 0.98 * self.h:
            return                              # walked out of the picture
        tall = float(np.median(p.heights))
        if self.depth(*p.feet) < -0.35 * tall / self.w:
            return
        cx, cy = x + w / 2, y + h / 2
        seen = [(s, b) for s, b in self.named_people] + [(o.seen, o.box) for o in self.people if o is not p]
        last = max([p.seen] + [s for s, b in seen if math.hypot(b[0] + b[2] / 2 - cx, b[1] + b[3] / 2 - cy) < tall])
        if last > p.seen + 1 or t - last < self.cfg["vanished_seconds"]:
            return                              # still there, or it was the same person under a new number
        p.vanished_sent = True
        self.emit(out, Event("person_vanished", "urgent", t, p.box, {"seconds": round(t - last, 1)}))

    def _check_down(self, out, t, p):
        if not p.down_since or not p.downs or p.fall_sent or p.water_sent or p.drop < self.cfg["fall_drop"]:
            return
        pond = self.by_the_pond(p)              # they could roll into the water, so wait less
        if t - p.down_since >= self.cfg["down_seconds_pond" if pond else "down_seconds"]:
            p.fall_sent = True
            self.emit(out, Event("person_fall_pond" if pond else "person_fall", "urgent", t, p.box, {"down_seconds": round(t - p.down_since, 1), "drop": round(p.drop, 2)}))

    def _missing(self, out, t, p):
        """Pose models often lose a person who lies down or goes under, so a lost person still counts,
        even when they were seen lying only once."""
        self._check_down(out, t, p)
        self._vanished(out, t, p)
        gone = t - p.seen
        close = abs(self.depth(*p.feet)) < EDGE
        if 0.3 < gone < 2 and close and not p.water_sent and abs(self.last_splash - p.seen) < 1.5:
            p.water_sent = True
            self.emit(out, Event("person_in_water", "urgent", t, p.box, {"lost_at_edge": True}))

    # ---- animals and objects
    def on_objects(self, t, objects):
        out = []
        self.objects = [o for o in objects if o["confidence"] >= self.cfg["object_confidence"]
                        and o["class_name"] != "person"]
        self.objects_t = t
        for o in self.objects:
            x, y, w, h = o["bbox"]
            name = o["class_name"]
            if self.depth(x + w / 2, y + h) <= 0.005:
                if self.depth(x + w / 2, y + h) < -0.03:
                    self.ashore[name] = t
                continue
            first, last = self.swimming.get(name, (t, t))
            self.swimming[name] = (first if t - last < 2 else t, t)
            # Ducks and turtles that live there are not falling in: it must have been out of the water just before.
            if name not in ANIMALS or t - self.ashore.get(name, -1e9) > 4:
                continue
            times = self.hits.setdefault(name, deque(maxlen=3))
            times.append(t)
            if len(times) == 3 and t - times[0] < 1.5:
                self.emit(out, Event("animal_in_water", "normal", t, o["bbox"], {"class": name}))
        return out

    # ---- things found by name; needs no motion, so it also works when the camera moves
    def surrounded(self, x, y, w, h, grow):
        """Share of water in a band around a box. The thing itself hides the water, so the inside does not count."""
        if self.depths is None:
            return 0.0
        rows, cols = self.depths.shape
        k = cols / self.w
        pad = max(grow * max(w, h), 0.01 * self.w)
        def cut(x0, y0, x1, y1):
            return self.depths[max(0, int(y0 * k)):min(rows, int(y1 * k) + 1), max(0, int(x0 * k)):min(cols, int(x1 * k) + 1)] > 0
        outer, inner = cut(x - pad, y - pad, x + w + pad, y + h + pad), cut(x, y, x + w, y + h)
        return float(outer.sum() - inner.sum()) / max(outer.size - inner.size, 1)

    def below(self, x, y, w, h):
        """Share of water right under a box, or 1 when that is outside the picture."""
        if self.depths is None:
            return 0.0
        rows, cols = self.depths.shape
        k = cols / self.w
        top, high = int((y + h) * k) + 1, max(3, int(0.4 * min(w, h) * k))
        band = self.depths[top:top + high, max(0, int((x + 0.1 * w) * k)):int((x + 0.9 * w) * k) + 1]
        return float((band > 0).mean()) if band.shape[0] >= min(high, 3) and band.shape[1] else 1.0

    def on_things(self, t, things):
        out = []
        self.named_people.extend((t, p["bbox"]) for p in things if p["kind"] in ("person", "child"))
        # Only turtles: the model at times calls a jumping fish a bird or a snake.
        self.turtles.extend((t, a["bbox"]) for a in things if a["name"] == "turtle" and a["confidence"] >= 0.3)
        turtles = [b for s, b in self.turtles if t - s < 3]
        self.first_look = t if self.first_look is None else self.first_look
        people = [b for s, b in self.named_people if t - s < 2] + [p.box for p in self.people if t - p.seen < 2]
        for thing in things:
            x, y, w, h = thing["bbox"]
            if thing["kind"] == "fish" and any(
                    near(b, x + w / 2, y + h / 2) for b in people + turtles):
                continue                        # a crawling baby or a turtle can look like a fish to the model
            if thing["kind"] in ("person", "child") and any(near(b, x + w / 2, y + h / 2) for b in turtles):
                continue
            if thing["kind"] == "fish" and thing["confidence"] >= self.cfg["fish_confidence"] and self.had_water:
                around = self.surrounded(x, y, w, h, 0.15)      # on a narrow rim two sides are still water
                dry = around < 0.3 or (around < 0.6 and self.below(x, y, w, h) < 0.1)
                self.fish.append((thing, t, dry))
                # Fish that looked dry from the very start swim over a bottom that shows through: nothing jumped out.
                if dry and (t - self.first_look < 0.8 or t - self.dry_before < 3):
                    self.dry_before = t
                    continue
                if dry and len({s for _, s, d in self.fish if d and t - s <= 0.5}) >= 2:
                    self.emit(out, Event("fish_out", "normal", t, thing["bbox"], {"seen": thing["name"]}), "fish_seen")
            elif thing["kind"] in ("person", "child") and thing["confidence"] >= self.cfg[
                    "child_confidence" if thing["kind"] == "child" else "named_person_confidence"]:
                self.someone = t
                (self.children if thing["kind"] == "child" else self.adults).append((t, thing["bbox"]))
                # The lower part decides: someone standing on the bank may have water behind them.
                if y + h < 0.98 * self.h and self.surrounded(x, y + 0.6 * h, w, 0.4 * h, 0.25) > 0.65:
                    self.floating.append(t)
                    if len({s for s in self.floating if t - s <= WINDOW}) >= 2:
                        self.sighted(t, thing["bbox"])
                        self.emit(out, Event("person_in_water", "urgent", t, thing["bbox"]))
        self._child(out, t)
        self._edge(out, t)
        return out

    def _edge(self, out, t):
        """Anyone right at the edge, once per visit. The models cannot tell children from adults well enough to rely
        on, so this early notice does not try to."""
        if self.edge and t - self.edge[-1] > 30:
            self.edge.clear()
            self.edge_told = False
        boxes = [(p.box, p.feet) for p in self.people if p.seen == t]
        boxes += [(b, feet_of(b, None)) for s, b in list(self.adults) + list(self.children) if s == t]
        close = next((b for b, feet in boxes if b[1] + b[3] < 0.98 * self.h
                      and self.depth(*feet) >= -0.3 * max(b[2:]) / self.w), None)
        if close is None:
            return
        self.edge.append(t)
        lately = [s for s in self.edge if t - s <= 2]
        if self.edge_told or len(lately) < 4 or t - lately[0] < self.cfg["edge_seconds"]:
            return
        self.edge_told = True
        worse = max(self.last.get(k, -1e9) for k in ("person_in_water", "child_near_water", "person_fall_pond"))
        if self.cfg["edge_notice"] and t - worse > self.cfg["cooldown_seconds"]:
            self.emit(out, Event("person_at_edge", "normal", t, close))

    def _child(self, out, t):
        """A child close to the water, before anything happens. With an adult beside them it is only a notice."""
        if t - self.last.get("person_in_water", -1e9) < self.cfg["cooldown_seconds"]:
            return                              # already the worse alarm
        now = [b for s, b in self.children if s == t]
        for box in now:
            x, y, w, h = box
            size = max(w, h)                    # about 1 m, also when crawling
            if self.depth(x + w / 2, y + h) < -1.5 * size / self.w:
                continue
            middle_of = lambda b: (b[0] + b[2] / 2, b[1] + b[3] / 2)
            def around(b, reach):
                (ax, ay), (bx, by) = middle_of(b), middle_of(box)
                return math.hypot(ax - bx, ay - by) < reach
            times = {s for s, b in self.children if t - s <= 1.5 and around(b, size)}
            grown = {s for s, b in self.adults if t - s <= 1.5 and overlap(b, box) > 0.5}
            if len(times) < 3 or len(times) <= len(grown):
                continue
            escorted = any(t - s < 1.5 and max(b[2:]) > 1.3 * size and around(b, 1.5 * max(b[2:])) for s, b in self.adults)
            if not escorted:
                self.emit(out, Event("child_near_water", "urgent", t, box, {"alone": True}))
            elif t - self.child_told > 300:
                self.child_told = t
                self.emit(out, Event("child_near_water", "normal", t, box, {"alone": False}), "child_with_adult")

    # ---- the water itself
    def on_waves(self, t, share):
        """`share` of the water that moves (Waves.update). Rough all over for seconds: someone may be thrashing in it."""
        out = []
        if share is None:
            return out
        self.rough.append((t, share))
        lately = [s for at, s in self.rough if t - at <= 3]
        first = next(at for at, s in self.rough if t - at <= 3)
        level = float(np.mean(lately))
        usual = float(np.median(self.usual)) if len(self.usual) >= 30 else 0.0      # a minute of this pond
        limit = max(self.cfg["rough_water"], 1.5 * usual)
        if t - self.usual_t >= 2 and self.incident is None:
            self.usual_t = t
            self.usual.append(level)
        # Calm a moment ago and rough all over now: something large went in, so do not wait the full three seconds.
        now = [s for at, s in self.rough if t - at <= 0.7]
        calm = [s for at, s in self.rough if 1.5 < t - at <= 5]
        sudden = len(now) >= 4 and len(calm) >= 8 and min(now) >= limit and np.mean(calm) < 0.5 * limit
        if not sudden and (t - first < 2.5 or len(lately) < 8 or level < limit):
            return out
        if t - self.someone < 60:
            self.emit(out, Event("struggle_in_water", "urgent", t, None, {"rough": round(level, 2)}))
        else:                                   # rain, wind, or someone nobody saw arrive
            self.emit(out, Event("water_rough", "normal", t, None, {"rough": round(level, 2)}))
        return out

    # ---- motion
    def on_motion(self, t, blobs, activity):
        """`activity(x, y, radius)` is the share of moving pixels around a point (Motion.activity)."""
        out = []
        self._track(t, blobs)
        for track in self.tracks:
            if not track.done:
                self._judge(t, track)
        self.tracks = [k for k in self.tracks if t - k.points[-1][0] < 0.35]
        for entry in list(self.entries):
            self._settle_entry(out, t, entry, activity)
        for landing in list(self.landings):
            self._settle_landing(out, t, landing, activity)
        return out

    def _track(self, t, blobs):
        reach = 0.12 * self.w
        free = [k for k in self.tracks if k.points[-1][0] < t]
        pairs = []
        for i, b in enumerate(blobs):
            x, y = b.x + b.w / 2, b.y + b.h
            for k in free:
                t0, x0, y0, _ = k.points[-1]
                if len(k.points) > 1:           # expect it to keep moving the same way
                    t1, x1, y1, _ = k.points[-2]
                    f = min((t - t0) / max(t0 - t1, 1e-3), 3)
                    x0, y0 = x0 + (x0 - x1) * f, y0 + (y0 - y1) * f
                d = math.hypot(x - x0, y - y0)
                if d < reach:
                    pairs.append((d, i, id(k), k))
        used, taken = set(), set()
        for _, i, kid, k in sorted(pairs, key=lambda p: p[:3]):
            if i in used or kid in taken:
                continue
            used.add(i)
            taken.add(kid)
            b = blobs[i]
            self._extend(k, t, b)
        if len(blobs) < 80:                     # rain or glare: too many to be meaningful
            for i, b in enumerate(blobs):
                if i not in used:
                    k = Track(deque(maxlen=25), self.depth(b.x + b.w / 2, b.y + b.h), length=0)
                    self._extend(k, t, b)
                    self.tracks.append(k)

    def _extend(self, track, t, b):
        x, y = b.x + b.w / 2, b.y + b.h
        track.points.append((t, x, y, b.area))
        track.length += 1
        if self.depth(x, y) < -0.01:
            track.outside.append(b.area)

    def _judge(self, t, track):
        pts = track.points
        if track.length < 3:
            return
        recent = [p for p in pts if p[0] >= pts[-1][0] - 0.25]
        span = recent[-1][0] - recent[0][0]
        if span <= 0:
            return
        vx, vy = (recent[-1][1] - recent[0][1]) / span, (recent[-1][2] - recent[0][2]) / span
        moving = math.hypot(vx, vy) / self.w >= self.cfg["min_speed"]
        track.fast |= moving
        _, x, y, _ = pts[-1]
        lost = t - pts[-1][0] > 0.1             # vanished: look a little ahead along its path
        ahead = (x + vx * 0.1, y + vy * 0.1) if lost else (x, y)

        if track.began < -0.01:
            if moving and len(track.outside) >= 2 and self.depth(*ahead) > 0.005:
                track.done = True
                already = {n for n, (first, last) in self.swimming.items() if t - last < 2 and t - first > 0.8}
                self.entries.append(Entry(t, *ahead, float(np.median(track.outside)), already=already))
        # Left the water fast, then vanished or came to rest (perhaps flapping) anywhere outside it, the rim included.
        elif track.began > 0.005 and track.fast and (lost or not moving) and self.depth(x, y) < -0.004:
            track.done = True
            self.landings.append(Landing(t, x, y))

    def _person_at(self, t, x, y):
        return any(t - p.seen < 0.8 and near(p.box, x, y) for p in self.people)

    def _objects_at(self, t, x, y, inside=False):
        """Classes seen at a point; with `inside`, only those in the water, looking further around it."""
        if t - self.objects_t > 0.8:
            return []
        found = []
        for o in self.objects:
            bx, by, bw, bh = o["bbox"]
            if inside:
                hit = self.depth(bx + bw / 2, by + bh) > 0 and math.hypot(bx + bw / 2 - x, by + bh / 2 - y) < 0.18 * self.w
            else:
                hit = near(o["bbox"], x, y, 0.5)
            if hit:
                found.append(o["class_name"])
        return found

    def _settle_entry(self, out, t, e, activity):
        e.splash = max(e.splash, activity(e.x, e.y, EDGE * self.w))
        if e.splash >= self.cfg["splash"]:
            self.last_splash = t
        for name in self._objects_at(t, e.x, e.y, inside=True):
            if name in ANIMALS and name not in e.already:
                e.animal = name
            elif name not in ANIMALS and name not in e.already:
                e.thing = name
        if t - e.t < 0.8:                       # give recognition a moment to name it
            return
        self.entries.remove(e)
        share = e.area / (self.w * self.h)
        if e.splash < self.cfg["splash"] or share < self.cfg["small_area"] or self._person_at(t, e.x, e.y):
            return
        r = EDGE * self.w
        box = [e.x - r, e.y - r, 2 * r, 2 * r]
        if e.animal:
            self.emit(out, Event("animal_in_water", "normal", t, box, {"class": e.animal}))
        elif e.thing:
            self.emit(out, Event("object_in_water", "normal", t, box, {"class": e.thing}))
        elif share >= self.cfg["large_area"] and not self._calm(t):     # large and unknown: treat it as a person
            if t - self.last.get("person_in_water", -1e9) > self.cfg["cooldown_seconds"]:
                self.emit(out, Event("unknown_in_water", "urgent", t, box, {"area": round(share, 4)}))
        else:
            self.emit(out, Event("object_in_water", "normal", t, box, {"area": round(share, 4)}))

    def _calm(self, t):
        """Is the pond known to be calm? A person cannot fall in without waves, but a hammock can swing over it."""
        now = [s for at, s in self.rough if t - at <= 0.6]
        return len(now) >= 3 and max(now) < 0.5 * self.cfg["rough_water"]

    def _settle_landing(self, out, t, k, activity):
        r = EDGE * self.w
        if self._person_at(t, k.x, k.y) or ANIMALS & set(self._objects_at(t, k.x, k.y)):
            self.landings.remove(k)
            return
        k.frames += 1
        k.present += activity(k.x, k.y, r) > 0.01
        if t - k.t < self.cfg["fish_out_seconds"]:
            return
        self.landings.remove(k)
        if k.present >= 0.7 * k.frames and activity(k.x, k.y, r) > 0.01:
            self.emit(out, Event("fish_out", "normal", t, [k.x - r, k.y - r, 2 * r, 2 * r]))
