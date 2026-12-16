import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('run_dir', type=Path)
args = parser.parse_args()
reference = json.loads((ROOT / 'docs/visual_reference.json').read_text(encoding='utf-8'))
start, end = reference['evaluation_frame_range_inclusive']
summary = json.loads((args.run_dir / 'summary.json').read_text(encoding='utf-8'))
settings = json.loads((args.run_dir / 'settings.json').read_text(encoding='utf-8'))
if settings['line_y'] != reference['line_y_ratio']:
    raise ValueError('Counting line differs from visual reference')
if settings['start_frame'] > start or settings['start_frame'] + summary['processed_frames'] <= end:
    raise ValueError('Run does not cover the complete evaluation interval')
with (args.run_dir / 'events.csv').open(encoding='utf-8-sig') as stream:
    events = [e for e in csv.DictReader(stream) if start <= int(e['frame']) <= end]
results = {}
for direction in ('up', 'down'):
    observed = sum(e['direction'] == direction for e in events)
    expected = reference['reference_' + direction]
    results[direction] = {'reference': expected, 'predicted': observed,
                          'absolute_error': abs(expected - observed),
                          'relative_error_percent': 100 * abs(expected - observed) / expected if expected else None}
results['frame_range'] = [start, end]
results['reference_type'] = reference['method']
results['note'] = 'Aggregate directional counts only. Equal counts do not establish per-event precision/recall.'
(args.run_dir / 'evaluation.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
