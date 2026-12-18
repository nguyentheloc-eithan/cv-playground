"""Check labelled clips and build a training set from them, split by clip.

    python training/build_dataset.py datasets/raw/own/*
    python training/build_dataset.py datasets/raw/own/* --val field-test-3 --train-only datasets/raw/public-x

Each folder is one clip or session, as prelabel.py makes it, with your corrected boxes in labels/ (exported from
CVAT as "Ultralytics YOLO Detection 1.0"; any subfolders are fine). An image with no label file, or an empty one,
is a "nothing here" example: that is how the model learns what is not a drone.

Whole clips go to train or val, never both, so the val score is honest. Writes:
    datasets/processed/<name>/                         images/{train,val}, labels/{train,val}, data.yaml (for train.py)
    datasets/processed/eval/<name>_val/                images/, labels.json (for evaluation/evaluate.py)
Class names are matched by name, so the order in CVAT does not matter. Stops on any bad label line.
"""
import argparse
import json
import math
import random
import shutil
from collections import Counter
from pathlib import Path

import yaml
from PIL import Image

NAMES = ["drone", "bird", "airplane", "helicopter"]  # the drone model's classes, in its order
ALIASES = {"uav": "drone", "quadcopter": "drone", "plane": "airplane", "aircraft": "airplane"}
PHOTO = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SMALL_PX = 32  # drones narrower than this are the hard case


def folder_names(folder: Path) -> list[str]:
    """Class names of a CVAT export (its data.yaml), else the drone model's order."""
    for candidate in sorted(folder.rglob("data.yaml")):
        if "labels" in candidate.relative_to(folder).parts[:-1]:
            continue
        names = yaml.safe_load(candidate.read_text()).get("names", {})
        return [names[i] for i in sorted(names)] if isinstance(names, dict) else list(names)
    return NAMES


def read_clip(folder: Path) -> list[tuple[Path, list[tuple[int, float, float, float, float]]]]:
    labels_dir = folder / "labels"
    if not labels_dir.is_dir():
        raise SystemExit(f"{folder}: no labels/ folder. Correct the drafts in CVAT and export them here first.")
    remap = {}
    for index, name in enumerate(folder_names(folder)):
        canonical = ALIASES.get(name.lower().strip(), name.lower().strip())
        if canonical not in NAMES:
            raise SystemExit(f"{folder}: class '{name}' is not one of {NAMES}")
        remap[index] = NAMES.index(canonical)

    label_files = {p.stem: p for p in labels_dir.rglob("*.txt")}
    images = sorted(p for p in folder.rglob("*") if p.suffix.lower() in PHOTO and "labels" not in p.parts)
    if not images:
        raise SystemExit(f"{folder}: no images found")
    orphans = set(label_files) - {p.stem for p in images}
    if orphans:
        raise SystemExit(f"{folder}: labels without an image, e.g. {sorted(orphans)[:3]}")

    clip = []
    errors = []
    for image in images:
        boxes = []
        label = label_files.get(image.stem)
        lines = label.read_text().splitlines() if label else []
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            parts = line.split()
            try:
                k, x, y, w, h = int(parts[0]), *map(float, parts[1:5])
                ok = len(parts) == 5 and k in remap and all(0 <= v <= 1.0001 for v in (x, y, w, h)) and w > 0 and h > 0
            except (ValueError, IndexError):
                ok = False
            if not ok:
                errors.append(f"{label}:{number}: '{line}'")
                continue
            boxes.append((remap[k], x, y, w, h))
        clip.append((image, boxes))
    if errors:
        raise SystemExit(f"{folder}: {len(errors)} bad label lines (class x_center y_center width height, 0-1):\n  "
                         + "\n  ".join(errors[:10]))
    return clip


def main() -> None:
    parser = argparse.ArgumentParser(description="Check labelled clips and build a YOLO training set.")
    parser.add_argument("clips", nargs="+", type=Path, help="one folder per clip or session")
    parser.add_argument("--name", default="uav_v1")
    parser.add_argument("--val", nargs="*", default=None, help="clip folder names to use for val (default: pick)")
    parser.add_argument("--val-fraction", type=float, default=0.2)
    parser.add_argument("--train-only", nargs="*", type=Path, default=[],
                        help="folders used only for training, e.g. a public dataset")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    clips = [c for c in args.clips if c.is_dir() and c not in args.train_only]
    if args.val is not None:
        val = [c for c in clips if c.name in set(args.val)]
        if len(val) != len(set(args.val)):
            raise SystemExit(f"--val names not found among {[c.name for c in clips]}")
    else:
        if len(clips) < 2:
            raise SystemExit("Need at least 2 clips: whole clips go to train or val. Record another, or pass --val.")
        shuffled = sorted(clips)
        random.Random(args.seed).shuffle(shuffled)
        val = shuffled[: max(1, math.ceil(len(clips) * args.val_fraction))]
    split = {c: ("val" if c in val else "train") for c in clips} | {c: "train" for c in args.train_only}

    out = Path("datasets/processed") / args.name
    eval_out = Path("datasets/processed/eval") / f"{args.name}_val"
    for target in (out, eval_out):
        if target.exists():
            shutil.rmtree(target)
    eval_labels = {}
    stats = {s: Counter() for s in ("train", "val")}
    for folder, subset in sorted(split.items()):
        for image, boxes in read_clip(folder):
            name = f"{folder.name}__{image.name}"
            (out / "images" / subset).mkdir(parents=True, exist_ok=True)
            (out / "labels" / subset).mkdir(parents=True, exist_ok=True)
            (out / "images" / subset / name).symlink_to(image.resolve())
            (out / "labels" / subset / Path(name).with_suffix(".txt")).write_text(
                "".join(f"{k} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for k, x, y, w, h in boxes))
            s = stats[subset]
            s["images"] += 1
            s["empty images"] += not boxes
            width, height = Image.open(image).size
            for k, x, y, w, h in boxes:
                s[NAMES[k]] += 1
                s[f"drones < {SMALL_PX} px"] += k == 0 and w * width < SMALL_PX
            if subset == "val":
                (eval_out / "images").mkdir(parents=True, exist_ok=True)
                (eval_out / "images" / name).symlink_to(image.resolve())
                eval_labels[name] = {
                    "boxes": [[(x - w / 2) * width, (y - h / 2) * height, w * width, h * height]
                              for k, x, y, w, h in boxes if k == 0],
                    "size": [width, height],
                }
        stats[subset]["clips"] += 1

    (out / "data.yaml").write_text(yaml.safe_dump(
        {"path": str(out), "train": "images/train", "val": "images/val", "names": dict(enumerate(NAMES))},
        sort_keys=False))
    if eval_labels:
        (eval_out / "labels.json").write_text(json.dumps(eval_labels))
    for subset, s in stats.items():
        print(f"{subset}: " + ", ".join(f"{k} {v}" for k, v in s.items()))
    print(f"val clips: {sorted(c.name for c in val)}")
    print(f"wrote {out}/data.yaml and {eval_out}/labels.json")


if __name__ == "__main__":
    main()
