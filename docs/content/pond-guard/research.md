# Research review

Searched on 22 December 2026. **These sources have been read as abstracts, summaries or search excerpts only.** Phase 0 includes reading the key papers in full and correcting this page.

## What earlier work says

| Source | Finding | What we do with it |
|---|---|---|
| [OmniFall](https://arxiv.org/abs/2505.19889) | 15k videos, 80 hours, one 16-class taxonomy, with a test-only set of genuine accidents. Zero-shot models confuse *fallen* with *lying*; models tuned on synthetic fallen-state scenes do substantially better | Never decide from one frame: keep the seconds before the person was down. Use real accidents only for testing |
| [ST-GCN review, Song and Xie 2026](https://cjournal.hep.com.cn/1003-7241/CN/PDF/10.20033/j.1003-7241.(2026)03-0001-08) (Chinese) | F1 up to 100% on several datasets, with weak robustness and generalization in real use | Treat benchmark scores as a starting point, not evidence |
| [FADE](https://arxiv.org/abs/2408.05750) | 2,611 videos of objects falling around buildings, 25 scenes. Motion information helps find small, blurred objects | Supports a motion branch, and gives clips to test it on early |
| [TrackNet](https://arxiv.org/abs/1907.03698) | Consecutive frames in, heatmap out. F1 98.5% for a tennis ball on one match | Fallback if background subtraction misses fish or fast objects |
| [Maritime detection study](https://arxiv.org/pdf/1608.01079) | Typical background models mark wakes, foam and speckle as foreground | Motion that stays inside the water never raises an alert by itself |
| [Early drowning detection, 2023](https://www.mdpi.com/2078-2489/14/1/52) | Five pretrained CNNs tested on 200 images collected through Google | Detect the *entry* into the water rather than signs of drowning |
| [Fish jumping with YOLOv5, 2024](https://ouci.dntb.gov.ua/works/42rmVzw4) | The closest work found on fish jumping; only the listing was seen | Read in full in phase 0 |

## The gap

This search found no public dataset of people, animals or objects falling into a garden pond, seen from a fixed raised camera. Existing drowning work is mostly about swimming pools. This is an absence in one round of searching, not proof that nothing exists; phase 0 repeats the search in academic databases.

If the gap holds, the pond dataset may be the most useful scientific output of the project.

## Research questions

| | Question | Hypothesis | Tested by |
|---|---|---|---|
| RQ1 | Can one ordinary camera detect falls and water entry within 5 s, with few enough false alarms that a family keeps it on? | Yes in daylight; night will be clearly worse | Locked test set and the 4-week trial |
| RQ2 | Are geometric rules good enough compared with a learned temporal model? | Rules are close for water entry; the learned model wins on fallen versus lying | Experiment A against C |
| RQ3 | How many misses are avoided by alerting on a large unknown object before classifying it? | It recovers entries where the person detector fails, at a small false-alarm cost | Ablation: same clips, rule on and off |
| RQ4 | How much is lost between day and night? | Animals and small objects lose the most | Every result reported by lighting |

A negative answer is a valid result and is reported the same way.

## Expected outputs

- A labelled pond event dataset, shared only without identifiable people and only if every licence allows it
- A comparison of rules and learned models on one real site
- An open implementation and an honest report of failures

## Limits of the study

One pond, one camera position and a few actors. Results describe this site and cannot be claimed for others. Staged falls differ from real ones, and a mannequin does not move like a person.
