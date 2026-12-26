"""Device Hub backend: projects, documents, the assessment, and the website. It never connects to a device."""
import argparse
import os
from pathlib import Path

import yaml
from flask import Flask, Response, jsonify, request, send_file, send_from_directory
from waitress import serve

from . import insights, planner, thing
from .reader import Reader
from .store import Store

APP = Path(__file__).parent.parent
TEXT_FIELDS = ("name", "kind", "protocol", "host")
YES_FIELDS = ("has_device", "has_access", "reachable")
FILE_MB, FILES = 40, 12


def clean_form(raw, platform):
    """What a person typed about the device. Raises ValueError with a message for that person."""
    form = {k: str(raw.get(k) or "").strip()[:120] for k in TEXT_FIELDS}
    form.update({k: raw.get(k) in (True, "1", "true", "on") for k in YES_FIELDS})
    port = str(raw.get("port") or "").strip()
    if port and not (port.isdigit() and 1 <= int(port) <= 65535):
        raise ValueError("Cổng mạng phải là số từ 1 đến 65535.")
    if form["kind"] and form["kind"] not in platform["kinds"] or form["protocol"] and form["protocol"] not in platform["protocols"]:
        raise ValueError("Loại thiết bị hoặc giao thức không có trong danh sách.")
    return {**form, "port": int(port) if port else None}


def create_app(store, reader, platform):
    app = Flask(__name__, static_folder=None)
    app.json.ensure_ascii, app.json.sort_keys = False, False
    app.config["MAX_CONTENT_LENGTH"] = FILE_MB * 1024 * 1024

    def fail(message, status):
        return jsonify(error=message), status

    def view(project, full=True):
        result = planner.assess(project["profile"], platform, project["answers"], project["form"]) if project["profile"] else None
        out = {k: project[k] for k in ("id", "name", "created", "status", "error", "form", "answers")}
        out["files"] = [{"name": f["name"], "bytes": f["bytes"]} for f in project["files"]]
        if not full:
            out["summary"] = result and {k: result[k] for k in ("score", "level", "verdict", "kind_title", "protocol_title")} | {"missing": len(result["missing"])}
            return out
        profile = project["profile"]
        out["result"] = result
        out["profile"] = profile and {k: profile[k] for k in ("operations", "fields", "settings", "endpoints", "documents", "warnings")}
        return out

    @app.before_request
    def only_this_computer():
        # No login, so a web page elsewhere must not be able to use this app through the person's browser.
        if request.host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            return fail("Chỉ mở được trên máy này.", 403)
        if request.method not in ("GET", "HEAD") and request.headers.get("X-Device-Hub") != "1":
            return fail("Yêu cầu không đến từ trang Device Hub.", 403)

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        return r

    @app.errorhandler(KeyError)
    def missing(_):
        return fail("Không tìm thấy.", 404)

    @app.errorhandler(ValueError)
    def wrong(e):
        return fail(str(e), 400)

    @app.errorhandler(413)
    def large(_):
        return fail(f"Tổng dung lượng tối đa {FILE_MB} MB mỗi lần tải.", 413)

    @app.get("/")
    def page():
        return send_from_directory(APP / "device_hub" / "web", "index.html")

    @app.get("/<path:name>")
    def asset(name):
        return send_from_directory(APP / "device_hub" / "web", name)

    @app.get("/healthz")
    def health():
        return {"status": "ok", "document_ai": reader.health()}

    @app.get("/api/platform")
    def catalogue():
        return {"protocols": [{"id": k, **v} for k, v in platform["protocols"].items()],
                "kinds": [{"id": k, "title": v["title"], "moves": bool(v.get("moves")), "capabilities": [c["name"] for c in v["capabilities"]]} for k, v in platform["kinds"].items()],
                "reader": reader.health()}

    @app.get("/api/samples/<name>")
    def sample(name):
        return send_from_directory(APP / "samples", name, mimetype="text/plain")

    @app.get("/api/projects")
    def projects():
        return jsonify([view(p, full=False) for p in store.all()])

    @app.get("/api/fleet")
    def fleet():
        ready = [(p, planner.assess(p["profile"], platform, p["answers"], p["form"])) for p in store.all() if p["profile"]]
        return insights.fleet([(p["id"], r["name"] or p["name"], r) for p, r in ready], platform)

    def sent_files():
        files = [(f.filename or "document", f.read()) for f in request.files.getlist("document") if f.filename]
        text = (request.form.get("text") or "").strip()
        if text:
            files.append(("ghi-chu.txt", text.encode()))
        if len(files) > FILES:
            raise ValueError(f"Mỗi lần tối đa {FILES} tệp.")
        return files

    @app.post("/api/projects")
    def create():
        form, files = clean_form(request.form, platform), sent_files()
        if not files:
            raise ValueError("Hãy thêm ít nhất một tài liệu hoặc dán nội dung.")
        project = store.create(form["name"] or files[0][0].rsplit(".", 1)[0][:80], form, files)
        reader.add(project["id"])
        return view(project), 201

    @app.get("/api/projects/<project_id>")
    def one(project_id):
        return view(store.get(project_id))

    @app.patch("/api/projects/<project_id>")
    def change(project_id):
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise ValueError("Dữ liệu gửi lên không đúng.")
        with store.lock:
            project = store.get(project_id)
            changes = {}
            if isinstance(body.get("form"), dict):
                changes["form"] = clean_form({**project["form"], **body["form"]}, platform)
                changes["name"] = changes["form"]["name"] or project["name"]
            if isinstance(body.get("answers"), dict):
                given = {k: str(v or "").strip()[:500] for k, v in body["answers"].items() if k in planner.ANSWERABLE}
                if given.get("protocol") and given["protocol"] not in platform["protocols"]:
                    raise ValueError("Giao thức không có trong danh sách.")
                changes["answers"] = {k: v for k, v in {**project["answers"], **given}.items() if v}
            return view(store.update(project_id, **changes))

    @app.delete("/api/projects/<project_id>")
    def delete(project_id):
        store.delete(project_id)
        return "", 204

    @app.post("/api/projects/<project_id>/documents")
    def more(project_id):
        files = sent_files()
        if len(store.get(project_id)["files"]) + len(files) > 3 * FILES:
            raise ValueError("Dự án đã có quá nhiều tài liệu.")
        project = store.add_files(project_id, files)                       # without files: read the same ones again
        reader.add(project_id)
        return view(project)

    @app.get("/api/projects/<project_id>/documents/<int:number>")
    def document(project_id, number):
        name, path = store.file(project_id, number)
        pdf = path.open("rb").read(5) == b"%PDF-"
        # A document from outside is shown as PDF or plain text, never as a web page.
        r = send_file(path, mimetype="application/pdf" if pdf else "text/plain; charset=utf-8", download_name=name)
        r.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'" if pdf else "sandbox; default-src 'none'"
        return r

    def finished(project_id):
        project = store.get(project_id)
        if not project["profile"]:
            raise ValueError("Tài liệu chưa đọc xong.")
        return project, planner.assess(project["profile"], platform, project["answers"], project["form"])

    @app.get("/api/projects/<project_id>/report.md")
    def report(project_id):
        return Response(planner.markdown(*finished(project_id)), mimetype="text/markdown", headers={"Content-Disposition": "attachment; filename=bao-cao-tich-hop.md"})

    @app.get("/api/projects/<project_id>/thing.json")
    def thing_description(project_id):
        project, result = finished(project_id)
        r = jsonify(thing.describe(project, result, project["profile"]))
        r.headers["Content-Disposition"] = "attachment; filename=thing-description.json"
        return r

    return app


def main():
    parser = argparse.ArgumentParser(description="Device Hub")
    parser.add_argument("--config", default=APP / "config" / "config.yaml")
    args = parser.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())
    platform = yaml.safe_load((APP / "config" / "platform.yaml").read_text())
    store = Store(APP / cfg["data"])
    reader = Reader(store, os.environ.get("DOCUMENT_AI_URL") or cfg["document_ai_url"], cfg.get("use_model", True))
    reader.start()
    host, port = cfg["server"]["host"], cfg["server"]["port"]
    print(f"Device Hub: http://{host}:{port}", flush=True)
    serve(create_app(store, reader, platform), host=host, port=port, threads=8)


if __name__ == "__main__":
    main()
