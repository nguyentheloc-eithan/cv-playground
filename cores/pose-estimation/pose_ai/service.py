"""Pose estimation service: this core's models behind HTTP, on its own port.

    python -m pose_ai.service                 # address and model from config/service.yaml

GET  /healthz    status, model, device, version
POST /v1/pose    body: image (JPEG or PNG) -> {"people": [{"bbox", "confidence", "keypoints"}]}
POST /v1/water   body: image (JPEG or PNG) -> PNG of the same size, 255 where there is open water
"""
import argparse
import threading

import cv2
import numpy as np
from flask import Flask, Response, jsonify, request
from waitress import serve

from .engine import VERSION, PoseEngine, load_config
from .water import WaterEngine


def create_app(engine, water):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
    lock = threading.Lock()                # one prediction at a time

    @app.get("/healthz")
    def health():
        return {"status": "ok", "model": engine.name, "water_model": water.name, "device": engine.device, "version": VERSION}

    def picture():
        data = np.frombuffer(request.get_data(), np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None

    @app.post("/v1/pose")
    def pose():
        image = picture()
        if image is None:
            return jsonify(error="body is not an image"), 400
        with lock:
            return {"people": engine.people(image), "model": engine.name, "version": VERSION}

    @app.post("/v1/water")
    def open_water():
        image = picture()
        if image is None:
            return jsonify(error="body is not an image"), 400
        with lock:
            mask = water.mask(image)
        return Response(cv2.imencode(".png", mask)[1].tobytes(), mimetype="image/png")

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
    water = WaterEngine(cfg)
    blank = np.zeros((640, 640, 3), np.uint8)
    engine.people(blank)                                    # warm up, so the first real frame is fast
    water.mask(blank)
    print(f"Pose service {VERSION}: http://{host}:{port} on {engine.device}", flush=True)
    serve(create_app(engine, water), host=host, port=port, threads=4)


if __name__ == "__main__":
    main()
