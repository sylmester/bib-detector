"""Save the preview as a video file."""

import subprocess

import imageio_ffmpeg

LONGEST_FRAME_SECONDS = 2  # longer gaps, such as a lost camera, are cut out of the video


class Recorder:
    """Writes H.264 MP4 files, which play in any browser.

    A live camera delivers frames unevenly. Each frame is repeated until the next
    one arrives, so the video plays at real speed.
    """

    def __init__(self, folder, frames_per_second):
        self.folder = folder
        self.frames_per_second = frames_per_second
        self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        self.is_recording = False
        self.process = None  # started by the first frame, which gives the size
        self.started = []  # every ffmpeg process, so close() can wait for them

    def start(self):
        self.is_recording = True

    def stop(self):
        """End the current file. ffmpeg finishes it in the background."""
        self.is_recording = False
        if self.process is None:
            return
        try:
            self.process.stdin.write(self.previous_frame)
            self.process.stdin.close()
        except OSError as error:
            print(f"Video is incomplete: {error}")
        else:
            print(f"Saving video {self.path}")
        self.process = None

    def toggle(self):
        if self.is_recording:
            self.stop()
        else:
            self.start()

    def write(self, frame, captured_at):
        """frame: (height, width, 3)."""
        if not self.is_recording:
            return
        if self.process is not None and frame.shape != self.frame_shape:
            # A video has one size, so continue in a new file
            self.stop()
            self.start()

        try:
            if self.process is None:
                self.open(frame, captured_at)
            else:
                self.repeat_previous_frame(captured_at)
        except OSError as error:
            # A failed recording must never stop the timing
            print(f"Recording stopped: {error}")
            self.is_recording = False
            self.process = None
            return

        self.previous_frame = frame.tobytes()
        self.previous_captured_at = captured_at

    def open(self, frame, captured_at):
        height, width = frame.shape[:2]
        self.path = self.folder / f"preview_{captured_at.strftime('%Y%m%dT%H%M%S.%fZ')}.mp4"
        command = [self.ffmpeg, "-y", "-loglevel", "error"]
        command += ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}"]
        command += ["-r", str(self.frames_per_second), "-i", "-"]
        command += ["-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2"]  # H.264 needs even sizes
        command += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
        command += ["-movflags", "+faststart", str(self.path)]
        # In its own session, so Ctrl+C reaches only the detector and the file is still finished
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, start_new_session=True)
        self.started.append(self.process)
        self.frame_shape = frame.shape
        self.video_seconds = 0
        self.frames_written = 0
        print(f"Recording {self.path}")

    def repeat_previous_frame(self, captured_at):
        """Show the previous frame until this moment."""
        seconds = (captured_at - self.previous_captured_at).total_seconds()
        self.video_seconds += min(seconds, LONGEST_FRAME_SECONDS)
        while self.frames_written < round(self.video_seconds * self.frames_per_second):
            self.process.stdin.write(self.previous_frame)
            self.frames_written += 1

    def close(self):
        """Wait until every video is complete."""
        self.stop()
        for process in self.started:
            process.wait()
