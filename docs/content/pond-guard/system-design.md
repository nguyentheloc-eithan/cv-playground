# System design

The first version follows this design. Parts marked *later* are not built yet.

## Idea: detect motion first, name the object second

A falling object is blurred and visible for only a few frames, so a detector can miss it. Two branches run in parallel and meet in the event rules. If recognition fails, motion can still say "something large just went into the water".

```mermaid
flowchart LR
  C[IP camera] -->|RTSP, 25 fps| I[Ingest and clip buffer]
  V[Uploaded video] -->|website| I
  I -->|every frame| M[Motion branch<br/>MOG2, tracking, splash]
  I -->|5-8 fps| P[Pose core<br/>people, 17 keypoints]
  I -->|5-8 fps| O[Object core<br/>animals, objects]
  I -->|every minute, or twice a second if the camera moves| W[Water model<br/>finds the pond]
  W -->|water mask| E
  I -->|5-8 fps| F[Find-by-name model<br/>fish, people]
  F -->|boxes, names| E
  M -->|paths| E[Event rules]
  P -->|boxes, keypoints| E
  O -->|boxes, classes| E
  E -->|event and clip| A[Alerts]
  A -->|repeat until accepted| H[People]
```

## Where it lives

| Part | Folder | Port | Status |
|---|---|---|---|
| App: ingest, motion, rules, alerts, web | `apps/pond-guard` (Python, Flask) and `clients/mobile` (Flutter) | 8320 | first version |
| Pose engine, the water model and the find-by-name model | `cores/pose-estimation` (Python, Flask) | 8500 | first version |
| Object engine | `cores/object-detection`, second instance with a COCO config | 8301 | running |

The second object instance needed no code change: only an ONNX export of `yolo26s.pt` and `configs/engine_everyday.yaml`. The app reaches both cores over HTTP and never loads their models, as [Conventions](../../CONVENTIONS.md) requires. The RTSP helper in Solavis is a useful reference, but apps do not import from each other, so the needed part is copied.

## Finding the water
Nobody draws anything. A segmentation model (`yolo26m-sem-ade20k`, in the pose service) marks every pixel that is water, pool, lake, river, sea, fountain or waterfall.

- **Fixed camera:** the water is what at least a third of several pictures agree on, so people walking past leave no holes. The live camera looks again every minute, and keeps the last answer in the dark.
- **Moving camera or cuts (uploads):** the water is looked for twice a second. Motion rules are switched off, also when a hand-held camera only shakes.
- **By the pond** means within 0.6 standing body heights of the water, about 1 m.
- **No water found:** only falls are checked, and the website says so.

## Event rules

Starting values, all kept in configuration.

| Event | Rule | Common confusion |
|---|---|---|
| Someone thrashing, not seen | More than 37% of the water surface changes for 3 s (0.7 s when it was calm just before), and a person was seen in the last minute. Without a person: only a notice | Rain, wind, many fish fighting for food |
| Someone at the edge | A person within 0.3 body heights of the water for about 1 s; a notice, once per visit | Feeding the fish |
| Child near the water | Recognised as a child within about 1.5 m, no adult beside them. Works only when the model names the child, which it often does not | Adults seen from far away |
| Person vanishes at the edge | Was at the edge, away from the picture's border, then not seen by either model for 3 s; no splash needed. Fixed camera only | Going behind a rock |
| Person lying by the pond | Lying within about 1 m of the water for 10 s, even when the fall was not seen | Resting there |
| Person falls | Torso goes from upright to flat in about 1 s with a fast hip drop, then stays down for 3 s, or 1 s within about 1 m of the water (reported as a fall by the pond) | Sitting, bending to feed fish, gardening |
| Person in water | Feet cross the edge into the water, or the track ends at the edge with a splash. No waiting time | Pond cleaning, a person hidden by a plant |
| Animal in water | Stable animal class and a path into the water | A crawling child, frogs, birds drinking |
| Object in water | Path starts outside the water and ends in it with a splash | Leaves, rain, glare, fish activity |
| Fish out | Either: a fish recognised twice within 0.5 s with land around or right under it (works with a moving camera). Or, fixed camera only: a path that starts in the water and ends outside it, still there after 0.5 s | Fish landing back in, frogs |

**Uncertain means urgent.** A large object entering the water without a stable class is treated as a person.

### Person state machine

```mermaid
stateDiagram-v2
  [*] --> Upright
  Upright --> Falling: fast hip drop
  Falling --> Down: torso flat
  Falling --> Upright: recovers
  Down --> Upright: gets up in time
  Down --> FallAlert: down for 3 s, or 1 s by the pond
  Upright --> WaterAlert: enters water
  Falling --> WaterAlert: enters water
  Down --> WaterAlert: enters water
```

### Someone in the water: the alarm does not end by itself

A drowning person is out of sight most of the time, and someone else on the bank can look like the one who was saved. So once anyone may be in the water, nothing the camera sees ends the alarm. It counts the time, shows the newest picture and keeps the siren and Telegram going until a person presses "Đã đưa lên bờ an toàn" (twice) or "Báo nhầm". It cannot be muted. When no model sees the person, no place is claimed: the whole pond is outlined in red as the area to search.

## Alerts

- **Urgent:** everyone on the list at once, repeated every 20 s until someone presses "I am going", plus a siren at home because phones may be muted or offline.
- **Normal:** one message with a clip. *Later:* repeat for a fish out of the water.
- **Ignored:** slow or tiny things such as leaves. *Later:* a log of fish that jump and land back in.

Telegram is the first channel because it is quick to build. It needs internet access, and clips sent through it leave the home network; the owner must accept that or choose text-only alerts.

**Maintenance mode** pauses water-entry alerts during pond cleaning and ends by itself after 60 minutes.

## Failure must be loud

The app reports a lost stream, a covered or frozen image, and a stopped core. *Later:* a moved camera. A heartbeat checked from **outside** the main computer detects a power or network failure, since a dead computer cannot report itself.

## Stored data

| Kept | Where |
|---|---|
| Event: type, level, time, details, who accepted it, correct or false | SQLite, `data/events.db` |
| Snapshot and clip, 10 s before and 10 s after | files beside it |

*Later:* model versions and rule values with every event, so results can be reproduced.

Ordinary video is never saved. Clips nobody has reviewed are deleted after 7 days; reviewed clips are kept as training data.

## Camera

- Fixed, not motorised. RTSP or ONVIF, 4 MP or more, 25 fps, H.264, IP66, infrared, PoE preferred, adjustable shutter (about 1/250 s in daylight).
- Mounted 2.5-3.5 m high, angled down, showing the whole pond and at least 1 m of bank.
- A fish should cover at least 40 pixels: `pixels = image width / covered width in metres x fish length in metres`. With 2,560 pixels across 8 m, a 20 cm fish covers 64.
- Default password changed, no port opened to the internet.
