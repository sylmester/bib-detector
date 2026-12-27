# line crossing + timestamp

"""Finish line crossing."""


class FinishLine:
    def __init__(self, points):
        self.start_point = points[0]
        self.end_point = points[1]
        self.previous_sides = {}  # track_id -> True/False
        self.crossed_ids = set()

    def has_crossed(self, track_id, box):
        """True only on the first frame where this track is across the line."""
        left, top, right, bottom = box
        foot_x = (left + right) / 2
        foot_y = bottom

        # Sign of the cross product says which side of the line the feet are on
        line_x = self.end_point[0] - self.start_point[0]
        line_y = self.end_point[1] - self.start_point[1]
        to_foot_x = foot_x - self.start_point[0]
        to_foot_y = foot_y - self.start_point[1]
        side = line_x * to_foot_y - line_y * to_foot_x > 0

        previous_side = self.previous_sides.get(track_id)
        self.previous_sides[track_id] = side

        if previous_side is None:
            return False
        if previous_side == side:
            return False
        if track_id in self.crossed_ids:
            return False

        # 0 is the start point of the line, 1 is the end point
        dot_product = to_foot_x * line_x + to_foot_y * line_y
        line_length_squared = line_x**2 + line_y**2
        position_along_line = dot_product / line_length_squared
        if position_along_line < 0 or position_along_line > 1:
            return False

        self.crossed_ids.add(track_id)
        return True