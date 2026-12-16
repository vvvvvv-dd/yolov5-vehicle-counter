"""Run the original detect.py, keeping its output and an exact command log."""
import os
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if hashlib.sha256((ROOT / 'weights/yolov5s.pt').read_bytes()).hexdigest() != '8b3b748c1e592ddd8868022e8732fde20025197328490623cc16c6f24d0782ee':
    raise ValueError('Official checkpoint hash mismatch; run scripts/download_assets.py')
for folder in ('.cache/yolov5', '.cache/matplotlib', 'docs/logs'):
    (ROOT / folder).mkdir(parents=True, exist_ok=True)
environment = dict(os.environ, YOLOv5_AUTOINSTALL='false', PYTHONIOENCODING='utf-8',
                   YOLOV5_CONFIG_DIR=str(ROOT / '.cache/yolov5'), MPLCONFIGDIR=str(ROOT / '.cache/matplotlib'))
command = [sys.executable, 'vendor/yolov5/detect.py', '--weights', 'weights/yolov5s.pt',
           '--source', 'vendor/yolov5/data/images/bus.jpg', '--device', 'cpu', '--save-txt', '--save-conf',
           '--project', 'runs', '--name', 'baseline']
result = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, encoding='utf-8', errors='replace')
log = 'COMMAND: ' + subprocess.list2cmdline(command) + '\n' + result.stdout + result.stderr
(ROOT / 'docs/logs/baseline.log').write_text(log, encoding='utf-8')
print(log)
raise SystemExit(result.returncode)
