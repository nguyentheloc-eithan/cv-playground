"""The contract apps rely on. A new model or engine must pass these unchanged."""
from pathlib import Path

import numpy as np
import pytest

from face_ai import VERSION, Face, FaceEngine, RemoteFaceEngine, ServiceError, load_config, similarity

ROOT = Path(__file__).resolve().parents[1]
HAVE_MODELS = (ROOT / load_config()["models"]["recognizer_file"]).exists()
needs_models = pytest.mark.skipif(not HAVE_MODELS, reason="models not downloaded")


def test_similarity_of_unit_vectors():
    a, b = np.array([1.0, 0.0]), np.array([0.0, 1.0])
    assert similarity(a, a) == 1.0 and similarity(a, b) == 0.0


def test_face_size_and_frontal_yaw():
    row = np.zeros(15, dtype=np.float32)
    row[4], row[6], row[8] = 10, 30, 20          # eyes and a centred nose
    face = Face(0, 0, 40, 60, 0.9, row)
    assert face.size == 40 and face.yaw == 0.0


def test_unreachable_service_gives_a_clear_error():
    with pytest.raises(ServiceError, match="not reachable"):
        RemoteFaceEngine("http://127.0.0.1:9", timeout=1).find_faces(np.zeros((8, 8, 3), np.uint8))


@needs_models
def test_blank_image_has_no_faces():
    assert FaceEngine().find_faces(np.zeros((240, 320, 3), dtype=np.uint8)) == []


@needs_models
def test_service_gives_the_same_vectors_as_local_models():
    from fastapi.testclient import TestClient

    from face_ai.service import create_app
    local = FaceEngine()
    image = np.random.default_rng(0).integers(0, 255, (240, 320, 3), dtype=np.uint8)
    row = np.array([100, 60, 120, 140, 140, 110, 180, 110, 160, 130, 145, 160, 175, 160, 0.9], np.float32)
    face = Face(100, 60, 120, 140, 0.9, row)
    with TestClient(create_app(local)) as http:
        remote = RemoteFaceEngine("http://testserver", client=http)
        assert remote.health()["version"] == VERSION
        assert len(remote.find_faces(image)) == len(local.find_faces(image))
        assert np.array_equal(remote.face_vector(image, face), local.face_vector(image, face))
        assert http.post("/v1/faces", content=b"not an image").status_code == 400
