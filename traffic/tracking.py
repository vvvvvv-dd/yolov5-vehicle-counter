"""Small original motion/IoU tracker with global one-to-one assignment."""
from collections import Counter, deque
from dataclasses import dataclass, field
import numpy as np
from scipy.optimize import linear_sum_assignment

@dataclass
class Detection:
    box: np.ndarray
    confidence: float
    class_id: int

@dataclass
class Track:
    id: int
    box: np.ndarray
    confidence: float
    votes: Counter
    velocity: np.ndarray = field(default_factory=lambda: np.zeros(4))
    hits: int = 1
    missed: int = 0
    trail: deque = field(default_factory=lambda: deque(maxlen=40))

    @property
    def class_id(self):
        return self.votes.most_common(1)[0][0]

    @property
    def anchor(self):
        return ((float(self.box[0]) + float(self.box[2])) / 2, float(self.box[3]))

def overlap(a, b):
    top = np.maximum(a[:2], b[:2])
    bottom = np.minimum(a[2:], b[2:])
    area = np.prod(np.maximum(0, bottom - top))
    union = np.prod(np.maximum(0, a[2:] - a[:2])) + np.prod(np.maximum(0, b[2:] - b[:2])) - area
    return float(area / max(union, 1e-6))

class VehicleTracker:
    def __init__(self, max_missed=15, min_hits=3):
        self.max_missed, self.min_hits = max_missed, min_hits
        self.tracks = []
        self.next_id = 1

    def update(self, detections):
        matched_d, matched_t = set(), set()
        if self.tracks and detections:
            costs = np.full((len(self.tracks), len(detections)), 1e6)
            for i, track in enumerate(self.tracks):
                prediction = track.box + track.velocity * (track.missed + 1)
                center = (prediction[:2] + prediction[2:]) / 2
                scale = max(20, np.linalg.norm(prediction[2:] - prediction[:2]))
                for j, detection in enumerate(detections):
                    iou = overlap(prediction, detection.box)
                    distance = np.linalg.norm(center - (detection.box[:2] + detection.box[2:]) / 2) / scale
                    # Motorcycle/large vehicle swaps are less plausible; car/truck labels may flicker.
                    incompatible = (track.class_id == 3) != (detection.class_id == 3)
                    if not incompatible and (iou > 0.05 or distance < 0.65):
                        costs[i, j] = 1 - iou + 0.4 * distance
            rows, cols = linear_sum_assignment(costs)
            for i, j in zip(rows, cols):
                if costs[i, j] >= 1e5:
                    continue
                track, detection = self.tracks[i], detections[j]
                movement = (detection.box - track.box) / (track.missed + 1)
                track.velocity = 0.6 * movement + 0.4 * track.velocity
                track.box = detection.box.copy()
                track.confidence = detection.confidence
                track.votes[detection.class_id] += detection.confidence
                track.hits += 1
                track.missed = 0
                track.trail.append(track.anchor)
                matched_t.add(i)
                matched_d.add(j)
        for i, track in enumerate(self.tracks):
            if i not in matched_t:
                track.missed += 1
        self.tracks = [t for t in self.tracks if t.missed <= self.max_missed]
        for j, detection in enumerate(detections):
            if j not in matched_d:
                track = Track(self.next_id, detection.box.copy(), detection.confidence,
                              Counter({detection.class_id: detection.confidence}))
                track.trail.append(track.anchor)
                self.tracks.append(track)
                self.next_id += 1
        return [t for t in self.tracks if t.missed == 0 and t.hits >= self.min_hits]
