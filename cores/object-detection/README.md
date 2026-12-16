# Core: object detection (drone AI)

Owner: drone AI team (see `docs/OWNERSHIP.md` at the repo root). One job: image in, detections out.
It runs as **its own service on port 8300** (`configs/engine.yaml`). Apps send frames over HTTP and never load the model.
It never includes anything from `apps/`.

| Folder | What | Owner |
|---|---|---|
| `datasets/` | Sources, label guide, splits (images stay out of Git) | Data / labeling |
| `training/` | Training and ONNX export | Model engineer |
| `models/benchmarks/` | Recorded results | Model engineer and a reviewer |
| `include/`, `src/` | C++ runtime engines | Inference engineer |
| `configs/` | Engine, training and export settings | Model engineer |

## Run the service
```bash
cd cores/object-detection
cmake --preset release && cmake --build --preset release -j
ctest --test-dir build/release
./build/release/uavsd_detection_service           # http://127.0.0.1:8300, needs the model in models/exports/
```
Needs CMake, OpenCV, ONNX Runtime and yaml-cpp. HTTP and JSON libraries are downloaded by CMake.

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

## Release checklist
1. Record model, dataset version, label guide version and code commit in `models/benchmarks/`.
2. Pass the fixed evaluation set (recall, false alarms, latency). **Not built yet.**
3. Run the app on a recorded video before merging.
