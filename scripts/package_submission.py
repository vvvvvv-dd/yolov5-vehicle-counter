"""Package the Git-visible source and evidence, excluding environments and caches."""
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
files = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT)
names = sorted(set(name.decode('utf-8') for name in files.split(b'\0') if name))
target = ROOT.parent / 'RoadFlow_提交材料.zip'
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for name in names:
        path = ROOT / name
        if path.is_file():
            archive.write(path, 'vehicle-counter/' + name)
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    assert 'vehicle-counter/demo/vehicle_counting.mp4' in archive.namelist()
    assert 'vehicle-counter/docs/实验报告.pdf' in archive.namelist()
print(json.dumps({'archive': str(target), 'files': len(names), 'bytes': target.stat().st_size,
                  'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}, ensure_ascii=False, indent=2))
