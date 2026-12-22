#!/bin/bash
# Install everything Pond Guard needs on this computer. Safe to run again.
set -eu
APP="$(cd "$(dirname "$0")" && pwd)"
CORES="$APP/../../cores"
PY=""
for p in python3.14 python3.13 python3.12 python3.11 python3.10; do command -v $p >/dev/null && { PY=$p; break; }; done
[ -n "$PY" ] || { echo "Python 3.10 or newer is needed (brew install python@3.14)."; exit 1; }

echo "== Backend"
cd "$APP"; [ -d .venv ] || $PY -m venv .venv
.venv/bin/pip install -q -r requirements.txt

echo "== Pose engine"
cd "$CORES/pose-estimation"; [ -d .venv ] || $PY -m venv .venv
.venv/bin/pip install -q -r requirements.txt

echo "== Object engine"
cd "$CORES/object-detection"
if [ ! -x build/release/uavsd_detection_service ]; then cmake --preset release; cmake --build --preset release -j; fi
if [ ! -f models/exports/yolo26s-coco-640.onnx ]; then
  [ -d .venv ] || $PY -m venv .venv
  .venv/bin/pip install -q -r training/requirements.txt
  [ -f models/checkpoints/yolo26s.pt ] || .venv/bin/python training/fetch_pretrained.py --config configs/pretrained_everyday.yaml
  .venv/bin/python training/export_onnx.py --config configs/export_everyday.yaml
fi
echo "Done. Next: ./run.sh --demo, or edit config.json and ./run.sh check"
