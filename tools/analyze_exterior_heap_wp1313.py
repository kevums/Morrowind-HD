#!/usr/bin/env python3
"""Analyze a CLOSED WP1313 town run without combining incompatible memory pools."""
import argparse
import hashlib
import json
from pathlib import Path

from compare_town_terrain_wp1311 import rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--expected-eboot', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Report must be new')
    names = ['TTY.log', 'RPCS3.log', 'result.json', 'wp1310-runner-result.json']
    data = {name: (args.evidence / name).read_bytes() for name in names}
    runtime = json.loads(data['result.json'])
    runner = json.loads(data['wp1310-runner-result.json'])
    text = data['TTY.log'].decode('utf-8', errors='replace')
    census = [{k: int(v) for k, v in row.items()} for row in rows(text, 'OPENMW_PS3_WP1313_EXTERIOR_HEAP')]
    blocked = [r for r in census if r['blocked']]
    residency = rows(text, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    checks = {
        'closed_and_restored': all(runner.get(k) is True for k in ['runtime_collected', 'runtime_stopped', 'input_state_restored']),
        'expected_executable': runtime['eboot_sha256'] == args.expected_eboot,
        'bounded_ordered_census': bool(census) and len(census) <= 16 and [r['sample'] for r in census] == list(range(1, len(census) + 1)),
        'memory_queries_succeeded': bool(census) and all(r['query_result'] == 0 for r in census),
        'allocator_fields_consistent': bool(census) and all(r['arena'] == r['allocated'] + r['free'] and 0 <= r['releasable'] <= r['free'] for r in census),
        'unchanged_policy': bool(census) and all(r['policy_changed'] == 0 for r in census),
        'pressure_observed': bool(blocked),
    }
    report = {'work_package': 'WP-1313', 'evidence': str(args.evidence), 'checks': checks,
              'census_valid': all(checks.values()), 'census': census,
              'first_blocked': blocked[0] if blocked else None,
              'residency_updates': len(residency),
              'blocked_residency_updates': sum(r['memory_blocked'] == '1' for r in residency),
              'last_residency': residency[-1] if residency else None,
              'runtime_summary': {key: runtime.get(key) for key in ['elapsed_seconds',
                  'ppu_decoder', 'ppu_decoder_request_honored', 'cell_enomem_lines', 'fatal_lines']},
              'closed_evidence_sha256': {name: hashlib.sha256(value).hexdigest() for name, value in data.items()},
              'interpretation_limits': [
                  'Allocator free bytes may be fragmented and are not a guaranteed contiguous allocation.',
                  'Releasable bytes are a subset of allocator free bytes, not another memory pool.',
                  'RSX local memory is separate from kernel-available main memory.',
                  'This observation does not validate a lower loading reserve or identify individual resource owners.'
              ], 'memory_policy_fixed': False, 'all_nearby_rendering_accepted': False, 'physical_ps3_evidence': False}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': checks, 'first_blocked': report['first_blocked']}, indent=2))
    return 0 if report['census_valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
