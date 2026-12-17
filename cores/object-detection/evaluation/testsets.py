"""Build the evaluation sets used to choose a model (models/benchmarks/README.md).

    python evaluation/testsets.py antiuav   # Anti-UAV-RGBT test videos, ground-to-air, mostly medium/large drones
    python evaluation/testsets.py panouav   # PanoUAV-AntiUAV-V1 hand-labelled frames, small drones, panoramic

Each set is written to datasets/processed/eval/<name>/ as images/ plus labels.json:
{"<image>": {"boxes": [[x, y, w, h], ...], "size": [width, height]}}. Images stay out of Git.
"""
import argparse
import io
import json
import urllib.request
import zipfile
from pathlib import Path

HF = "https://huggingface.co"
OUT = Path("datasets/processed/eval")


def api_tree(repo: str, path: str) -> list[dict]:
    with urllib.request.urlopen(f"{HF}/api/datasets/{repo}/tree/main/{path}") as r:
        return json.load(r)


def download(url: str, target: Path) -> None:
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    urllib.request.urlretrieve(url, partial)
    partial.rename(target)


def build_antiuav(sequences: int, per_seq: int, empty_per_seq: int) -> None:
    import cv2

    repo = "CornBac0n/Anti-UAV-RGBT"
    raw, out = Path("datasets/raw/anti-uav-rgbt-test"), OUT / "antiuav_rgbt_test"
    seqs = [e["path"] for e in api_tree(repo, "test") if e["type"] == "directory"]
    seqs = seqs[:: max(1, len(seqs) // sequences)][:sequences]
    (out / "images").mkdir(parents=True, exist_ok=True)
    labels = {}
    for seq in seqs:
        name = Path(seq).name
        for f in ("visible.json", "visible.mp4"):
            download(f"{HF}/datasets/{repo}/resolve/main/{seq}/{f}", raw / name / f)
        gt = json.loads((raw / name / "visible.json").read_text())
        exist, rects = gt["exist"], gt["gt_rect"]
        pos = [i for i, e in enumerate(exist) if e and rects[i] and rects[i][2] > 1 and rects[i][3] > 1]
        neg = [i for i, e in enumerate(exist) if not e]
        pick = set(pos[:: max(1, len(pos) // per_seq)][:per_seq])
        pick |= set(neg[:: max(1, len(neg) // empty_per_seq)][:empty_per_seq])
        cap = cv2.VideoCapture(str(raw / name / "visible.mp4"))
        index = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if index in pick:
                image = f"{name}_{index:04d}.jpg"
                cv2.imwrite(str(out / "images" / image), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                boxes = [rects[index]] if exist[index] and rects[index] else []
                labels[image] = {"boxes": boxes, "size": [frame.shape[1], frame.shape[0]]}
            index += 1
        print(name, flush=True)
    (out / "labels.json").write_text(json.dumps(labels))
    print(f"{out}: {len(labels)} images")


class RemoteFile(io.RawIOBase):
    """Seekable file over HTTP range requests, so zipfile reads only the members it needs."""

    def __init__(self, url: str):
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD")) as r:
            self.url, self.size = r.geturl(), int(r.headers["Content-Length"])
        self.pos = 0

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def readinto(self, buffer) -> int:
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(buffer), self.size) - 1
        request = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(request) as r:
            data = r.read()
        buffer[: len(data)] = data
        self.pos += len(data)
        return len(data)


def build_panouav(sequences: int, per_seq: int) -> None:
    # Hand-labelled anchors are frames 1, 51, 101, ...; the frames between them were labelled by a tracker.
    repo = "kkk2026/PanoUAV-AntiUAV-V1"
    out = OUT / "panouav_anchors"
    with urllib.request.urlopen(f"{HF}/datasets/{repo}/resolve/main/manifest.json") as r:
        archives = [a for a in json.load(r)["archives"] if a["frames"] >= 200]
    (out / "images").mkdir(parents=True, exist_ok=True)
    labels = {}
    for a in archives[:: max(1, len(archives) // sequences)][:sequences]:
        archive = zipfile.ZipFile(io.BufferedReader(RemoteFile(f"{HF}/datasets/{repo}/resolve/main/{a['archive']}"), 1 << 16))
        members = set(archive.namelist())
        anchors = list(range(a["first_frame"], a["last_frame"] + 1, 50))
        for frame in anchors[:: max(1, len(anchors) // per_seq)][:per_seq]:
            stem = f"{a['sequence']}/frame_{frame:06d}"
            if f"{stem}.json" not in members or f"{stem}.jpg" not in members:
                continue
            ann = json.loads(archive.read(f"{stem}.json"))
            boxes = []
            for shape in ann.get("shapes", []):
                xs, ys = [p[0] for p in shape["points"]], [p[1] for p in shape["points"]]
                boxes.append([min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)])
            image = f"{a['sequence']}_{frame:06d}.jpg"
            (out / "images" / image).write_bytes(archive.read(f"{stem}.jpg"))
            labels[image] = {"boxes": boxes, "size": [ann.get("imageWidth"), ann.get("imageHeight")]}
        print(a["sequence"], flush=True)
    (out / "labels.json").write_text(json.dumps(labels))
    print(f"{out}: {len(labels)} images")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an evaluation set under datasets/processed/eval/.")
    parser.add_argument("set", choices=["antiuav", "panouav"])
    parser.add_argument("--sequences", type=int, default=None, help="sequences to sample (23 / 20)")
    parser.add_argument("--per-seq", type=int, default=None, help="frames per sequence (20 / 6)")
    args = parser.parse_args()
    if args.set == "antiuav":
        build_antiuav(args.sequences or 23, args.per_seq or 20, empty_per_seq=6)
    else:
        build_panouav(args.sequences or 20, args.per_seq or 6)


if __name__ == "__main__":
    main()
