import csv
import json
import subprocess
import time
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
import cv2
import numpy as np
from traffic.counting import LineCounter, CLASS_NAMES
from traffic.tracking import VehicleTracker

@dataclass
class Settings:
    source: str
    output: str
    line_y: float = 0.60
    line_x1: float = 0.05
    line_x2: float = 0.95
    confidence: float = 0.30
    size: int = 640
    device: str = 'auto'
    max_frames: int = 0
    start_frame: int = 0
    width: int = 1280
    margin: int = 6
    min_hits: int = 3
    max_missed: int = 15

def validate(settings):
    if not Path(settings.source).is_file():
        raise ValueError('视频文件不存在')
    if not 0 < settings.line_y < 1 or not 0 <= settings.line_x1 < settings.line_x2 <= 1:
        raise ValueError('计数线位置必须在画面范围内')
    if not 0 < settings.confidence <= 1 or settings.size < 32 or settings.size % 32:
        raise ValueError('置信度应在 (0,1]；推理尺寸应为 32 的正整数倍')
    if settings.max_frames < 0 or settings.start_frame < 0 or settings.width < 64:
        raise ValueError('帧范围或输出宽度无效')
    if settings.margin < 0 or settings.min_hits < 1 or settings.max_missed < 0:
        raise ValueError('跟踪参数无效')

def annotate(frame, tracks, counter, frame_number, fps):
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 92), (25, 20, 16), -1)
    frame = cv2.addWeighted(overlay, .88, frame, .12, 0)
    cv2.putText(frame, 'ROADFLOW | YOLOv5 Vehicle Counter', (22, 32), cv2.FONT_HERSHEY_SIMPLEX, .75, (255, 255, 255), 2)
    text = f"DOWN {counter.counts['down']:03d}   UP {counter.counts['up']:03d}   TOTAL {len(counter.events):03d}   VIDEO {frame_number / fps:.1f}s"
    cv2.putText(frame, text, (22, 69), cv2.FONT_HERSHEY_SIMPLEX, .68, (100, 240, 210), 2)
    y, x1, x2 = int(counter.y), int(counter.x1), int(counter.x2)
    cv2.line(frame, (x1, y), (x2, y), (0, 235, 255), 3)
    cv2.putText(frame, 'COUNTING LINE', (x1, y - 12), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 235, 255), 2)
    for track in tracks:
        color = ((track.id * 73) % 155 + 100, (track.id * 37) % 155 + 100, (track.id * 17) % 155 + 100)
        x1, y1, x2, y2 = map(int, track.box)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f'{CLASS_NAMES[track.class_id]} #{track.id}', (x1, max(16, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, .5, color, 2)
        cv2.polylines(frame, [np.array(track.trail, dtype=np.int32)], False, color, 2)
        cv2.circle(frame, tuple(map(int, track.anchor)), 4, color, -1)
    return frame

def save_image(path, frame):
    # imencode/tofile supports Windows Unicode paths.
    ok, encoded = cv2.imencode('.jpg', frame)
    if not ok:
        raise RuntimeError('截图编码失败')
    encoded.tofile(str(path))

def run(settings, callback=None, stop_event=None):
    validate(settings)
    output = Path(settings.output)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'settings.json').write_text(json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding='utf-8')
    capture = cv2.VideoCapture(str(Path(settings.source).resolve()))
    writer = None
    try:
        if not capture.isOpened():
            raise ValueError('视频无法解码，请检查格式和文件完整性')
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if fps <= 0:
            raise ValueError('视频帧率无效')
        source_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if settings.start_frame >= source_frames:
            raise ValueError('开始帧超出视频长度')
        capture.set(cv2.CAP_PROP_POS_FRAMES, settings.start_frame)
        from traffic.detector import YoloDetector
        load_started = time.perf_counter()
        detector = YoloDetector(device=settings.device, size=settings.size, confidence=settings.confidence)
        load_seconds = time.perf_counter() - load_started
        tracker = VehicleTracker(settings.max_missed, settings.min_hits)
        counter = None
        processed, detection_seconds = 0, 0.0
        expected = source_frames - settings.start_frame
        if settings.max_frames:
            expected = min(expected, settings.max_frames)
        started = time.perf_counter()
        last = None
        with (output / 'detections.jsonl').open('w', encoding='utf-8') as detection_file:
            while processed < expected:
                if stop_event is not None and stop_event.is_set():
                    break
                ok, frame = capture.read()
                if not ok:
                    break
                if frame.shape[1] > settings.width:
                    h = round(frame.shape[0] * settings.width / frame.shape[1] / 2) * 2
                    frame = cv2.resize(frame, (settings.width, h))
                height, width = frame.shape[:2]
                if counter is None:
                    counter = LineCounter(settings.line_y * height, settings.line_x1 * width,
                                          settings.line_x2 * width, settings.margin)
                    writer = cv2.VideoWriter(str(output / 'annotated_raw.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), fps, (width, height))
                    if not writer.isOpened():
                        raise RuntimeError('无法创建输出视频')
                before = time.perf_counter()
                detections = detector.predict(frame)
                detection_seconds += time.perf_counter() - before
                frame_number = settings.start_frame + processed
                detection_file.write(json.dumps({'frame': frame_number, 'detections': [
                    {'box': d.box.tolist(), 'confidence': d.confidence, 'class_id': d.class_id} for d in detections]}) + '\n')
                tracks = tracker.update(detections)
                new_events = counter.update(tracks, frame_number, fps, {t.id for t in tracker.tracks})
                last = annotate(frame, tracks, counter, frame_number, fps)
                writer.write(last)
                if processed == 0:
                    save_image(output / 'first_frame.jpg', last)
                for event in new_events:
                    save_image(output / f"event_{event['frame']:05d}_{event['track_id']}.jpg", last)
                processed += 1
                if callback and (processed % 5 == 0 or processed == expected):
                    callback(last, processed, expected, dict(counter.counts))
        processing_seconds = time.perf_counter() - started
        if not processed:
            raise ValueError('未处理任何视频帧')
        writer.release()
        writer = None
        save_image(output / 'last_frame.jpg', last)
        fields = ['frame', 'time_seconds', 'track_id', 'class_name', 'direction', 'crossing_x']
        with (output / 'events.csv').open('w', newline='', encoding='utf-8-sig') as stream:
            csv_writer = csv.DictWriter(stream, fieldnames=fields)
            csv_writer.writeheader()
            csv_writer.writerows(counter.events)
        by_class = Counter((e['class_name'], e['direction']) for e in counter.events)
        with (output / 'counts.csv').open('w', newline='', encoding='utf-8-sig') as stream:
            csv_writer = csv.writer(stream)
            csv_writer.writerow(['class_name', 'up', 'down', 'total'])
            for name in CLASS_NAMES.values():
                up, down = by_class[name, 'up'], by_class[name, 'down']
                csv_writer.writerow([name, up, down, up + down])
        summary = {'processed_frames': processed, 'expected_frames': expected,
                   'status': 'complete' if processed == expected else 'partial',
                   'source_fps': fps, 'processed_video_seconds': processed / fps,
                   'up': counter.counts['up'], 'down': counter.counts['down'], 'total': len(counter.events),
                   'device': str(detector.device), 'model_load_seconds': load_seconds,
                   'processing_seconds': processing_seconds, 'processing_fps': processed / processing_seconds,
                   'mean_detection_ms': 1000 * detection_seconds / processed,
                   'timing_scope': 'decode+resize+inference+tracking+draw+MPEG4 write; excludes model load and H264 transcode',
                   'output_width': width, 'output_height': height, 'video_file': 'annotated_raw.mp4'}
        try:
            import imageio_ffmpeg
            command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-i', str(output / 'annotated_raw.mp4'),
                       '-c:v', 'libx264', '-preset', 'fast', '-crf', '23', '-pix_fmt', 'yuv420p',
                       '-movflags', '+faststart', str(output / 'annotated.mp4')]
            transcode = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            (output / 'transcode.log').write_text(transcode.stderr, encoding='utf-8')
            if transcode.returncode == 0:
                summary['video_file'] = 'annotated.mp4'
            else:
                summary['transcode_warning'] = 'H264 conversion failed; use annotated_raw.mp4'
        except (ImportError, OSError) as error:
            summary['transcode_warning'] = str(error)
        (output / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
        return summary
    except Exception as error:
        (output / 'error.txt').write_text(str(error), encoding='utf-8')
        raise
    finally:
        capture.release()
        if writer is not None:
            writer.release()
