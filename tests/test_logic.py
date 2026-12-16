import unittest
from types import SimpleNamespace
import numpy as np
from traffic.counting import LineCounter
from traffic.tracking import Detection, VehicleTracker

def tracked(y, x=50, identity=1):
    return SimpleNamespace(id=identity, anchor=(x, y), class_id=2)

class CountingTests(unittest.TestCase):
    def setUp(self):
        self.counter = LineCounter(100, 10, 90, margin=5)

    def feed(self, values, x=50):
        for frame, y in enumerate(values):
            self.counter.update([tracked(y, x)], frame, 25)

    def test_both_directions_and_dedup(self):
        self.feed([80, 95, 102, 110, 120, 80, 120, 80])
        self.assertEqual(dict(self.counter.counts), {'down': 1, 'up': 1})

    def test_dead_band_no_count(self):
        self.feed([90, 99, 102, 98, 104, 96])
        self.assertEqual(len(self.counter.events), 0)

    def test_outside_segment(self):
        self.feed([80, 120], x=150)
        self.assertEqual(len(self.counter.events), 0)

    def test_first_appearance_below_is_not_crossing(self):
        self.feed([110, 120, 140])
        self.assertEqual(len(self.counter.events), 0)

    def test_segment_intersection_not_endpoint(self):
        self.counter.update([tracked(80, 0)], 0, 25)
        self.counter.update([tracked(120, 100)], 1, 25)
        self.assertEqual(self.counter.counts['down'], 1)

    def test_two_independent_vehicles(self):
        self.counter.update([tracked(80, 30, 1), tracked(120, 70, 2)], 0, 25)
        self.counter.update([tracked(120, 30, 1), tracked(80, 70, 2)], 1, 25)
        self.assertEqual(len(self.counter.events), 2)

    def test_expired_state_removed(self):
        self.feed([80])
        self.counter.update([], 10, 25, active_ids=set())
        self.assertEqual(self.counter.states, {})

class TrackerTests(unittest.TestCase):
    def det(self, x, y=20, class_id=2):
        return Detection(np.array([x, y, x + 40, y + 30], dtype=float), 0.9, class_id)

    def test_short_occlusion_keeps_identity(self):
        tracker = VehicleTracker(min_hits=1)
        first = tracker.update([self.det(20)])[0].id
        tracker.update([self.det(25)])
        tracker.update([])
        self.assertEqual(tracker.update([self.det(35)])[0].id, first)

    def test_expiration_assigns_new_id(self):
        tracker = VehicleTracker(max_missed=1, min_hits=1)
        first = tracker.update([self.det(20)])[0].id
        tracker.update([])
        tracker.update([])
        self.assertNotEqual(tracker.update([self.det(20)])[0].id, first)

    def test_reordered_detections_keep_ids(self):
        tracker = VehicleTracker(min_hits=1)
        tracker.update([self.det(20), self.det(150)])
        result = tracker.update([self.det(145), self.det(25)])
        self.assertEqual([(t.id, t.box[0]) for t in result], [(1, 25), (2, 145)])

    def test_min_hits_suppresses_one_frame_noise(self):
        tracker = VehicleTracker(min_hits=3)
        self.assertEqual(tracker.update([self.det(20)]), [])

if __name__ == '__main__':
    unittest.main()
