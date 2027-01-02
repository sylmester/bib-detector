"""Frame sources. read() returns (success, frame, captured_at), with captured_at in UTC.

A live camera that stops sending video returns success with frame None until it is back.
"""

import sys
import threading
import time
from datetime import datetime, timedelta, timezone

import cv2

if sys.platform == "darwin":
    import AVFoundation

REOPEN_SECONDS = 5  # without video for this long, connect to the camera again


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

    def close(self):
        self.video.release()


def list_mac_cameras():
    """Return the unique ID of every connected camera, in the order OpenCV numbers them."""
    device_class = AVFoundation.AVCaptureDevice
    devices = list(device_class.devicesWithMediaType_(AVFoundation.AVMediaTypeVideo))
    devices += list(device_class.devicesWithMediaType_(AVFoundation.AVMediaTypeMuxed))
    return sorted(str(device.uniqueID()) for device in devices)


class LiveCamera:
    """Only the newest frame, timed by when it arrived."""

    frames_per_second = 30  # for saved videos; the real rate varies

    def __init__(self, camera_index):
        self.camera_index = camera_index
        self.camera_id = None  # macOS only, known once the camera has opened
        self.latest = None  # (frame, captured_at)
        self.previous_captured_at = None
        self.interrupted = threading.Event()
        self.stopped = threading.Event()

        # The first open must be on the main thread, so macOS can ask for camera permission
        self.video = cv2.VideoCapture()
        self.open()

        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()

    def open(self):
        """Connect to the camera, or leave the video closed if it is not there."""
        self.video.release()
        index = self.camera_index
        camera_id = None

        if sys.platform == "darwin" and isinstance(index, int):
            # Numbers shift when a camera disconnects. Without this check, losing
            # the phone could silently switch to the computer's own camera.
            cameras = list_mac_cameras()
            if self.camera_id is not None:
                if self.camera_id not in cameras:
                    return
                index = cameras.index(self.camera_id)
            if index < len(cameras):
                camera_id = cameras[index]

        if self.video.open(index):
            self.camera_id = camera_id

    def update(self):
        last_video_at = time.monotonic()
        while not self.stopped.is_set():
            success, frame = self.video.read()  # (height, width, 3)
            if success:
                self.latest = (frame, datetime.now(timezone.utc))
                last_video_at = time.monotonic()
                continue

            # On macOS, OpenCV gives up on a frame after one second
            self.latest = None
            if not self.interrupted.is_set():
                print("No video from the camera, waiting for it to come back")
                self.interrupted.set()

            if time.monotonic() - last_video_at > REOPEN_SECONDS:
                self.open()
                last_video_at = time.monotonic()
            self.stopped.wait(0.1)
        self.video.release()

    def read(self):
        while True:
            latest = self.latest
            is_new = latest is not None and latest[1] != self.previous_captured_at

            if self.interrupted.is_set():
                # Report every interruption at least once, even if it is already over
                if is_new:
                    print("Camera is back")
                    self.interrupted.clear()
                time.sleep(0.03)
                return True, None, None

            if is_new:
                frame, captured_at = latest
                self.previous_captured_at = captured_at
                return True, frame, captured_at

            time.sleep(0.001)

    def close(self):
        self.stopped.set()
        self.thread.join(timeout=3)
