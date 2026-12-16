"""Run the face recognition core's service for the tests, the way the app uses it in production."""
import os
import socket
import threading
import time

import pytest
import uvicorn

from face_ai import load_config
from face_ai.engine import ROOT


@pytest.fixture(scope="session", autouse=True)
def face_ai_service():
    if not (ROOT / load_config()["models"]["recognizer_file"]).exists():
        yield                                   # no models: tests that need faces fail with a clear error
        return
    from face_ai.service import create_app
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    os.environ["FACE_AI_URL"] = f"http://127.0.0.1:{port}"
    yield
    server.should_exit = True
    thread.join(5)
