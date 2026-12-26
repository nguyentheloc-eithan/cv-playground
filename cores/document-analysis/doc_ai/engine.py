"""Documents in, one profile out."""
from pathlib import Path

import yaml

from . import profile, rules, specs
from .documents import DocumentError, open_document

DEFAULT = Path(__file__).parent.parent / "config" / "service.yaml"


def load_config(path=None):
    return yaml.safe_load(Path(path or DEFAULT).read_text())


class Engine:
    def __init__(self, cfg, assistant=None):
        self.max_pages, self.assistant = cfg["limits"]["pages"], assistant

    def analyze(self, files, reader="rules"):
        """files: [(name, bytes)]. Raises DocumentError or AssistantError with a message for people."""
        documents = []
        for name, data in files:
            try:
                documents.append(open_document(name, data, self.max_pages))
            except DocumentError as e:
                e.document = name
                raise
        profiles = []
        for doc in documents:
            exact = specs.read(doc)
            found = exact or rules.read(doc, self.assistant.columns if reader == "columns" and self.assistant else None)
            if exact:                                # the words around it still say what the device is
                extra = rules.words(doc)
                found["kinds"], found["topics"] = extra["kinds"], {**extra["topics"], **found["topics"]}
            if reader in ("model", "both") and not exact and self.assistant:
                read = self.assistant.read(doc)
                found = read if reader == "model" else profile.merge([found, read])
            for page in doc.unread:
                found["warnings"].append({"code": "unread_page", "document": doc.name, "page": page})
            found["documents"] = [{"name": doc.name, "format": doc.format, "pages": len(doc.pages) if doc.pages[0].number else None,
                                   "characters": len(doc.text), "scanned_pages": doc.scanned, "reader": "exact" if exact else
                                   reader if self.assistant else "rules"}]
            profiles.append(found)
        # A machine-readable description is the most reliable source, so its names win.
        profiles.sort(key=lambda p: p["documents"][0]["reader"] != "exact")
        return profile.merge(profiles)
