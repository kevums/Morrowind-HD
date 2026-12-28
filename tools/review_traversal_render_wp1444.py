"""Summarize only closed observations of UI storage, native upload churn and fog."""
from pathlib import Path
import argparse
import hashlib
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
    log = directory / 'TTY.log'
    ui, render = [], []
    for number, line in enumerate(log.read_text(errors='replace').splitlines(), 1):
        if line.startswith('OPENMW_PS3_WP1444_UI_BUFFERS '):
            ui.append(dict(line=number, **dict(re.findall(r'(\w+)=([^ ]+)', line))))
        elif line.startswith('OPENMW_PS3_WP1444_RENDER_CACHE '):
            render.append(dict(line=number, **dict(re.findall(r'(\w+)=([^ ]+)', line))))
    routes = {}
    for row in render:
        routes.setdefault(row['route'], []).append(row)
    summary = dict(run=args.run, process_closed=True, tty_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
                   ui_samples=len(ui), ui_final=ui[-1] if ui else None, render_samples=len(render),
                   routes={key: dict(samples=len(rows), first=rows[0], last=rows[-1],
                           fog_values=sorted(set((r['fog_start'], r['fog_scale'], r['fog_rgb']) for r in rows)))
                           for key, rows in routes.items()},
                   physical_ps3_evidence=False)
    output = ROOT / 'reports/input' / (args.run + '-render.json')
    with output.open('x') as stream:
        json.dump(dict(summary=summary, render=render, ui=ui), stream, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
