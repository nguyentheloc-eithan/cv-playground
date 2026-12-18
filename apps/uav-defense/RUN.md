# Run UAV defense (copy and paste)

Every block starts with its own `cd`, so you can paste it into any terminal window.

## 1. One-time setup

Tools (macOS with Homebrew):
```bash
brew install cmake opencv onnxruntime yaml-cpp ffmpeg python@3.14
```

The drone model: download it (pinned version, hash checked) and convert it for the C++ service. Takes a few
minutes the first time, because it installs PyTorch.
```bash
cd /Users/eithan/Documents/priv/cv-playground/cores/object-detection
python3.14 -m venv .venv
.venv/bin/pip install -r training/requirements.txt
.venv/bin/python training/fetch_pretrained.py
.venv/bin/python training/export_onnx.py --config configs/export_pretrained.yaml
ls -lh models/exports/yolo26s-drone-1280.onnx
```

Build and test the detection service:
```bash
cd /Users/eithan/Documents/priv/cv-playground/cores/object-detection
cmake --preset release
cmake --build --preset release -j
ctest --test-dir build/release
```

Build and test the app:
```bash
cd /Users/eithan/Documents/priv/cv-playground/apps/uav-defense
cmake --preset release
cmake --build --preset release -j
ctest --test-dir build/release
```

## 2. Start it (2 terminals)

Terminal 1, the detection service (port 8300). Wait for `Detection service ... on coreml`:
```bash
cd /Users/eithan/Documents/priv/cv-playground/cores/object-detection
./build/release/uavsd_detection_service --device coreml
```

Terminal 2, the web console (port 8310):
```bash
cd /Users/eithan/Documents/priv/cv-playground/apps/uav-defense
./build/release/apps/web/uavsd_web
```

Open the console:
```bash
open http://127.0.0.1:8310
```

The chip at the top right should say **Detector online · yolo26s-drone-1280.onnx**.

## 3. Try it

Drag an image or a video onto the page, or click **Open file**. Sample files (they stay on this machine; Git
ignores them):
```bash
open /Users/eithan/Documents/priv/cv-playground/apps/uav-defense/data/samples
```

Browsers play MP4 with H.264 only. To convert a video:
```bash
ffmpeg -i input.avi -c:v libx264 -pix_fmt yuv420p -movflags +faststart output.mp4
```

## 4. Stop

Press `Ctrl+C` in each terminal.

## 5. Check from the command line (optional)

With both terminals running:
```bash
curl -s http://127.0.0.1:8310/api/health; echo
curl -s -X POST --data-binary @/Users/eithan/Documents/priv/cv-playground/apps/uav-defense/data/samples/panouav_small_drone.jpg \
  -H "Content-Type: image/jpeg" http://127.0.0.1:8310/api/detect; echo
```

## 6. After you change code

Detection service (then restart terminal 1):
```bash
cd /Users/eithan/Documents/priv/cv-playground/cores/object-detection
cmake --build --preset release -j && ctest --test-dir build/release
```

App backend (then restart terminal 2). Changes to `web/` need only a browser reload:
```bash
cd /Users/eithan/Documents/priv/cv-playground/apps/uav-defense
cmake --build --preset release -j && ctest --test-dir build/release
```

For VS Code IntelliSense after adding C++ files, run `cmake --preset debug` in the folder you changed.

## 7. Other ways to run

Without the Apple GPU (about 7 times slower):
```bash
cd /Users/eithan/Documents/priv/cv-playground/cores/object-detection
./build/release/uavsd_detection_service --device cpu
```

A video from the command line, without the UI (writes `outputs/<name>_annotated.mp4`):
```bash
cd /Users/eithan/Documents/priv/cv-playground/apps/uav-defense
./build/release/apps/video/uavsd_video --source data/samples/antiuav_20190926_102042_1_5.mp4 --show
```

## Troubleshooting

| You see | Do this |
|---|---|
| Chip says **Detector offline** | Start terminal 1 and wait for its ready line |
| Chip says **App backend offline** | Start terminal 2 |
| `model file not found: models/exports/yolo26s-drone-1280.onnx` | Run the drone model block in step 1 |
| `cannot listen on 127.0.0.1:8300` (or `8310`) | It is already running somewhere. Stop it with the command below |
| The video does not play, but the analysis runs | Convert it to MP4 (H.264) with the `ffmpeg` command in step 3 |
| About 300 ms per frame in **Detect time** | Start the service with `--device coreml` |
| `ONNX Runtime not found` when running `cmake` | `brew install onnxruntime`, then run `cmake --preset release` again |

Stop whatever holds the two ports:
```bash
kill $(lsof -ti tcp:8300 -sTCP:LISTEN) $(lsof -ti tcp:8310 -sTCP:LISTEN)
```

## Screenshots for the portfolio and posts

Saves the console with the sample image and video, dark and light, as 2880 × 1800 PNGs in
`~/Desktop/uav-defense-screens` (or the folder you name). It starts both services if they are not running and
stops them afterwards. Needs the step 1 builds, the sample files, Node 22 or newer and Google Chrome.
```bash
cd /Users/eithan/Documents/priv/cv-playground/apps/uav-defense
node scripts/capture_ui.mjs
```
The video frames come from Anti-UAV-RGBT, licensed for research use: credit it when you post them.
