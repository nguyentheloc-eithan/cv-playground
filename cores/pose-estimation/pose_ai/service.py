"""Pose estimation service: this core's model behind HTTP, on its own port.

    python -m pose_ai.service                 # address and model from config/service.yaml

GET  /healthz    status, model, device, version
POST /v1/pose    body: image (JPEG or PNG) -> {"people": [{"bbox", "confidence", "keypoints"}]}
"""
import argparse
import threading

import cv2
import numpy as np
from flask import Flask, jsonify, request
from waitress import serve

from .engine import VERSION, PoseEngine, load_config


def create_app(engine):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
    lock = threading.Lock()                # one prediction at a time

    @app.get("/healthz")
    def health():
        return {"status": "ok", "model": engine.name, "device": engine.device, "version": VERSION}

    @app.post("/v1/pose")
    def pose():
        data = np.frombuffer(request.get_data(), np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
        if image is None:
            return jsonify(error="body is not an image"), 400
        with lock:
            return {"people": engine.people(image), "model": engine.name, "version": VERSION}

    return app


def main():
    parser = argparse.ArgumentParser(description="Pose estimation service")
    parser.add_argument("--config", help="settings file (default: config/service.yaml in this core)")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    cfg = load_config(args.config)
    host, port = args.host or cfg["service"]["host"], args.port or cfg["service"]["port"]
    engine = PoseEngine(cfg)
    engine.people(np.zeros((640, 640, 3), np.uint8))       # warm up, so the first real frame is fast
    print(f"Pose service {VERSION}: http://{host}:{port} on {engine.device}", flush=True)
    serve(create_app(engine), host=host, port=port, threads=4)


if __name__ == "__main__":
    main()
