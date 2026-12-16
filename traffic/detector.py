"""Adapter calling the pinned upstream YOLOv5 model and NMS directly."""
import os
import hashlib
import sys
from pathlib import Path
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
(ROOT / '.cache' / 'yolov5').mkdir(parents=True, exist_ok=True)
(ROOT / '.cache' / 'matplotlib').mkdir(parents=True, exist_ok=True)
os.environ.setdefault('YOLOv5_AUTOINSTALL', 'false')
os.environ.setdefault('YOLOV5_CONFIG_DIR', str(ROOT / '.cache' / 'yolov5'))
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.cache' / 'matplotlib'))
sys.path.insert(0, str(ROOT / 'vendor' / 'yolov5'))

class YoloDetector:
    def __init__(self, weights=None, device='auto', size=640, confidence=0.3):
        from models.common import DetectMultiBackend
        from utils.torch_utils import select_device
        from utils.general import check_img_size
        if device == 'auto':
            device = '0' if torch.cuda.is_available() else 'cpu'
        self.device = select_device(device)
        weights = Path(weights or ROOT / 'weights' / 'yolov5s.pt')
        expected = '8b3b748c1e592ddd8868022e8732fde20025197328490623cc16c6f24d0782ee'
        if hashlib.sha256(weights.read_bytes()).hexdigest() != expected:
            raise ValueError('模型校验失败，请运行 scripts/download_assets.py 获取固定的官方权重')
        self.model = DetectMultiBackend(str(weights), device=self.device)
        self.size = check_img_size(size, s=self.model.stride)
        self.confidence = confidence
        self.model.warmup(imgsz=(1, 3, self.size, self.size))

    @torch.inference_mode()
    def predict(self, frame):
        from utils.augmentations import letterbox
        from utils.general import non_max_suppression, scale_boxes
        from traffic.tracking import Detection
        image = letterbox(frame, self.size, stride=self.model.stride, auto=True)[0]
        image = np.ascontiguousarray(image.transpose((2, 0, 1))[::-1])
        tensor = torch.from_numpy(image).to(self.device).float() / 255.0
        tensor = tensor.unsqueeze(0)
        predictions = self.model(tensor)
        results = non_max_suppression(predictions, self.confidence, 0.45, classes=[2, 3, 5, 7], agnostic=True)[0]
        if len(results):
            results[:, :4] = scale_boxes(tensor.shape[2:], results[:, :4], frame.shape)
        return [Detection(row[:4].astype(float), float(row[4]), int(row[5])) for row in results.cpu().numpy()]
