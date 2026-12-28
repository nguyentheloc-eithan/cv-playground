"""Uploaded videos: the same engines, motion detection and rules as the camera, run over a file.

Each video is a folder with the original, `meta.json`, a first picture and, when done, `result.mp4`.
Something found in a video raises the same alarm as the camera would, while the video is still being read.
Practice videos (those with a `lesson`, see teach.py) stay silent: what happens in them is staged or already known.
"""
import json
import logging
import queue
import re
import secrets
import shutil
import subprocess
import threading
import time

import cv2
import imageio_ffmpeg
import numpy as np

from . import teach
from .motion import Motion
from .rules import Rules
from .vision import draw, draw_incident, fit, jpeg, mark, vote
from .waves import Waves

log = logging.getLogger("pond_guard.videos")
SIZE = 1280                 # longest side while working


def shrink(frame):
    """Phones film in 4K: halve first, that is several times faster than one exact step."""
    h, w = frame.shape[:2]
    while max(h, w) >= 1.5 * SIZE:
        frame = cv2.resize(frame, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]
    return fit(frame, SIZE * w / max(h, w))


class VideoError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class Cancelled(Exception):
    pass


class Videos(threading.Thread):
    def __init__(self, config, engines, folder, alarm):
        super().__init__(daemon=True, name="videos")
        self.config, self.engines, self.folder = config, engines, folder
        self.alarm = alarm                      # called with (event, picture, video=name)
        folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.jobs = queue.Queue()
        self.items = {}
        for file in folder.glob("*/meta.json"):
            item = json.loads(file.read_text(encoding="utf-8"))
            if item["state"] in ("queued", "running"):      # the backend was stopped halfway
                item.update(state="uploaded", progress=0)
            self.items[item["id"]] = item
        for part in folder.glob("*.part"):
            part.unlink()

    # ---- used by the API
    def list(self):
        with self.lock:
            return sorted((dict(i) for i in self.items.values()), key=lambda i: -i["created"])

    def get(self, video_id):
        with self.lock:
            if video_id not in self.items:
                raise VideoError("Không tìm thấy video.", 404)
            return dict(self.items[video_id])

    def file(self, video_id, name):
        self.get(video_id)                      # also proves the id is one of ours, never a path
        file = self.folder / video_id / name
        if not file.exists():
            raise VideoError("Chưa có tệp này.", 404)
        return file

    def teach(self, video_id, change):
        """Say what a video is for, or what really happened in it."""
        with self.lock:
            self.get(video_id)
            item = self.items[video_id]
            lesson = change.get("lesson", item.get("lesson"))
            if lesson is not None and lesson not in teach.LESSONS:
                raise VideoError("unknown lesson")
            if "truth" in change:
                if lesson is None:
                    raise VideoError("lesson first")
                item["truth"] = teach.clean_truth(change["truth"], item["seconds"])
            if lesson != item.get("lesson"):
                item["exam"] = self._exam(lesson)
                item["lesson"] = lesson
            if lesson is None:
                item["truth"] = None
            self._save(item)
            return dict(item)

    def _exam(self, lesson):
        """Every second clip of a kind is kept apart for testing. Found recordings were already used to set the rules."""
        same = [v for v in self.items.values() if v.get("lesson") == lesson]
        return lesson not in (None, "found") and sum(bool(v.get("exam")) for v in same) < len(same) - sum(bool(v.get("exam")) for v in same)

    def recheck(self):
        """Analyze every video with a known truth again, to see what a changed setting does."""
        with self.lock:
            again = [i["id"] for i in self.items.values()
                     if i.get("truth") is not None and i["state"] not in ("queued", "running")]
            for video_id in again:
                self.analyze(video_id)
        return len(again)

    def add(self, name, stream, lesson=None):
        if lesson is not None and lesson not in teach.LESSONS:
            raise VideoError("unknown lesson")
        video_id = secrets.token_hex(6)
        part = self.folder / f"{video_id}.part"
        try:
            with open(part, "wb") as f:
                shutil.copyfileobj(stream, f, 1024 * 1024)
            info, first = self._probe(part)
            home = self.folder / video_id
            home.mkdir()
            part.replace(home / "source")
        finally:
            part.unlink(missing_ok=True)
        (home / "first.jpg").write_bytes(jpeg(first, 85))
        item = {"id": video_id, "name": re.sub(r"[\x00-\x1f/\\]", " ", name).strip()[:120] or "Video",
                "created": time.time(), "state": "queued", "progress": 0, "error": None, "warnings": [],
                "events": [], "water": None, "in_water": None, "truth": None, "lesson": lesson, **info}
        with self.lock:
            item["exam"] = self._exam(lesson)
            self.items[video_id] = item
        self._save(item)
        self.jobs.put(video_id)
        return dict(item)

    def _probe(self, file):
        cap = cv2.VideoCapture(str(file), cv2.CAP_FFMPEG)
        try:
            ok, frame = cap.read() if cap.isOpened() else (False, None)
            if not ok:
                raise VideoError("Không đọc được video này. Hãy dùng tệp MP4 hoặc MOV.")
            fps = cap.get(cv2.CAP_PROP_FPS)
            fps = fps if 1 <= fps <= 240 else 25.0
            seconds = max(0.0, cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps)
        finally:
            cap.release()
        limit = self.config.data["uploads"]["max_minutes"]
        if seconds > limit * 60:
            raise VideoError(f"Video dài hơn {limit:g} phút.")
        h, w = frame.shape[:2]
        return {"width": w, "height": h, "fps": round(fps, 2), "seconds": round(seconds, 1)}, shrink(frame)

    def analyze(self, video_id):
        """Do it again, for example after a setting was changed."""
        with self.lock:
            if self.get(video_id)["state"] in ("queued", "running"):
                raise VideoError("Video này đang được xử lý.", 409)
            item = self.items[video_id]
            item.update(state="queued", progress=0, error=None, warnings=[], events=[], water=None, in_water=None)
        self._save(item)
        self.jobs.put(video_id)
        return dict(item)

    def cancel(self, video_id):
        with self.lock:
            self.get(video_id)
            if self.items[video_id]["state"] in ("queued", "running"):
                self.items[video_id].update(state="uploaded", progress=0)
            return dict(self.items[video_id])

    def delete(self, video_id):
        with self.lock:
            self.get(video_id)
            del self.items[video_id]
            shutil.rmtree(self.folder / video_id, ignore_errors=True)

    def _save(self, item):
        with self.lock:
            home = self.folder / item["id"]
            if item["id"] not in self.items or not home.exists():
                return
            part = home / "meta.part"
            part.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8")
            part.replace(home / "meta.json")

    # ---- the worker: one video at a time
    def run(self):
        while True:
            video_id = self.jobs.get()
            with self.lock:
                item = self.items.get(video_id)
                if not item or item["state"] != "queued":
                    continue
                item["state"] = "running"
            try:
                self._process(item)
                with self.lock:
                    self._still_wanted(item)
                    item.update(state="done", progress=1)
            except Cancelled:
                pass
            except VideoError as e:
                item.update(state="failed", error=str(e))
            except Exception:
                log.exception("video %s failed", video_id)
                item.update(state="failed", error="Lỗi khi xử lý video. Xem log của backend.")
            self._save(item)

    def _still_wanted(self, item):
        if self.items.get(item["id"]) is not item or item["state"] != "running":
            raise Cancelled

    @staticmethod
    def _samples(file, count=24):
        """Pictures spread over the whole recording, to learn what the empty scene looks like."""
        cap = cv2.VideoCapture(str(file), cv2.CAP_FFMPEG)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        found = []
        step = max(total, 1) / count
        for i in range(count):
            if step < 120:                      # reading on is much faster than jumping around in 4K video
                while int(cap.get(cv2.CAP_PROP_POS_FRAMES)) < int(i * step) and cap.grab():
                    pass
            else:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(i * step))
            ok, frame = cap.read()
            if ok:
                found.append(fit(shrink(frame), 640))
        cap.release()
        return found

    @staticmethod
    def _moving(samples, masks):
        """Did the camera move, pan or cut? Follows details outside the water, which should stay where they are."""
        orb, last, still = cv2.ORB_create(800, fastThreshold=8), None, []
        for frame, mask in zip(samples, masks):
            wet = cv2.resize(mask, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST)
            dry = 255 - cv2.dilate(wet, np.ones((9, 9), np.uint8))
            now = orb.detectAndCompute(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), dry)
            if last is not None and last[1] is not None and now[1] is not None and min(len(last[0]), len(now[0])) >= 30:
                found = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(last[1], now[1])
                a = np.float32([last[0][m.queryIdx].pt for m in found])
                b = np.float32([now[0][m.trainIdx].pt for m in found])
                still.append(np.mean(np.hypot(*(a - b).T) < 0.008 * frame.shape[1]) if len(found) else 0)
            last = now
        # Nothing but water to go by: assume a hand-held close-up.
        if not still:
            return any(m.any() for m in masks)
        log.info("details that stay in place: median %.2f, lowest fifth %.2f", np.median(still), np.quantile(still, 0.2))
        return bool(np.median(still) < 0.6 or np.quantile(still, 0.2) < 0.6)

    def _water(self, frame):
        mask = self.engines.water(frame)
        if mask is None:
            raise VideoError("Bộ nhận diện AI không trả lời. Kiểm tra run.sh rồi phân tích lại.")
        return mask

    def _look(self, frame, seq, t):
        for wait in (0, 1, 4):                  # an engine may be restarting
            time.sleep(wait)
            found = self.engines.look(frame, seq, t)
            if all(part is not None for part in found):
                return found
        raise VideoError("Bộ nhận diện AI không trả lời. Kiểm tra run.sh rồi phân tích lại.")

    def _process(self, item):
        home = self.folder / item["id"]
        item["rules"] = dict(self.config.data["rules"])         # so that results of older settings can be told apart
        motion, waves = Motion(), Waves()
        samples = self._samples(home / "source")
        masks = [self._water(s) for s in samples]
        moving = self._moving(samples, masks)
        # A fixed camera: one map of the water for the whole video. A moving one: look again all the time.
        water = None if moving else vote(masks)
        found, watered = water is not None, -1e9
        cap = cv2.VideoCapture(str(home / "source"), cv2.CAP_FFMPEG)
        fps = min(item["fps"], 30)
        total = max(item["seconds"], 0.1)
        rules = writer = None
        n = written = shaky = 0
        t, looked = -1.0, -1e9
        part = home / "result.part.mp4"
        try:
            skip = max(1, round(item["fps"] / 30))      # 60 pictures a second add time, not information
            while True:
                for _ in range(skip - 1):
                    cap.grab()
                ok, frame = cap.read()
                if not ok:
                    break
                self._still_wanted(item)
                stamp = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
                t = stamp if stamp > t else t + skip / item["fps"]     # phones record at an uneven rate
                frame = shrink(frame)
                h, w = frame.shape[:2]
                if rules is None:
                    rules = Rules(item["rules"], water, w, h)
                    rules.moving = moving
                    if samples:
                        motion.prime([cv2.resize(s, (w, h)) for s in samples])
                    writer = self._writer(part, w, h, fps)
                blobs = motion.update(t, frame)
                shaky += t < motion.quiet_until or len(blobs) >= 80
                events = []
                if t - looked >= 1 / self.config.data["engines"]["fps"] - 0.001:
                    looked = t
                    if moving and t - watered >= 0.5:
                        watered = t
                        rules.set_water(self._water(frame))
                        found |= rules.water is not None
                    people, objects, things = self._look(frame, n, t)
                    events += rules.on_objects(t, objects) + rules.on_people(t, people) + rules.on_things(t, things)
                if not moving:                  # everything moves in a moving picture
                    events += rules.on_motion(t, blobs, motion.activity)
                events += rules.on_waves(t, waves.update(t, frame, rules.water))
                picture = draw_incident(draw(frame.copy(), 1, rules, t), 1, rules, t)
                if rules.incident:
                    item["in_water"] = {"since": round(rules.incident.since, 2), "seen": round(rules.incident.seen, 2), "now": round(t, 2)}
                for e in events:
                    mark(picture, e.box)
                    item["events"].append({"type": e.type, "level": e.level, "t": round(e.t, 2), "detail": e.detail})
                    if not item.get("lesson"):
                        self.alarm(e, picture, video=item["name"], video_id=item["id"], at=round(e.t, 2))
                if events or n % 10 == 0:
                    preview = home / "preview.part"
                    preview.write_bytes(jpeg(picture, 75))
                    preview.replace(home / "preview.jpg")
                raw = picture.tobytes()
                while written <= t * fps:       # an even rate, so times match the original
                    writer.stdin.write(raw)
                    written += 1
                n += 1
                item["progress"] = round(min(t / total, 0.99), 3)
            if not n:
                raise VideoError("Không đọc được video này.")
            writer.stdin.close()
            if writer.wait():
                raise RuntimeError("ffmpeg failed")
            part.replace(home / "result.mp4")
            item["water"] = bool(found)
            if moving:
                item["warnings"] = ["Máy quay di chuyển hoặc video có cắt cảnh, nên đồ vật rơi xuống nước không được kiểm tra. "
                                    "Người, cá và động vật vẫn được kiểm tra."]
            elif shaky > 0.1 * n:
                item["warnings"] = ["Hình rung hoặc ánh sáng đổi nhiều, nên vật rơi và cá nhảy có thể bị bỏ sót."]
        except BrokenPipeError:
            raise RuntimeError("ffmpeg stopped early") from None
        finally:
            cap.release()
            if writer and writer.poll() is None:
                writer.kill()
                writer.wait()
            part.unlink(missing_ok=True)

    @staticmethod
    def _writer(file, w, h, fps):
        return subprocess.Popen(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-g", "30",
             "-movflags", "+faststart", str(file)], stdin=subprocess.PIPE)
