"""Read cache measurements only from a closed isolated native observation."""
from pathlib import Path
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    args = parser.parse_args()
    assert re.fullmatch(r'wp1444-traversal-candidate-\d{4}', args.run)
    directory = ROOT / 'reports/runtime' / args.run
    assert json.loads((directory / 'post-run-payload-audit.json').read_text())['selected_rpcs3_stopped']
    rows = []
    for line in (directory / 'TTY.log').read_text(errors='replace').splitlines():
        if line.startswith('OPENMW_PS3_WP1444_CACHE manager=0 '):
            rows.append(dict(managers=[], stats={}))
        if not rows:
            continue
        if line.startswith('OPENMW_PS3_WP1444_CACHE '):
            row = dict(re.findall(r'(\w+)=([^ ]+)', line))
            rows[-1]['managers'].append(row)
        if line.startswith('OPENMW_PS3_WP1444_CACHE_STAT '):
            match = re.search(r'time=([^ ]+) key=\[(.*)\] value=([^ ]+)', line)
            rows[-1]['time'] = float(match[1])
            rows[-1]['stats'][match[2]] = float(match[3])
    output = ROOT / 'reports/input' / f'{args.run}-census.json'
    with output.open('x') as stream:
        json.dump(dict(run=args.run, snapshots=rows), stream, indent=2)
    keys = ['Image Bytes', 'Image Count', 'Image Unused Bytes', 'Node Count', 'Node Expired',
            'Texture', 'StateSet', 'Shape Count', 'Shape Expired', 'Terrain Chunk Count',
            'Terrain Texture Count', 'Land Count', 'Compiling']
    print('time allocated free ' + ' | '.join(keys))
    for row in rows:
        final = row['managers'][-1]
        print(row.get('time'), final['allocated'], final['free'],
            ' | '.join(str(int(row['stats'].get(k, -1))) for k in keys))
    if rows:
        print('Last snapshot:', json.dumps(rows[-1], indent=2))


if __name__ == '__main__':
    main()
