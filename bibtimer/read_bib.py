"""Bib detection and number OCR."""

import cv2
import easyocr
from ultralytics import YOLO


class BibReader:
    def __init__(self, model_path):
        self.detector = YOLO(model_path)
        self.ocr = easyocr.Reader(["en"])

    def find_bibs(self, frame):
        """Return bib boxes [x1, y1, x2, y2]. frame: (height, width, 3)."""
        results = self.detector.predict(frame, verbose=False)
        return results[0].boxes.xyxy.int().tolist()  # (num_bibs, 4)

    def read_number(self, frame, bib_box):
        """Return the number on the bib, or None."""
        left, top, right, bottom = bib_box
        crop = frame[top:bottom, left:right]  # (crop_height, crop_width, 3)
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)  # (crop_height, crop_width)
        enlarged = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

        texts = self.ocr.readtext(enlarged, allowlist="0123456789", detail=0)
        digits = "".join(texts)
        if digits == "":
            return None
        return int(digits)


def find_owner(bib_box, people):
    """Return the track_id of the person wearing this bib, or None."""
    bib_center_x = (bib_box[0] + bib_box[2]) / 2
    bib_center_y = (bib_box[1] + bib_box[3]) / 2

    owner_id = None
    smallest_distance = float("inf")
    for track_id, person_box in people:
        left, top, right, bottom = person_box
        inside_horizontally = left <= bib_center_x <= right
        inside_vertically = top <= bib_center_y <= bottom
        if not (inside_horizontally and inside_vertically):
            continue

        # With overlapping runners, pick the one the bib is most centered on
        person_center_x = (left + right) / 2
        distance = abs(person_center_x - bib_center_x)
        if distance < smallest_distance:
            smallest_distance = distance
            owner_id = track_id
    return owner_id