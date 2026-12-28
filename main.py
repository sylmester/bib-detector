"""Detect finish line crossings and report when each one happened."""

import csv
from pathlib import Path

import cv2
import numpy as np
import yaml

from bibtimer.camera import LiveCamera, VideoFile
from bibtimer.crossing import FinishLine
from bibtimer.read_bib import BibReader, find_owner
from bibtimer.track import PersonTracker
from bibtimer.upload import Uploader
from bibtimer.vote import BibVoter

WINDOW_NAME = "bibtimer (q to quit)"


def draw(frame, people, voter, finish_line_points):
    cv2.line(frame, finish_line_points[0], finish_line_points[1], (0, 0, 255), 3)
    for track_id, box in people:
        left, top, right, bottom = box
        label = f"id {track_id} bib {voter.winner(track_id)}"
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(frame, label, (left, top - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow(WINDOW_NAME, frame)


def draw_no_video():
    screen = np.zeros((360, 640, 3), dtype=np.uint8)
    cv2.putText(screen, "NO VIDEO FROM CAMERA", (90, 170), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    cv2.putText(screen, "Runners are not being timed", (125, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.imshow(WINDOW_NAME, screen)


def main():
    config = yaml.safe_load(Path("config.yaml").read_text())

    tracker = PersonTracker(config["person_model"])
    reader = BibReader(config["bib_model"])
    voter = BibVoter(config["first_bib"], config["last_bib"])
    finish_line = FinishLine(config["finish_line"])

    results_folder = Path(config["results_folder"])
    review_folder = Path(config["review_folder"])
    finishers_folder = Path(config["finishers_folder"])
    results_folder.mkdir(exist_ok=True)
    review_folder.mkdir(exist_ok=True)
    finishers_folder.mkdir(exist_ok=True)

    file_mode = "a" if config["live"] else "w"
    results_file = open(config["results_path"], file_mode, newline="")
    results_writer = csv.writer(results_file)
    results_writer.writerow(["track_id", "bib_number", "crossed_at"])

    uploader = Uploader(config) if config["website_url"] else None

    if config["live"]:
        source = LiveCamera(config["camera_index"])
    else:
        source = VideoFile(config["video_path"], config["video_started_at"])

    while True:
        success, frame, captured_at = source.read()  # (height, width, 3)
        if not success:
            break

        if uploader:
            uploader.has_video = frame is not None

        if frame is None:
            # Runners moved while we could not see them, so forget where they were.
            # Otherwise they could seem to cross the line when the video returns.
            tracker.reset()
            voter = BibVoter(config["first_bib"], config["last_bib"])
            finish_line = FinishLine(config["finish_line"])

            if config["show_video"]:
                draw_no_video()
                if cv2.waitKey(1) == ord("q"):
                    break
            continue

        people = tracker.track(frame)

        for bib_box in reader.find_bibs(frame):
            track_id = find_owner(bib_box, people)
            if track_id is None:
                continue
            bib_number = reader.read_number(frame, bib_box)
            voter.add(track_id, bib_number)

        for track_id, box in people:
            if not finish_line.has_crossed(track_id, box):
                continue

            bib_number = voter.winner(track_id)
            file_time = captured_at.strftime("%Y%m%dT%H%M%S.%fZ")
            if bib_number is None:
                folder = review_folder
                file_name = f"track_{track_id}_time_{file_time}.jpg"
            else:
                folder = finishers_folder
                file_name = f"bib_{bib_number}_time_{file_time}.jpg"

            left, top, right, bottom = box
            photo = frame[top:bottom, left:right]
            cv2.imwrite(str(folder / file_name), photo)

            crossed_at = captured_at.isoformat(timespec="milliseconds")
            print(f"track {track_id}  bib {bib_number}  crossed at {crossed_at}")
            results_writer.writerow([track_id, bib_number, crossed_at])
            results_file.flush()

            if uploader:
                uploader.add(bib_number, captured_at, photo)

        if config["show_video"]:
            draw(frame, people, voter, config["finish_line"])
            if cv2.waitKey(1) == ord("q"):
                break

    source.close()
    results_file.close()
    cv2.destroyAllWindows()
    if uploader:
        uploader.close()


if __name__ == "__main__":
    main()