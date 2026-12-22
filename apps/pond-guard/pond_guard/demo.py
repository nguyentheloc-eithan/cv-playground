"""A drawn 40-second demo video: a ball falls into the pond, a leaf drifts down, a fish jumps out.

Drawn shapes only, so there is no person in it. It shows that the whole chain works, not how well it detects.
"""
import math
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np

W, H, FPS, SECONDS = 1280, 720, 25, 40
CENTER, AXES = (640, 372), (318, 132)


def background():
    y = np.linspace(0, 1, H)[:, None]
    img = np.empty((H, W, 3), np.float32)
    img[:] = np.stack([70 + 10 * y, 150 - 40 * y, 120 - 40 * y], -1)
    img += np.random.default_rng(1).normal(0, 7, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)
    img = np.clip(img, 0, 255).astype(np.uint8)
    cv2.ellipse(img, CENTER, (AXES[0] + 40, AXES[1] + 28), 0, 0, 360, (190, 205, 212), -1, cv2.LINE_AA)
    cv2.ellipse(img, CENTER, AXES, 0, 0, 360, (120, 105, 40), -1, cv2.LINE_AA)
    return img


def splash(img, x, y, age):
    if 0 <= age < 1.2:
        for k in (1, 0.6):
            cv2.ellipse(img, (int(x), int(y)), (int(14 + 70 * age * k), int(6 + 26 * age * k)), 0, 0, 360,
                        (235, 235, 225), max(1, int(7 * (1.2 - age))), cv2.LINE_AA)


def draw(base, t, rng):
    img = base.copy()
    for i in range(6):                          # gentle ripples, always there
        x = 440 + i * 75 + 12 * math.sin(t * 0.7 + i)
        cv2.ellipse(img, (int(x), 330 + (i * 37) % 90), (24, 5), 0, 200, 340, (150, 140, 80), 1, cv2.LINE_AA)
    if 8 <= t < 14:                             # a ball: thrown from the right, floats, fades
        u = min(1, (t - 8) / 0.8)
        x, y = 1130 - 380 * u, 190 + 190 * u - 150 * math.sin(math.pi * u) * 0.5
        splash(img, 750, 385, t - 8.8)
        cv2.circle(img, (int(x), int(y)), 22, (60, 60, 225), -1, cv2.LINE_AA)
        cv2.circle(img, (int(x) - 6, int(y) - 6), 6, (170, 170, 250), -1, cv2.LINE_AA)
    if 17 <= t < 23:                            # a leaf: small, slow
        u = (t - 17) / 6
        cv2.ellipse(img, (int(560 + 40 * math.sin(6 * u)), int(150 + 200 * u)), (7, 4), 360 * u, 0, 360,
                    (40, 150, 200), -1, cv2.LINE_AA)
    if 25 <= t < 36:                            # a fish: out of the water, onto the bank, flapping
        u = min(1, (t - 25) / 0.7)
        x, y = 860 + 180 * u, 400 + 90 * u - 170 * math.sin(math.pi * u)
        angle = 180 * u + (25 * math.sin(t * 22) if u == 1 else 0)
        splash(img, 860, 400, t - 25)
        cv2.ellipse(img, (int(x), int(y)), (26, 10), angle, 0, 360, (40, 110, 240), -1, cv2.LINE_AA)
    noise = rng.integers(-3, 4, (H // 2, W // 2, 1), np.int16).repeat(2, 0).repeat(2, 1)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def make(path):
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print("Drawing the demo video ...", flush=True)
    part = path.with_suffix(".part.mp4")
    out = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-g", "25", "-bf", "0", str(part)], stdin=subprocess.PIPE)
    base, rng = background(), np.random.default_rng(2)
    for n in range(FPS * SECONDS):
        out.stdin.write(draw(base, n / FPS, rng).tobytes())
    out.stdin.close()
    if out.wait():
        raise RuntimeError("could not write the demo video")
    part.replace(path)
    return path
