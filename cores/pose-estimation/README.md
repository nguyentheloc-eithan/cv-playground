# Core: pose estimation

Image in, people with 17 body points out. A second model marks open water, and a third finds fish and people by name. Runs as its own service on **port 8500** (`config/service.yaml`).
Used by `apps/pond-guard`.

## Run
```bash
cd cores/pose-estimation
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt     # Python 3.10 or newer
.venv/bin/python -m pose_ai.service                                       # downloads the models on first start
.venv/bin/python -m pytest
```

## HTTP contract
| Call | Body | Answer |
|---|---|---|
| `GET /healthz` | | `status`, `model`, `device`, `version` |
| `POST /v1/pose` | image (JPEG or PNG) | `people`: `bbox` [x, y, w, h] in pixels, `confidence`, `keypoints`: 17 of [x, y, confidence] in COCO order |
| `POST /v1/water` | image (JPEG or PNG) | PNG of the same size: 255 where there is open water, 0 elsewhere |
| `POST /v1/find` | image (JPEG or PNG) | `things`: `kind` (fish, person, child, other), `name`, `confidence`, `bbox` |

COCO order: nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles; left before right.

## Model
`yolo26s-pose` from Ultralytics (AGPL-3.0), 62.9 mAP on COCO keypoints, and `yolo26m-sem-ade20k` (AGPL-3.0),
trained on ADE20K, for water, and `yoloe-26l-seg` (AGPL-3.0) for
finding things by name; change the names with `tools/make_prompts.py`. The downloads are checked against the SHA-256
in the config before they are loaded. The service does not check who is calling: keep it on `127.0.0.1`.
