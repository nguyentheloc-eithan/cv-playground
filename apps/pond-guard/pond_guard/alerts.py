"""Sends alerts out: Telegram and a siren command. Urgent alerts repeat until someone accepts them in the app."""
import logging
import subprocess
import threading
import time

import requests

from .rules import IN_WATER

log = logging.getLogger("pond_guard.alerts")

TEXT = {
    "person_fall": "CÓ NGƯỜI TÉ NGÃ",
    "person_fall_pond": "CÓ NGƯỜI TÉ GẦN MÉP AO, có thể rơi xuống nước",
    "child_near_water": "TRẺ EM Ở GẦN MẶT NƯỚC",
    "person_at_edge": "Có người ở sát mép nước",
    "person_vanished": "NGƯỜI BIẾN MẤT Ở MÉP NƯỚC, có thể đã chìm",
    "person_down": "CÓ NGƯỜI NẰM CẠNH AO",
    "water_not_found": "Không nhận ra mặt nước: hiện chỉ báo được người té ngã",
    "person_in_water": "CÓ NGƯỜI RƠI XUỐNG AO",
    "struggle_in_water": "NƯỚC BỊ QUẪY MẠNH, có thể có người đang ở dưới nước",
    "water_rough": "Mặt ao động mạnh bất thường, hãy ra xem",
    "unknown_in_water": "VẬT LỚN RƠI XUỐNG AO, có thể là người",
    "animal_in_water": "Động vật rơi xuống ao",
    "object_in_water": "Có vật rơi xuống ao",
    "fish_out": "Cá nhảy ra ngoài ao",
    "camera_offline": "Mất kết nối camera: ao KHÔNG được theo dõi",
    "camera_frozen": "Hình camera bị đứng: ao KHÔNG được theo dõi",
    "camera_covered": "Camera bị che hoặc quá tối",
    "engine_offline": "Bộ nhận diện không chạy: có thể bỏ sót người",
    "test": "Báo động thử",
}


class Alerts(threading.Thread):
    def __init__(self, config, store):
        super().__init__(daemon=True, name="alerts")
        self.config, self.store = config, store
        self.wake = threading.Condition()
        self.queue = []
        self.error = None

    def send(self, event):
        with self.wake:
            self.queue.append([time.monotonic(), 0, event])
            self.wake.notify()

    def run(self):
        while True:
            with self.wake:
                due = min((q[0] for q in self.queue), default=None)
                now = time.monotonic()
                if due is None or due > now:
                    self.wake.wait(None if due is None else due - now)
                    continue
                item = min(self.queue, key=lambda q: q[0])
                self.queue.remove(item)
            try:
                self._deliver(item)
            except Exception:                   # one bad alert must not stop the next one
                log.exception("alert failed")

    def _deliver(self, item):
        _, count, event = item
        cfg = self.config.data["alerts"]
        urgent = event["level"] == "urgent"
        current = self.store.get(event["id"])
        if count and (current is None or current["acked_at"]):
            return
        if urgent and (count < cfg["max_repeats"] or event["type"] in IN_WATER):     # in the water: never give up
            with self.wake:
                self.queue.append([time.monotonic() + cfg["repeat_seconds"], count + 1, event])
        if urgent and cfg["siren_command"]:
            try:
                subprocess.Popen(cfg["siren_command"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as e:
                self.error = f"siren_command failed: {e.strerror}"
                log.error(self.error)
        if cfg["telegram"]["enabled"]:
            self._telegram(cfg["telegram"], event, count)

    def _telegram(self, cfg, event, count):
        clock = time.strftime("%H:%M:%S %d/%m", time.localtime(event["time"]))
        text = f"{TEXT.get(event['type'], event['type'])}\n{clock}, {'video ' + event['detail']['video'] if event['detail'].get('video') else self.config.data['camera']['name']}"
        if event["level"] == "urgent":
            text += ("\nChưa ai xác nhận người đó đã lên bờ. Chỉ dừng khi bấm “Đã đưa lên bờ an toàn” trong app." if event["type"] in IN_WATER
                     else "\nMở app và bấm “Tôi đang tới” để dừng nhắc.") + (f" (nhắc lần {count})" if count else "")
        photo = self.store.file(event["id"], "jpg")
        photo = photo.read_bytes() if cfg["send_photo"] and not count and photo.exists() else None
        errors = []
        for chat in cfg["chat_ids"]:
            base = f"https://api.telegram.org/bot{cfg['bot_token']}/"
            try:
                if photo:
                    res = requests.post(base + "sendPhoto", data={"chat_id": chat, "caption": text},
                                        files={"photo": photo}, timeout=10)
                if not photo or not res.ok:
                    res = requests.post(base + "sendMessage", data={"chat_id": chat, "text": text}, timeout=10)
                if not res.ok:
                    errors.append(f"HTTP {res.status_code}")
            except requests.RequestException as e:      # its message holds the bot token: keep only the kind
                errors.append(type(e).__name__)
        self.error = f"Telegram failed: {', '.join(errors)}" if errors else None
        if errors:
            log.error(self.error)
