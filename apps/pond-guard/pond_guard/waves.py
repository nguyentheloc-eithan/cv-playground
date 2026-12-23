"""How rough is the water? Someone thrashing in a small pond moves the whole surface, while fish, a pump or a
waterfall move a part of it. This works when the person is under water and no model can see them. It cannot tell
where they are."""
import cv2
import numpy as np

WIDTH = 480
EVERY = 0.12                # seconds between the two pictures compared
STILL = np.float32([[1, 0, 0], [0, 1, 0]])


class Waves:
    def __init__(self):
        self.t, self.last = -1e9, None

    def update(self, t, frame, water):
        """Share of the water that changed clearly, or None when that cannot be measured now."""
        if water is None or 0 <= t - self.t < EVERY:
            return None
        while frame.shape[1] >= 2 * WIDTH:
            frame = cv2.resize(frame, (frame.shape[1] // 2, frame.shape[0] // 2), interpolation=cv2.INTER_AREA)
        size = WIDTH, round(WIDTH * frame.shape[0] / frame.shape[1])
        small = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
        grey = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        soft = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2LAB), (0, 0), 2).astype(np.float32)
        last, before = self.last, self.t
        self.t, self.last = t, (grey, soft)
        if last is None or last[0].shape != grey.shape or not 0 < t - before < 0.5:
            return None
        wet = cv2.resize(water, size, interpolation=cv2.INTER_NEAREST)
        inside = cv2.erode(wet, np.ones((9, 9), np.uint8)) > 0
        bank = cv2.dilate(wet, np.ones((9, 9), np.uint8)) == 0
        if inside.sum() < 300:
            return None
        move = self._camera(last[0], grey, bank)
        moved = cv2.warpAffine(last[1], move, size, borderMode=cv2.BORDER_REPLICATE)
        change = np.abs(soft - moved).max(2)
        # The bank changes too: the camera shakes or cut to another scene, so this says nothing about the water.
        if bank.sum() >= 300 and np.median(change[bank]) > 2.5:
            return None
        return float(np.mean(change[inside] > 10))

    @staticmethod
    def _camera(before, now, bank):
        """How the camera moved, from details on the bank."""
        points = cv2.goodFeaturesToTrack(before, 200, 0.01, 8, mask=bank.astype(np.uint8) * 255)
        if points is None or len(points) < 12:
            return STILL
        there, found, _ = cv2.calcOpticalFlowPyrLK(before, now, points, None)
        good = found[:, 0] > 0
        if good.sum() < 12:
            return STILL
        move, _ = cv2.estimateAffinePartial2D(points[good], there[good], ransacReprojThreshold=1.5)
        return STILL if move is None else move
