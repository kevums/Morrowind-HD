"""Summarize closed native observations without treating survival as streaming success."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    args = parser.parse_args()
    assert re.fullmatch(r'wp1444-traversal-candidate-\d{4}', args.run)
    directory = ROOT / 'reports/runtime' / args.run
    closed = json.loads((directory / 'wp1444-traversal-result.json').read_text())
    audit = json.loads((directory / 'post-run-payload-audit.json').read_text())
    assert audit['selected_rpcs3_stopped'], 'Never inspect live guest logs'
    tty_path = directory / 'TTY.log'
    tty = tty_path.read_text(errors='replace')
    segments = []
    for line in tty.splitlines():
        if 'Reading save file ' in line:
            segments.append(dict(rows=[], cells=[]))
        if not segments:
            continue
        if line.startswith('OPENMW_PS3_WP1444_TRAVERSAL '):
            segments[-1]['rows'].append(dict(re.findall(r'(\w+)=([^ ]+)', line)))
        if 'Loading cell ' in line:
            segments[-1]['cells'].append(line.partition('Loading cell ')[2])
    result = dict(run=args.run, eboot_sha256=closed['eboot_sha256'],
        tty_sha256=hashlib.sha256(tty_path.read_bytes()).hexdigest(),
        process_closed=True, runner_passed=closed['passed'],
        failed_runner_checks=[k for k, v in closed['checks'].items() if not v],
        saves=[] , physical_ps3_evidence=False,
        note='Sampled positions and pending counts; screenshots and gameplay remain separate evidence.')
    for segment in segments:
        rows = segment['rows']
        if not rows:
            result['saves'].append(dict(rows=0, cells=segment['cells']))
            continue
        points = [(float(r['x']), float(r['y'])) for r in rows]
        distances = [math.dist(points[0], p) for p in points]
        peak_index = max(range(len(points)), key=distances.__getitem__)
        item = dict(rows=len(rows), first=rows[0], last=rows[-1],
            unique_cells=len(set(segment['cells'])), cells=segment['cells'],
            requested=sorted({float(r['requested']) for r in rows}),
            max_displacement=max(distances),
            closest_after_furthest=min(distances[peak_index:]),
            sampled_path=sum(math.dist(a, b) for a, b in zip(points, points[1:])),
            peak_residents=max(int(r['residents']) for r in rows),
            minimum_kernel=min(int(r['kernel']) for r in rows),
            activated=sum(int(r['activated']) for r in rows),
            retired=sum(int(r['retired']) for r in rows),
            blocked_samples=sum(int(r['blocked']) for r in rows))
        if 'visible_pending' in rows[-1]:
            item['last_visible_pending'] = int(rows[-1]['visible_pending'])
            item['zero_visible_pending_samples'] = sum(int(r['visible_pending']) == 0 for r in rows)
        result['saves'].append(item)
    output = ROOT / 'reports/input' / f'{args.run}-review.json'
    with output.open('x') as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
