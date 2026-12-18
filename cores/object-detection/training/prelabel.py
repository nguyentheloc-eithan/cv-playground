"""Turn your own videos (or photos) into frames with draft boxes from the current drone model, ready to correct.

    python training/prelabel.py ~/Movies/field-test-1.mov ~/Movies/field-test-2.mov
    python training/prelabel.py clip.mov --fps 4 --keep hits     # only frames where the model saw something

Each video becomes one folder, datasets/raw/own/<clip>/:
    images/train/<clip>_000120.jpg       the frames (from --fps frames per second)
    prelabels.zip                        draft boxes in "Ultralytics YOLO Detection 1.0" format, for CVAT
Draft boxes are the model's guesses, not labels: correct them in CVAT, then export the result into
<clip>/labels/ (TRAINING.md, step 3). build_dataset.py reads only labels/, so unchecked drafts never reach training.
A folder of photos is treated as one clip. The class order matches the drone model: drone, bird, airplane, helicopter.
"""
import argparse
import io
import re
import zipfile
from pathlib import Path

import cv2

VIDEO = {".mov", ".mp4", ".m4v", ".avi", ".mkv"}
PHOTO = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def clip_name(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", path.stem).strip("-") or "clip"


def frames(source: Path, fps: float):
    """Yields (frame name suffix, BGR image)."""
    if source.is_dir():
        for photo in sorted(p for p in source.iterdir() if p.suffix.lower() in PHOTO):
            image = cv2.imread(str(photo))
            if image is not None:
                yield clip_name(photo), image
        return
    video = cv2.VideoCapture(str(source))
    if not video.isOpened():
        raise SystemExit(f"cannot open {source}")
    rate = video.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(rate / fps))
    index = 0
    while True:
        ok, image = video.read()
        if not ok:
            break
        if index % step == 0:
            yield f"{index:06d}", image
        index += 1
    video.release()


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract frames and draft boxes for labelling.")
    parser.add_argument("sources", nargs="+", type=Path, help="videos, or folders of photos")
    parser.add_argument("--out", type=Path, default=Path("datasets/raw/own"))
    parser.add_argument("--fps", type=float, default=2.0, help="frames kept per second of video")
    parser.add_argument("--keep", choices=("all", "hits"), default="all",
                        help="all frames, or only frames where the model drew a box")
    parser.add_argument("--conf", type=float, default=0.25, help="lowest score drawn as a draft box")
    parser.add_argument("--model", default="models/checkpoints/yolo26s-drone-1280.pt")
    parser.add_argument("--imgsz", type=int, default=1280)
    parser.add_argument("--device", default="mps", help="mps (Apple), cpu, or 0 (NVIDIA)")
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.model)
    names = model.names
    for source in args.sources:
        clip = clip_name(source)
        folder = args.out / clip
        images = folder / "images" / "train"
        if folder.exists() and any(folder.iterdir()):
            raise SystemExit(f"{folder} already exists: move it away or pick another --out")
        images.mkdir(parents=True)
        drafts: dict[str, str] = {}
        kept = boxes = 0
        for suffix, image in frames(source, args.fps):
            result = model.predict(image, imgsz=args.imgsz, conf=args.conf, device=args.device, verbose=False)[0]
            lines = [f"{int(k)} {x:.6f} {y:.6f} {w:.6f} {h:.6f}"
                     for (x, y, w, h), k in zip(result.boxes.xywhn.tolist(), result.boxes.cls.tolist())]
            if args.keep == "hits" and not lines:
                continue
            name = f"{clip}_{suffix}"
            cv2.imwrite(str(images / f"{name}.jpg"), image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            drafts[name] = "\n".join(lines) + ("\n" if lines else "")
            kept += 1
            boxes += len(lines)
        yaml = "path: .\ntrain: images/train\nnames:\n" + "".join(f"  {i}: {n}\n" for i, n in sorted(names.items()))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("data.yaml", yaml)
            for name, text in drafts.items():
                archive.writestr(f"labels/train/{name}.txt", text)
        (folder / "prelabels.zip").write_bytes(buffer.getvalue())
        print(f"{folder}: {kept} frames, {boxes} draft boxes")


if __name__ == "__main__":
    main()
