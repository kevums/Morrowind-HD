#!/usr/bin/env python3
"""Assess actual particle submission and RSX fog-constant readbacks in closed evidence."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from inspect_particle_shaders_wp1318 import EXPECTED
from compare_live_cache_town_wp1314 import load


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(text, marker):
    return [dict(re.findall(r'(\w+)=(.*?)(?= \w+=|$)', line))
            for line in text.splitlines() if line.startswith(marker + ' ')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison', type=Path, required=True)
    parser.add_argument('--particles', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Assessment output must be new')
    comparison = json.loads(args.comparison.read_text(encoding='utf-8'))
    particles = json.loads(args.particles.read_text(encoding='utf-8'))
    candidate = Path(comparison['candidate'])
    if particles['comparison_sha256'] != sha(args.comparison) or Path(particles['candidate']) != candidate:
        raise ValueError('Inherited particle assessment does not match the street comparison')
    runner = json.loads((candidate / 'wp1310-runner-result.json').read_text(encoding='utf-8'))
    if not all(runner.get(k) is True for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored')):
        raise ValueError('Evidence must be closed and restored')
    observed = load(candidate)
    if observed['hashes'] != comparison['after']['hashes'] or observed['main'] != comparison['candidate_main_passes']:
        raise ValueError('Closed evidence changed after the inherited comparison')
    tty_path = candidate / 'TTY.log'
    text = tty_path.read_text(encoding='utf-8', errors='strict')
    draws = records(text, 'OPENMW_PS3_WP1317_PARTICLE_SUBMISSION')
    fog = records(text, 'OPENMW_PS3_WP1319_WORLD_FOG_VARIANT')
    groups = {kind: [r for r in draws if r.get('program_sha') == identity[0]] for kind, identity in EXPECTED.items()}
    phases = {r.get('phase'): r for r in fog}
    fields = ('frame', 'epoch', 'slot', 'offset', 'additive_fog', 'alpha_test', 'alpha_ref',
              'fog_r', 'fog_g', 'fog_b', 'weather_r', 'weather_g', 'weather_b', 'local_readback')
    complete = len(fog) == 3 and set(phases) == {'1', '2', '4'} and all(row.get('schema') == '1' and
        all(key in row and math.isfinite(float(row[key])) for key in fields) for row in fog)

    def ordinary(row):
        return row['additive_fog'] == '0' and row['local_readback'] == '1' and all(
            abs(float(row['fog_' + c]) - float(row['weather_' + c])) <= 0.000002 for c in 'rgb')

    def submitted(group, blend):
        return bool(group) and all(row.get('mapping_status') == '0' and row.get('program') == '3'
            and row.get('blend') == blend and row.get('accepted') == '1' and row.get('submitted') == '1'
            and row.get('resource_visited') == '1' and row.get('resource_skipped') == '0'
            and row.get('resource_status') == '0' and row.get('depth_test') == '1'
            and row.get('depth_write') == '0' for row in group)

    checks = {
        'all_original_street_gates_passed': comparison.get('sampled_transparent_routing_passed') is True and all(
            len(comparison.get(k, {})) == 8 and all(comparison[k].values()) for k in ('comparison_checks', 'render_checks')),
        'all_original_particle_gates_passed': particles.get('sampled_particle_routing_passed') is True
            and len(particles.get('checks', {})) == 8 and all(particles['checks'].values()),
        'every_observed_fire_draw_submitted_additively': submitted(groups['fire'], '3'),
        'every_observed_smoke_draw_submitted_with_alpha': submitted(groups['smoke'], '1'),
        'all_particle_records_accounted_by_captured_programs': len(draws) == sum(map(len, groups.values())) and bool(draws),
        'three_bounded_fog_observations_complete': complete,
        'ordinary_weather_fog_before_additive_verified': complete and ordinary(phases['1']),
        'additive_black_fog_verified_in_local_microcode': complete and phases['2']['additive_fog'] == '1'
            and phases['2']['local_readback'] == '1' and all(float(phases['2']['fog_' + c]) == 0.0 for c in 'rgb')
            and any(abs(float(phases['2']['weather_' + c])) > 0.000002 for c in 'rgb'),
        'ordinary_weather_fog_after_additive_verified': complete and ordinary(phases['4'])
            and int(phases['4']['frame']) >= int(phases['2']['frame']),
        'same_frame_fog_switch_uses_distinct_cache_entries': complete
            and phases['4']['frame'] == phases['2']['frame'] and phases['4']['epoch'] == phases['2']['epoch']
            and phases['4']['slot'] != phases['2']['slot'] and phases['4']['offset'] != phases['2']['offset'],
        'completed_shader_source_capture_removed': 'OPENMW_PS3_WP1318_SHADER_CAPTURE_RESULT' not in text,
    }
    report = {'work_package': 'WP-1319', 'candidate': str(candidate), 'comparison': str(args.comparison),
              'comparison_sha256': sha(args.comparison), 'particle_assessment': str(args.particles),
              'particle_assessment_sha256': sha(args.particles), 'tty_sha256': sha(tty_path),
              'checks': checks, 'sampled_additive_particle_fog_passed': all(checks.values()),
              'particle_records': groups, 'fog_records': fog,
              'ordinary_after_additive_in_same_frame': complete and phases['4']['frame'] == phases['2']['frame'],
              'all_nearby_rendering_accepted': False, 'visual_effect_correctness_proven': False,
              'physical_ps3_evidence': False, 'hardware_package_promoted': False}
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps({'checks': checks, 'sampled_additive_particle_fog_passed': all(checks.values())}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
