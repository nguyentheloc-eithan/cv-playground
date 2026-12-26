"""Connects everything: camera -> motion and engines -> rules -> events, clips and alerts."""
import logging
import subprocess
import threading
import time
from collections import deque

import imageio_ffmpeg
import requests

from .camera import Camera
from .motion import Motion
from .rules import IN_WATER, Rules
from .vision import Engines, draw, draw_incident, fit, jpeg, mark, vote
from .waves import Waves

log = logging.getLogger("pond_guard")


class Pipeline:
    def __init__(self, config, store, alerts):
        self.config, self.store, self.alerts = config, store, alerts
        self.lock = threading.RLock()           # guards rules
        self.rules = self.size = None
        self.water = None                       # mask of the pond, found automatically
        self.maintenance_until = 0.0            # monotonic
        self.ring = deque()                     # (t, jpeg) for clips
        self.engines = Engines(config)
        self.problems = {}                      # name -> since, for faults being timed or already reported
        self.reported = set()
        self.live = (None, 0, b"")              # camera, seq, picture shared by all viewers
        self.live_lock = threading.Lock()
        self.camera = Camera(config.data["camera"])

    def start(self):
        self.camera.start()
        for work in (self._motion_loop, self._engine_loop, self._water_loop, self._watch_loop):
            threading.Thread(target=self._forever, args=(work,), daemon=True, name=work.__name__).start()

    @staticmethod
    def _forever(work):
        while True:
            try:
                work()
            except Exception:
                log.exception("%s stopped, starting it again", work.__name__)
                time.sleep(1)

    # ---- settings
    def apply_config(self, camera_changed):
        with self.lock:
            self.size = None                    # rules are rebuilt on the next frame
        if camera_changed:
            old, self.camera = self.camera, Camera(self.config.data["camera"])
            old.stop()
            self.ring.clear()
            with self.lock:
                self.water, self.size = None, None
            self.camera.start()

    def _rules_for(self, frame):
        size = frame.shape[1], frame.shape[0]
        if size != self.size:
            self.rules = Rules(self.config.data["rules"], self.water, *size)
            self.rules.maintenance_until = self.maintenance_until
            self.size = size
        return self.rules

    def set_maintenance(self, minutes):
        with self.lock:
            self.maintenance_until = time.monotonic() + minutes * 60 if minutes else 0.0
            if self.rules:
                self.rules.maintenance_until = self.maintenance_until

    # ---- loops
    def _motion_loop(self):
        camera, motion, waves, seq, kept = None, None, None, 0, 0.0
        while True:
            if camera is not self.camera:
                camera, motion, waves, seq = self.camera, Motion(), Waves(), 0
            got = camera.wait_next(seq)
            if not got:
                continue
            frame, t, seq = got
            blobs = motion.update(t, frame)
            rough = waves.update(t, frame, self.water)
            with self.lock:
                events = self._rules_for(frame).on_motion(t, blobs, motion.activity) + self.rules.on_waves(t, rough)
            live, clips = self.config.data["live"], self.config.data["clips"]
            if t - kept >= 0.9 / live["fps"]:
                kept = t
                self.ring.append((t, jpeg(fit(frame, live["max_width"]), 80)))
                while self.ring and self.ring[0][0] < t - clips["before_seconds"] - clips["after_seconds"] - 5:
                    self.ring.popleft()
            for event in events:
                self._happened(event, frame)

    def _engine_loop(self):
        seq = 0
        while True:
            started = time.monotonic()
            got = self.camera.wait_next(seq)
            if not got:
                seq = 0 if self.camera.seq < seq else seq
                continue
            frame, t, seq = got
            people, objects, things = self.engines.look(frame, seq, t)
            events = []
            with self.lock:
                rules = self._rules_for(frame)
                if objects is not None:
                    events += rules.on_objects(t, objects)
                if people is not None:
                    events += rules.on_people(t, people)
                if things is not None:
                    events += rules.on_things(t, things)
            for event in events:
                self._happened(event, frame)
            time.sleep(max(0, 1 / self.config.data["engines"]["fps"] - (time.monotonic() - started)))

    def _water_loop(self):
        """Find the pond by looking at several pictures, then keep looking in case the camera is moved."""
        camera, masks = None, deque(maxlen=9)
        while True:
            if camera is not self.camera:
                camera = self.camera
                masks.clear()
            got = camera.wait_next(0)
            if not got:
                continue
            mask = self.engines.water(got[0])
            if mask is not None and mask.any() and camera is self.camera:   # in the dark: keep what is known
                masks.append(mask)
                with self.lock:
                    self.water = vote(masks)
                    if self.rules:
                        self.rules.set_water(self.water)
            for _ in range(3 if len(masks) < 5 else 60):
                time.sleep(1)
                if camera is not self.camera:
                    break

    def _watch_loop(self):
        beat = clean = ping = 0.0
        while True:
            time.sleep(1)
            now = time.monotonic()
            before = self.config.data["camera"]
            if self.config.reload():
                log.info("config.json changed: applied")
                self.apply_config(self.config.data["camera"] != before)
            if self.camera.state == "none" and now - ping > 10:
                ping = now
                self.engines.ping()             # no frames are flowing, so ask directly
            fault = self.camera.problem()
            engine = "engine_offline" if "offline" in self.engines.state.values() and fault != "camera_offline" else None
            blind = "water_not_found" if self.water is None and self.camera.state == "online" and not engine else None
            faults = {f for f in (fault, engine, blind) if f}
            for name in list(self.problems):
                if name not in faults:
                    del self.problems[name]
                    self.reported.discard(name)
            for name in faults:
                since = self.problems.setdefault(name, now)
                if now - since > (60 if name == "water_not_found" else 15) and name not in self.reported:
                    self.reported.add(name)
                    self.alerts.send(self.store.add(name, "normal", {}))
            url = self.config.data["alerts"]["heartbeat_url"]
            if url and not faults and now - beat > 60:
                beat = now
                threading.Thread(target=self._beat, args=(url,), daemon=True).start()
            if now - clean > 3600:
                clean = now
                self.store.clean(self.config.data["clips"]["keep_days"])

    @staticmethod
    def _beat(url):
        try:
            requests.get(url, timeout=10)
        except requests.RequestException as e:
            log.warning("heartbeat failed: %s", type(e).__name__)

    # ---- events
    def _happened(self, event, frame):
        row = self.alarm(event, mark(frame.copy(), event.box))
        timer = threading.Timer(self.config.data["clips"]["after_seconds"], self._save_clip, (row["id"], event.t))
        timer.daemon = True
        timer.start()

    def alarm(self, event, picture, **detail):
        """Save the event and tell people: website, app, Telegram, siren. Used for the camera and for uploads."""
        row = self.store.add(event.type, event.level, {**event.detail, **detail}, jpeg(fit(picture, 1280)))
        log.info("event %s: %s (%s) %s", row["id"], row["type"], row["level"], row["detail"])
        self.alerts.send(row)
        return row

    def answered(self, row):
        """Someone accepted an alarm. For a person in the water that means: everyone is out."""
        still = [e for e in self.store.open_urgent() if e["type"] in IN_WATER and not e["detail"].get("video")]
        if row and row["type"] in IN_WATER and not still:
            with self.lock:
                if self.rules:
                    self.rules.incident = None

    def _save_clip(self, event_id, t):
        cfg = self.config.data["clips"]
        frames = [f for f in list(self.ring) if t - cfg["before_seconds"] <= f[0] <= t + cfg["after_seconds"]]
        if len(frames) < 2:
            return
        fps = (len(frames) - 1) / (frames[-1][0] - frames[0][0])
        out = self.store.file(event_id, "mp4")
        done = subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg",
             "-framerate", f"{fps:.3f}", "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
            input=b"".join(f[1] for f in frames), stderr=subprocess.PIPE)
        if done.returncode:
            log.error("clip %s failed: %s", event_id, done.stderr.decode(errors="replace")[-300:])
            out.unlink(missing_ok=True)
        else:
            self.store.has_clip(event_id)

    # ---- pictures for the app
    def picture(self, seq, timeout=2.0):
        """(seq, JPEG) of a frame newer than `seq` with boxes drawn, or None. Encoded once for all viewers."""
        camera = self.camera
        got = camera.wait_next(seq, timeout)
        if not got:
            return None
        frame, t, number = got
        with self.live_lock:
            if self.live[0] is not camera or self.live[1] < number:
                cfg = self.config.data["live"]
                small = fit(frame, cfg["max_width"]).copy()
                with self.lock:
                    draw(small, small.shape[1] / frame.shape[1], self.rules, t)
                    draw_incident(small, small.shape[1] / frame.shape[1], self.rules, t)
                self.live = camera, number, jpeg(small, cfg["jpeg_quality"])
            return self.live[1], self.live[2]

    def status(self):
        left = max(0.0, self.maintenance_until - time.monotonic())
        frame = self.camera.frame
        return {
            "camera": {"name": self.config.data["camera"]["name"], "state": self.camera.state,
                       "message": self.camera.message, "problem": self.camera.problem(),
                       "fps": round(self.camera.fps, 1),
                       "width": frame.shape[1] if frame is not None else None,
                       "height": frame.shape[0] if frame is not None else None},
            "water_found": self.water is not None,
            "engines": dict(self.engines.state),
            "maintenance_seconds": round(left),
            "config_error": self.config.error,
            "alert_error": self.alerts.error,
            "latest_event": self.store.latest(),
            "urgent": self.store.open_urgent(),
        }
