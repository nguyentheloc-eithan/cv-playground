"""Face recognition core. Apps import from here only.

    engine = connect("http://127.0.0.1:8200")   # the service (normal use)
    engine = connect("")                         # models in this process (offline work, tests)
"""
from .client import RemoteFaceEngine, ServiceError
from .engine import VERSION, Face, FaceEngine, load_config, similarity


def connect(url=""):
    return RemoteFaceEngine(url) if url else FaceEngine(load_config())


__all__ = ["VERSION", "Face", "FaceEngine", "RemoteFaceEngine", "ServiceError", "connect", "load_config", "similarity"]
