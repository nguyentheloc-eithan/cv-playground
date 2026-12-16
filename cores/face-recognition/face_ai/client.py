"""Client for the face recognition service. Same methods as FaceEngine, so an app does not care where the models run."""
import cv2
import httpx
import numpy as np

from .engine import Face, ImageTools


class ServiceError(RuntimeError):
    pass


def _png(image):
    ok, buf = cv2.imencode(".png", image, [cv2.IMWRITE_PNG_COMPRESSION, 1])   # lossless: the service sees the same pixels
    if not ok:
        raise ValueError("cannot encode image")
    return buf.tobytes()


class RemoteFaceEngine(ImageTools):
    def __init__(self, url, timeout=10.0, client=None):
        self.url = url.rstrip("/")
        self.http = client or httpx.Client(base_url=self.url, timeout=timeout)

    def _call(self, method, path, **kw):
        try:
            r = self.http.request(method, path, **kw)
        except httpx.HTTPError as e:
            raise ServiceError(f"face recognition service not reachable at {self.url} ({e}). "
                               "Start it: python -m face_ai.service") from e
        if r.status_code != 200:
            raise ServiceError(f"face recognition service error {r.status_code}: {r.text[:200]}")
        return r.json()

    def _post_image(self, path, image, params=None):
        return self._call("POST", path, content=_png(image), params=params, headers={"Content-Type": "image/png"})

    def health(self):
        return self._call("GET", "/healthz")

    def find_faces(self, image):
        return [Face(*f["box"], f["score"], np.asarray(f["row"], np.float32))
                for f in self._post_image("/v1/faces", image)["faces"]]

    def face_vector(self, image, face):
        row = ",".join(repr(float(v)) for v in face.row)
        return np.asarray(self._post_image("/v1/vector", image, {"row": row})["vector"], np.float32)
