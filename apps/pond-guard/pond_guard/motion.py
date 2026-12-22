"""Motion branch: background subtraction on a small image. Finds moving blobs; knows nothing about what they are."""
from collections import namedtuple

import cv2
import numpy as np

Blob = namedtuple("Blob", "x y w h area")       # full-size pixels
WIDTH = 640


class Motion:
    def __init__(self):
        self.bg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=25, detectShadows=True)
        self.start = self.mask = None
        self.scale = 1.0
        self.quiet_until = 0.0

    def prime(self, frames):
        """Learn the background from pictures of a whole recording, so its first seconds count too."""
        self._scale(frames[0])
        small = [self._small(f) for f in frames]
        self.bg.apply(np.median(np.stack(small), axis=0).astype(np.uint8), learningRate=1)
        for picture in small:
            self.bg.apply(picture, learningRate=0.02)
        self.start = self.quiet_until = -1e9

    def _scale(self, frame):
        self.scale = max(1.0, frame.shape[1] / WIDTH)

    def _small(self, frame):
        h, w = frame.shape[:2]
        return cv2.resize(frame, (round(w / self.scale), round(h / self.scale)), interpolation=cv2.INTER_AREA)

    def update(self, t, frame):
        """Blobs in this frame. Empty while the background is being learned or the whole picture changes."""
        self._scale(frame)
        small = self._small(frame)
        if self.start is None:
            self.start, self.quiet_until = t, t + 3
        # Learn fast at first, then slowly: a fish lying still must stay visible for several seconds.
        mask = self.bg.apply(small, learningRate=0.02 if t < self.quiet_until else 0.0005)
        mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)[1]      # drop shadows (127)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        self.mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        if cv2.countNonZero(self.mask) > 0.35 * self.mask.size:         # light switched, camera moved
            self.quiet_until = t + 2
        if t < self.quiet_until:
            return []
        _, _, stats, _ = cv2.connectedComponentsWithStats(self.mask)
        s = self.scale
        return [Blob(x * s, y * s, bw * s, bh * s, a * s * s) for x, y, bw, bh, a in stats[1:].tolist() if a >= 12]

    def activity(self, x, y, radius):
        """Share of moving pixels within `radius` of a point."""
        if self.mask is None:
            return 0.0
        x, y, r = x / self.scale, y / self.scale, max(2, radius / self.scale)
        h, w = self.mask.shape
        part = self.mask[max(0, int(y - r)):min(h, int(y + r) + 1), max(0, int(x - r)):min(w, int(x + r) + 1)]
        return float(np.count_nonzero(part)) / part.size if part.size else 0.0
