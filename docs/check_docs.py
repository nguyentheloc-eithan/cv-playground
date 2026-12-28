"""Check the docs site: python3 docs/check_docs.py

Fails when nav.json lists a missing file, a file under docs/content is not in the menu, or a listed page
has a broken relative link. A page that starts with <!-- private --> must stay out of the menu. Standard library only.
"""
import json
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent


def main():
    site = json.loads((DOCS / "nav.json").read_text(encoding="utf-8"))
    problems, listed, ids = [], set(), set()
    for space in site["spaces"]:
        if space["id"] in ids:
            problems.append(f"nav.json: space id used twice: {space['id']}")
        ids.add(space["id"])
        for group in space["groups"]:
            for title, path in group["pages"].items():
                file = (DOCS / path).resolve()
                if file in listed:
                    problems.append(f"nav.json: listed twice: {path}")
                listed.add(file)
                if not file.is_file():
                    problems.append(f"nav.json: missing file for '{title}': {path}")

    for file in sorted((DOCS / "content").rglob("*.md")):
        private = file.read_text(encoding="utf-8").startswith("<!-- private -->")
        if private and file.resolve() in listed:
            problems.append(f"private page in nav.json: {file.relative_to(DOCS)}")
        elif not private and file.resolve() not in listed:
            problems.append(f"not in nav.json: {file.relative_to(DOCS)}")

    for file in sorted(f for f in listed if f.is_file()):
        text = re.sub(r"```.*?```|`[^`\n]*`", "", file.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)", text):
            path = target.split("#")[0]
            if path and not re.match(r"[a-z]+:", path) and not (file.parent / path).exists():
                problems.append(f"broken link in {file.relative_to(DOCS.parent)}: {target}")

    print("\n".join(problems) or f"OK: {len(site['spaces'])} spaces, {len(listed)} pages")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
