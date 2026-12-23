"""Open-vocabulary model: finds things by name. Used for fish, which common detectors do not know, and as a second
opinion on people who are half under water or lying in an unusual way."""
from pathlib import Path

from .engine import ROOT, fetch_model, pick_device

FISH = ["fish", "catfish", "goldfish", "koi fish", "eel"]
ADULTS = ["person"]
CHILDREN = ["baby", "toddler", "child"]
OTHERS = ["dog", "cat", "bird", "snake", "turtle", "frog"]      # named so that they are not taken for fish
NAMES = FISH + ADULTS + CHILDREN + OTHERS


class FinderEngine:
    def __init__(self, cfg):
        from ultralytics import YOLO

        self.cfg = cfg["finder_model"]
        self.model = YOLO(str(fetch_model(self.cfg)))
        self.model.load_prompt_embeddings(ROOT / self.cfg["prompts"])
        self.name = Path(self.cfg["file"]).stem
        self.device = pick_device(self.cfg["device"])

    def find(self, image):
        result = self.model.predict(image, imgsz=self.cfg["imgsz"], conf=self.cfg["conf_threshold"], agnostic_nms=True,
                                    device=self.device, verbose=False)[0]
        found = []
        for box, conf, cls in zip(result.boxes.xyxy.tolist(), result.boxes.conf.tolist(), result.boxes.cls.tolist()):
            name = self.model.names[int(cls)]
            kind = "fish" if name in FISH else "person" if name in ADULTS else "child" if name in CHILDREN else "other"
            x1, y1, x2, y2 = box
            found.append({"kind": kind, "name": name, "confidence": conf, "bbox": [x1, y1, x2 - x1, y2 - y1]})
        return found
