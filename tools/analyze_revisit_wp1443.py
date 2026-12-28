"""Summarize a closed hill-return run; never inspect live guest logs."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--trips', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    closure_path = args.run / 'wp1441-exterior-budget-result.json'
    closure = json.loads(closure_path.read_text())
    tty = args.run / 'TTY.log'
    lines = tty.read_text(errors='replace').splitlines()

    def rows(marker):
        return [dict(re.findall(r'(\w+)=([^\s]+)', line)) for line in lines if marker in line]

    updates = rows('OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=')
    assert updates
    blocked = [row for row in updates if row['memory_blocked'] != '0']
    report = dict(
        run=str(args.run), eboot_sha256=closure['eboot_sha256'],
        input_route_trips=args.trips, route='36 seconds outward, 36 seconds backward per trip',
        route_limitation='Fixed input duration; collisions and frame pacing affect endpoint coordinates.',
        closure_sha256=hashlib.sha256(closure_path.read_bytes()).hexdigest(),
        tty_sha256=hashlib.sha256(tty.read_bytes()).hexdigest(),
        updates=len(updates), activated=sum(int(x['activated']) for x in updates),
        retired=sum(int(x['retired']) for x in updates), blocked_updates=len(blocked),
        first_blocked=blocked[0] if blocked else None, last_update=updates[-1],
        minimum_kernel_free=min(int(x['after_available']) for x in updates),
        grid_allocator_samples=rows('OPENMW_PS3_EXTERIOR_ALLOCATOR_TRIM schema='),
        grid_native_cleanup=rows('OPENMW_PS3_EXTERIOR_NATIVE_RESOURCE_CLEAR schema='),
        loading_exceptions=sum('failed to render' in x.lower() for x in lines),
        hardware_evidence=False, framerate_acceptance=False,
    )
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('run', 'input_route_trips', 'updates', 'activated',
        'retired', 'blocked_updates', 'minimum_kernel_free', 'last_update')}, indent=2))


if __name__ == '__main__':
    main()
