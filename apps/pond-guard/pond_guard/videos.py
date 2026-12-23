"""Uploaded videos: the same engines, motion detection and rules as the camera, run over a file.

Each video is a folder with the original, `meta.json`, a first picture and, when done, `result.mp4`.
Results never raise alarms and are kept apart from the real events.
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

from .motion import Motion
from .rules import Rules
from .vision import draw, fit, jpeg, mark, vote

log = logging.getLogger("pond_guard.videos")
WIDTH = 1280


class VideoError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class Cancelled(Exception):
    pass


class Videos(threading.Thread):
    def __init__(self, config, engines, folder):
        super().__init__(daemon=True, name="videos")
        self.config, self.engines, self.folder = config, engines, folder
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

    def add(self, name, stream):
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
                "events": [], "water": None, **info}
        with self.lock:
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
        return {"width": w, "height": h, "fps": round(fps, 2), "seconds": round(seconds, 1)}, fit(frame, WIDTH)

    def analyze(self, video_id):
        """Do it again, for example after a setting was changed."""
        with self.lock:
            if self.get(video_id)["state"] in ("queued", "running"):
                raise VideoError("Video này đang được xử lý.", 409)
            item = self.items[video_id]
            item.update(state="queued", progress=0, error=None, warnings=[], events=[], water=None)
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
    def _samples(file, count=40):
        """Pictures spread over the whole recording, to learn what the empty scene looks like."""
        cap = cv2.VideoCapture(str(file), cv2.CAP_FFMPEG)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        found = []
        for i in range(count):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * max(total - 1, 0) // count)
            ok, frame = cap.read()
            if ok:
                found.append(fit(frame, 640))
        cap.release()
        return found

    @staticmethod
    def _moving(samples, masks):
        """Did the camera move, pan or cut? Follows details outside the water, which should stay where they are."""
        orb, last, moved, pairs = cv2.ORB_create(800, fastThreshold=8), None, 0, 0
        for frame, mask in zip(samples, masks):
            wet = cv2.resize(mask, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST)
            dry = 255 - cv2.dilate(wet, np.ones((9, 9), np.uint8))
            now = orb.detectAndCompute(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), dry)
            if last is not None and last[1] is not None and now[1] is not None and min(len(last[0]), len(now[0])) >= 30:
                pairs += 1
                found = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(last[1], now[1])
                a = np.float32([last[0][m.queryIdx].pt for m in found])
                b = np.float32([now[0][m.trainIdx].pt for m in found])
                fixed = np.mean(np.hypot(*(a - b).T) < 0.008 * frame.shape[1]) if len(found) else 0
                moved += fixed < 0.3
            last = now
        # Nothing but water to go by: assume a hand-held close-up.
        return moved > 0.2 * pairs if pairs else any(m.any() for m in masks)

    def _water(self, frame):
        mask = self.engines.water(frame)
        if mask is None:
            raise VideoError("Bộ nhận diện AI không trả lời. Kiểm tra run.sh rồi phân tích lại.")
        return mask

    def _look(self, frame, seq, t):
        for wait in (0, 1, 4):                  # an engine may be restarting
            time.sleep(wait)
            people, objects = self.engines.look(frame, seq, t)
            if people is not None and objects is not None:
                return people, objects
        raise VideoError("Bộ nhận diện AI không trả lời. Kiểm tra run.sh rồi phân tích lại.")

    def _process(self, item):
        home = self.folder / item["id"]
        motion = Motion()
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
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                self._still_wanted(item)
                stamp = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
                t = stamp if stamp > t else t + 1 / item["fps"]     # phones record at an uneven rate
                frame = fit(frame, WIDTH)
                h, w = frame.shape[:2]
                if rules is None:
                    rules = Rules(self.config.data["rules"], water, w, h)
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
                    people, objects = self._look(frame, n, t)
                    events += rules.on_objects(t, objects) + rules.on_people(t, people)
                if not moving:                  # everything moves in a moving picture
                    events += rules.on_motion(t, blobs, motion.activity)
                picture = draw(frame.copy(), 1, rules, t)
                for e in events:
                    mark(picture, e.box)
                    item["events"].append({"type": e.type, "level": e.level, "t": round(e.t, 2), "detail": e.detail})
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
                item["warnings"] = ["Máy quay di chuyển hoặc video có cắt cảnh, nên chỉ kiểm tra được người và động vật. "
                                    "Muốn phát hiện vật rơi và cá nhảy, hãy dùng video quay cố định."]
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
