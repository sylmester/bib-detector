# Bib Detector

Experimental pipeline that reads race bib numbers and reports the time of day when each runner crosses a finish line. It keeps no race clock: start times, lap times and results belong to the website.

## Pipeline

1. Read frames from a video file or a live camera.
2. Find and track people (pretrained YOLOv8n + ByteTrack).
3. Find bibs (our own YOLO model) and assign each to a person.
4. Read the number with EasyOCR.
5. Vote across frames, ignoring numbers outside the registered range.
6. When a person's feet cross the finish line, record the timestamp (UTC).
7. Save a photo, write the crossing and optionally upload it.

## Setup

```bash
pip install -r requirements.txt
```

Put the bib model at `models/best.pt`. `yolov8n.pt` downloads automatically on first run.

## Run

Edit `config.yaml`, then:

```bash
python main.py   # in the preview window: r starts and stops recording, q quits
```

| Setting                                  | Meaning                                             |
| ---------------------------------------- | --------------------------------------------------- |
| `live`                                   | `true` uses the camera, `false` uses the video file |
| `camera_index`                           | Camera number (0, 1, ...) or stream URL             |
| `video_path`                             | Video to process                                    |
| `person_model`, `bib_model`              | YOLO weights                                        |
| `finish_line`                            | Two pixel points, placed at the edges of the course |
| `video_started_at`                       | When the recording started (empty means now)        |
| `first_bib`, `last_bib`                  | Valid bib range (`001` is read as `1`)              |
| `show_video`                             | Show the preview window                             |
| `save_video`                             | `true` saves the preview as a video from the start (not set means `false`) |
| `results_folder`                         | Folder for all output                               |
| `results_path`                           | Results CSV                                         |
| `review_folder`                          | Photos of crossings without a readable bib          |
| `finishers_folder`                       | Photos of runners with a known bib                  |
| `website_url`, `race_id`, `timer_api_key` | Website upload (empty `website_url` disables it)   |

Live timestamps come from the computer's clock, so keep it synced to internet time. `video_started_at` is an ISO time such as `2026-12-28T10:00:00+01:00`. On macOS, the terminal needs camera permission.

The preview shows runners in green, bibs in yellow and the finish line in red.

### Record the preview

Press `r` in the preview window to start recording and `r` again to stop. Each recording becomes an MP4 in `results/videos/`, with the boxes drawn in and without sound. It plays at real speed, but live video looks less smooth when the computer cannot keep up. Recording uses extra processing power.

To keep the original quality and frame rate, film with the phone's own camera app instead. Then set `live: false`, `video_path` to that file, and add the line `save_video: true`. Move `finish_line` to fit that video, and leave `website_url` empty so the crossings are not sent to a race. This overwrites `results.csv`, so copy that file first if it holds results you need.

### If the camera stops

An iPhone used through Continuity Camera has to stay locked, still and mounted. The video can pause when it is moved or unlocked. The preview then shows "NO VIDEO FROM CAMERA", and the detector keeps trying the same camera until it is back. Check that the finish line still sits in the right place, because the camera may have moved.

Runners who cross while there is no video are missed. Enter them by hand on the website.

## Output

Everything is saved in `results/`:

```text
results/
    results.csv      # track ID, bib number, crossing time (UTC)
    finishers/       # photos of runners with a known bib
    review/          # photos of crossings to check manually
    videos/          # recordings of the preview
```

`results.csv` is overwritten for video files and appended in live mode. Photos from earlier runs are not deleted.

## Website upload

Setup steps for race day helpers are on the website, at `/admin/video-setup`.

Every crossing is posted to `/api/crossings` as JSON:

```json
{ "race_id": "...", "bib_number": 12, "crossed_at": "2026-12-28T09:41:07.250+00:00", "photo": "<base64 JPEG>" }
```

`bib_number` is `null` when the bib could not be read. The website keeps the photo only when an official has to check the bib. The API key is sent in the `x-timer-key` header. Never commit the real key.

The website ignores crossings unless the race was started with video. It also decides what counts as a lap, and the detector prints its answer.

Uploads run in the background. If one fails, the detector prints the error and continues; the crossing is still in `results.csv`, but it is not sent again. While running, the detector also posts to `/api/detector/heartbeat` every 10 seconds, so the timer page can show that it is connected. It stops doing so while there is no video from the camera.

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
    record.py        # saves the preview as a video
    upload.py        # website upload
models/best.pt       # bib model
```

## Status

Works on video files as a first version. Accuracy has not been measured.

Still to do:

- Test live capture from a phone, including latency, frame rate and blur.
- Measure detection, OCR and timing accuracy on real race footage.
- Test website upload on race day.

## Known limitations

- Spectators crossing the line are recorded in `results/review/`.
- A tracking ID that changes near the line can lose votes or miss a crossing.
- Video timing assumes a constant frame rate.
- Live processing skips frames when the computer cannot keep up.
- Track IDs start again from 1 after the camera has been interrupted.
- The same runner can be reported twice if their tracking ID changes at the line.
