"""Generate timestamped raw-frame sheets for independent visual count review."""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
output = ROOT / 'docs' / 'review'
output.mkdir(parents=True, exist_ok=True)
capture = cv2.VideoCapture(str(ROOT / 'data/vehicles.mp4'))
fps = capture.get(cv2.CAP_PROP_FPS)
total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
tiles = []
for frame_index in range(0, total, 12):
    capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, frame = capture.read()
    if not ok:
        raise RuntimeError(f'Cannot read frame {frame_index}')
    frame = cv2.resize(frame, (640, 360))
    cv2.line(frame, (32, 216), (608, 216), (0, 255, 255), 1)
    cv2.rectangle(frame, (0, 0), (250, 27), (0, 0, 0), -1)
    cv2.putText(frame, f'RAW f={frame_index} t={frame_index/fps:.2f}s', (5, 19), cv2.FONT_HERSHEY_SIMPLEX, .55, (255,255,255), 1)
    tiles.append(frame)
capture.release()
for page, start in enumerate(range(0, len(tiles), 12), 1):
    batch = tiles[start:start + 12]
    batch += [np.zeros_like(tiles[0])] * (12 - len(batch))
    sheet = np.vstack([np.hstack(batch[i:i + 3]) for i in range(0, 12, 3)])
    cv2.imencode('.jpg', sheet)[1].tofile(str(output / f'raw_sheet_{page}.jpg'))
print(f'Saved {len(tiles)} raw frames in {output}')
