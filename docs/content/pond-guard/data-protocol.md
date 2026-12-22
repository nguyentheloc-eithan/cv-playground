# Data protocol

## Safety rules for recording

These come before any data target.

1. Nobody acts out falling into water. A mannequin does.
2. No children, older adults or real animals take part in staged clips.
3. Falls are performed by healthy adults on a thick mat, away from the edge, with a second person present.
4. A fence or cover is in place before unattended recording begins.
5. Family and visitors are told about the camera. It covers the pond, not neighbours or the street.

## Staged clips

| Clip type | Train | Tune | Locked test | Total |
|---|---|---|---|---|
| Adult falls on a mat, many directions | 70 | 30 | 60 | 160 |
| Mannequin enters the pond | 30 | 30 | 60 | 120 |
| Weighted soft toy enters the pond | 20 | 20 | 20 | 60 |
| Ball, bottle, shoe, branch enters the pond | 40 | 30 | 30 | 100 |
| Artificial fish thrown from water to bank | 20 | 20 | 20 | 60 |
| Look-alikes: sitting, feeding, cleaning, leaves | 100 | 50 | 50 | 200 |
| **Total** | **280** | **180** | **240** | **700** |

The two person rows have 60 test clips because 59 detections with no miss is the smallest result that supports "at least 95%" with 95% confidence. The reasoning is in [Training and evaluation](training-and-evaluation.md#how-many-trials-are-enough).

Spread each type over daylight, dusk and infrared night, with some sessions after rain. Vary clothing, direction, speed and position.

## Continuous recording

Record two weeks without staging. This is the source of real false alarms: rain, glare, birds, cats, insects near the infrared light. It may also catch real fish jumps.

## Splitting

- Split by **recording day**, never by frame or by clip from the same session.
- Use different actors, clothes and objects in the test set where possible.
- Lock the test set before the first training run. It is opened once, at the end.
- Clips confirmed during the live trial go into the next version's training data, never back into this test set.

## Labels

| Field | Values |
|---|---|
| `event_type` | person_fall, person_fall_pond, person_in_water, animal_in_water, object_in_water, fish_out, none |
| `t_start`, `t_contact`, `t_end` | seconds; contact is the first touch of ground or water |
| `object_class` | person, mannequin, cat, dog, bird, fish, ball, other |
| `lighting` | day, dusk, night_ir |
| `weather` | dry, rain, wind |
| `source` | staged, natural |
| `session_id` | date and session, used for splitting |

Boxes and keypoints are labelled only for clips used in training. A second pass on 10% of clips, done on another day, measures labelling consistency.

## Public data and licences

| Data | Use | Licence |
|---|---|---|
| [OmniFall](https://huggingface.co/datasets/simplexsigil2/omnifall) | Fall pretraining and an external test | CC BY-NC-SA 4.0 on its card; source videos have their own terms |
| [FADE](https://fadedataset.github.io/FADE.github.io/) | Test the motion branch | CC BY-NC-SA 4.0 data, Apache 2.0 code |
| COCO weights from Ultralytics | People, animals, common objects | AGPL-3.0 |

The non-commercial terms suit research. A commercial product would need models trained without this data and a review of the AGPL terms. Check every licence again at download time and record the version.

## Privacy

Raw video stays on the local machine and out of Git. No face recognition. Ordinary recording is deleted after 7 days; the two-week study recording is kept only until labelling is finished. Nothing showing an identifiable person is published without that person's written consent.
