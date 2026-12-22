"""Contract test. Runs without the model."""
import cv2
import numpy as np

from pose_ai.service import create_app


class FakeEngine:
    name, device = "fake", "cpu"

    def people(self, image):
        h, w = image.shape[:2]
        return [{"bbox": [0, 0, w, h], "confidence": 0.9, "keypoints": [[1, 2, 0.5]] * 17}]


client = create_app(FakeEngine()).test_client()


def test_health():
    assert client.get("/healthz").json["status"] == "ok"


def test_pose_returns_people():
    body = cv2.imencode(".jpg", np.zeros((20, 30, 3), np.uint8))[1].tobytes()
    people = client.post("/v1/pose", data=body).json["people"]
    assert people[0]["bbox"] == [0, 0, 30, 20]
    assert len(people[0]["keypoints"]) == 17


def test_bad_body_is_rejected():
    assert client.post("/v1/pose", data=b"not an image").status_code == 400
    assert client.post("/v1/pose", data=b"").status_code == 400
