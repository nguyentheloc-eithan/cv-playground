# Training and evaluation

Train as little as possible, and only when a measurement asks for it.

## Experiments

Each step is kept only if it beats the one before on the **tuning** set.

| | Experiment | What changes | Run when |
|---|---|---|---|
| A | No training | YOLO26s-pose, YOLO26s COCO, MOG2 and rules | Always: this is the baseline |
| B | Fine-tuned YOLO | Pond images: high angle, night, people lying, small animals, optional fish class | A misses because the detector misses |
| C | Temporal model | Small GRU or TCN over 2-3 s of keypoints: upright, falling, fallen, lying on purpose | A detects the person but judges the event wrongly |
| D | Small fast object model | TrackNet-style network over 3 frames | The motion branch misses fish or objects |

Sort every miss by cause before choosing the next experiment. Training a detector does not fix a wrong rule.

## Starting commands

```bash
# A: pretrained pose on a phone clip
yolo pose predict model=yolo26s-pose.pt source=clip.mov imgsz=640

# B: fine-tune from pretrained weights; early layers frozen because data is small
yolo detect train model=yolo26s.pt data=pond.yaml epochs=80 imgsz=960 \
  freeze=10 patience=15 seed=0

# Export for the service
yolo export model=best.pt format=onnx imgsz=960
```

YOLO26s-pose scores 62.9 mAP on COCO with 10.4 M parameters ([Ultralytics](https://docs.ultralytics.com/tasks/pose)). COCO is everyday photography, not a raised view of a pond, so expect a drop.

Fine-tuning on pond classes replaces the 80 COCO classes. List every class still needed in `pond.yaml` and label it, or keep the COCO model running beside the new one.

## Results so far

**22 December 2026, experiment A: fall rule on UR Fall Detection, camera 0.** Pretrained `yolo26s-pose`, no training.
[The dataset](https://fenix.ur.edu.pl/~mkepski/ds/uf.html) has 30 staged falls and 40 daily activities, indoors.
Odd-numbered clips were used to change the rule, even-numbered clips to score it. The same few actors appear in both halves.
Three even clips (fall-10, fall-20, adl-10) had been looked at before the rule changed, so they are left out of the score.

| Version | Falls caught, odd | False alarms, odd | Falls caught, even | False alarms, even |
|---|---|---|---|---|
| First rule: torso flat for 3 s | 12 of 15 | 4 of 20 | not scored | not scored |
| Hips must drop at least 0.2 body heights within 1 s; one look at the fallen person is enough | 15 of 15 | 2 of 20 | 12 of 13 | 3 of 19 |
| Same rule, repeated 1 January 2027 on the 320 × 240 preview videos | 11 to 14 of 15 | 2 of 20 | **11 to 13 of 13** | **1 to 4 of 19** |
| Same rule, repeated 1 January 2027 on the 640 × 480 original frames | 9 to 10 of 15 | 2 of 20 | **8 to 10 of 13** | **3 to 5 of 19** |

**The first run does not stand on its own.** No script, log or note of the picture size was kept, and its exact numbers were not
reached again. In the repeat, 7 pictures per second were taken, starting at video frame 0, 1, 2 or 3; the ranges are those four runs.
Starting one frame later changes up to three clips. On the original frames the pose model loses the person in the last second more
often (found in 52% of frames, against 71% on the preview videos). Use 8 to 13 of 13 as the current result, and never 12 of 13 alone.

- With the 1 s wait used by the pond, the first run gave 12 of 13 and 3 of 19 again. In the repeat falls barely change and the odd
  clips give 3 to 4 false alarms of 20.
- The misses of the first rule came from the pose model losing people once they lay on the floor.
- Clips end soon after the fall, so the last picture was held for 4 s to let the 3 s wait finish.
- 12 of 13 supports only "at least 68%" with 95% confidence, and 8 of 13 only "at least 35%". The set is indoors, at eye level, with few actors. It says
  nothing yet about a raised camera over a pond, night, or falls away from the camera.

**23 December 2026, finding the water.** Pretrained `yolo26m-sem-ade20k`, no training.

- 70 indoor clips without water: no water found in any of them.
- 7 public photos of garden and koi ponds: water found in 6. The miss is a pond almost covered by plants. The smaller `s` model outlined ponds worse.
- 2 public videos of a person jumping into a pool: one alert each, at the jump. One video of a swimming turtle and one of koi: no alert. The rules were adjusted on these same videos, so this shows that it works, not how often.

**23 December 2026, fish.** The detectors in use did not know fish, so a fish was only found by its movement and never with a moving camera. Added: `yoloe-26l-seg` with the names fish, catfish, goldfish, koi fish and eel; no training.

| Video (hand-held, filmed from a screen) | What happens | Reported |
|---|---|---|
| IMG_9134 | Large fish jumps onto the grass | as it leaves the water, 1.4 s into the video |
| IMG_9133 | Red fish jumps onto a stone rim | on landing |
| IMG_9135 | Baby goes into a pool | person in the water, at 1.7 s |

- Koi and a turtle swimming normally (2 public videos): no fish alarm.
- Known false alarm: at the end of IMG_9134 the reflection of the hand holding the phone is taken for a person.
- A fish that is already lying outside when watching begins is not reported, because fish over a visible pebble bottom look the same.
- The thresholds were chosen on these same videos, so this shows that it works, not how often.

**23 December 2026, people first.**

- **Child or adult:** the find-by-name model gave the baby in IMG_9135 no child score at all, and called adults a child in 16 of 1,029 frames. It cannot be relied on, so the early notice covers everyone.
- **Edge notice:** in IMG_9135 it comes at 0.85 s, 0.8 s before the baby is reported in the water.
- **Vanished at the edge:** the 40 daily-activity clips of UR Fall with a made-up pond in three places gave 1 false alarm in 120 runs. A real person going under without a splash has not been tested.

**23 December 2026, two recordings of real accidents at rockery ponds.** These two and the calm ponds were used to choose the limits, so this is not an independent test.

| Recording | Before | Now |
|---|---|---|
| Child already in the water when it starts, two children on the bank | One alarm at 1.2 s, for the wrong child: one on the bank | Notice for the child on the bank; alarm for the water at 5.3 s, kept until the end |
| Adult and child fall in at about 23.5 s | False alarm at 1.8 s; real one at 26.5 s | Real one at 24.4 s; no false urgent alarm |

- **No model sees the child.** A head or an arm shows for moments. The person, pose and find-by-name models gave nothing, also on enlarged pictures and with names such as "head", "arm" and "drowning person"; at very low limits, ponds with only fish scored higher.
- **The water does show it.** Share of the surface that changes: 37-55% with someone thrashing, at most 35% in the ponds with only fish. The margin is thin and must be measured at the real pond.
- **Their place is not known.** Six ways to locate the strongest movement were right in 0-9% of the pictures, and colour patches in 28-38%.
- **Not covered:** someone who sinks without moving the water and was not seen at the edge before.

## Metrics

| Metric | Definition |
|---|---|
| Event recall | Correct alerts divided by labelled events |
| False alarms | Alerts with no matching event, per day or per week of continuous video |
| Time to alert | From `t_contact` to the alert being sent |
| Level accuracy | Share of detected events given the right urgency |

An alert matches an event if the type is right and it comes between `t_start` and 10 s after `t_contact`. Each event matches once. Report day, dusk and night separately as well as together. A single overall number can hide a failure at night.

## How many trials are enough?

A percentage without its uncertainty is misleading. To claim at least 95% detection with 95% confidence (one-sided exact binomial):

| Misses allowed | Trials needed |
|---|---|
| 0 | 59 |
| 1 | 93 |
| 2 | 124 |
| 3 | 153 |

So with 60 test clips, **one miss already means the 95% claim is not proven**. The report then gives the measured rate and its lower bound, and more test clips are recorded on new days for the next version.

For false alarms, zero in *T* weeks supports a rate below about 3/*T* per week. Two clean weeks show only "below 1.5"; three are needed to approach "below 1". The live trial therefore runs four weeks.

These formulas assume independent trials. Clips from one session are similar, so the true uncertainty is larger.

## Experiment record

Copy this for every run.

```text
Date:
Experiment: A / B / C / D
Question:
Code commit:
Data version and split:
Model and weights:
Settings and seed:
Result on tuning set (day / dusk / night):
False alarms per day:
Misses by cause:
Conclusion and next step:
```

## Release checklist

1. The model, data version, settings and commit are recorded.
2. It beats the current version on the tuning set, with no loss in person events.
3. It runs on recorded video for 72 hours without a crash or a growing delay.
4. The locked test set is opened once, and the result is reported whatever it says.
