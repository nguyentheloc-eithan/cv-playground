"""HTTP API and website (Flask). Every /api call needs the token: the app sends `Authorization: Bearer <token>`,
the website gets a cookie from /api/login because pictures and videos in a page cannot send that header."""
import hmac
import sys
import time
from pathlib import Path

import requests
from flask import Flask, Response, jsonify, request, send_file

from .config import ConfigError
from .teach import CAUTIOUS, Profile, TeachError, overview
from .videos import VideoError

COOKIE = "pond_guard"
# The website can switch the siren on and off, but never choose the command that is run.
SIREN = ["afplay", "/System/Library/Sounds/Sosumi.aiff"] if sys.platform == "darwin" else []


def create_app(config, store, pipeline, alerts, videos, profile=None):
    profile = profile or Profile(store.folder / "profile.json")
    app = Flask(__name__, static_folder=str(Path(__file__).parent / "web"), static_url_path="/web")
    app.json.ensure_ascii = False
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

    def fail(status, message):
        return jsonify(error=message), status

    @app.before_request
    def authorize():
        if not request.path.startswith("/api/") or request.path == "/api/login":
            return None
        given = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        return None if right(given or request.cookies.get(COOKIE, "")) else fail(401, "wrong or missing token")

    def right(token):
        return hmac.compare_digest(token.encode(), config.data["server"]["token"].encode())

    @app.after_request
    def protect(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if response.mimetype == "text/html":
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'")
        return response

    @app.get("/")
    def website():
        return app.send_static_file("index.html")

    @app.post("/api/login")
    def login():
        token = str((request.get_json(silent=True) or {}).get("token", ""))
        if not right(token):
            time.sleep(0.5)
            return fail(401, "wrong token")
        response = jsonify(ok=True)
        response.set_cookie(COOKIE, token, max_age=90 * 86400, httponly=True, samesite="Strict")
        return response

    @app.get("/healthz")
    def health():
        return {"status": "ok", "service": "pond-guard"}

    @app.get("/api/status")
    def status():
        return pipeline.status()

    @app.get("/api/snapshot.jpg")
    def snapshot():
        got = pipeline.picture(0)
        return Response(got[1], mimetype="image/jpeg") if got else fail(503, "no picture from the camera yet")

    @app.get("/api/live.mjpg")
    def live():
        def parts():
            seq = 0
            while True:
                started = time.monotonic()
                got = pipeline.picture(seq)
                if got:
                    seq = got[0]
                    yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(got[1])).encode()
                           + b"\r\n\r\n" + got[1] + b"\r\n")
                    time.sleep(max(0, 1 / config.data["live"]["fps"] - (time.monotonic() - started)))
                else:
                    seq = 0                     # the camera may have been replaced
                    yield b"\r\n"               # lets the server notice a viewer that left
        return Response(parts(), mimetype="multipart/x-mixed-replace; boundary=frame",
                        headers={"Cache-Control": "no-store"})

    @app.post("/api/maintenance")
    def maintenance():
        minutes = (request.get_json(silent=True) or {}).get("minutes")
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not 0 <= minutes <= 240:
            return fail(400, "minutes must be 0 to 240")
        pipeline.set_maintenance(minutes)
        return pipeline.status()

    @app.post("/api/test-alert")
    def test_alert():
        got = pipeline.picture(0, timeout=1)
        event = store.add("test", "urgent", {}, got[1] if got else None)
        alerts.send(event)
        return event

    @app.get("/api/events")
    def events():
        return store.list(request.args.get("before", type=int), request.args.get("limit", 50, type=int))

    @app.post("/api/events/<int:event_id>/ack")
    def ack(event_id):
        name = str((request.get_json(silent=True) or {}).get("name", "")).strip()[:40]
        row = store.ack(event_id, name or "?")
        pipeline.answered(row)
        return row or fail(404, "no such event")

    @app.post("/api/events/<int:event_id>/review")
    def review(event_id):
        correct = (request.get_json(silent=True) or {}).get("correct")
        if not isinstance(correct, bool):
            return fail(400, "correct must be true or false")
        return store.review(event_id, correct) or fail(404, "no such event")

    @app.get("/api/events/<int:event_id>/<any('snapshot.jpg', 'clip.mp4'):name>")
    def media(event_id, name):
        file = store.file(event_id, name.rsplit(".", 1)[1])
        if not file.exists():
            return fail(404, "not saved (yet)")
        return send_file(file, conditional=True)

    # ---- uploaded videos
    @app.errorhandler(VideoError)
    def video_error(e):
        return fail(e.status, str(e))

    @app.get("/api/videos")
    def list_videos():
        return videos.list()

    @app.post("/api/videos")
    def upload():
        """The body is the video file itself; ?name= is its name. Analysis starts by itself."""
        request.max_content_length = int(config.data["uploads"]["max_mb"] * 1024 * 1024)
        return videos.add(request.args.get("name", ""), request.stream, request.args.get("lesson")), 201

    @app.get("/api/videos/<video_id>")
    def get_video(video_id):
        return videos.get(video_id)

    @app.delete("/api/videos/<video_id>")
    def delete_video(video_id):
        videos.delete(video_id)
        return {"ok": True}

    @app.post("/api/videos/<video_id>/teach")
    def teach_video(video_id):
        return videos.teach(video_id, body())

    @app.post("/api/videos/<video_id>/analyze")
    def analyze(video_id):
        return videos.analyze(video_id)

    @app.post("/api/videos/<video_id>/cancel")
    def cancel(video_id):
        return videos.cancel(video_id)

    @app.get("/api/videos/<video_id>/<any('first.jpg', 'preview.jpg', 'result.mp4'):name>")
    def video_file(video_id, name):
        response = send_file(videos.file(video_id, name), conditional=True)
        response.headers["Cache-Control"] = "no-cache"
        return response

    # ---- what the owner tells the system
    @app.errorhandler(TeachError)
    @app.errorhandler(ConfigError)
    def teach_error(e):
        return fail(400, str(e))

    def body():
        given = request.get_json(silent=True)
        return given if isinstance(given, dict) else {}

    @app.get("/api/teach")
    def teach():
        return {**overview(config, profile, videos.list()), "can_siren": bool(SIREN)}

    @app.put("/api/teach/profile")
    def save_profile():
        return profile.save(body())

    @app.post("/api/teach/sensitivity")
    def set_sensitivity():
        level = body().get("level")
        if level not in ("normal", "cautious"):
            return fail(400, "level: normal, cautious")
        config.update("rules", CAUTIOUS if level == "cautious" else {k: config.example["rules"][k] for k in CAUTIOUS})
        pipeline.apply_config(False)
        return teach()

    @app.post("/api/teach/recheck")
    def recheck():
        return {"videos": videos.recheck()}

    @app.post("/api/teach/alerts")
    def set_alerts():
        given, old = body(), config.data["alerts"]
        telegram = dict(old["telegram"])
        if isinstance(given.get("bot_token"), str) and given["bot_token"].strip():
            telegram["bot_token"] = given["bot_token"].strip()
        if isinstance(given.get("chats"), list):
            telegram["chat_ids"] = [c for c in given["chats"] if isinstance(c, (int, str)) and not isinstance(c, bool)][:20]
        for key, name in (("telegram", "enabled"), ("send_photo", "send_photo")):
            if isinstance(given.get(key), bool):
                telegram[name] = given[key]
        change = {"telegram": telegram}
        if isinstance(given.get("siren"), bool) and given["siren"] != bool(old["siren_command"]):
            change["siren_command"] = SIREN if given["siren"] else []
        config.update("alerts", change)
        return teach()

    @app.post("/api/teach/telegram-chats")
    def telegram_chats():
        """People who have written to the bot, so that nobody has to look up a chat number."""
        token = config.data["alerts"]["telegram"]["bot_token"]
        if not token:
            return fail(400, "no bot token yet")
        try:
            answer = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=10)
            found = answer.json().get("result", []) if answer.ok else None
        except (requests.RequestException, ValueError):     # the message would hold the token
            found = None
        if found is None:
            return fail(502, "Telegram did not accept the token or cannot be reached")
        chats = {}
        for update in found:
            chat = (update.get("message") or {}).get("chat") or {}
            if "id" in chat:
                chats[chat["id"]] = chat.get("title") or " ".join(filter(None, (chat.get("first_name"), chat.get("last_name")))) or str(chat["id"])
        return jsonify([{"id": i, "name": n} for i, n in chats.items()])

    @app.post("/api/teach/camera")
    def set_camera():
        given = body()
        change = {k: given[k].strip() for k in ("host", "path", "username") if isinstance(given.get(k), str)}
        if isinstance(given.get("password"), str) and given["password"]:
            change["password"] = given["password"]
        if isinstance(given.get("on"), bool):
            change["source"] = "rtsp" if given["on"] else "none"
        before = config.data["camera"]
        config.update("camera", change)
        if config.data["camera"] != before:
            pipeline.apply_config(True)
        return teach()

    return app
