"""Measure the closed WP1443 longer-travel baseline; do not infer a return pass."""
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'reports/runtime/wp1444-traversal-baseline-0001'


def main():
    closed = json.loads((RUN / 'wp1441-exterior-budget-result.json').read_text())
    assert closed['passed'] and not closed['physical_ps3_evidence']
    audit = json.loads((RUN / 'post-run-payload-audit.json').read_text())
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    tty = (RUN / 'TTY.log').read_text(errors='replace')
    rows = [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in tty.splitlines()
        if line.startswith('OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE ')]
    points = [(float(r['player_x']), float(r['player_y'])) for r in rows]
    cells = re.findall(r'Loading cell ([^\r\n]+)', tty)
    result = dict(eboot_sha256=closed['eboot_sha256'],
        tty_sha256=hashlib.sha256((RUN/'TTY.log').read_bytes()).hexdigest(),
        closed=True, settings_distance=4096,
        activation_radii=sorted({float(r['activation_radius']) for r in rows}),
        first_position=points[0], last_position=points[-1],
        furthest_displacement=round(max(math.dist(points[0],p) for p in points),3),
        sampled_path_length=round(sum(math.dist(a,b) for a,b in zip(points,points[1:])),3),
        cells_loaded=cells, unique_cells=len(set(cells)),
        update_count=len(rows),
        first_kernel_available=int(rows[0]['after_available']),
        last_kernel_available=int(rows[-1]['after_available']),
        minimum_kernel_available=min(int(r['after_available']) for r in rows),
        observation='Longer outward travel with obstacle stops; no completed return route. Radius still collapses far below UI distance.',
        accepted_long_traversal=False, physical_ps3_evidence=False)
    destination=ROOT/'reports/input/wp1444-traversal-baseline-review.json'
    with destination.open('x') as stream: json.dump(result,stream,indent=2)
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
