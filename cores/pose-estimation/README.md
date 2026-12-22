# Core: pose estimation

One job: image in, people with 17 body points out. Runs as its own service on **port 8500** (`config/service.yaml`).
Used by `apps/pond-guard`.

## Run
```bash
cd cores/pose-estimation
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt     # Python 3.10 or newer
.venv/bin/python -m pose_ai.service                                       # downloads the model on first start
.venv/bin/python -m pytest
```

## HTTP contract
| Call | Body | Answer |
|---|---|---|
| `GET /healthz` | | `status`, `model`, `device`, `version` |
| `POST /v1/pose` | image (JPEG or PNG) | `people`: `bbox` [x, y, w, h] in pixels, `confidence`, `keypoints`: 17 of [x, y, confidence] in COCO order |

COCO order: nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles; left before right.

## Model
`yolo26s-pose` from Ultralytics (AGPL-3.0), 62.9 mAP on COCO keypoints. The download is checked against the SHA-256
in the config before it is loaded. The service does not check who is calling: keep it on `127.0.0.1`.
