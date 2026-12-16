# Core: face recognition

Owner: face AI team (see `docs/OWNERSHIP.md`). One job: find faces, turn them into vectors, compare them.
It knows nothing about users, tenants, alerts or databases, and never imports from an app.

It runs as **its own service on port 8200** (`config/service.yaml`). Apps call it over HTTP and never load its models.

## Run
```bash
cd cores/face-recognition
python3 -m venv .venv
.venv/bin/pip install opencv-python -e ".[service,test]"
.venv/bin/python -m face_ai.service          # http://127.0.0.1:8200
.venv/bin/python -m pytest tests
```
Models: see `models/README.md`.

## HTTP contract (version `VERSION` in `face_ai/engine.py`)
| Call | Body | Answer |
|---|---|---|
| `GET /healthz` | | `status`, `version`, model files |
| `POST /v1/faces` | image (PNG or JPEG) | `faces`: `box` [x, y, w, h] in pixels, `score`, `row` (15 numbers) |
| `POST /v1/vector?row=...` | the same image | `vector`: 128 floats, length 1 |

Vectors from different recognizer models cannot be compared: a model change means everyone registers again.

## Using it from a Python app
```python
from face_ai import connect, similarity
engine = connect("http://127.0.0.1:8200")      # "" runs the models in-process instead
faces = engine.find_faces(image)
vector = engine.face_vector(image, faces[0])
```
`connect` returns an engine with the same methods either way: `find_faces`, `face_vector`, and the image
helpers `sharpness`, `crop_jpeg`, `to_jpeg`. The client sends PNG, so vectors match the in-process ones exactly.
