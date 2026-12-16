"""Download public upstream assets; record their actual SHA256 hashes."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from urllib.request import urlopen, Request

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    'weights/yolov5s.pt': 'https://github.com/ultralytics/yolov5/releases/download/v7.0/yolov5s.pt',
    'data/vehicles.mp4': 'https://media.roboflow.com/supervision/video-examples/vehicles.mp4',
}
EXPECTED = {
    'weights/yolov5s.pt': (14808437, '8b3b748c1e592ddd8868022e8732fde20025197328490623cc16c6f24d0782ee'),
    'data/vehicles.mp4': (35345757, 'ac81100d9310bd4e9c02bc0b13b6492781d009742ced347766b2601be3c44ad4'),
}

def main():
    records = []
    for name, url in ASSETS.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        expected, expected_hash = EXPECTED[name]
        temp = target.with_suffix(target.suffix + '.part')
        if target.exists() and target.stat().st_size != expected:
            target.replace(temp)
        if not target.exists():
            curl = shutil.which('curl.exe') or shutil.which('curl')
            if curl:
                subprocess.run([curl, '-L', '--fail', '--retry', '3', '--output', str(temp), url], check=True)
            for attempt in range(5 if not curl else 0):
                offset = temp.stat().st_size if temp.exists() else 0
                if offset == expected:
                    break
                print(f'Downloading {name}: {offset}/{expected}', flush=True)
                headers = {'User-Agent': 'vehicle-counter-coursework', 'Range': f'bytes={offset}-'}
                with urlopen(Request(url, headers=headers), timeout=120) as src:
                    mode = 'ab' if src.status == 206 and offset else 'wb'
                    with temp.open(mode) as dst:
                        while block := src.read(1024 * 1024):
                            dst.write(block)
            if temp.stat().st_size != expected:
                raise RuntimeError(f'Incomplete download: {name}; rerun to resume')
            temp.replace(target)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != expected_hash:
            raise RuntimeError(f'SHA256 mismatch: {name}; remove the invalid file and retry')
        records.append({'path': name, 'url': url, 'bytes': target.stat().st_size, 'sha256': digest})
        print(f'{name}: {target.stat().st_size} bytes / {digest}', flush=True)
    (ROOT / 'assets_manifest.json').write_text(json.dumps(records, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
