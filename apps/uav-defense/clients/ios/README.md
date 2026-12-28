# UAV Defense Mobile (iPhone app)

Point the iPhone camera around: it boxes everyday objects (cup, laptop, bottle, person, phone and more: 80 kinds
with the Accurate setting, 365 with Wide) and raises a red alarm when it sees a drone. Everything runs on the phone,
so no server or network is needed and video never leaves the phone.

**Install it on your iPhone:** [DEPLOY.md](DEPLOY.md), step by step.

## How it works
```text
back camera 1920×1080, portrait, BGRA
  └─ each frame (late frames are dropped) ─┬─ Drone model     YOLO26s, 1280 px → drone / bird / airplane / helicopter
                                            └─ Objects model   YOLO26s, 640 px  → Accurate: 80 COCO classes
                                                                                  or Wide: 365 Objects365 classes
       merge: a drone box the everyday model sees more surely as a ground thing (keyboard, phone,
              person...) is dropped; an everyday box on top of a drone box is hidden (e.g. COCO "kite")
       confidence filter (slider, 40% by default)
       alert monitor (Alert/AlertMonitor.swift), steady frames only (gyroscope):
              drone held ½ s in at least half the frames of the last second → ALERT (siren)
              Acknowledge → silent, clears 3 s after the last sighting
              no Acknowledge, drone gone 5 s → silent "Drone out of view" banner until Dismiss
              leaving the app (Home Screen, app switcher, lock) stops everything; it starts fresh on return
```
Each frame is letterboxed into a grey-padded square, the same way Ultralytics trains and scores the models, so the
app sees what `cores/object-detection/evaluation/evaluate.py` measured. Results:
`cores/object-detection/models/benchmarks/README.md`.

| Box colour | Meaning |
|---|---|
| Red, "DRONE nn%" | Drone. Counts towards the alarm. |
| Orange | Bird, airplane or helicopter. Never alarms. |
| Cyan | Everyday object. |

While the alarm is raised: pulsing red border, red banner, siren (plays in Silent mode too) and a vibration every
second. Bird, airplane and helicopter never raise it.

## Folders
| Path | What |
|---|---|
| `UAVDefenseMobile/App/` | App entry and `ScanModel` (state: models, camera, detections, alert, settings) |
| `UAVDefenseMobile/Camera/` | `CameraSource` (AVFoundation), `StillImageSource` (debug builds: an image file as the camera) |
| `UAVDefenseMobile/Detection/` | `YOLODetector` (one Core ML model), `DetectionPipeline` (drone + objects model, merge), `ObjectModel` (Accurate or Wide), `Letterbox` |
| `UAVDefenseMobile/Alert/` | `AlertMonitor` (the state machine), `AlarmPlayer` (siren, vibration) |
| `UAVDefenseMobile/UI/` | The screen: preview, boxes, banner, controls, settings |
| `UAVDefenseMobile/Models/` | `Drone.mlpackage`, `Everyday.mlpackage` (Accurate), `Wide.mlpackage`, copied in by `scripts/copy_models.sh` (not in Git) |
| `UAVDefenseMobileTests/` | Alert rules, geometry, output decoding, and the real models on still images |
| `Config/` | `App.xcconfig`; your `Signing.local.xcconfig` (not in Git) |
| `scripts/` | `copy_models.sh`, `test.sh`, `install_on_iphone.sh` |

Xcode picks up new files in `UAVDefenseMobile/` and `UAVDefenseMobileTests/` by itself (folder-synced groups), so
adding a file never needs a project edit.

## Develop
```bash
cd apps/uav-defense/clients/ios
scripts/copy_models.sh          # after each model export (DEPLOY.md, step 2)
scripts/test.sh                 # 29 tests in the Simulator, then an unsigned compile for iPhone
open UAVDefenseMobile.xcodeproj
```
The Simulator has no camera. A debug build can be fed an image instead, to see boxes and the alert on a Mac:
```bash
xcrun simctl launch booted <bundle id> -UAVDStillImage /absolute/path/to/frame.jpg
```
A folder of `.jpg` frames instead of one image is played at 10 frames a second.

Needs Xcode 16 or newer (built with 27.3) and iOS 17 or newer on the phone. Swift 6 language mode, no packages.

## Limits
- Drones under about 20 pixels across are mostly missed. Use 2× zoom or move closer.
- The models make mistakes in scenes unlike their training data. To teach them yours:
  `cores/object-detection/TRAINING.md`.
- Portrait only.
- The models are AGPL-3.0 (Ultralytics and the drone model's author). Fine for this research app; a closed-source
  release would need an Ultralytics licence or our own model.
