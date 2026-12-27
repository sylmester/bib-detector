# Bib Detector

Experimental pipeline that reads race bib numbers and records when each runner crosses a finish line.

## Pipeline

1. Read frames from a video file or a live camera.
2. Find and track people (pretrained YOLOv8n + ByteTrack).
3. Find bibs (our own YOLO model) and assign each to a person.
4. Read the number with EasyOCR.
5. Vote across frames, ignoring numbers outside the registered range.
6. When a person's feet cross the finish line, record the time.
7. Save a photo, write the result and optionally upload it.

## Setup

```bash
pip install -r requirements.txt
```

Put the bib model at `models/best.pt`. `yolov8n.pt` downloads automatically on first run.

## Run

Edit `config.yaml`, then:

```bash
python main.py   # press q in the preview window to quit
```

| Setting                                  | Meaning                                             |
| ---------------------------------------- | --------------------------------------------------- |
| `live`                                   | `true` uses the camera, `false` uses the video file |
| `camera_index`                           | Camera number (0, 1, ...) or stream URL             |
| `video_path`                             | Video to process                                    |
| `person_model`, `bib_model`              | YOLO weights                                        |
| `finish_line`                            | Two pixel points, placed at the edges of the course |
| `start_time_seconds`                     | Time in the video when the race starts              |
| `min_lap_seconds`                        | Minimum time between two laps for the same bib      |
| `first_bib`, `last_bib`                  | Valid bib range (`001` is read as `1`)              |
| `show_video`                             | Show the preview window                             |
| `results_folder`                         | Folder for all output                               |
| `results_path`                           | Results CSV                                         |
| `review_folder`                          | Photos of crossings without a readable bib          |
| `finishers_folder`                       | Photos of runners with a known bib                  |
| `upload_url`, `race_id`, `timer_api_key` | Website upload (empty `upload_url` disables it)     |

In live mode, press Enter when the race starts. On macOS, the terminal needs camera permission.

## Output

Everything is saved in `results/`:

```text
results/
    results.csv      # track ID, bib number, elapsed seconds
    finishers/       # photos of runners with a known bib
    review/          # photos of crossings to check manually
```

`results.csv` is overwritten for video files and appended in live mode. Photos from earlier runs are not deleted.

## Website upload

Each crossing is posted as one lap: `race_id`, `bib_number`, `elapsed_ms`. The API key is sent in the `x-timer-key` header, so the website's `/api/laps` route must accept it (`TIMER_API_KEY`). Never commit the real key.

## Layout

```text
main.py              # runs the pipeline
config.yaml          # settings
bibtimer/
    camera.py        # video file and live camera input
    track.py         # person detection and tracking
    read_bib.py      # bib detection, OCR, bib-to-person matching
    vote.py          # majority vote per track
    crossing.py      # finish line crossing
    upload.py        # website upload
models/best.pt       # bib model
```

## Status

Works on video files as a first version. Accuracy has not been measured.

Still to do:

- Test live capture from a phone, including latency, frame rate and blur.
- Measure detection, OCR and timing accuracy on real race footage.
- Test website upload.
- Add manual correction for unreadable bibs.

## Known limitations

- Spectators crossing the line are recorded in `results/review/`.
- A tracking ID that changes near the line can lose votes or miss a crossing.
- Video timing assumes a constant frame rate.
- Live processing skips frames when the computer cannot keep up.
- Restarting a live run resets the race clock.
