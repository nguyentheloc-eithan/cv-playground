"""Contract test. Runs without the model."""
import cv2
import numpy as np

from pose_ai.service import create_app


class FakeEngine:
    name, device = "fake", "cpu"

    def people(self, image):
        h, w = image.shape[:2]
        return [{"bbox": [0, 0, w, h], "confidence": 0.9, "keypoints": [[1, 2, 0.5]] * 17}]


class FakeWater:
    name = "fake-water"

    def mask(self, image):
        mask = np.zeros(image.shape[:2], np.uint8)
        mask[10:] = 255
        return mask


class FakeFinder:
    name = "fake-finder"

    def find(self, image):
        return [{"kind": "fish", "name": "koi fish", "confidence": 0.8, "bbox": [1, 2, 3, 4]}]


client = create_app(FakeEngine(), FakeWater(), FakeFinder()).test_client()


def test_health():
    assert client.get("/healthz").json["status"] == "ok"


def test_pose_returns_people():
    body = cv2.imencode(".jpg", np.zeros((20, 30, 3), np.uint8))[1].tobytes()
    people = client.post("/v1/pose", data=body).json["people"]
    assert people[0]["bbox"] == [0, 0, 30, 20]
    assert len(people[0]["keypoints"]) == 17


def test_water_returns_a_mask_of_the_same_size():
    body = cv2.imencode(".jpg", np.zeros((20, 30, 3), np.uint8))[1].tobytes()
    res = client.post("/v1/water", data=body)
    mask = cv2.imdecode(np.frombuffer(res.data, np.uint8), cv2.IMREAD_GRAYSCALE)
    assert mask.shape == (20, 30) and mask[5].max() == 0 and mask[15].min() == 255


def test_find_returns_things():
    body = cv2.imencode(".jpg", np.zeros((20, 30, 3), np.uint8))[1].tobytes()
    assert client.post("/v1/find", data=body).json["things"][0]["kind"] == "fish"
    assert client.post("/v1/find", data=b"x").status_code == 400


def test_bad_body_is_rejected():
    assert client.post("/v1/water", data=b"not an image").status_code == 400
    assert client.post("/v1/pose", data=b"not an image").status_code == 400
    assert client.post("/v1/pose", data=b"").status_code == 400
