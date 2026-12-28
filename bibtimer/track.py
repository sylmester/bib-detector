"""Person detection and tracking."""

from ultralytics import YOLO


class PersonTracker:
    def __init__(self, model_path):
        self.model = YOLO(model_path)

    def reset(self):
        """Forget everyone. Track IDs start from 1 again."""
        trackers = getattr(self.model.predictor, "trackers", [])  # none before the first frame
        for tracker in trackers:
            tracker.reset()

    def track(self, frame):
        """Return a list of (track_id, box). frame: (height, width, 3)."""
        results = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            classes=[0],  # person
            verbose=False,
        )
        boxes = results[0].boxes
        if boxes.id is None:
            return []

        track_ids = boxes.id.int().tolist()  # (num_people,)
        coordinates = boxes.xyxy.int().tolist()  # (num_people, 4)

        people = []
        for track_id, box in zip(track_ids, coordinates):
            people.append((track_id, box))
        return people