# Make the drone model smarter: train it on your own footage

The drone model ([illimax/yolo26s-drone](https://huggingface.co/illimax/yolo26s-drone)) learned from public anti-drone
videos. It is wrong most often on scenes unlike those: your sky, your light, your distance, and the things around
you that it takes for a drone. Training teaches it those scenes. You do not start from zero: you **fine-tune** the
current model, so it keeps what it knows and learns your footage on top.

The loop, with the tool for each step (all from `cores/object-detection`):

| Step | What you do | Tool |
|---|---|---|
| 1 | Record clips with the phone | Camera app |
| 2 | Turn them into frames with draft boxes | `training/prelabel.py` |
| 3 | Correct the boxes | CVAT (free, in the browser) |
| 4 | Check the labels and build the training set | `training/build_dataset.py` |
| 5 | Train | `training/train.py` |
| 6 | Compare with the current model, keep it only if it is better | `evaluation/evaluate.py` |
| 7 | Put it on the phone | `training/export_coreml.py`, `scripts/copy_models.sh` |

Setup, once: the `.venv` from [README.md](README.md#model), with `training/requirements.txt` installed and
`fetch_pretrained.py` run.

## How "smarter" is measured
A model is better only if it scores better on footage it never trained on. Three test sets:

| Set | What it tests | Current model (Core ML, 1280 px, at 40%) |
|---|---|---|
| A, `antiuav_rgbt_test` | Close and medium drones, day and night | recall 0.689, 17 false positives |
| B, `panouav_anchors` | Small, distant drones | recall 0.210, 9 false positives |
| Yours, `<name>_val` | Your own scenes (made in step 4) | measure it first, step 6 |

**Recall** is the share of real drones it finds. **False positives** are boxes it calls a drone where there is none.
Keep a new model only if recall goes up on your set, and sets A and B do not get worse. If A or B drop, the model
has forgotten general drones while learning yours (see [When it goes wrong](#when-it-goes-wrong)).

## What footage helps most
1. **The mistakes.** Scenes where the app raised a false alarm, or missed a drone. Nothing teaches more.
2. **Your real conditions.** The places, sky, time of day and distances where you will use it.
3. **Small, far drones.** Every model is weakest here: drones under about 32 px wide.
4. **Look-alikes,** labelled as what they are: birds (`bird`), planes (`airplane`), helicopters (`helicopter`).
5. **"Nothing here" frames:** empty sky, trees, power lines, rooftops. A frame with no box teaches "no drone here".

A good first round: 5 to 10 clips, 300 to 1,000 frames, about a third of them with no drone at all.

## Step 1: record
- Record with the **Camera app**, not a screen recording of our app: the boxes it draws would end up in the
  training images and the model would learn them.
- Keep clips short (20 seconds to 2 minutes) and one place or session each. Name them so you know them later,
  e.g. `park-evening-far.mov`. Each clip goes whole to training or to testing (step 4), so more, shorter clips are
  better than one long one.
- Film the drone at several distances, against sky, trees and buildings, and hold the phone still (as in the app).
- Filming drone videos on a laptop screen is fine for a demo, but the model then also learns the screen. Real sky
  footage matters most.
- Avoid faces and number plates where you can: they are personal data. If they are in the footage, label locally
  (CVAT on your own Mac, below), not in the cloud.

Copy the clips to the Mac (AirDrop works).

## Step 2: frames and draft boxes
```bash
cd cores/object-detection
.venv/bin/python training/prelabel.py ~/Movies/park-evening-far.mov ~/Movies/rooftop-birds.mov
```
Each clip becomes `datasets/raw/own/<clip>/` with `images/train/` (2 frames per second) and `prelabels.zip` (the
current model's guesses). Options:
- `--fps 4` keeps more frames (fast motion); `--fps 1` fewer (slow, similar frames).
- `--keep hits` keeps only frames where the model drew a box: the quickest way to collect its false alarms
  from a clip with no drone in it.
- A folder of photos works too, as one clip.

The drafts are not labels. Nothing is trained from them until you have checked them in step 3.

## Step 3: correct the boxes in CVAT
CVAT is a free labelling tool. Use [app.cvat.ai](https://app.cvat.ai) (free account, footage is uploaded to their
servers) or run it on your Mac with Docker ([install guide](https://docs.cvat.ai/docs/administration/basics/installation/))
when the footage shows people.

1. **Projects → +**: name it `uav`, add four labels named exactly `drone`, `bird`, `airplane`, `helicopter`
   (rectangle).
2. **Tasks → +**: one task per clip, in the `uav` project. Select the files in `datasets/raw/own/<clip>/images/train/`.
   **Submit & Open**.
3. In the task: **Actions → Upload annotations**, format **Ultralytics YOLO Detection 1.0**, file
   `datasets/raw/own/<clip>/prelabels.zip`. The drafts appear on the frames.
4. Open the job and go through every frame (`F` next, `D` previous):
   - Delete wrong boxes (select, `Delete`). Fix boxes that are off. Draw missed ones (`N`, then drag).
   - Box **every** drone you can see, however small or cut off by the frame edge. Zoom in for tiny ones; keep
     the box tight, 1 to 2 px around the drone.
   - Birds, planes and helicopters get their own label. Anything else gets no box.
   - A frame with no drone stays empty. That is correct, not missing work.
   - Not sure if it is a drone? Delete the frame from the task instead of guessing.
   - Save often (`Ctrl+S`).
5. **Actions → Export task dataset**, format **Ultralytics YOLO Detection 1.0**, "Save images" off. Unzip the
   download into the clip's folder:
   ```bash
   unzip ~/Downloads/task_park-evening-far*.zip -d datasets/raw/own/park-evening-far/
   ```
   The folder now has `labels/` next to `images/`. That is what step 4 reads.

## Step 4: build the training set
```bash
.venv/bin/python training/build_dataset.py datasets/raw/own/*
```
It checks every label line (it stops and names the file and line of a bad one), matches classes by name, puts
whole clips into `train` or `val` (about 20% of clips to val), and writes:
- `datasets/processed/uav_v1/`: the training set and its `data.yaml`, for step 5.
- `datasets/processed/eval/uav_v1_val/`: your own test set, for step 6.

It prints how many images, empty images, drones and small drones each side got. Pick the val clips yourself with
`--val park-evening-far rooftop-birds`: choose clips that look like real use. Public data you add (below) goes in
with `--train-only <folder>`, so it never lands in val.

## Step 5: train
```bash
.venv/bin/python training/train.py epochs=1      # a first short run, to see the time per epoch
.venv/bin/python training/train.py               # the real run: configs/train_yolo.yaml
```
`configs/train_yolo.yaml` starts from the current drone model, at 1280 px (as the app runs it), for up to 50
epochs, and stops early when val stops improving. It trains on the Mac's GPU (`device: mps`). Change any setting
for one run on the command line: `batch=4` if memory runs out, `name=uav_v2` for a new run folder. The last line
gives the weights, e.g. `models/runs/yolo26s_uav_v1/weights/best.pt`. Ultralytics also saves charts there
(`results.png`): the val mAP50 line should go up and level off.

No time on the Mac? Kaggle and Google Colab give free NVIDIA GPUs: upload `cores/object-detection` with
`datasets/processed/uav_v1` (the image links must become real files: `cp -RL`), run the same command with
`device=0`, and download `best.pt`. That uploads your footage to Google, so not for footage with people.

## Step 6: is it better?
Score the new and the current model side by side on all three sets:
```bash
NEW=models/runs/yolo26s_uav_v1/weights/best.pt
OLD=models/checkpoints/yolo26s-drone-1280.pt
for set in uav_v1_val antiuav_rgbt_test panouav_anchors; do
  .venv/bin/python evaluation/evaluate.py datasets/processed/eval/$set --model $NEW@1280 --model $OLD@1280 --device mps
done
```
Read the `0.40` columns (the app's default threshold): R is recall, FP false positives. Keep the new model only if
it wins on your set and A and B hold. Write each run as a row in `models/benchmarks/results.csv` (what data, how
many epochs, the scores), so you can see what helped.

## Step 7: on the phone
```bash
.venv/bin/python training/export_coreml.py --only drone --weights models/runs/yolo26s_uav_v1/weights/best.pt
../../apps/uav-defense/clients/ios/scripts/copy_models.sh
```
Then build in Xcode (⌘R). Point the phone at the scenes that fooled it before, and watch the speed in the status
strip. To go back, run the export without `--weights` and copy again.

## When it goes wrong
| You see | Likely cause | Try |
|---|---|---|
| Your val improves, A or B get worse | It forgot general drones | Fewer epochs (`epochs=20`), lower learning rate (`optimizer=AdamW lr0=0.0005`), freeze the first layers (`freeze=10`), add public drone data |
| Train scores high, val low | Too little or too similar footage | More clips from new places; check val clips look like train |
| Still false alarms on one thing | Too few examples of it | Record that thing with no drone, `--keep hits`, label as empty |
| Misses small drones | Few small drones in training | Film farther away; keep `imgsz` 1280 |
| `MPS out of memory` | Batch too big | `batch=4` or `batch=2` |
| A label error stops step 4 | Box outside the image or unknown class | Fix that frame in CVAT and export again |

## Adding public datasets
More varied data helps, but check each licence first and record it in [datasets/SOURCES.md](datasets/SOURCES.md).
Many drone datasets are research-only. Never train on the test sets (Anti-UAV-RGBT test and PanoUAV-AntiUAV-V1):
the scores in step 6 would then mean nothing. Convert a dataset to the same layout (`images/` and `labels/` in YOLO
format, names drone, bird, airplane, helicopter) and add it with `--train-only`.

## Switching to another model
The app takes any Ultralytics **YOLO26** detection model, exported by `training/export_coreml.py`: it reads the
class names from the file. In the drone slot, the class that raises the alarm must be named `drone`; its other
classes show as aircraft that never alarm. YOLOv8 and YOLO11 models do not work yet (they need an extra box
clean-up step, NMS, that the app does not have). Set `weights` and `imgsz` in `configs/export_coreml.yaml`, export,
copy, build. Load only weights you trust (a `.pt` file can run code), and pin their SHA-256 in a
`configs/pretrained*.yaml` the way the current ones are.
