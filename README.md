# Computer Vision Playground

Personal computer vision lab. One repo, many self-contained projects, grouped by **task**.

## Layout

```
cores/<engine>/    the system's engines (AI), each its own service: contract, code, training, models
apps/<app>/        products, each with its own backend, calling the engines over HTTP
docs/              documents for the whole repo, with one viewer
infra/             infrastructure notes
```

## Cores

| Core | What | Status |
| ---- | ---- | ------ |
| [face-recognition](cores/face-recognition) | Face detection and matching | working |
| [object-detection](cores/object-detection) | Drone detection service (pretrained YOLO26s drone model) | working, own model in training |
| [pose-estimation](cores/pose-estimation) | People with 17 body points | working |
| [document-analysis](cores/document-analysis) | Hardware document analysis | working |

## Apps

| App | What | Stack | Status |
| --- | ---- | ----- | ------ |
| [solavis](apps/solavis) | Gate camera and face register: backend, web and mobile apps | Python, Flutter | MVP |
| [uav-defense](apps/uav-defense) | UAV detection console (image and video upload), later localization and tracking | C++, HTML/JS | early development |
| [pond-guard](apps/pond-guard) | Garden pond camera: falls, fish out of the water, anything falling in | Python (Flask), Flutter, HTML/JS | first version, video upload; no camera yet |
| [device-hub](apps/device-hub) | Device documents in; integration score, gaps, next steps and plan out, plus driver priorities and automation ideas across devices | Python (Flask), HTML/JS | first version, nothing connects to a device |
| [smart-home](apps/smart-home) | Home app: control devices one by one or in groups, users with permissions, timers, alerts, and a check of other makers' devices with Device Hub's data | Flutter (iOS, Android) | interface only, sample data |

Services and ports: [docs/SERVICES.md](docs/SERVICES.md). Who owns what: [docs/OWNERSHIP.md](docs/OWNERSHIP.md). How to add things: [docs/CONVENTIONS.md](docs/CONVENTIONS.md).

## License

AGPL-3.0, see [LICENSE](LICENSE) (some projects depend on AGPL components such as Ultralytics).

## Docs

All documents are markdown, shown by one viewer in `docs/`. From the repo root:

```
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open <http://127.0.0.1:8000/docs/>. To add a project, see [docs/CONVENTIONS.md](docs/CONVENTIONS.md#documents).
