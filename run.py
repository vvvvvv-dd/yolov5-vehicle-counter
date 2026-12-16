import argparse
from datetime import datetime
import json
from traffic.pipeline import Settings, run

def main():
    parser = argparse.ArgumentParser(description='YOLOv5 vehicle tracking and directional counting')
    parser.add_argument('--source', default='data/vehicles.mp4')
    parser.add_argument('--output', default=None)
    parser.add_argument('--line-y', type=float, default=.60)
    parser.add_argument('--line-x1', type=float, default=.05)
    parser.add_argument('--line-x2', type=float, default=.95)
    parser.add_argument('--confidence', type=float, default=.30)
    parser.add_argument('--size', type=int, default=640)
    parser.add_argument('--device', default='auto')
    parser.add_argument('--max-frames', type=int, default=0)
    parser.add_argument('--start-frame', type=int, default=0)
    parser.add_argument('--width', type=int, default=1280)
    args = vars(parser.parse_args())
    args['output'] = args['output'] or 'runs/' + datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    def progress(frame, current, total, counts):
        if current % 100 == 0 or current == total:
            print(f'{current}/{total} frames | {counts}', flush=True)
    print(json.dumps(run(Settings(**args), progress), ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
