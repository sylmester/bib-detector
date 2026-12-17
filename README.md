# Bib Detector

Bib Detector is an experimental computer vision pipeline for identifying race bib numbers, tracking runners, and associating bib readings with finish times.

The project is designed around a fixed, high-speed camera pointed at the finish line. A pretrained person detector finds runners, tracking keeps a stable identity across frames, bib-specific localization identifies the bib region, and OCR reads the number. Repeated readings are combined before a result is submitted to a race website or results database.

## Pipeline

```text
Fixed camera
    |
    v
Frame capture (60+ fps, fast shutter, synced timestamps)
    |
    v
Person detection + tracking
    |
    v
Bib localization
    |
    v
OCR bib number
    |
    v
Track-level voting
    |
    v
Registered bib validation
    |
    v
Finish timestamp + manual override
    |
    v
REST API or database
```

### 1. Capture

Capture video from a fixed camera with a frame rate of at least 60 fps and a fast shutter. Synchronize frame timestamps with the race clock and record the starting signal separately. A fixed viewpoint makes finish-line detection and bib-region localization more reliable.

### 2. Person detection and tracking

Use a pretrained YOLO model to detect the `person` class. No person-detection training is required for this stage.

Assign a persistent track ID to each runner with a tracker such as:

- ByteTrack
- DeepSORT

The track ID links all frames belonging to the same runner and allows readings to be accumulated over time.

### 3. Bib localization

The pretrained person detector does not specifically recognize race bibs. Bib localization can be implemented in either of these ways:

**Recommended for better accuracy:** fine-tune a small YOLO detector for the `bib` class using labelled bib images.

**Training-free fallback:** crop the torso area of each detected person and pass that crop to OCR. This is a useful baseline, but it is less robust to pose, clothing overlap, and camera angle.

This repository currently includes a YOLO bib detector under [`yolo-v1/`](yolo-v1/).

### 4. Number reading

OCR is applied to the bib crop to extract the runner's number. PaddleOCR and EasyOCR are suitable pretrained baselines. Fine-tuning OCR or preprocessing bib crops can improve results for:

- Creased bibs
- Angled bibs
- Motion blur
- Small or partially obscured numbers
- Unusual bib fonts

Normalize each OCR result as a text or integer bib number, and record a confidence score when available.

### 5. Voting across frames

Each runner usually appears in multiple frames before reaching the finish line. Collect all recognized bib numbers for a track and select the most common valid result.

Voting should prefer:

1. A registered bib number
2. OCR readings with higher confidence
3. Results that occur repeatedly across frames

The tracker should retain the readings until the runner crosses the finish line, where the final result is recorded.

### 6. Registered bib validation

A race registration list of approximately 70 bib numbers can be used as a strict validation set. It:

- Removes many OCR substitutions and hallucinated numbers
- Automatically selects the most likely result among close matches
- Reduces the need for manual correction

Validation should report unmatched readings for manual review instead of silently accepting a false number.

### 7. Finish time

Record the timestamp for the frame in which a runner's track crosses the defined finish line.

The finishing result can be calculated in two ways:

- **Net time:** finish timestamp minus the runner's start time
- **Gun time:** finish timestamp minus the race start timestamp

The finish line should be represented by a configurable image-space or physical coordinate to avoid relying on hard-coded pixels.

### 8. Website integration

Send the confirmed result to a race website or results system through:

- A REST endpoint
- A database insert
- A message queue or other event-based integration

A typical result contains:

```json
{
  "bib": "123",
  "finish_time": "2026-12-17T11:10:05.182+01:00",
  "track_id": 42,
  "confidence": 0.94
}
```

Include a manual override interface for race-day corrections. The override should replace or confirm the automatically detected bib and preserve the original detected value for audit purposes.

## Repository layout

```text
bib-detector/
├── data/
│   ├── other_env/       # Additional sample images
│   └── target_env/      # Race images, extracted frames, and videos
└── yolo-v1/
    ├── images/          # Bib training images
    ├── labels/          # YOLO-format annotations
    ├── data.yaml        # YOLO dataset configuration
    ├── classes.txt      # Class names
    └── runs/
        ├── detect/train/    # Initial training run
        ├── detect/train-2/  # Latest training run
        └── detect/predict/  # Prediction examples
```

The dataset and model folders are currently excluded by [`.gitignore`](.gitignore). This prevents large race footage and generated training assets from being committed.

## Working with the YOLO bib model

The dataset is configured for the single `bib` class.

```yaml
names:
  0: bib
```

Training outputs and weights can be found in [`yolo-v1/runs/detect/train-2/`](yolo-v1/runs/detect/train-2/). The trained weights are [`yolo-v1/runs/detect/train-2/weights/best.pt`](yolo-v1/runs/detect/train-2/weights/best.pt).

For example, with Ultralytics YOLO installed:

```bash
yolo detect train \
  model=yolo-v1/yolov8n.pt \
  data=yolo-v1/data.yaml \
  epochs=100 \
  imgsz=640
```

Run inference with:

```bash
yolo detect predict \
  model=yolo-v1/runs/detect/train-2/weights/best.pt \
  source=<image-or-video-path> \
  conf=0.25
```

Adjust paths and model parameters for the hardware and dataset used for each race.

## Key configuration

The final application should keep these values configurable:

- Camera source and frame rate
- Frame timestamp source
- Person detector model and confidence threshold
- Tracker model and track-loss threshold
- Bib detector model and confidence threshold
- OCR engine and confidence threshold
- Finish-line coordinate or plane
- Race start timestamp
- Gun-time and net-time rules
- Registered bib list
- Results API or database destination
- Manual override workflow

## Accuracy and reliability

Recommended operational practices:

- Test with bibs placed in the same position and orientation used on race day
- Capture several test runs from the actual camera angle
- Label both clear and difficult bib images for retraining
- Measure OCR accuracy before relying on automatic submission
- Use registered bib validation as a second-stage correctness check
- Require confidence or repeated agreement before publishing a result
- Keep a manual correction tool available at the finish area
- Retain ambiguous frame crops for post-race review