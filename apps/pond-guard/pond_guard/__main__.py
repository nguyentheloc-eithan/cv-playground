"""Pond Guard backend.

    python -m pond_guard              run it (creates config.json on first start)
    python -m pond_guard check        test config.json and the camera, save one picture
    python -m pond_guard report       what the owner has provided so far, and the score on the labelled videos
    python -m pond_guard --demo       run with a drawn demo video instead of the camera
"""
import argparse
import json
import logging
import socket
import sys
import time

from waitress import serve

from .alerts import Alerts
from .api import create_app
from .camera import Camera
from .config import ROOT, ConfigError, ConfigFile
from .pipeline import Pipeline
from .store import Store
from .teach import Profile, judge, overview
from .videos import Videos
from .vision import jpeg


def lan_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.255.255", 9))   # sends nothing; only asks which interface would be used
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def check(config):
    cam = config.data["camera"]
    if cam["source"] == "none":
        print('config.json is fine. No camera yet: set camera.source to "rtsp" when you have one.')
        return 0
    print(f"config.json is fine. Opening {cam['file'] if cam['source'] == 'file' else cam['host'] or 'camera.url'} ...")
    camera = Camera(cam)
    camera.start()
    end = time.monotonic() + cam["timeout_seconds"] + 5
    while time.monotonic() < end and camera.state == "connecting":
        time.sleep(0.2)
    if camera.state != "online":
        print(f"FAILED: {camera.message or 'no answer from the camera'}")
        return 1
    time.sleep(3)
    file = ROOT / "data" / "check.jpg"
    file.parent.mkdir(exist_ok=True)
    file.write_bytes(jpeg(camera.frame, 90))
    h, w = camera.frame.shape[:2]
    print(f"OK: {w}x{h}, about {camera.fps:.0f} frames per second. Picture saved to {file}")
    return 0


def report(config, folder):
    videos = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((folder / "videos").glob("*/meta.json"))]
    data = overview(config, Profile(folder / "profile.json"), videos)
    data["videos"] = [{"id": v["id"], "name": v["name"], "lesson": v["lesson"], "exam": v.get("exam"),
                       **(judge(v) if v.get("truth") is not None else {"truth": "not labelled"})}
                      for v in videos if v.get("lesson")]
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Pond Guard backend")
    parser.add_argument("command", nargs="?", choices=["run", "check", "report"], default="run")
    parser.add_argument("--config", help="settings file (default: config.json in this app)")
    parser.add_argument("--demo", action="store_true", help="use a drawn demo video instead of the camera")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = ConfigFile(args.config)
    except ConfigError as e:
        sys.exit(f"config.json: {e}")
    if args.command == "check":
        sys.exit(check(config))

    folder = ROOT / "data"
    if args.command == "report":
        sys.exit(report(config, folder))
    if args.demo:
        from .demo import make
        folder = folder / "demo"
        config.demo(str(make(folder / "demo.mp4")))
    store = Store(folder)
    alerts = Alerts(config, store)
    pipeline = Pipeline(config, store, alerts)
    videos = Videos(config, pipeline.engines, folder / "videos", pipeline.alarm)
    alerts.start()
    pipeline.start()
    videos.start()
    server = config.data["server"]
    print(f"\nPond Guard is running.\n  Website: http://127.0.0.1:{server['port']}/#token={server['token']}"
          f"\n  App:     address {lan_address()}:{server['port']}, token {server['token']}\n", flush=True)
    app = create_app(config, store, pipeline, alerts, videos, Profile(folder / "profile.json"))
    serve(app, host=server["host"], port=server["port"], threads=24,
          max_request_body_size=int(config.data["uploads"]["max_mb"] * 1024 * 1024) + 1024)


if __name__ == "__main__":
    main()
