"""Face recognition service: this core's models behind HTTP, on their own port.

    python -m face_ai.service                       # address and models from config/service.yaml
    python -m face_ai.service --host 0.0.0.0 --port 8200

GET  /healthz                 status, contract version, model files
POST /v1/faces                body: image (PNG or JPEG)  -> {"faces": [{"box", "score", "row"}]}
POST /v1/vector?row=a,b,...   body: the same image, row: one face's "row" -> {"vector": [128 floats]}
"""
import argparse
import threading
from pathlib import Path

import cv2
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .engine import VERSION, Face, FaceEngine, load_config


def create_app(engine=None, config=None):
    cfg = config or load_config()
    engine = engine or FaceEngine(cfg)
    lock = threading.Lock()                # the OpenCV models are not thread-safe
    app = FastAPI(title="Face recognition", version=VERSION)

    async def read_image(request):
        img = cv2.imdecode(np.frombuffer(await request.body(), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(400, "body is not an image")
        return img

    def locked(fn, *args):
        with lock:
            return fn(*args)

    @app.get("/healthz")
    def health():
        files = {k: Path(v).name for k, v in cfg["models"].items() if k.endswith("_file")}
        return {"status": "ok", "version": VERSION, "models": files}

    @app.post("/v1/faces")
    async def faces(request: Request):
        found = await run_in_threadpool(locked, engine.find_faces, await read_image(request))
        return {"faces": [{"box": [f.x, f.y, f.w, f.h], "score": f.score, "row": [float(v) for v in f.row]}
                          for f in found]}

    @app.post("/v1/vector")
    async def vector(request: Request, row: str):
        try:
            values = np.array([float(v) for v in row.split(",")], np.float32)
        except ValueError:
            raise HTTPException(400, "row must be comma-separated numbers")
        if values.size != 15:
            raise HTTPException(400, "row must have 15 numbers (one face from /v1/faces)")
        face = Face(*(float(v) for v in values[:4]), float(values[14]), values)
        vec = await run_in_threadpool(locked, engine.face_vector, await read_image(request), face)
        return {"vector": vec.tolist(), "version": VERSION}

    return app


def main():
    parser = argparse.ArgumentParser(description="Face recognition service")
    parser.add_argument("--config", help="settings file (default: config/service.yaml in this core)")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    cfg = load_config(args.config)
    host, port = args.host or cfg["service"]["host"], args.port or cfg["service"]["port"]
    print(f"Face recognition service {VERSION}: http://{host}:{port}")
    uvicorn.run(create_app(config=cfg), host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
