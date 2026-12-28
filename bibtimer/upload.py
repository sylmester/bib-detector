# POST to website

"""Report crossings to the website."""

import base64
import queue
import threading

import cv2
import requests

HEARTBEAT_SECONDS = 10
MAX_PHOTO_HEIGHT = 640


def encode_photo(photo):
    """photo: (height, width, 3). Return a base64 JPEG, or None if it is empty."""
    if photo.size == 0:
        return None
    height, width = photo.shape[:2]
    if height > MAX_PHOTO_HEIGHT:
        scale = MAX_PHOTO_HEIGHT / height
        photo = cv2.resize(photo, (max(1, round(width * scale)), MAX_PHOTO_HEIGHT), interpolation=cv2.INTER_AREA)
    success, jpeg = cv2.imencode(".jpg", photo)
    if not success:
        return None
    return base64.b64encode(jpeg.tobytes()).decode()


class Uploader:
    """Sends in the background, so a slow connection never holds up detection."""

    def __init__(self, config):
        self.website_url = config["website_url"].rstrip("/")
        self.race_id = config["race_id"]
        self.headers = {"x-timer-key": config["timer_api_key"]}
        self.crossings = queue.Queue()
        self.stopped = threading.Event()
        self.has_video = True

        self.sender = threading.Thread(target=self.send_crossings, daemon=True)
        self.sender.start()
        threading.Thread(target=self.send_heartbeats, daemon=True).start()

    def add(self, bib_number, crossed_at, photo):
        """bib_number is None when the bib could not be read."""
        self.crossings.put((bib_number, crossed_at, photo.copy()))

    def close(self):
        """Wait until every crossing has been sent."""
        self.stopped.set()
        self.crossings.put(None)
        self.sender.join()

    def send_crossings(self):
        while True:
            crossing = self.crossings.get()
            if crossing is None:
                return

            bib_number, crossed_at, photo = crossing
            payload = {
                "race_id": self.race_id,
                "bib_number": bib_number,
                "crossed_at": crossed_at.isoformat(timespec="milliseconds"),
                "photo": encode_photo(photo),
            }
            # If this fails, the crossing is still saved in the results CSV
            self.post("/api/crossings", payload, f"Upload bib {bib_number}")

    def send_heartbeats(self):
        connected = False
        while not self.stopped.is_set():
            # Stay silent without video, so the timer page shows the detector as not connected
            if not self.has_video:
                self.stopped.wait(1)
                continue
            # Only print the first success, or every failure
            label = "Connect to website"
            connected = self.post("/api/detector/heartbeat", {"race_id": self.race_id}, label, quiet=connected)
            self.stopped.wait(HEARTBEAT_SECONDS)

    def post(self, path, payload, label, quiet=False):
        """Return True if the website accepted it."""
        try:
            response = requests.post(self.website_url + path, json=payload, headers=self.headers, timeout=10)
        except requests.RequestException as error:
            print(f"{label} failed: {error}")
            return False

        try:
            answer = response.json()
        except ValueError:
            answer = {}
        if not response.ok:
            print(f"{label} failed: {response.status_code} {answer.get('error', '')}")
            return False
        if not quiet:
            reason = f" ({answer['reason']})" if "reason" in answer else ""
            print(f"{label}: {answer.get('status', response.status_code)}{reason}")
        return True
