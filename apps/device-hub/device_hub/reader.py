"""Sends documents to the document analysis core, one project at a time, and keeps the answer."""
import queue
import threading

import requests

# What the core says, in words for the person who uploaded the file.
ERRORS = {
    "empty": "Tệp trống.", "damaged": "Tệp bị hỏng hoặc không đúng định dạng.", "unsupported": "Chưa đọc được loại tệp này. Hãy dùng PDF, Word, Excel hoặc tệp văn bản.",
    "encoding": "Không nhận ra bảng mã của tệp. Hãy lưu lại dạng UTF-8.", "locked": "PDF có mật khẩu. Hãy bỏ mật khẩu rồi tải lại.",
    "too_many_pages": "PDF quá dài. Hãy tách riêng phần API, giao thức và thông số.", "too_big_inside": "Tệp quá lớn sau khi giải nén.", "too_large": "Tệp quá lớn.",
}


class Reader:
    def __init__(self, store, url, use_model=True):
        self.store, self.url, self.use_model = store, url.rstrip("/"), use_model
        self.waiting = queue.Queue()

    def start(self):
        for p in reversed(self.store.all()):                               # stopped in the middle: read again
            if p["status"] in ("queued", "reading"):
                self.waiting.put(p["id"])
        threading.Thread(target=self._loop, daemon=True).start()

    def add(self, project_id):
        self.waiting.put(project_id)

    def health(self):
        try:
            r = requests.get(f"{self.url}/healthz", timeout=2)
            return {"ok": r.ok, "assistant": bool(r.json().get("assistant"))}
        except (requests.RequestException, ValueError):
            return {"ok": False, "assistant": False}

    def _loop(self):
        while True:
            project_id = self.waiting.get()
            try:
                self.read(project_id)
            except KeyError:
                pass                                                       # deleted while waiting
            except Exception as e:                                         # one bad project must not stop the others
                print(f"{project_id}: {type(e).__name__}: {e}", flush=True)
                try:
                    self.store.update(project_id, status="failed", error="Có lỗi khi đọc tài liệu. Hãy thử lại.")
                except KeyError:
                    pass

    def read(self, project_id):
        project = self.store.update(project_id, status="reading", error=None)
        count = len(project["files"])
        files = [("document", (f["name"], self.store.file(project_id, i)[1].read_bytes())) for i, f in enumerate(project["files"])]
        reader = "columns" if self.use_model and self.health()["assistant"] else "rules"
        try:
            r = requests.post(f"{self.url}/v1/analyze", params={"reader": reader}, files=files, timeout=900)
            if r.status_code == 502 and reader != "rules":                  # the model stopped: the rules still work
                r = requests.post(f"{self.url}/v1/analyze", files=files, timeout=900)
            answer = r.json()
        except (requests.RequestException, ValueError):
            return self.store.update(project_id, status="failed", error="Bộ đọc tài liệu chưa chạy. Hãy chạy ./run.sh rồi bấm Đọc lại.")
        if not r.ok:
            name = answer.get("document")
            message = ERRORS.get(answer.get("code"), "Không đọc được tài liệu.")
            return self.store.update(project_id, status="failed", error=f"{name}: {message}" if name else message)
        with self.store.lock:
            if len(self.store.get(project_id)["files"]) != count:          # more files came meanwhile: they are in the queue
                return None
            return self.store.update(project_id, status="ready", profile=answer)
