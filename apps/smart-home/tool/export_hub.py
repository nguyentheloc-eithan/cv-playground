"""Writes assets/hub/hub.json from Device Hub: what the platform supports, and the real assessment of its sample documents.

Run it again after a change in apps/device-hub/config/platform.yaml:
    ../device-hub/.venv/bin/python tool/export_hub.py
Needs ../device-hub/setup.sh to have run once, and Node.js for the English text.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import requests
import yaml

APP = Path(__file__).resolve().parent.parent
HUB, CORE = APP.parent / "device-hub", APP.parent.parent / "cores" / "document-analysis"
URL = "http://127.0.0.1:8409"
SAMPLES = ("gate-lock-openapi.yaml", "pan-tilt-icd.md", "air-sensor-brochure.txt")
sys.path.insert(0, str(HUB))
from device_hub import planner  # noqa: E402

# Runs Device Hub's own English dictionary (web/en.js) over every text.
TRANSLATE = """
const fs = require('fs'), vm = require('vm');
const box = { URLSearchParams, location: { search: '' }, localStorage: { getItem: () => null } };
vm.createContext(box); vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), box);
const walk = v => typeof v === 'string' ? box.tr(v) : Array.isArray(v) ? v.map(walk) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x)])) : v;
process.stdout.write(JSON.stringify(walk(JSON.parse(fs.readFileSync(0, 'utf8')))));
"""


def analyse(name):
    file = HUB / "samples" / name
    r = requests.post(f"{URL}/v1/analyze", files=[("document", (name, file.read_bytes()))], timeout=120)
    r.raise_for_status()
    return r.json()


def main():
    platform = yaml.safe_load((HUB / "config" / "platform.yaml").read_text())
    core = subprocess.Popen([CORE / ".venv/bin/python", "-m", "doc_ai.service", "--port", "8409"], cwd=CORE, stdout=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                requests.get(f"{URL}/healthz", timeout=1)
                break
            except requests.RequestException:
                time.sleep(0.5)
        results = [(n, planner.assess(analyse(n), platform)) for n in SAMPLES]
    finally:
        core.terminate()
    keep = ("name", "score", "level", "verdict", "limit", "kind", "kind_title", "protocol", "protocol_title", "document_score", "platform_score")
    vi = {
        "protocols": [{"id": k, "title": v["title"], "support": v["support"], "need": v.get("need")} for k, v in platform["protocols"].items()],
        "kinds": [{"id": k, "title": v["title"], "moves": bool(v.get("moves")), "capabilities": [c["name"] for c in v["capabilities"]]} for k, v in platform["kinds"].items()],
        "scenes": [{"title": s["title"], "note": s.get("note"), "when": s["when"], "then": s["then"]} for s in platform["scenes"]],
        "samples": [{"file": n, **{k: r[k] for k in keep}, "next": [{k: s[k] for k in ("title", "ask", "gain", "score")} for s in r["next"]],
                     "capabilities": [{"name": c["name"], "required": c["required"], "found": bool(c["found"]), "sure": c["sure"]} for c in r["capabilities"]]} for n, r in results],
    }
    en = json.loads(subprocess.run(["node", "-e", TRANSLATE, HUB / "device_hub/web/en.js"], input=json.dumps(vi), capture_output=True, text=True, check=True).stdout)
    out = APP / "assets/hub/hub.json"
    out.write_text(json.dumps({"vi": vi, "en": en}, ensure_ascii=False, indent=1) + "\n")
    print(f"{out.name}: {len(vi['protocols'])} protocols, {len(vi['kinds'])} kinds, scores {[r['score'] for _, r in results]}")


if __name__ == "__main__":
    main()
