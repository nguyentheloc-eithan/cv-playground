"""Collect the docs site into a new folder: python3 docs/build_site.py _site

Only the viewer (docs/index.html) and the pages in its menu (docs/nav.json) are copied, with their pictures,
and only files tracked by Git. Links to anything else in the repo go to GitHub.
Text between <!-- private --> and <!-- /private --> is left out. Standard library only.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VIEWER = ["docs/index.html", "docs/app.js", "docs/style.css", "docs/nav.json"]
PICTURES = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif")
SOURCE = f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'nguyentheloc-eithan/cv-playground')}/blob/main/"
HOME = """<!doctype html><meta charset="utf-8"><title>CV Playground docs</title>
<meta http-equiv="refresh" content="0; url=docs/"><a href="docs/">CV Playground docs</a>
"""


def public(page):
    text = re.sub(r"<!-- private -->.*?<!-- /private -->\n?", "", (REPO / page).read_text(encoding="utf-8"), flags=re.S)
    if "<!-- private -->" in text:
        sys.exit(f"{page}: private page in the menu, or <!-- /private --> is missing")
    return text


def main(out):
    out.mkdir(parents=True)                     # fails when it exists, so nothing is overwritten
    tracked = set(subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split("\0"))
    site = json.loads((REPO / "docs/nav.json").read_text(encoding="utf-8"))
    pages = {os.path.normpath(f"docs/{path}") for s in site["spaces"] for g in s["groups"] for path in g["pages"].values()}
    missing = sorted((pages | set(VIEWER)) - tracked)
    if missing:
        sys.exit("Not in Git, so not published: " + ", ".join(missing))
    pictures = set()

    def copy(name, text=None):
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        if text is None:
            shutil.copyfile(REPO / name, out / name)
        else:
            (out / name).write_text(text, encoding="utf-8")

    for page in pages:
        def link(match, page=page):
            path, _, heading = match[2].partition("#")
            if not path or re.match(r"[a-z]+:", path):
                return match[0]
            target = os.path.normpath(os.path.join(os.path.dirname(page), path))
            if target in pages:
                return match[0]
            if target in tracked and target.lower().endswith(PICTURES):
                pictures.add(target)
                return match[0]
            return f"{match[1]}{SOURCE}{target}{'#' + heading if heading else ''}"
        copy(page, re.sub(r"(\]\(|src=\")([^)\s\"]+)", link, public(page)))
    for name in [*VIEWER, *pictures]:
        copy(name)
    (out / "index.html").write_text(HOME, encoding="utf-8")
    print(f"Site: {len(pages)} pages, {len(pictures)} pictures")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: build_site.py FOLDER")
    main(Path(sys.argv[1]))
