"""Fine-tune the drone detector on datasets/processed/uav_v1 (TRAINING.md).

    python training/train.py                                  # settings from configs/train_yolo.yaml
    python training/train.py epochs=1 imgsz=640 name=smoke    # override any setting for one run

The best weights land in <project>/<name>/weights/best.pt; the last line printed gives the exact path (a second run
with the same name gets a number added, e.g. yolo26s_uav_v1-2).
"""
import argparse
from pathlib import Path

import yaml
from ultralytics import YOLO


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune a YOLO model for UAV detection.")
    parser.add_argument("--config", type=Path, default=Path("configs/train_yolo.yaml"))
    parser.add_argument("overrides", nargs="*", help="key=value, e.g. epochs=1 device=cpu")
    args = parser.parse_args()

    settings = yaml.safe_load(args.config.read_text())
    for item in args.overrides:
        key, _, value = item.partition("=")
        settings[key] = yaml.safe_load(value)
    # Ultralytics puts a relative project under its own global runs folder; keep runs here instead.
    settings["project"] = str(Path(settings.get("project", "models/runs")).resolve())
    model = YOLO(settings.pop("model"))
    model.train(**settings)
    print(f"best weights: {model.trainer.best}")


if __name__ == "__main__":
    main()
