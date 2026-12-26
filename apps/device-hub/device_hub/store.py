"""Projects on disk: one folder each, with the uploaded files and one JSON file."""
import json
import re
import shutil
import threading
import time
import uuid
from pathlib import Path


class Store:
    def __init__(self, folder):
        self.folder, self.lock = Path(folder), threading.RLock()
        self.folder.mkdir(parents=True, exist_ok=True)

    def _path(self, project_id):
        if not re.fullmatch(r"[0-9a-f]{12}", project_id or ""):
            raise KeyError(project_id)
        return self.folder / project_id

    def create(self, name, form, files):
        project = {"id": uuid.uuid4().hex[:12], "name": name, "created": time.time(), "form": form, "answers": {}, "files": [],
                   "status": "queued", "error": None, "profile": None}
        self._path(project["id"]).mkdir()
        self.save(project)
        return self.add_files(project["id"], files)

    def save(self, project):
        with self.lock:
            path = self._path(project["id"]) / "project.json"
            part = path.with_suffix(".part")
            part.write_text(json.dumps(project, ensure_ascii=False))
            part.replace(path)                                             # never half a file

    def get(self, project_id):
        path = self._path(project_id) / "project.json"
        if not path.is_file():
            raise KeyError(project_id)
        return json.loads(path.read_text())

    def update(self, project_id, **changes):
        with self.lock:
            project = self.get(project_id)
            project.update(changes)
            self.save(project)
            return project

    def add_files(self, project_id, files):
        """files: [(name, bytes)]. Stored under a number, so a name from outside never becomes a path."""
        with self.lock:
            project = self.get(project_id)
            for name, data in files:
                stored = f"doc{len(project['files']) + 1}"
                (self._path(project_id) / stored).write_bytes(data)
                taken, name = {f["name"] for f in project["files"]}, Path(name.replace("\\", "/")).name[:120] or "document"
                while name in taken:
                    name = f"_{name}"
                project["files"].append({"name": name, "stored": stored, "bytes": len(data)})
            project.update(status="queued", error=None)
            self.save(project)
            return project

    def file(self, project_id, number):
        project = self.get(project_id)
        if not 0 <= number < len(project["files"]):
            raise KeyError(number)
        f = project["files"][number]
        return f["name"], self._path(project_id) / f["stored"]

    def delete(self, project_id):
        with self.lock:
            self.get(project_id)
            shutil.rmtree(self._path(project_id))

    def all(self):
        found = []
        for path in self.folder.glob("*/project.json"):
            try:
                found.append(json.loads(path.read_text()))
            except (OSError, ValueError):
                continue                                                   # deleted meanwhile, or damaged: the others still show
        return sorted(found, key=lambda p: -p["created"])
