"""Frame sources. read() returns (success, frame, elapsed_seconds)."""

import threading
import time

import cv2


class VideoFile:
    """Every frame, timed by its position in the video."""

    def __init__(self, path, start_time_seconds):
        self.video = cv2.VideoCapture(path)
        self.frames_per_second = self.video.get(cv2.CAP_PROP_FPS)
        self.start_time_seconds = start_time_seconds
        self.frame_index = 0

    def read(self):
        success, frame = self.video.read()  # (height, width, 3)
        elapsed_seconds = self.frame_index / self.frames_per_second - self.start_time_seconds
        self.frame_index += 1
        return success, frame, elapsed_seconds


class LiveCamera:
    """Only the newest frame, timed by when it arrived."""

    def __init__(self, camera_index):
        self.video = cv2.VideoCapture(camera_index)
        self.latest = None  # (frame, capture_time)
        self.previous_capture_time = None

        input("Press Enter when the race starts")
        self.race_start_time = time.time()

        thread = threading.Thread(target=self.update, daemon=True)
        thread.start()

    def update(self):
        while True:
            success, frame = self.video.read()  # (height, width, 3)
            if success:
                self.latest = (frame, time.time())

    def read(self):
        # Wait for a frame that has not been processed yet
        while self.latest is None or self.latest[1] == self.previous_capture_time:
            time.sleep(0.001)

        frame, capture_time = self.latest
        self.previous_capture_time = capture_time
        elapsed_seconds = capture_time - self.race_start_time
        return True, frame, elapsed_seconds