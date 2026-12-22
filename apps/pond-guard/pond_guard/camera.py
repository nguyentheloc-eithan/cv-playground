"""Reads the camera (RTSP) or a video file on its own thread and keeps only the newest frame."""
import os
import threading
import time

import cv2
import numpy as np

from .config import rtsp_url


class Camera(threading.Thread):
    def __init__(self, cfg):
        super().__init__(daemon=True, name="camera")
        self.cfg = cfg
        self.ready = threading.Condition()
        self.frame, self.t, self.seq = None, 0.0, 0
        self.state, self.message = "none" if cfg["source"] == "none" else "connecting", ""
        self.changed = time.monotonic()         # last time the picture was different
        self.contrast = 255.0
        self.fps = 0.0
        self._thumb = None
        self._halt = threading.Event()

    def _open(self):
        if self.cfg["source"] == "file":
            return cv2.VideoCapture(self.cfg["file"])
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = f"rtsp_transport;{self.cfg['transport']}"
        ms = int(self.cfg["timeout_seconds"] * 1000)
        return cv2.VideoCapture(rtsp_url(self.cfg), cv2.CAP_FFMPEG,
                                [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, ms, cv2.CAP_PROP_READ_TIMEOUT_MSEC, ms])

    def _set(self, state, message=""):
        self.state, self.message = state, message

    def run(self):
        if self.state == "none":
            return
        while not self._halt.is_set():
            cap = self._open()
            try:
                if not cap.isOpened():
                    self._set("offline", "Cannot open the stream. Check host, port, path, username and password.")
                else:
                    self._read(cap)
            finally:
                cap.release()
            self._halt.wait(0.05 if self.state == "online" else self.cfg["reconnect_seconds"])

    def _read(self, cap):
        is_file = self.cfg["source"] == "file"
        step = 1 / (cap.get(cv2.CAP_PROP_FPS) or 25) if is_file else 0
        due = last = time.monotonic()
        while not self._halt.is_set():
            ok, frame = cap.read()
            if not ok:
                if not is_file:
                    self._set("offline", "The stream stopped. Reconnecting.")
                return                          # a file starts again from the beginning
            if is_file:
                due += step
                time.sleep(max(0, due - time.monotonic()))
            now = time.monotonic()
            self.fps = 0.95 * self.fps + 0.05 / max(now - last, 1e-3) if self.fps else 1 / max(now - last, 1e-3)
            last = now
            thumb = cv2.resize(frame, (64, 36), interpolation=cv2.INTER_AREA)
            if self._thumb is None or not np.array_equal(thumb, self._thumb):
                self.changed = now
            self._thumb = thumb
            self.contrast = float(thumb.std())
            with self.ready:
                self.frame, self.t = frame, now
                self.seq += 1
                self.ready.notify_all()
            self._set("online")

    def wait_next(self, seq, timeout=1.0):
        """(frame, time, seq) newer than `seq`, or None."""
        with self.ready:
            if not self.ready.wait_for(lambda: self.seq != seq or self._halt.is_set(), timeout) or self.frame is None:
                return None
            return self.frame, self.t, self.seq

    def problem(self):
        """camera_offline, camera_frozen, camera_covered or None."""
        now = time.monotonic()
        if self.state == "none":
            return None
        if self.state != "online" or now - self.t > 5:
            return "camera_offline"
        if now - self.changed > 20:
            return "camera_frozen"
        if self.contrast < 6:
            return "camera_covered"
        return None

    def stop(self):
        self._halt.set()
        with self.ready:
            self.ready.notify_all()
