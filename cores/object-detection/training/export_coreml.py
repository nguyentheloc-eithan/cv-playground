"""Export the detectors to Core ML for the iPhone app.

    python training/export_coreml.py [--config configs/export_coreml.yaml] [--only drone]
    python training/export_coreml.py --only drone --weights models/runs/yolo26s_uav_v1/weights/best.pt

Needs macOS (or x86-64 Linux) and coremltools (pip install -r training/requirements-coreml.txt).
Each model becomes <output_dir>/<output_name>, an .mlpackage the app bundles as is.
"""
import argparse
import shutil
from pathlib import Path

import yaml
from ultralytics import YOLO


def export_one(entry: dict, output_dir: Path) -> Path:
    model = YOLO(entry["weights"])
    exported = Path(
        model.export(
            format="coreml",
            imgsz=entry["imgsz"],
            quantize=entry.get("quantize", 8),
            nms=False,
        )
    )
    target = output_dir / entry["output_name"]
    if target.exists():
        shutil.rmtree(target)
    shutil.move(str(exported), target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Export YOLO detectors to Core ML for the iPhone app.")
    parser.add_argument("--config", type=Path, default=Path("configs/export_coreml.yaml"))
    parser.add_argument("--only", help="export only the model with this name (drone, everyday or wide)")
    parser.add_argument("--weights", help="use these weights instead of the config's (needs --only)")
    args = parser.parse_args()
    if args.weights and not args.only:
        parser.error("--weights needs --only")

    settings = yaml.safe_load(args.config.read_text())
    output_dir = Path(settings["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    for entry in settings["models"]:
        if args.only and entry["name"] != args.only:
            continue
        if args.weights:
            entry = entry | {"weights": args.weights}
        print(export_one(entry, output_dir))


if __name__ == "__main__":
    main()
