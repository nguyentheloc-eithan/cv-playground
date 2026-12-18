#!/usr/bin/env bash
# Builds the app signed with your Apple ID and installs it on your iPhone. DEPLOY.md, step 4.
#   scripts/install_on_iphone.sh           first paired iPhone
#   scripts/install_on_iphone.sh <UDID>    a given one (xcrun devicectl list devices)
set -euo pipefail

ios="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ios"

if [[ ! -f Config/Signing.local.xcconfig ]]; then
  echo "Config/Signing.local.xcconfig is missing: copy Config/Signing.example.xcconfig and fill it in (DEPLOY.md, step 3)." >&2
  exit 1
fi
for name in Drone Everyday; do
  if [[ ! -d "UAVDefenseMobile/Models/$name.mlpackage" ]]; then
    echo "UAVDefenseMobile/Models/$name.mlpackage is missing: run scripts/copy_models.sh (DEPLOY.md, step 2)." >&2
    exit 1
  fi
done

device="${1:-}"
if [[ -z "$device" ]]; then
  list="$(mktemp)"
  trap 'rm -f "$list"' EXIT
  xcrun devicectl list devices --json-output "$list" >/dev/null
  device="$(python3 -I - "$list" <<'PY'
import json, sys
found = []
for d in json.load(open(sys.argv[1]))["result"]["devices"]:
    p = d.get("properties") or {}
    hardware = p.get("hardware") or d.get("hardwareProperties") or {}
    connection = p.get("connection") or d.get("connectionProperties") or {}
    if hardware.get("osPlatform", hardware.get("platform")) != "iOS":
        continue
    if hardware.get("fidelity", hardware.get("reality")) == "simulated":
        continue
    if connection.get("pairingState") != "paired":
        continue
    found.append((connection.get("state") == "connected" or connection.get("tunnelState") == "connected", hardware.get("udid", "")))
found.sort(reverse=True)
print(found[0][1] if found else "")
PY
)"
fi
if [[ -z "$device" ]]; then
  echo "No paired iPhone found. Connect it by cable, unlock it and tap Trust (DEPLOY.md, step 4)." >&2
  exit 1
fi
echo "iPhone: $device"

xcodebuild build \
  -project UAVDefenseMobile.xcodeproj -scheme UAVDefenseMobile -configuration Debug \
  -destination "id=$device" -derivedDataPath build/DerivedData \
  -allowProvisioningUpdates -allowProvisioningDeviceRegistration -quiet

app=build/DerivedData/Build/Products/Debug-iphoneos/UAVDefenseMobile.app
bundle_id="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")"
xcrun devicectl device install app --device "$device" "$app"
if ! xcrun devicectl device process launch --device "$device" "$bundle_id"; then
  echo "Installed, but iOS did not open it. On the iPhone: Settings > General > VPN & Device Management," >&2
  echo "tap your Apple ID under Developer App, then Trust. Then open UAV Defense (DEPLOY.md, step 5)." >&2
fi
