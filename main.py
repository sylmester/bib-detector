"""Run the bib timing pipeline on a video."""

import csv
from pathlib import Path

import cv2
import yaml

from bibtimer.camera import LiveCamera, VideoFile
from bibtimer.crossing import FinishLine
from bibtimer.read_bib import BibReader, find_owner
from bibtimer.track import PersonTracker
from bibtimer.upload import upload_lap
from bibtimer.vote import BibVoter


def draw(frame, people, voter, finish_line_points):
    cv2.line(frame, finish_line_points[0], finish_line_points[1], (0, 0, 255), 3)
    for track_id, box in people:
        left, top, right, bottom = box
        label = f"id {track_id} bib {voter.winner(track_id)}"
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(frame, label, (left, top - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow("bibtimer (q to quit)", frame)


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
    results_writer.writerow(["track_id", "bib_number", "elapsed_seconds"])

    last_lap_times = {}  # bib_number -> elapsed_seconds

    if config["live"]:
        source = LiveCamera(config["camera_index"])
    else:
        source = VideoFile(config["video_path"], config["start_time_seconds"])

    while True:
        success, frame, elapsed_seconds = source.read()  # (height, width, 3)
        if not success:
            break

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
            if bib_number is not None:
                previous_lap_time = last_lap_times.get(bib_number)
                if previous_lap_time is not None:
                    if elapsed_seconds - previous_lap_time < config["min_lap_seconds"]:
                        continue
                last_lap_times[bib_number] = elapsed_seconds

            if bib_number is None:
                folder = review_folder
                file_name = f"track_{track_id}_time_{elapsed_seconds:.2f}.jpg"
            else:
                folder = finishers_folder
                file_name = f"bib_{bib_number}_time_{elapsed_seconds:.2f}.jpg"

            left, top, right, bottom = box
            cv2.imwrite(str(folder / file_name), frame[top:bottom, left:right])

            print(f"track {track_id}  bib {bib_number}  time {elapsed_seconds:.2f}")
            results_writer.writerow([track_id, bib_number, f"{elapsed_seconds:.2f}"])
            results_file.flush()

            if bib_number is not None and config["upload_url"]:
                upload_lap(config, bib_number, elapsed_seconds)

        if config["show_video"]:
            draw(frame, people, voter, config["finish_line"])
            if cv2.waitKey(1) == ord("q"):
                break

    source.video.release()
    results_file.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()