# Core: object detection (drone AI)

Owner: drone AI team (see `docs/OWNERSHIP.md` at the repo root). One job: image in, detections out.
It runs as **its own service on port 8300** (`configs/engine.yaml`). Apps send frames over HTTP and never load the model.
The one exception is the iPhone app (`apps/uav-defense/clients/ios`), which runs a Core ML export of the same model on
the phone; this folder builds that export (see [Core ML export](#core-ml-export-for-the-iphone-app)).
It never includes anything from `apps/`.

| Folder | What | Owner |
|---|---|---|
| `datasets/` | Sources, label guide, splits (images stay out of Git) | Data / labeling |
| `training/` | Training, ONNX export, pretrained model download | Model engineer |
| `evaluation/` | Evaluation sets and scoring | Model engineer |
| `models/benchmarks/` | Recorded results and the model choice | Model engineer and a reviewer |
| `include/`, `src/` | C++ runtime engines | Inference engineer |
| `configs/` | Engine, training and export settings | Model engineer |

## Model
The service runs the pretrained drone detector `yolo26s-drone-1280` (classes `drone`, `bird`, `airplane`,
`helicopter`) until our own model passes the release checklist. Why this one, and how it scored against the other
candidates: [models/benchmarks/README.md](models/benchmarks/README.md). Weights are not in Git; get them once:
```bash
cd cores/object-detection
python3 -m venv .venv && .venv/bin/pip install -r training/requirements.txt          # Python 3.10 or newer
.venv/bin/python training/fetch_pretrained.py                                     # pinned download, SHA-256 checked
.venv/bin/python training/export_onnx.py --config configs/export_pretrained.yaml  # models/exports/yolo26s-drone-1280.onnx
```

## Run the service
```bash
cd cores/object-detection
cmake --preset release && cmake --build --preset release -j
ctest --test-dir build/release
./build/release/uavsd_detection_service --device coreml   # http://127.0.0.1:8300
```
`--device` picks where the model runs: `cpu` (default in `configs/engine.yaml`), `coreml` (Apple GPU and Neural
Engine, about 7 times faster than `cpu` on an M5) or `cuda:N`. Needs CMake, OpenCV, ONNX Runtime and yaml-cpp.
HTTP and JSON libraries are downloaded by CMake.

## HTTP contract
| Call | Body | Answer |
|---|---|---|
| `GET /healthz` | | `status`, `engine`, `model`, `version` |
| `POST /v1/detect?frame_index=N&timestamp=T` | image (JPEG or PNG) | `detections`: `class_id`, `class_name`, `confidence`, `bbox` [x, y, w, h] in pixels, `frame_index`, `timestamp` |

C++ apps link `uavsd::detection_client` and use `RemoteDetectionEngine` (`include/uavsd/client/`), which builds
without ONNX Runtime. Other languages call the HTTP API. Changing the contract, the class list or the box format
needs the app team's review.

Each frame is sent as JPEG, which adds encoding and transfer time. The app prints `avg_detect_ms` including it;
check it against the latency budget on the target hardware.

## Train and export (Python, inside this folder)
```bash
pip install -r training/requirements.txt
python training/train.py
python training/export_onnx.py
```

## Core ML export for the iPhone app
```bash
cd cores/object-detection
.venv/bin/pip install -r training/requirements-coreml.txt                         # macOS only
.venv/bin/python training/fetch_pretrained.py                                     # drone model
.venv/bin/python training/fetch_pretrained.py --config configs/pretrained_everyday.yaml   # YOLO26n COCO, everyday objects
.venv/bin/python training/export_coreml.py                                        # models/exports/coreml/{Drone,Everyday}.mlpackage
```
Settings (input size, INT8 or FP16) are in `configs/export_coreml.yaml`. The export scores the same AP50 as the
PyTorch weights: [models/benchmarks/README.md](models/benchmarks/README.md#core-ml-export-for-the-iphone-app-2026-12-17).

## Release checklist
1. Record model, dataset version, label guide version and code commit in `models/benchmarks/`.
2. Score it on the evaluation sets (`evaluation/`) and beat the current model: recall, false alarms, latency.
   A false-alarm set (birds, aircraft, empty sky) is **not built yet**.
3. Run the app on a recorded video before merging.
