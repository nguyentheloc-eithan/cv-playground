"""YOLO pose model: image in, people with 17 COCO keypoints out."""
import hashlib
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.1.0"


def load_config(path=None):
    return yaml.safe_load(Path(path or ROOT / "config" / "service.yaml").read_text(encoding="utf-8"))


def fetch_model(cfg):
    """Path of the weights; downloads them once and checks the hash before anything loads the file."""
    file = ROOT / cfg["file"]
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part")
        print(f"Downloading {cfg['url']}")
        urllib.request.urlretrieve(cfg["url"], part)
        part.replace(file)
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    if digest != cfg["sha256"]:
        raise RuntimeError(f"{file.name} has SHA-256 {digest}, expected {cfg['sha256']}. Delete it and start again.")
    return file


def pick_device(name):
    import torch

    if name != "auto":
        return name
    return "cuda:0" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"


class PoseEngine:
    def __init__(self, cfg):
        from ultralytics import YOLO

        self.cfg = cfg["model"]
        self.model = YOLO(str(fetch_model(self.cfg)))
        self.name = Path(self.cfg["file"]).stem
        self.device = pick_device(self.cfg["device"])

    def people(self, image):
        result = self.model.predict(image, imgsz=self.cfg["imgsz"], conf=self.cfg["conf_threshold"],
                                    device=self.device, verbose=False)[0]
        found = []
        for box, conf, points in zip(result.boxes.xyxy.tolist(), result.boxes.conf.tolist(),
                                     result.keypoints.data.tolist()):
            x1, y1, x2, y2 = box
            found.append({"bbox": [x1, y1, x2 - x1, y2 - y1], "confidence": conf, "keypoints": points})
        return found
