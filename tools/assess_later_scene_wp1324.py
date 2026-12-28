#!/usr/bin/env python3
"""Join closed later scene images to their actual native passes and surrounding loading records."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load

PASS = 'OPENMW_PS3_WP1324_LATE_RENDER_PASS'
CAPTURE = 'OPENMW_PS3_WP1324_LATE_READBACK'
UPDATE = 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE'
TARGETS = [32, 96, 192]


def verify_capture_join(early, passes, captures):
    if len(early) != 16 or len({r['frame'] for r in early}) != 16 \
        or len(passes) != 3 or len(captures) != 3:
        raise ValueError('Expected sixteen original passes and three independent later captures')
    last = max(int(r['frame']) for r in early)
    for ordinal, (p, c) in enumerate(zip(passes, captures), 1):
        if p.get('sample') != str(ordinal) or c.get('ordinal') != str(ordinal) \
            or p.get('schema') != '2' or c.get('schema') != '1' \
            or p.get('frame') != c.get('frame') or p.get('osg_frame') != p.get('frame') \
            or int(p['frame']) <= last or p.get('main_terrain_frames') != '16' \
            or c.get('early_main_frames') != '16' or c.get('post_window_main_passes') != str(TARGETS[ordinal - 1]) \
            or c.get('captured') != '1' or c.get('settled_claim') != '0' \
            or p.get('active') != '1' or p.get('main_scene') != '1' or p.get('finish_ok') != '1' \
            or int(p.get('terrain_base', 0)) + int(p.get('terrain_blend', 0)) == 0 \
            or any(p.get(k) != early[0].get(k) for k in (
                'camera_name', 'perspective', 'viewport', 'near', 'far', 'fog_start', 'fog_scale')):
            raise ValueError('Later image does not identify the expected completed primary-scene pass')
        if p.get('camera_name') != 'SceneCam' or p.get('perspective') != '1' \
            or int(p['frame']) - last < TARGETS[ordinal - 1] - (TARGETS[ordinal - 2] if ordinal > 1 else 0):
            raise ValueError('Later observation cadence or primary camera changed')
        last = int(p['frame'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    comparison = json.loads(args.comparison.read_bytes())
    evidence = Path(comparison['candidate'])
    runner = json.loads((evidence / 'wp1310-runner-result.json').read_bytes())
    if not all(runner.get(k) is True for k in ('runtime_stopped', 'runtime_collected',
        'input_state_restored', 'temporary_profile_removed', 'later_scene_capture_requested')):
        raise ValueError('Expected closed, restored evidence from the requested later-capture fixture')
    after = load(evidence)
    if after['hashes'] != comparison['after']['hashes'] or after['main'] != comparison['candidate_main_passes'] \
        or not comparison.get('sampled_transparent_routing_passed') \
        or any(len(comparison[k]) != 8 or not all(comparison[k].values()) for k in ('comparison_checks', 'render_checks')):
        raise ValueError('Original street comparison or its evidence changed')
    audit = json.loads((evidence / 'post-run-payload-audit.json').read_bytes())
    if audit.get('passed') is not True or audit.get('payload_count') != 410 or audit.get('owner_count') != 6:
        raise ValueError('Expected all 410 staged payloads and six owner files unchanged')
    text = (evidence / 'TTY.log').read_text(errors='strict')
    passes, captures = records(text, PASS), records(text, CAPTURE)
    verify_capture_join(after['main'], passes, captures)
    switches = records(text, 'OPENMW_PS3_WP1324_LATE_DIAGNOSTIC')
    if len(switches) != 1 or switches[0].get('enabled') != '1' \
        or switches[0].get('post_window_main_passes') != '32,96,192':
        raise ValueError('Missing bounded diagnostic activation')
    lines = text.splitlines()
    updates = [(i + 1, records(line, UPDATE)[0]) for i, line in enumerate(lines) if line.startswith(UPDATE + ' ')]
    observations = []
    previous_line = 0
    for ordinal, (p, c) in enumerate(zip(passes, captures), 1):
        positions = [i + 1 for i, line in enumerate(lines) if line.startswith(CAPTURE + ' ')
            and records(line, CAPTURE)[0].get('ordinal') == str(ordinal)]
        assert len(positions) == 1
        line_number = positions[0]
        before = [v for v in updates if v[0] < line_number]
        following = [v for v in updates if v[0] > line_number]
        interval = [v for v in updates if previous_line < v[0] < line_number]
        marker = evidence / f'openmw_ps3_wp1324_later_{ordinal}.txt'
        image = evidence / f'openmw_ps3_wp1324_later_{ordinal}.ppm'
        marker_rows = records(marker.read_text(errors='strict'), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
        if len(marker_rows) != 1:
            raise ValueError('Missing native image marker')
        m = marker_rows[0]
        data = image.read_bytes()
        if not data.startswith(b'P6\n1280 720\n255\n') or len(data) != 16 + 1280 * 720 * 3 \
            or m.get('schema') != '2' or m.get('status') != 'captured' or m.get('width') != '1280' \
            or m.get('height') != '720' or m.get('image_written') != '1' or m.get('passed') != '1' \
            or int(m.get('image_bytes', 0)) != len(data) or m.get('buffer') != c.get('buffer'):
            raise ValueError('Incomplete or mismatched native image')
        observations.append({'ordinal': ordinal, 'native_pass': p, 'capture': c, 'tty_line': line_number,
            'image': str(image), 'image_sha256': sha(image), 'marker': str(marker), 'marker_sha256': sha(marker),
            'preceding_residency_update_in_tty': before[-1] if before else None,
            'following_residency_update_in_tty': following[0] if following else None,
            'updates_since_previous_capture': len(interval),
            'memory_blocked_updates_since_previous_capture': sum(r.get('memory_blocked') == '1' for _, r in interval),
            'activated_since_previous_capture': sum(int(r.get('activated', 0)) for _, r in interval),
            'retired_since_previous_capture': sum(int(r.get('retired', 0)) for _, r in interval),
            'residency_records_have_frame_identity': False})
        previous_line = line_number
    report = {'work_package': 'WP-1324', 'comparison': str(args.comparison), 'comparison_sha256': sha(args.comparison),
        'evidence': str(evidence), 'tty_sha256': sha(evidence / 'TTY.log'),
        'audit_sha256': sha(evidence / 'post-run-payload-audit.json'),
        'original_sixteen_frame_comparison_passed': True, 'all_three_later_capture_joins_passed': True,
        'late_passes': passes, 'late_rejections': records(text, 'OPENMW_PS3_WP1324_LATE_RENDER_REJECTION'),
        'late_lowering_skips': [int(p['skipped']) for p in passes], 'observations': observations,
        'interpretation': 'Residency updates are surrounding TTY records, not a frame-exact loading snapshot.',
        'loading_complete_proven': False, 'settled_visibility_proven': False, 'visual_review_required': True,
        'physical_ps3_evidence': False, 'hardware_package_promoted': False}
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1324_LATER_SCENE_CAPTURE_JOIN_PASS frames=' + ','.join(p['frame'] for p in passes))


if __name__ == '__main__':
    main()
