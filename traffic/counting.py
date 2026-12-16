"""Finite horizontal line crossing with hysteresis and per-direction deduplication."""
from collections import Counter

CLASS_NAMES = {2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'}

class LineCounter:
    def __init__(self, y, x1, x2, margin=6):
        if x2 <= x1 or margin < 0:
            raise ValueError('Invalid counting segment or margin')
        self.y, self.x1, self.x2, self.margin = y, x1, x2, margin
        self.states = {}
        self.events = []
        self.counts = Counter()

    def update(self, tracks, frame, fps, active_ids=None):
        new_events = []
        for track in tracks:
            x, y = track.anchor
            side = -1 if y < self.y - self.margin else 1 if y > self.y + self.margin else 0
            if side == 0:
                continue
            previous = self.states.get(track.id)
            if previous is None:
                self.states[track.id] = (side, (x, y), set())
                continue
            old_side, (old_x, old_y), counted = previous
            if side != old_side:
                crossing_x = old_x + (x - old_x) * (self.y - old_y) / (y - old_y)
                direction = 'down' if side == 1 else 'up'
                if self.x1 <= crossing_x <= self.x2 and direction not in counted:
                    event = {'frame': frame, 'time_seconds': round(frame / fps, 3),
                             'track_id': track.id, 'class_name': CLASS_NAMES[track.class_id],
                             'direction': direction, 'crossing_x': round(crossing_x, 1)}
                    counted.add(direction)
                    self.events.append(event)
                    new_events.append(event)
                    self.counts[direction] += 1
            self.states[track.id] = (side, (x, y), counted)
        if active_ids is not None:
            self.states = {k: v for k, v in self.states.items() if k in active_ids}
        return new_events
