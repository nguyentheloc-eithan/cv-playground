"""Events in SQLite; snapshots and clips as files beside it."""
import json
import sqlite3
import threading
import time

FIELDS = "id, type, level, time, detail, snapshot, clip, acked_by, acked_at, correct"


class Store:
    def __init__(self, folder):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(folder / "events.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS event (
            id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT NOT NULL, level TEXT NOT NULL, time REAL NOT NULL,
            detail TEXT NOT NULL, snapshot INTEGER NOT NULL DEFAULT 0, clip INTEGER NOT NULL DEFAULT 0,
            acked_by TEXT, acked_at REAL, correct INTEGER)""")
        self.db.commit()

    def _run(self, sql, args=()):
        with self.lock:
            cursor = self.db.execute(sql, args)
            rows = cursor.fetchall()
            self.db.commit()
            return cursor, rows

    @staticmethod
    def _event(row):
        event = dict(row)
        event["detail"] = json.loads(event["detail"])
        event["snapshot"], event["clip"] = bool(event["snapshot"]), bool(event["clip"])
        event["correct"] = None if event["correct"] is None else bool(event["correct"])
        return event

    def file(self, event_id, kind):
        return self.folder / f"{int(event_id)}.{kind}"

    def add(self, type, level, detail, jpeg=None):
        cursor, _ = self._run("INSERT INTO event (type, level, time, detail, snapshot) VALUES (?, ?, ?, ?, ?)",
                              (type, level, time.time(), json.dumps(detail), int(jpeg is not None)))
        if jpeg is not None:
            self.file(cursor.lastrowid, "jpg").write_bytes(jpeg)
        return self.get(cursor.lastrowid)

    def get(self, event_id):
        rows = self._run(f"SELECT {FIELDS} FROM event WHERE id = ?", (event_id,))[1]
        return self._event(rows[0]) if rows else None

    def list(self, before=None, limit=50):
        rows = self._run(f"SELECT {FIELDS} FROM event WHERE id < ? ORDER BY id DESC LIMIT ?",
                         (before or 2**62, max(1, min(limit, 200))))[1]
        return [self._event(r) for r in rows]

    def latest(self):
        """Id of the newest event, so that clients can tell cheaply whether something is new."""
        return self._run("SELECT COALESCE(MAX(id), 0) FROM event")[1][0][0]

    def open_urgent(self):
        """Urgent events nobody has accepted, newest first."""
        rows = self._run(f"SELECT {FIELDS} FROM event WHERE level = 'urgent' AND acked_at IS NULL AND time > ? "
                         "ORDER BY id DESC", (time.time() - 86400,))[1]
        return [self._event(r) for r in rows]

    def ack(self, event_id, name):
        self._run("UPDATE event SET acked_by = ?, acked_at = ? WHERE id = ? AND acked_at IS NULL",
                  (name, time.time(), event_id))
        return self.get(event_id)

    def review(self, event_id, correct):
        self._run("UPDATE event SET correct = ? WHERE id = ?", (int(correct), event_id))
        return self.get(event_id)

    def has_clip(self, event_id):
        self._run("UPDATE event SET clip = 1 WHERE id = ?", (event_id,))

    def clean(self, keep_days):
        """Delete old pictures and clips. Reviewed events keep theirs: they are the training data."""
        rows = self._run("SELECT id FROM event WHERE time < ? AND correct IS NULL AND (snapshot = 1 OR clip = 1)",
                         (time.time() - keep_days * 86400,))[1]
        for row in rows:
            for kind in ("jpg", "mp4"):
                self.file(row["id"], kind).unlink(missing_ok=True)
            self._run("UPDATE event SET snapshot = 0, clip = 0 WHERE id = ?", (row["id"],))
