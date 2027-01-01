# Evidence audit

Checked on 1 January 2027 on a MacBook with an M5 chip. Every AI result in this repository was sorted by what can be shown today, not by what was written earlier.

**No model here was trained by us.** All are published models used as they are. Our own work is the choice of model, the test sets, the C++ service, the phone export, the rules on top and the document reader. Seeds and repeated training runs therefore do not apply yet; they will with the first training.

| Status | Meaning |
|---|---|
| Proven | Run again on this date, same result |
| Supported | Evidence exists, not run again |
| Unproven | No script, log or data to check it with |
| Wrong | The evidence says something else |

## Verdict per model

| Part | Verdict | Why |
|---|---|---|
| Drone detector | Needs work | Scores repeat exactly. Set B is small and its labels miss drones |
| Everyday objects | Ready, as a score of published models | COCO scores repeat exactly |
| Fall rule | Not valid as first published | The result depends on picture size and on the first video frame |
| Water, fish, child or adult, rough water | Needs work | No script or log; limits were chosen on the same videos |
| Face recognition | Needs work | Good on public photos, never measured on gate pictures |
| Face login as proof of a live person | Not valid | Two still photos can satisfy it |
| Document reader, rules | Needs work | Scores repeat; one person made rules, answers and choice of documents |
| Document reader with a language model | Needs work | No log of any run was kept |

## Drone detector

Set A has 514 frames from 23 sequences, set B 119 frames from 20. Intervals are 95%, from 2,000 draws of whole sequences, because frames of one sequence are alike.

| Claim | Status | Evidence |
|---|---|---|
| AP50 0.793 on set A, 0.272 on set B | Proven | Two identical runs. Intervals 0.63 to 0.92 and 0.17 to 0.40 |
| Scores of the four other models | Proven | All repeat to three decimals |
| Best AP50 on small, distant drones (set B) | Proven for these frames | Lead over SkyGuard 0.02 to 0.17, over greatkoko 0.03 to 0.19. Over sapoepsilon 0.00 to 0.18, so it may be chance |
| "4 to 9 times fewer false alarms" | Wrong comparison | 40% confidence does not mean the same for each model. At equal recall (24 drones) it is 5 against 20, 23 and 26 |
| "Best on both small targets and false alarms" | Wrong on set A | The YOLO11 models have higher AP50 (0.86 to 0.88) and, at equal recall, 11 to 22 false alarms against 23 |
| 6 false alarms on set B | Wrong label | All six are real drones without a label |
| No model had seen set B | Supported | It was published on 10 December 2026, after every model was uploaded |
| No model had seen set A | Unproven | sapoepsilon used its test split for validation. The chosen model and others trained on Seraphim, a collection of public sets |
| Finds almost five times as many as a general model (24 against 5) | Proven, but not a fair contest | The general model has no drone class |
| C++ service: 0.793 and 0.282, 41 to 46 ms, CPU about 315 ms | Proven | 40.8 and 45.6 ms; CPU 317 ms. Recall on set A differs a little from Python (0.704 against 0.687) |
| 1280 px gives 45% fewer false alarms than 960 px on the phone export | Proven on set A only | 31 to 17, interval of the drop 2 to 29. On set B 8 to 9 |
| Hides the night false alarms at 40% | Wrong | 20 of 23 false alarms on set A are lit structures at night, scored 0.44 to 0.75 |
| 30 pictures per second on the phone | Supported for the first 960 px build | The 1280 px build that ships has not been timed on a phone |

**Labels of set B.** Every frame has exactly one label, but at least 16 frames show a second drone. One reviewer added those 16 by eye, looking only where a model had already reported something, so this is a check and not a new answer key. The order of the models stays the same (0.373, 0.294, 0.283, 0.229), but only the lead over greatkoko stays clear of chance.

**Size.** At 40% confidence the chosen model finds 0 of 15 drones under 16 px, 3 of 39 from 16 to 32 px, 14 of 45 from 32 to 64 px and 7 of 20 above that.

## Everyday objects

COCO val2017, 5,000 images, Core ML at 640 px.

| Claim | Status |
|---|---|
| mAP50 0.628 (YOLO26s COCO), 0.543 (YOLO26n COCO), 0.535 (YOLO26s Objects365) | Proven |
| mAP50 0.432 (YOLO26n Objects365) | Supported; the weights are no longer on the computer |

## Pond Guard

| Claim | Status | Evidence |
|---|---|---|
| 12 of 13 falls, 3 false alarms in 19 clips | Not repeated | 11 to 13 and 1 to 4 on the preview videos, 8 to 10 and 3 to 5 on the original frames. See [Results so far](../pond-guard/training-and-evaluation.md#results-so-far) |
| Even clips were scored once | Wrong | They were scored again with the 1 s wait, and the daily-activity clips were used for the edge test |
| Water in 6 of 7 photos and in 0 of 70 indoor clips | Unproven | No script, photo list or log |
| Child or adult, 16 of 1,029 frames; water movement 37 to 55% against 35% | Unproven | Same |

## Face recognition

Measured for the first time, with our own engine on the public LFW photos (13,233 photos, 5,749 people). SFace may have learned some of these faces, and they are clearer than gate pictures, so expect worse at a gate.

| Limit | Correct on the 6,000 standard pairs | Strangers matched to someone, 50 enrolled | 200 enrolled |
|---|---|---|---|
| 0.363 (accept) | 99.2% | 4% | 15% |
| 0.45 (watch list, "likely") | 97.7% | 0.1% | 0.4% |

- With one photo per person enrolled, **0.363 is meant for comparing two photos, not for searching a long list**. A camera with many residents needs a higher limit.
- 0.363 is the [value published by OpenCV](https://docs.opencv.org/5.0/tutorials/dnn/dnn_face/dnn_face.html). 0.30 is our own margin, not a published value.
- **Face login.** The check wants one straight and one turned picture of the same face. Of 610 people with at least four LFW photos, the ordinary photos of 351 (58%) already satisfy those rules. The pictures were given to the rules directly, not held up to a camera. Treat face login as a second check after the password, never as proof that a person is present.

## Document reader

| Claim | Status | Evidence |
|---|---|---|
| 1,028 of 1,109 facts (93%) after improving | Proven | Two identical runs: 615 of 676 and 413 of 433 |
| 67% on nine documents at first sight | Supported | Saved log: 288 of 433 |
| 30% on five documents at first sight | Wrong | Saved log: 125 of 342, 37% |
| 0 invented | Proven, but the test is weak | See [Model comparison](../device-hub/model-comparison.md#test-set) |
| 88% and 92% with Qwen3.5-9B | Unproven | No log; the model file is gone |

## Automated tests

342 tests pass: Solavis 165, Pond Guard 82, document analysis 27, object detection 24, Device Hub 23, UAV Defense app 11, pose 5, face recognition 5. The 29 iPhone tests also pass, in the simulator. Passing tests show that the code does what its author meant. They say nothing about accuracy.

## What to fix, in order

1. Face login: add a real liveness check, or stop describing it as one.
2. Face search: choose the limit for the number of people enrolled, on gate pictures.
3. Fall rule: fix the picture size and the sampling, keep the script and log, and report the range over start frames.
4. Set B: have two people label every drone in every frame, then score all models again.
5. Drone false alarms at night: collect lit buildings and masts as negatives.
6. Language model: run it again and keep the log, or remove the numbers.
7. Keep logs for every model that is compared, with its revision and hash. Pin the two face models and the test set downloads too.
8. Training guide: the `val` split picks the best checkpoint, so it is not a test. Add a third, locked split before the first training.

## Experiments still needed

| Question | Experiment |
|---|---|
| Is the chosen detector really better on small drones? | At least 100 new sequences from several cameras, every drone labelled, including birds and empty sky; compare at equal false alarms per hour |
| Does our own training help? | Three seeds, fixed split, mean and spread, against the published weights |
| Does the fall rule work at a pond? | The 240 locked clips of the [data protocol](../pond-guard/data-protocol.md), other actors than in tuning |
| How often is a stranger named at a gate? | Pictures of at least 200 consenting people from the real camera, day and night |
| Can face login be fooled? | Printed photos, a phone screen and a video replay, at least 50 tries each |
| Does the document reader work on a new document? | 20 documents chosen and answered by a second person, reader frozen first |

## Limits of this audit

- One computer, one day. Phone speed and the run on a real camera were not checked.
- The scripts for the intervals, the fall repeat and the face test are not in the repository yet.
- Only the drone detector, the fall rule, the face engine and the document reader were run. Water, fish and find-by-name models were read, not scored.
