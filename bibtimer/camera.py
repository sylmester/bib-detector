"""Frame sources. read() returns (success, frame, captured_at), with captured_at in UTC."""

import threading
import time
from datetime import datetime, timedelta, timezone

import cv2


class VideoFile:
    """Every frame, timed by its position in the video."""

    def __init__(self, path, video_started_at):
        self.video = cv2.VideoCapture(path)
        self.frames_per_second = self.video.get(cv2.CAP_PROP_FPS)
        if video_started_at:
            self.started_at = datetime.fromisoformat(video_started_at).astimezone(timezone.utc)
        else:
            self.started_at = datetime.now(timezone.utc)
        self.frame_index = 0

    def read(self):
        success, frame = self.video.read()  # (height, width, 3)
        captured_at = self.started_at + timedelta(seconds=self.frame_index / self.frames_per_second)
        self.frame_index += 1
        return success, frame, captured_at


class LiveCamera:
    """Only the newest frame, timed by when it arrived."""

    def __init__(self, camera_index):
        self.video = cv2.VideoCapture(camera_index)
        self.latest = None  # (frame, captured_at)
        self.previous_captured_at = None

        thread = threading.Thread(target=self.update, daemon=True)
        thread.start()

    def update(self):
        while True:
            success, frame = self.video.read()  # (height, width, 3)
            if success:
                self.latest = (frame, datetime.now(timezone.utc))

    def read(self):
        # Wait for a frame that has not been processed yet
        while self.latest is None or self.latest[1] == self.previous_captured_at:
            time.sleep(0.001)

        frame, captured_at = self.latest
        self.previous_captured_at = captured_at
        return True, frame, captured_at
