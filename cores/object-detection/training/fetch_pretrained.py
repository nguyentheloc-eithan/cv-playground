"""Download the pinned pretrained model into models/checkpoints/ and check its SHA-256.

    python training/fetch_pretrained.py [--config configs/pretrained.yaml]
    python training/fetch_pretrained.py --config configs/pretrained_everyday.yaml   # COCO model for the iPhone app
"""
import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

import yaml


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the pinned pretrained detector.")
    parser.add_argument("--config", type=Path, default=Path("configs/pretrained.yaml"))
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text())
    target = Path("models/checkpoints") / cfg["file"]
    if target.exists() and sha256(target) == cfg["sha256"]:
        print(f"{target} already present")
        return

    # A config gives either a Hugging Face repo and revision, or a direct release URL.
    url = cfg.get("url") or f"https://huggingface.co/{cfg['repo']}/resolve/{cfg['revision']}/{cfg['file']}"
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    print(f"downloading {url}")
    urllib.request.urlretrieve(url, partial)
    if sha256(partial) != cfg["sha256"]:
        partial.unlink()
        sys.exit(f"SHA-256 mismatch for {cfg['file']}: not saved")
    partial.rename(target)
    print(target)


if __name__ == "__main__":
    main()
