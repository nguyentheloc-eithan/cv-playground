#!/usr/bin/env bash
# Builds the app, runs its tests in the iOS Simulator, and checks that it compiles for a real iPhone.
# The model tests run only when the models were copied in (scripts/copy_models.sh) and the test
# images are found; otherwise they are skipped. Override the images with UAVD_TEST_OBJECTS_IMAGE and
# UAVD_TEST_DRONE_IMAGE.
set -euo pipefail

ios="$(cd "$(dirname "$0")/.." && pwd)"
repo="$(cd "$ios/../../../.." && pwd)"
cd "$ios"
derived="$ios/build/DerivedData"

simulator="$(xcrun simctl list devices available -j | python3 -I -c '
import json, sys
best = None
for runtime, devices in json.load(sys.stdin)["devices"].items():
    if ".iOS-" not in runtime:
        continue
    version = tuple(int(p) for p in runtime.split(".iOS-")[1].split("-")[:2] if p.isdigit())
    for device in devices:
        if device.get("isAvailable") and device["name"].startswith("iPhone"):
            if best is None or version > best[0]:
                best = (version, device["udid"], device["name"])
print(f"{best[1]} {best[2]}" if best else "")
')"
if [[ -z "$simulator" ]]; then
  echo "No iPhone simulator found. Install one in Xcode > Settings > Components." >&2
  exit 1
fi
echo "Simulator: ${simulator#* }"

objects_image="${UAVD_TEST_OBJECTS_IMAGE:-$(ls "$repo"/cores/object-detection/.venv/lib/python*/site-packages/ultralytics/assets/bus.jpg 2>/dev/null | head -1 || true)}"
drone_image="${UAVD_TEST_DRONE_IMAGE:-$repo/cores/object-detection/datasets/processed/eval/antiuav_rgbt_test/images/20190925_111757_1_4_0350.jpg}"
[[ -f "$drone_image" ]] || drone_image=""

# TEST_RUNNER_ variables reach the test process without the prefix.
TEST_RUNNER_UAVD_TEST_OBJECTS_IMAGE="$objects_image" \
TEST_RUNNER_UAVD_TEST_DRONE_IMAGE="$drone_image" \
xcodebuild test \
  -project UAVDefenseMobile.xcodeproj -scheme UAVDefenseMobile \
  -destination "id=${simulator%% *}" -derivedDataPath "$derived" -quiet

echo "Compiling for iPhone (unsigned)..."
xcodebuild build \
  -project UAVDefenseMobile.xcodeproj -scheme UAVDefenseMobile -configuration Release \
  -destination "generic/platform=iOS" -derivedDataPath "$derived" \
  CODE_SIGNING_ALLOWED=NO -quiet
echo "OK"
