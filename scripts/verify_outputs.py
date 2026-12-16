"""Independently decode final video and reconcile CSV/JSON deliverables."""
import csv
import json
from pathlib import Path
import sys
import cv2

folder = Path(sys.argv[1])
summary = json.loads((folder / 'summary.json').read_text(encoding='utf-8'))
with (folder / 'events.csv').open(encoding='utf-8-sig') as stream:
    events = list(csv.DictReader(stream))
assert len(events) == summary['total']
assert len({(e['track_id'], e['direction']) for e in events}) == len(events)
assert sum(e['direction'] == 'up' for e in events) == summary['up']
assert sum(e['direction'] == 'down' for e in events) == summary['down']
capture = cv2.VideoCapture(str(folder / summary['video_file']))
assert capture.isOpened()
frames = 0
while True:
    ok, frame = capture.read()
    if not ok:
        break
    assert frame.shape[:2] == (summary['output_height'], summary['output_width'])
    frames += 1
capture.release()
assert frames == summary['processed_frames'], (frames, summary['processed_frames'])
result = {'status': 'passed', 'fully_decoded_video_frames': frames, 'events': len(events),
          'unique_track_direction_pairs': True, 'csv_summary_consistent': True}
(folder / 'verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
