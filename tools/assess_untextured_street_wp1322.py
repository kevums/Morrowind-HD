#!/usr/bin/env python3
"""Assess bounded untextured submissions in closed, restored street evidence."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load

EXPECTED = 'bb3a6146118341ad331946d657b8ade3224881c42371f3af3c4ad63311e37c29'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison', type=Path, required=True)
    parser.add_argument('--particles', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    comparison = json.loads(args.comparison.read_bytes())
    particles = json.loads(args.particles.read_bytes())
    evidence = Path(comparison['candidate'])
    runner = json.loads((evidence / 'wp1310-runner-result.json').read_bytes())
    if not all(runner.get(k) is True for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored')):
        raise ValueError('Expected closed and restored runtime evidence')
    after = load(evidence)
    if after['hashes'] != comparison['after']['hashes'] or after['main'] != comparison['candidate_main_passes'] \
            or particles.get('comparison_sha256') != sha(args.comparison):
        raise ValueError('Evidence/assessment identities differ')
    tty = evidence / 'TTY.log'
    text = tty.read_text(errors='strict')
    observed = records(text, 'OPENMW_PS3_WP1322_UNTEXTURED_RESULT')
    rejected = records(text, 'OPENMW_PS3_WP1299_REJECTED_LEAF')
    frames = {r['frame'] for r in after['main']}
    checks = {
        'original_street_gates_passed': comparison.get('sampled_transparent_routing_passed') is True and all(
            len(comparison.get(k, {})) == 8 and all(comparison[k].values()) for k in ('comparison_checks', 'render_checks')),
        'original_particle_and_payload_audit_gates_passed': particles.get('sampled_particle_routing_passed') is True
            and len(particles.get('checks', {})) == 8 and all(particles['checks'].values()),
        'bounded_observations_complete': 1 <= len(observed) <= 4
            and [r.get('ordinal') for r in observed] == [str(i + 1) for i in range(len(observed))],
        'observed_exact_untextured_shader_submitted': bool(observed) and all(r.get('schema') == '1'
            and r.get('sha') == EXPECTED and r.get('status') == '0' and r.get('accepted') == '1'
            and r.get('submitted') == '1' and r.get('resource_skips') == '0' and r.get('uv') == '0' for r in observed),
        'captured_missing_uv_shape_submitted_in_main_window': any(r.get('name') == 'Tri_Box02'
            and r.get('vertices') == '24' and r.get('indices') == '36' and r.get('frame') in frames for r in observed),
        'missing_uv_shape_no_longer_rejected': not any(r.get('name') == 'Tri_Box02' and r.get('reason') == '13'
            for r in rejected),
    }
    report = {'work_package': 'WP-1322', 'comparison': str(args.comparison), 'comparison_sha256': sha(args.comparison),
        'particles': str(args.particles), 'particles_sha256': sha(args.particles), 'evidence': str(evidence),
        'tty_sha256': sha(tty), 'checks': checks, 'observations': observed,
        'sampled_untextured_submission_passed': all(checks.values()), 'all_nearby_rendering_accepted': False,
        'settled_visibility_proven': False, 'physical_ps3_evidence': False, 'hardware_package_promoted': False}
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps({'checks': checks, 'sampled_untextured_submission_passed': all(checks.values())}))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
