"""Rebuild config/finder_prompts.npz after changing the names in FISH, ADULTS, CHILDREN or OTHERS (pose_ai/finder.py).

Needs the text model, which the service itself does not:
    pip install ftfy regex "git+https://github.com/ultralytics/CLIP.git"
    python -m tools.make_prompts
"""
from ultralytics import YOLO

from pose_ai.engine import ROOT, fetch_model, load_config
from pose_ai.finder import NAMES

cfg = load_config()["finder_model"]
model = YOLO(str(fetch_model(cfg)))
model.set_classes(NAMES)
print("Saved", model.save_prompt_embeddings(ROOT / cfg["prompts"]))
