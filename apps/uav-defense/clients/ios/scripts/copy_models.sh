#!/usr/bin/env bash
# Copies the Core ML models built in cores/object-detection into the app (UAVDefenseMobile/Models/).
# Run after training/export_coreml.py, then build the app again.
set -euo pipefail

ios="$(cd "$(dirname "$0")/.." && pwd)"
repo="$(cd "$ios/../../../.." && pwd)"
source_dir="$repo/cores/object-detection/models/exports/coreml"
target_dir="$ios/UAVDefenseMobile/Models"

for name in Drone Everyday Wide; do
  if [[ ! -d "$source_dir/$name.mlpackage" ]]; then
    echo "Missing $source_dir/$name.mlpackage" >&2
    echo "Build the models first (DEPLOY.md, step 2):" >&2
    echo "  cd cores/object-detection && .venv/bin/python training/export_coreml.py" >&2
    exit 1
  fi
done

mkdir -p "$target_dir"
for name in Drone Everyday Wide; do
  rm -rf "$target_dir/$name.mlpackage"
  cp -R "$source_dir/$name.mlpackage" "$target_dir/"
  echo "copied $name.mlpackage ($(du -sh "$target_dir/$name.mlpackage" | cut -f1))"
done
