"""Semantic segmentation model (ADE20K classes): image in, mask of open water out."""
from pathlib import Path

import cv2
import numpy as np

from .engine import fetch_model, pick_device

WATER = {"water", "sea", "river", "lake", "swimming pool", "fountain", "waterfall"}


class WaterEngine:
    def __init__(self, cfg):
        from ultralytics import YOLO

        self.cfg = cfg["water_model"]
        self.model = YOLO(str(fetch_model(self.cfg)))
        self.name = Path(self.cfg["file"]).stem
        self.device = pick_device(self.cfg["device"])
        self.ids = [i for i, name in self.model.names.items() if name in WATER]
        if len(self.ids) != len(WATER):
            raise RuntimeError(f"{self.name} does not know all of: {', '.join(sorted(WATER))}")

    def mask(self, image):
        """255 where there is water, 0 elsewhere, in the size of the image."""
        result = self.model.predict(image, device=self.device, verbose=False)[0]
        classes = result.semantic_mask.data.cpu().numpy().squeeze()
        wet = np.isin(classes, self.ids).astype(np.uint8) * 255
        return cv2.resize(wet, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)
