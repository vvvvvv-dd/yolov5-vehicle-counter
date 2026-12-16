import json
import platform
import subprocess
from pathlib import Path
import cv2
import torch
import torchvision

ROOT = Path(__file__).resolve().parents[1]
record = {'python': platform.python_version(), 'platform': platform.platform(),
          'processor': platform.processor(), 'torch': torch.__version__, 'torchvision': torchvision.__version__,
          'opencv': cv2.__version__, 'cuda_available': torch.cuda.is_available(), 'torch_cuda': torch.version.cuda,
          'upstream_commit': '915bbf294bb74c859f0b41f1c23bc395014ea679'}
try:
    record['installed_gpu'] = subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], text=True).strip()
except (OSError, subprocess.CalledProcessError):
    record['installed_gpu'] = None
(ROOT / 'docs').mkdir(exist_ok=True)
(ROOT / 'docs/environment.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
print(json.dumps(record, indent=2))
