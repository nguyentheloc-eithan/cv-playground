"""config.json: load, check, save. Every setting has a default in config.example.json."""
import copy
import json
import os
import secrets
import threading
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "config.example.json"


class ConfigError(ValueError):
    pass


def merge(default, given, where=""):
    """Defaults filled in; unknown names and wrong types are errors, so a typing mistake is not ignored."""
    out = copy.deepcopy(default)
    for key, value in given.items():
        name = f"{where}{key}"
        if key not in default:
            raise ConfigError(f"unknown setting: {name}")
        base = default[key]
        if isinstance(base, dict):
            if not isinstance(value, dict):
                raise ConfigError(f"{name} must be a group {{...}}")
            out[key] = merge(base, value, name + ".")
            continue
        number = isinstance(base, (int, float)) and not isinstance(base, bool)
        right = isinstance(value, (int, float)) and not isinstance(value, bool) if number else isinstance(value, type(base))
        if not right:
            raise ConfigError(f"{name} must be a {'number' if number else type(base).__name__}")
        out[key] = value
    return out


def check_zone(name, points):
    if not isinstance(points, list) or len(points) < 3:
        raise ConfigError(f"zones.{name} needs at least 3 points")
    for p in points:
        ok = isinstance(p, list) and len(p) == 2 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in p)
        if not ok:
            raise ConfigError(f"zones.{name}: every point is [x, y] with values from 0 to 1")


def check(cfg):
    cam = cfg["camera"]
    if cam["source"] not in ("none", "rtsp", "file"):
        raise ConfigError('camera.source must be "none", "rtsp" or "file"')
    if cam["source"] == "rtsp" and not (cam["url"] or cam["host"]):
        raise ConfigError("camera.host (or camera.url) is required")
    if cam["url"] and not cam["url"].lower().startswith(("rtsp://", "rtsps://")):
        raise ConfigError("camera.url must start with rtsp://")
    if cam["source"] == "file" and not cam["file"]:
        raise ConfigError("camera.file is required when camera.source is file")
    if cam["transport"] not in ("tcp", "udp"):
        raise ConfigError('camera.transport must be "tcp" or "udp"')
    for name in ("water", "bank"):
        check_zone(name, cfg["zones"][name])
    for group, key in (("live", "fps"), ("live", "max_width"), ("engines", "fps"), ("engines", "max_width"),
                       ("engines", "timeout_seconds"), ("camera", "timeout_seconds"), ("camera", "reconnect_seconds"),
                       ("alerts", "repeat_seconds"), ("rules", "down_seconds"), ("rules", "down_seconds_pond"), ("rules", "fish_out_seconds")):
        if cfg[group][key] <= 0:
            raise ConfigError(f"{group}.{key} must be above 0")
    telegram = cfg["alerts"]["telegram"]
    if telegram["enabled"] and not (telegram["bot_token"] and telegram["chat_ids"]):
        raise ConfigError("alerts.telegram needs bot_token and chat_ids when enabled")
    return cfg


def rtsp_url(cam):
    if cam["url"]:
        return cam["url"]
    login = ""
    if cam["username"]:
        login = quote(cam["username"], safe="") + (":" + quote(cam["password"], safe="") if cam["password"] else "") + "@"
    return f"rtsp://{login}{cam['host']}:{int(cam['port'])}/{cam['path'].lstrip('/')}"


class ConfigFile:
    """The live settings. `reload` picks up edits; a broken edit keeps the last good settings and sets `error`."""

    def __init__(self, path=None):
        self.path = Path(path or ROOT / "config.json")
        self.lock = threading.Lock()
        self.error = None
        self.example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        if not self.path.exists():
            self._write(self.example)
        self.data = self._read()
        if not self.data["server"]["token"]:
            self.update("server", {"token": secrets.token_urlsafe(12)})

    def _read(self):
        self.seen = self.path.stat().st_mtime_ns
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ConfigError(f"{self.path.name} is not valid JSON (line {e.lineno}: {e.msg})") from None
        if not isinstance(raw, dict):
            raise ConfigError(f"{self.path.name} must be a group {{...}}")
        return check(merge(self.example, raw))

    def _write(self, data):
        part = self.path.with_suffix(".part")
        with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        part.replace(self.path)

    def update(self, group, values):
        """Change one group in the file, keeping everything else that was typed there."""
        with self.lock:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            raw[group] = {**raw.get(group, {}), **values}
            data = check(merge(self.example, raw))
            self._write(raw)
            self.seen = self.path.stat().st_mtime_ns
            self.data, self.error = data, None

    def reload(self):
        """True when the file changed and the new settings are good."""
        with self.lock:
            try:
                if self.path.stat().st_mtime_ns == self.seen:
                    return False
                self.data, self.error = self._read(), None
                return True
            except (ConfigError, OSError) as e:
                self.error = str(e)
                return False

    def demo(self, video):
        """Use the demo video with default zones, in memory only. Alerts stay inside the app."""
        self.example["camera"].update(source="file", file=video, name="Ao cá (demo)")
        data = copy.deepcopy(self.example)
        data["server"] = self.data["server"]
        self.data = check(data)
        self.reload = lambda: False
        self.update = self._update_memory

    def _update_memory(self, group, values):
        self.data = check(merge(self.example, {**self.data, group: {**self.data[group], **values}}))
