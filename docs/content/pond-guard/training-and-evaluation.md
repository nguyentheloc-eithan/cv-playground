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
