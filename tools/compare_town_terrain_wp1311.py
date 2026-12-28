#!/usr/bin/env python3
"""Compare closed fixed-town diagnostics; terrain routing acceptance is scoped."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def rows(text, marker):
    return [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in text.splitlines()
            if line.startswith(marker + ' ')]


def read(directory):
    text = (directory / 'TTY.log').read_text()
    passes = rows(text, 'OPENMW_PS3_WP1298_RENDER_PASS')
    main = [p for p in passes if p.get('main_scene') == '1']
    samples = {p['sample'] for p in main}
    residency = rows(text, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    return {'runtime': json.loads((directory / 'result.json').read_text()),
            'runner': json.loads((directory / 'wp1310-runner-result.json').read_text()),
            'main': main, 'orthographic': [p for p in passes if p.get('perspective') == '0'],
            'rejections': [r for r in rows(text, 'OPENMW_PS3_WP1298_RENDER_REJECTION') if r['sample'] in samples],
            'capture': rows(text, 'OPENMW_PS3_WP1298_NEARBY_READBACK'),
            'residency': {'samples': len(residency),
                          'blocked_samples': sum(r.get('memory_blocked') == '1' for r in residency),
                          'min_available_bytes': min((int(r['after_available']) for r in residency), default=0),
                          'last': residency[-1] if residency else None},
            'hashes': {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
                       for name in ['TTY.log', 'RPCS3.log', 'result.json', 'wp1310-runner-result.json',
                                    'openmw_ps3_wp1298_nearby_frame.ppm', 'openmw_ps3_wp1298_nearby_readback.txt']}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--expected-eboot', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Report must be new')
    before, after = read(args.baseline), read(args.candidate)
    b, a = before['main'], after['main']
    checks = {
        'both_collected_and_restored': all(r['runner']['runtime_collected']
            and r['runner']['runtime_stopped'] and r['runner']['input_state_restored'] for r in [before, after]),
        'executable_identities': before['runtime']['eboot_sha256'] ==
            'b52058814353bed758d5214618c37853a29f6932bde5e85da01391ca8de50277'
            and after['runtime']['eboot_sha256'] == args.expected_eboot,
        'sixteen_distinct_main_frames_each': all(len(m) == len({p['frame'] for p in m}) == 16 for m in [b, a]),
        'same_camera_projection_and_fog': bool(a) and bool(b) and all(p.get(k) == b[0].get(k)
            for p in a + b for k in ['camera_name','perspective','viewport','near','far','fog_start','fog_scale']),
        'baseline_has_seven_rejected_blends': bool(b) and all(p['terrain_blend'] == '16' and p['rejected'] == '10' for p in b)
            and sum(int(r['count']) for r in before['rejections'] if r['reason'] == '20') == 7 * len(b),
        'all_seven_missing_layers_submitted': bool(a) and all(p['terrain_blend'] == '23' for p in a),
        'no_blending_rejections': not any(r['reason'] == '20' for r in after['rejections']),
        'no_lowering_skips': bool(a) and all(p['skipped'] == '0' for p in a),
        'remaining_rejections_bounded': bool(a) and all(int(p['rejected']) <= 3 for p in a),
        'other_categories_retained': bool(a) and all(p['terrain_base'] == p['terrain_weighted_base'] == '7'
            and p['water'] == '1' and p['sky'] == '3' and int(p['other']) >= 101 for p in a),
        'color_capture_from_eighth_terrain_frame': len(after['capture']) == 1
            and after['capture'][0].get('captured') == '1' and after['capture'][0].get('main_terrain_frames') == '8'
            and after['capture'][0].get('frame') in {p['frame'] for p in a},
    }
    report = {'work_package': 'WP-1311', 'baseline_evidence': str(args.baseline),
              'candidate_evidence': str(args.candidate), 'checks': checks,
              'terrain_routing_passed': all(checks.values()), 'baseline': before, 'candidate': after,
              'visual_review_required': True, 'scenery_residency_fixed': False,
              'all_nearby_rendering_accepted': False, 'physical_ps3_evidence': False,
              'scope': 'Checks native submissions for the fixed town view. Does not certify pixels, scene completeness or PS3 FPS.'}
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'checks': checks, 'terrain_routing_passed': report['terrain_routing_passed']}, indent=2))
    return 0 if report['terrain_routing_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
