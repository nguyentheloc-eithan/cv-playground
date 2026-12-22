# System design

Planned design. Nothing here is built yet.

## Idea: detect motion first, name the object second

A falling object is blurred and visible for only a few frames, so a detector can miss it. Two branches run in parallel and meet in the event rules. If recognition fails, motion can still say "something large just went into the water".

```mermaid
flowchart LR
  C[IP camera] -->|RTSP, 25 fps| I[Ingest and clip buffer]
  I -->|every frame| M[Motion branch<br/>MOG2, tracking, splash]
  I -->|5-8 fps| P[Pose core<br/>people, 17 keypoints]
  I -->|5-8 fps| O[Object core<br/>animals, objects]
  M -->|paths| E[Event rules]
  P -->|boxes, keypoints| E
  O -->|boxes, classes| E
  E -->|event and clip| A[Alerts]
  A -->|repeat until accepted| H[People]
```

## Where it lives

| Part | Folder | Port | Status |
|---|---|---|---|
| App: ingest, motion, rules, alerts, web | `apps/pond-guard` (Python, FastAPI) | 8320 | to build |
| Pose engine | `cores/pose-estimation` (Python) | 8500 | to build |
| Object engine | `cores/object-detection`, second instance with a COCO config | 8301 | existing code, new config |

The object service already accepts `--config` and `--port`, so a second instance should need only an ONNX export of `yolo26s.pt` and a config file. This must be confirmed by running it. The app reaches both cores over HTTP and never loads their models, as [Conventions](../../CONVENTIONS.md) requires. The RTSP helper in Solavis is a useful reference, but apps do not import from each other, so the needed part is copied.

## Zones

The owner draws two polygons once: **water** and **bank**. Every rule uses them. If the camera moves, the zones are wrong, so the app compares the view with a reference image and reports a shift.

## Event rules

Starting values, all kept in configuration.

| Event | Rule | Common confusion |
|---|---|---|
| Person falls | Torso goes from upright to flat in about 1 s with a fast hip drop, then stays down for 3 s | Sitting, bending to feed fish, gardening |
| Person in water | Feet cross the edge into the water, or the track ends at the edge with a splash. No waiting time | Pond cleaning, a person hidden by a plant |
| Animal in water | Stable animal class and a path into the water | A crawling child, frogs, birds drinking |
| Object in water | Path starts outside the water and ends in it with a splash | Leaves, rain, glare, fish activity |
| Fish out | Path starts in the water, ends on the bank, still there after 5 s | Fish landing back in, frogs |

**Uncertain means urgent.** A large object entering the water without a stable class is treated as a person.

### Person state machine

```mermaid
stateDiagram-v2
  [*] --> Upright
  Upright --> Falling: fast hip drop
  Falling --> Down: torso flat
  Falling --> Upright: recovers
  Down --> Upright: gets up within 3 s
  Down --> FallAlert: down for 3 s
  Upright --> WaterAlert: enters water
  Falling --> WaterAlert: enters water
  Down --> WaterAlert: enters water
```

## Alerts

- **Urgent:** everyone on the list at once, repeated every 20 s until someone presses "I am going", plus a siren at home because phones may be muted or offline.
- **Normal:** one message with a clip. A fish out of the water is repeated.
- **Log only:** visible in the web app.

Telegram is the first channel because it is quick to build. It needs internet access, and clips sent through it leave the home network; the owner must accept that or choose text-only alerts.

**Maintenance mode** pauses water-entry alerts during pond cleaning and ends by itself after 60 minutes.

## Failure must be loud

The app reports a lost stream, a covered or frozen image, a stopped core and a moved camera. A heartbeat checked from **outside** the main computer detects a power or network failure, since a dead computer cannot report itself.

## Stored data

| Record | Main fields |
|---|---|
| `event` | id, type, level, start and alert time, zones, model versions, rule values |
| `clip` | event id, 10 s before and 10 s after, expiry |
| `review` | event id, correct or false, corrected type, reviewer |
| `delivery` | event id, recipient, sent, accepted |

Ordinary video is deleted after 7 days. Storing model versions and rule values with each event makes every result reproducible.

## Camera

- Fixed, not motorised. RTSP or ONVIF, 4 MP or more, 25 fps, H.264, IP66, infrared, PoE preferred, adjustable shutter (about 1/250 s in daylight).
- Mounted 2.5-3.5 m high, angled down, showing the whole pond and at least 1 m of bank.
- A fish should cover at least 40 pixels: `pixels = image width / covered width in metres x fish length in metres`. With 2,560 pixels across 8 m, a 20 cm fish covers 64.
- Default password changed, no port opened to the internet.
