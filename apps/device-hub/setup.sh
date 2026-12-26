#!/bin/bash
# Install Device Hub and the document analysis core on this computer. Safe to run again.
#   ./setup.sh          the app and the word rules
#   ./setup.sh --model  also the optional language model that reads unusual tables (about 6 GB)
set -eu
APP="$(cd "$(dirname "$0")" && pwd)"
CORE="$APP/../../cores/document-analysis"
PY=""
for p in python3.14 python3.13 python3.12; do command -v $p >/dev/null && { PY=$p; break; }; done
[ -n "$PY" ] || { echo "Python 3.12 or newer is needed (brew install python@3.14)."; exit 1; }
for folder in "$APP" "$CORE"; do
  echo "== $(basename "$folder")"
  cd "$folder"; [ -d .venv ] || $PY -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
done
command -v tesseract >/dev/null || echo "Note: scanned pages need Tesseract (brew install tesseract). Everything else works without it."
[ "${1:-}" = "--model" ] && "$CORE/get_model.sh"
echo "Done. Next: ./run.sh"
