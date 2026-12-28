# Model choice: pretrained drone detector

**Decision (2026-12-16):** the detection service runs [illimax/yolo26s-drone](https://huggingface.co/illimax/yolo26s-drone)
(YOLO26s, 1280 input, classes `drone`, `bird`, `airplane`, `helicopter`) until our own `yolo26s_uav_v1` passes
the release checklist. It is pinned in `configs/pretrained.yaml` (revision and SHA-256).

## Why this model
- **Best on small, distant drones**, the hard case for counter-UAS. On set B it scores AP50 0.27; the next best is
  0.18. At 40% confidence its precision is 0.80; the others reach 0.45 at most. Set B was published after every
  candidate, so none of them trained on it.
- **Fewer false alarms.** It was trained with birds, airplanes and helicopters as their own classes, so it labels
  them instead of calling them drones. The UI shows them as non-threats.
- **Same architecture and input size as our training setup** (`configs/train_yolo.yaml`: YOLO26s at 1280), so we
  can fine-tune from it.
- **AGPL-3.0**, the same license as this project. Its training data keeps its own terms (see the model card).

## Weak points to know
- **Close and medium drones:** on set A its recall is lower than the YOLO11 models' (0.69 against 0.74–0.82 at 40%).
- **Small drones:** no candidate is good at them. All stay below 0.30 recall on set B, and drones under about
  20 px are mostly missed.
- **Night:** in an Anti-UAV night clip it boxed lit buildings at 27% confidence and missed the real drone. The UI
  defaults to 40% (the model card's recommended threshold), which hides that box.
- **Test size:** both sets are small (514 and 119 frames) and have no bird-only images, so false alarms on birds
  are not measured yet.

## Candidates
| Model | Arch, input | Trained on | License | Result |
|---|---|---|---|---|
| **illimax/yolo26s-drone** | YOLO26s, 1280 | DUT Anti-UAV, Det-Fly, AOT, AOD-4, Seraphim; test leakage removed | AGPL-3.0 | **chosen** |
| sapoepsilon/yolov11s-drone-detector | YOLO11s, 640 | pathikg drone-detection (YouTube) | Apache-2.0 (card) | tested |
| greatkoko/drone-detection-yolo11n | YOLO11n, 640 | Seraphim | AGPL-3.0 | tested |
| SkyGuardAI/drone-detection-yolov11 | YOLO11, 640 | not stated | MIT (card) | tested |
| doguilmak/Drone-Detection-YOLOv11x | YOLO11x, 640 | about 1,000 images | MIT (card) | tested, weak |
| IRIS-Computer-Vision/YOLOv8s_EO_Drone_Detection | YOLOv8s | not stated | CC BY-NC 4.0 | skipped: non-commercial |
| TomSmail/drone-yolo-v1 | YOLOv8n, 640 | Seraphim + military drones | CC BY 4.0 | skipped: older, nano |

Before any model was loaded, all weights were checked for unsafe pickle imports. Each one imports only PyTorch and
Ultralytics classes.

## Results
Drone class only, IoU 0.5. P, R and FP are at 40% confidence. Python (Ultralytics) on Apple M5.

**Set A: Anti-UAV-RGBT test.** 23 of the 91 test sequences, 514 frames, 460 drones. Ground-to-air, day and night,
drones mostly 40–250 px wide. Seraphim merges 23 public datasets, so greatkoko (and possibly SkyGuard) may have
seen similar footage.

| Model | Input | AP50 | P | R | FP |
|---|---|---|---|---|---|
| illimax yolo26s | 1280 | 0.793 | 0.932 | 0.687 | 23 |
| sapoepsilon yolo11s | 640 | 0.864 | 0.932 | 0.739 | 25 |
| greatkoko yolo11n | 640 | 0.876 | 0.922 | 0.822 | 32 |
| SkyGuard yolo11 | 640 | 0.859 | 0.933 | 0.761 | 25 |
| doguilmak yolo11x | 640 | 0.460 | 0.818 | 0.215 | 22 |

**Set B: PanoUAV-AntiUAV-V1, hand-labelled frames.** 20 sequences, 119 frames, 119 drones, 1920×960 panoramic
cameras. Drones have a median width of 36 px, and 10% are under 15 px. Published 2026-12-10, after every candidate.

| Model | Input | AP50 | P | R | FP |
|---|---|---|---|---|---|
| **illimax yolo26s** | 1280 | **0.272** | **0.800** | 0.202 | **6** |
| sapoepsilon yolo11s | 1280 | 0.177 | 0.448 | 0.252 | 37 |
| SkyGuard yolo11 | 1280 | 0.178 | 0.342 | 0.227 | 52 |
| greatkoko yolo11n | 1280 | 0.163 | 0.444 | 0.168 | 25 |
| sapoepsilon yolo11s | 640 | 0.072 | 0.263 | 0.084 | 28 |
| SkyGuard yolo11 | 640 | 0.081 | 0.375 | 0.076 | 15 |
| greatkoko yolo11n | 640 | 0.040 | 0.353 | 0.050 | 11 |

**Why not a general detector?** (2026-12-27) On set B at 1280 px, 40% confidence and IoU 0.5, `yolo26s.pt` (COCO, no drone
class) puts a box of any class on 5 of the 119 drones and calls all 5 `airplane`. The chosen model finds 24, all as `drone`.

**In our C++ service** (`models/exports/yolo26s-drone-1280.onnx`), accuracy matches the Python run: AP50 0.793 on
set A and 0.282 on set B. The table shows the time per full-HD image, including HTTP and JPEG decoding:

| Device | Time per image |
|---|---|
| `cpu` | about 315 ms |
| `coreml` (Apple GPU and Neural Engine) | 41–46 ms |

## Re-run
From `cores/object-detection`, with `.venv` holding `training/requirements.txt`:
```bash
python training/fetch_pretrained.py && python training/export_onnx.py --config configs/export_pretrained.yaml
python evaluation/testsets.py antiuav            # datasets/processed/eval/antiuav_rgbt_test
python evaluation/testsets.py panouav            # datasets/processed/eval/panouav_anchors
python evaluation/evaluate.py datasets/processed/eval/panouav_anchors \
  --model models/checkpoints/yolo26s-drone-1280.pt@1280 --device mps
# or score the running service (set conf_threshold to 0.01 in a copy of engine.yaml for a full AP50)
python evaluation/evaluate.py datasets/processed/eval/panouav_anchors --service http://127.0.0.1:8300
```
Record each run in `results.csv`. Use the same two sets to compare our own model with this one.

## Core ML export for the iPhone app (2026-12-17)
`training/export_coreml.py` makes `models/exports/coreml/Drone.mlpackage` (this model at 960 px, INT8 weights, 9.4 MB)
and `Everyday.mlpackage` (YOLO26n COCO at 640 px, 2.6 MB). Scored with `evaluation/evaluate.py` against the PyTorch
weights at the same 960 px input:

| Set | PyTorch AP50 | Core ML AP50 | Core ML FP at 0.40 (PyTorch) |
|---|---|---|---|
| A, antiuav_rgbt_test | 0.756 | 0.778 | 31 (20) |
| B, panouav_anchors | 0.265 | 0.294 | 8 (4) |

The export loses no AP50 (Ultralytics feeds the Core ML model a square 960 px letterbox, which changes results a
little). It finds more drones and also more false positives, so the app confirms a drone over several frames
before it alarms. Speed on the Mac was 15 ms per image; phone speed is measured in the app's status strip.

### Input size and precision for the app (2026-12-18)
Same model, Core ML, scored with `evaluation/evaluate.py` on the Mac (Apple M5). P, R and FP at 40%, the app's default.

| Export | Set A AP50 | A: P / R / FP | Set B AP50 | B: P / R / FP | Mac time |
|---|---|---|---|---|---|
| 960 px, INT8 (before) | 0.778 | 0.911 / 0.691 / 31 | 0.294 | 0.714 / 0.168 / 8 | 18 ms |
| 960 px, FP16 | 0.777 | 0.915 / 0.678 / 29 | 0.295 | 0.704 / 0.160 / 8 | 19 ms |
| **1280 px, INT8 (now)** | 0.778 | **0.949 / 0.689 / 17** | 0.273 | 0.735 / **0.210** / 9 | 28 ms |
| 1280 px, FP16 | 0.779 | 0.949 / 0.691 / 17 | 0.274 | 0.727 / 0.202 / 9 | 29 ms |

**Decision:** the app runs 1280 px INT8. At the app's threshold it raises 45% fewer false positives on set A for
the same recall, and finds 25% more of set B's small drones (25 against 20 of 119). FP16 gains nothing over INT8
and is twice the size. AP50 on set B drops a little (it counts the low-confidence boxes the app filters out). It
costs about 1.5 times the time per frame; phone speed is read in the app's status strip.

The everyday-object model's merge with the drone model cancelled no drone on either set (COCO YOLO26n, YOLO26s,
and Objects365 YOLO26n and YOLO26s tried).

### Everyday-object model for the app (2026-12-18)
Scored on **COCO val2017** (5,000 images, 80 classes), Core ML INT8 at 640 px on the Mac (Apple M5). Objects365
models are scored on the COCO classes by name, with their finer classes rolled into the COCO parent (wild bird,
pigeon… → bird; SUV, van… → car; sailboat, ship → boat; soccer, tennis ball… → sports ball). That favours the COCO
models, which follow COCO's labelling rules. mAP50 uses COCO's 101-point interpolation; P and R are over all boxes.

| Model | Classes | mAP50 | P / R at 40% | P / R at 50% | Mac time |
|---|---|---|---|---|---|
| YOLO26n COCO (before) | 80 | 0.543 | 0.859 / 0.399 | 0.899 / 0.350 | 6.6 ms |
| **YOLO26s COCO ("Accurate")** | 80 | **0.628** | 0.843 / **0.505** | 0.887 / 0.452 | 7.8 ms |
| YOLO26n Objects365 | 365 | 0.432 | 0.793 / 0.351 | 0.849 / 0.305 | 7.3 ms |
| **YOLO26s Objects365 ("Wide")** | 365 | 0.535 | 0.761 / 0.466 | 0.812 / 0.417 | 8.7 ms |

**Decision:** the app ships both s models and a setting. "Accurate" (default) finds 27% more objects than the old
YOLO26n at the same threshold; at 50% it beats YOLO26n at 40% on both precision and recall. "Wide" knows 4.5 times
as many kinds of objects (sneakers, glasses, helmet, street lights, power outlet…) but is wrong more often on
common ones. Both are 9.4–9.5 MB. On the drone test sets, Objects365 labels drones only as airplane or wild bird;
COCO YOLO26n also called them traffic light, person, sheep or cow. Re-run: `evaluation/coco_objects.py` (how to get
COCO val2017 is in its header).

## Next
1. Fine-tune from this checkpoint on our own footage: [TRAINING.md](../../TRAINING.md).
2. Add a false-alarm set (birds, aircraft, empty sky) and night footage to the evaluation.
3. Add small drones (under 32 px) to the training data. This is where every model fails.
