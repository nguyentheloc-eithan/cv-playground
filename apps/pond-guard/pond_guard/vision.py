"""Shared by the live camera and uploaded videos, so both are judged in exactly the same way."""
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import requests

MIN_WATER = 0.005           # share of the picture
RED, WHITE, BLUE = (40, 60, 220), (255, 255, 255), (200, 160, 40)


def fit(frame, max_width):
    h, w = frame.shape[:2]
    if w <= max_width:
        return frame
    while w >= 2 * max_width:                   # exact halves are several times faster, which matters for 4K
        frame = cv2.resize(frame, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]
    if w <= max_width:
        return frame
    return cv2.resize(frame, (int(max_width), round(h * max_width / w)), interpolation=cv2.INTER_AREA)


def jpeg(frame, quality=80):
    return cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, int(quality)])[1].tobytes()


def clean_water(mask):
    """Close gaps left by fish and reflections, drop specks. Nothing left means there is no pond."""
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    largest = stats[1:, cv2.CC_STAT_AREA].max(initial=0)       # small islands elsewhere are glass, shade or a screen
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= max(MIN_WATER * mask.size, 0.1 * largest)]
    return np.isin(labels, keep).astype(np.uint8) * 255


def vote(masks):
    """Water seen in at least a third of the pictures: people who walk past do not leave holes."""
    masks = [m for m in masks if m.any()]
    return (np.mean([m > 0 for m in masks], axis=0) >= 1 / 3).astype(np.uint8) * 255 if masks else None


class Engines:
    """The two AI services. They only ever see single pictures and do not know where a picture came from."""

    def __init__(self, config):
        self.config = config
        self.state = {"pose": "starting", "objects": "starting"}
        self.pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix="engine")

    def _ask(self, name, url, body):
        try:
            res = requests.post(url, data=body, headers={"Content-Type": "image/jpeg"},
                                timeout=self.config.data["engines"]["timeout_seconds"])
            res.raise_for_status()
            self.state[name] = "ok"
            return res.json()
        except (requests.RequestException, ValueError):
            self.state[name] = "offline"
            return None

    def look(self, frame, seq=0, t=0.0):
        """(people, objects, things) in pixels of `frame`. Each is None when its engine did not answer."""
        cfg = self.config.data["engines"]
        small = fit(frame, cfg["max_width"])
        k = frame.shape[1] / small.shape[1]
        body = jpeg(small, 85)
        pose = self.pool.submit(self._ask, "pose", cfg["pose_url"] + "/v1/pose", body)
        named = self.pool.submit(self._ask, "pose", cfg["pose_url"] + "/v1/find", body)
        things = self.pool.submit(self._ask, "objects",
                                  f"{cfg['objects_url']}/v1/detect?frame_index={seq}&timestamp={t:.3f}", body)
        pose, named, things = pose.result(), named.result(), things.result()
        people = None if pose is None else [
            {**p, "bbox": [v * k for v in p["bbox"]], "keypoints": [[x * k, y * k, c] for x, y, c in p["keypoints"]]}
            for p in pose["people"]]
        objects = None if things is None else [
            {**o, "bbox": [v * k for v in o["bbox"]]} for o in things["detections"]]
        found = None if named is None else [
            {**o, "bbox": [v * k for v in o["bbox"]]} for o in named["things"]]
        return people, objects, found

    def water(self, frame):
        """Mask of the open water in a picture (640 wide, 255 = water), or None when the engine did not answer."""
        cfg = self.config.data["engines"]
        try:
            res = requests.post(cfg["pose_url"] + "/v1/water", data=jpeg(fit(frame, 960), 90),
                                headers={"Content-Type": "image/jpeg"}, timeout=max(10, cfg["timeout_seconds"]))
            res.raise_for_status()
            mask = cv2.imdecode(np.frombuffer(res.content, np.uint8), cv2.IMREAD_GRAYSCALE)
            return clean_water(cv2.resize(mask, (640, max(1, round(640 * frame.shape[0] / frame.shape[1]))),
                                          interpolation=cv2.INTER_NEAREST))
        except (requests.RequestException, cv2.error):
            return None

    def ping(self):
        cfg = self.config.data["engines"]
        for name, url in (("pose", cfg["pose_url"]), ("objects", cfg["objects_url"])):
            try:
                self.state[name] = "ok" if requests.get(url + "/healthz", timeout=2).ok else "offline"
            except requests.RequestException:
                self.state[name] = "offline"


def draw(picture, k, rules, t):
    """Draw the water found, people and objects on `picture`, which is `k` times the size the rules work in."""
    if rules is None:
        return picture
    # Someone is in there but not seen: the whole pond is the place to search.
    search = rules.incident and (not rules.incident.box or t - rules.incident.seen >= 2)
    area = rules.search_area() if search else rules.water
    if area is not None:
        scale = np.array([picture.shape[1] / area.shape[1], picture.shape[0] / area.shape[0]])
        outlines, _ = cv2.findContours(area, cv2.RETR_EXTERNAL if search else cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        cv2.polylines(picture, [(o * scale).astype(np.int32) for o in outlines], True, RED if search else BLUE, 4 if search else 2, cv2.LINE_AA)
    for p in rules.people:
        if t - p.seen < 0.7:
            x, y, w, h = (int(v * k) for v in p.box)
            danger = p.down_since is not None or p.wet > 0
            cv2.rectangle(picture, (x, y), (x + w, y + h), RED if danger else WHITE, 2)
    if t - rules.objects_t < 0.7:
        for o in rules.objects:
            x, y, w, h = (int(v * k) for v in o["bbox"])
            cv2.rectangle(picture, (x, y), (x + w, y + h), BLUE, 2)
            cv2.putText(picture, o["class_name"], (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
    for f, t0, out in rules.fish:
        if t - t0 < 0.3:
            x, y, w, h = (int(v * k) for v in f["bbox"])
            cv2.rectangle(picture, (x, y), (x + w, y + h), RED if out else BLUE, 2)
            cv2.putText(picture, "fish", (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
    return picture


def draw_incident(picture, k, rules, t):
    """Someone is in the water: say so on every picture, and where they were last seen. After a moving camera has
    turned away the old place means nothing, so then only the banner stays."""
    who = rules.incident if rules else None
    if who is None:
        return picture
    w, unit = picture.shape[1], max(0.5, picture.shape[1] / 1100)
    seconds, unseen = int(t - who.since), t - who.seen
    if who.box and (unseen < 1 or not rules.moving):
        x, y, bw, bh = (int(v * k) for v in who.box)
        cv2.rectangle(picture, (x, y), (x + bw, y + bh), RED, max(2, w // 240))
        if unseen >= 2:
            cv2.putText(picture, "last seen here", (x, max(int(60 * unit), y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * unit, RED, 2, cv2.LINE_AA)
    text = f"IN THE WATER {seconds // 60}:{seconds % 60:02d}"
    cv2.rectangle(picture, (0, 0), (w, int(44 * unit)), RED, -1)
    cv2.putText(picture, text, (int(14 * unit), int(31 * unit)), cv2.FONT_HERSHEY_SIMPLEX, unit, WHITE, max(2, round(2 * unit)), cv2.LINE_AA)
    return picture


def mark(picture, box, k=1.0):
    if box:
        x, y, w, h = (int(v * k) for v in box)
        cv2.rectangle(picture, (x, y), (x + w, y + h), RED, max(2, picture.shape[1] // 320))
    return picture
