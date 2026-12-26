"""Document analysis service: this core behind HTTP, on its own port.

    python -m doc_ai.service                  # address from config/service.yaml

GET  /healthz      status, version, whether the optional language model can be used
POST /v1/analyze   form files "document" (one or more) -> one profile of the device
                   ?reader=columns also asks the language model on this computer about unusual tables
"""
import argparse
import threading

from flask import Flask, jsonify, request
from waitress import serve

from . import VERSION
from .assistant import Assistant, AssistantError
from .documents import DocumentError
from .engine import Engine, load_config


def create_app(engine, file_mb=40):
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.config["MAX_CONTENT_LENGTH"] = file_mb * 1024 * 1024
    lock = threading.Lock()                # one analysis at a time

    @app.get("/healthz")
    def health():
        return {"status": "ok", "version": VERSION, "assistant": bool(engine.assistant and engine.assistant.available())}

    @app.post("/v1/analyze")
    def analyze():
        files = [(f.filename or "document", f.read()) for f in request.files.getlist("document")]
        reader = request.args.get("reader", "rules")
        if not files:
            return jsonify(error="Send at least one file in the form field 'document'.", code="no_file"), 400
        if reader not in ("rules", "columns"):
            return jsonify(error="reader must be rules or columns.", code="bad_reader"), 400
        if reader == "columns" and not engine.assistant:
            return jsonify(error="The language model is turned off in config/service.yaml.", code="assistant_off"), 403
        try:
            with lock:
                return engine.analyze(files, reader)
        except DocumentError as e:
            return jsonify(error=str(e), code=e.code, document=e.document), 422
        except AssistantError as e:
            return jsonify(error=str(e), code="assistant_failed"), 502

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error=f"The files are larger than {file_mb} MB.", code="too_large"), 413

    return app


def main():
    parser = argparse.ArgumentParser(description="Document analysis service")
    parser.add_argument("--config", help="settings file (default: config/service.yaml in this core)")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    cfg = load_config(args.config)
    host, port = args.host or cfg["service"]["host"], args.port or cfg["service"]["port"]
    engine = Engine(cfg, Assistant(cfg["assistant"]) if cfg["assistant"]["enabled"] else None)
    print(f"Document analysis {VERSION}: http://{host}:{port}", flush=True)
    serve(create_app(engine, cfg["limits"]["file_mb"]), host=host, port=port, threads=4)


if __name__ == "__main__":
    main()
