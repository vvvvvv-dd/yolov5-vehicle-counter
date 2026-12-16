"""One explicit compatibility change for official trusted v7.0 PyTorch checkpoints."""
from pathlib import Path
import subprocess
ROOT = Path(__file__).resolve().parents[1]
commit = subprocess.check_output(['git', '-C', str(ROOT / 'vendor/yolov5'), 'rev-parse', 'HEAD'], text=True).strip()
if commit != '915bbf294bb74c859f0b41f1c23bc395014ea679':
    raise RuntimeError(f'Unexpected upstream commit: {commit}')
path = ROOT / 'vendor/yolov5/models/experimental.py'
old = "torch.load(attempt_download(w), map_location='cpu')"
new = "torch.load(attempt_download(w), map_location='cpu', weights_only=False)"
source = path.read_text(encoding='utf-8')
if old in source:
    path.write_text(source.replace(old, new), encoding='utf-8')
elif new not in source:
    raise RuntimeError('Unexpected upstream version; compatibility patch not applied')
print('Applied PyTorch 2.6+ checkpoint compatibility patch. Only load trusted weights.')
