#!/usr/bin/env python3
"""Add particle-specific checks to an unchanged WP1315 street comparison."""
import argparse
import hashlib
import json
from pathlib import Path

from compare_live_cache_town_wp1314 import load, range_of


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--later-scene-capture', action='store_true',
        help='Require exactly the additional WP1324 capture sentinel and a 410-file audit')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Report must be new')
    comparison = json.loads(args.comparison.read_text(encoding='utf-8'))
    candidate = Path(comparison['candidate'])
    runner = json.loads((candidate / 'wp1310-runner-result.json').read_text(encoding='utf-8'))
    if runner.get('runtime_stopped') is not True:
        parser.error('Evidence must be closed before inspection')
    after = load(candidate)
    if after['hashes'] != comparison['after']['hashes'] or after['main'] != comparison['candidate_main_passes']:
        parser.error('Closed evidence no longer matches the inherited comparison')
    audit_path = candidate / 'post-run-payload-audit.json'
    audit = json.loads(audit_path.read_text(encoding='utf-8')) if audit_path.exists() else {}
    stage = Path(comparison['candidate_stage'])
    stage_identity = json.loads((stage / 'result.json').read_bytes())
    expected_payloads = 409
    extra_capture_payload_valid = True
    if args.later_scene_capture:
        expected_payloads = 410
        relative = 'USRDIR/openmw/wp1324-later-scene-capture.enabled'
        sentinel = stage / 'stage' / relative
        expected_sentinel = hashlib.sha256(b'WP1324\n').hexdigest()
        extra_capture_payload_valid = stage_identity.get('later_scene_capture_requested') is True \
            and runner.get('later_scene_capture_requested') is True and sentinel.is_file() \
            and sha(sentinel) == expected_sentinel and sum(row.get('path') == relative \
                and row.get('expected_sha256') == expected_sentinel for row in audit.get('payloads', [])) == 1
    audited_files = audit.get('payloads', []) + audit.get('owner_files', [])
    frames = after['main']
    fields = ('particle_systems', 'particle_empty', 'particle_submitted')
    complete = bool(frames) and all(all(str(row.get(key, '')).isdecimal() for key in fields) for row in frames)
    positive = [int(row.get('particle_submitted', 0)) > 0 for row in frames]
    capture_frames = {row.get('frame') for row in after['capture'] if row.get('captured') == '1'}
    inherited = comparison.get('sampled_transparent_routing_passed') is True and all(
        len(comparison.get(key, {})) == 8 and all(comparison[key].values())
        for key in ('comparison_checks', 'render_checks'))
    checks = {
        'original_street_comparison_passed': inherited,
        'particle_census_present_in_every_main_sample': complete,
        'consecutive_main_samples_submit_particles': complete and any(x and y for x, y in zip(positive, positive[1:])),
        'every_reached_system_empty_or_submitted': complete and all(int(row['particle_systems']) ==
            int(row['particle_empty']) + int(row['particle_submitted']) for row in frames),
        'captured_main_frame_contains_particle_submission': complete and any(
            row['frame'] in capture_frames and int(row['particle_submitted']) > 0 for row in frames),
        'no_unsupported_particle_system_rejections': not any(row['reason'] == '38' for row in after['rejections']),
        'main_config_restored': bool(runner.get('main_config_sha256_before')) and
            runner.get('main_config_sha256_before') == runner.get('main_config_sha256_after'),
        'post_run_payload_and_owner_audit_passed': audit.get('passed') is True and
            audit.get('selected_rpcs3_stopped') is True and extra_capture_payload_valid and
            len(audit.get('payloads', [])) == expected_payloads and
            len(audit.get('owner_files', [])) == 6 and all(row.get('passed') is True and
                row.get('actual_sha256') == row.get('expected_sha256') for row in audited_files) and
            audit.get('payload_manifest_sha256') == sha(stage / 'PAYLOAD-SHA256SUMS') and
            audit.get('stage_result_sha256') == sha(stage / 'result.json'),
    }
    before_residents = comparison['before']['residency']['last']
    after_residents = after['residency']['last']
    delta = int(after_residents['residents']) - int(before_residents['residents']) if before_residents and after_residents else None
    report = {
        'work_package': 'WP-1316', 'comparison': str(args.comparison), 'comparison_sha256': sha(args.comparison),
        'candidate': str(candidate), 'checks': checks, 'sampled_particle_routing_passed': all(checks.values()),
        'expected_payload_count': expected_payloads, 'later_scene_capture_requested': args.later_scene_capture,
        'particle_ranges': {key: range_of(frames, key) if complete else None for key in fields},
        'final_resident_delta': delta, 'residency_no_lower': delta is not None and delta >= 0,
        'candidate_main_passes': frames, 'candidate_rejections': after['rejections'],
        'visual_review_required': True, 'all_nearby_rendering_accepted': False, 'physical_ps3_evidence': False,
        'scope': 'Particle submission checks only; residency differences and visual failures still prevent promotion.',
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('checks', 'sampled_particle_routing_passed', 'particle_ranges',
        'final_resident_delta', 'residency_no_lower')}, indent=2))
    return 0 if report['sampled_particle_routing_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
