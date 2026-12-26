"""Downloads the public test documents into evaluation/documents. They belong to their makers, so they are not in this repository.

    .venv/bin/python -m evaluation.fetch

A page on the web can change after its answers were written: evaluate.py then finds less. The hashes tell when that happened.
"""
import hashlib
import shutil
from pathlib import Path

import pymupdf
import requests
import yaml

HERE = Path(__file__).parent
SAMPLES = HERE.parents[2] / "apps" / "device-hub" / "samples"


def main():
    folder = HERE / "documents"
    folder.mkdir(exist_ok=True)
    for name, item in yaml.safe_load((HERE / "sources.yaml").read_text()).items():
        path = folder / name
        if path.exists():
            data = path.read_bytes()
        elif "sample" in item:
            shutil.copy(SAMPLES / item["sample"], path)
            continue
        elif "scan_of" in item:                                            # every page as a picture, like a scanned paper
            pages, out = pymupdf.open(folder / item["scan_of"]), pymupdf.open()
            for page in pages:
                new = out.new_page(width=page.rect.width, height=page.rect.height)
                new.insert_image(new.rect, stream=page.get_pixmap(dpi=150).tobytes("png"))
            out.save(path, deflate=True)
            continue
        else:
            r = requests.get(item["url"], timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            if not r.ok:
                print(f"{name}: {r.status_code} from {item['url']}")
                continue
            data = r.content
            path.write_bytes(data)
        if item.get("sha256") and hashlib.sha256(data).hexdigest() != item["sha256"]:
            print(f"{name}: changed since the answers were written")
    print(f"{len(list(folder.iterdir()))} documents in {folder}")


if __name__ == "__main__":
    main()
