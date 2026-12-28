#!/usr/bin/env python3
"""Evaluate CLOSED street captures without weakening the original town gates."""
import argparse
import json
from pathlib import Path

from compare_live_cache_town_wp1314 import load, range_of, summary


def reject_counts(run, sample):
    return {r['reason']: int(r['count']) for r in run['rejections'] if r['sample'] == sample}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'candidate', 'baseline-stage', 'candidate-stage', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--expected-eboot', required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Report must be new')
    for directory in (args.baseline, args.candidate):
        runner = json.loads((directory / 'wp1310-runner-result.json').read_text(encoding='utf-8'))
        if runner.get('runtime_stopped') is not True:
            p.error('Evidence must be closed before inspection')
    before, after = load(args.baseline), load(args.candidate)
    b, a = before['main'], after['main']
    stages = [json.loads((root / 'result.json').read_text(encoding='utf-8'))
              for root in (args.baseline_stage, args.candidate_stage)]
    known_fixtures = {
        '36c0864d705e0904c279ba94b0797a5beb5a403ec6359fc0ba22fc762ae9bd50',
        '9ff3bc0b25e546e3940a833ecccb9d8615f9618604db0706af7e9b72ad72b1f2',
    }
    shared = min(len(before['activated']), len(after['activated']))
    activation = lambda row: [row.get(k) for k in ('id', 'distance', 'player_x', 'player_y')]
    common = {
        'closed_and_restored': all(all(r['runner'].get(k) is True for k in
            ('runtime_collected', 'runtime_stopped', 'input_state_restored', 'temporary_profile_removed'))
            for r in (before, after)),
        'expected_executables': before['runtime']['eboot_sha256'] ==
            '9e81f561fcff3f2e129b05aeddd24411b82e69e03055b108edff58cbc08e91e8'
            and after['runtime']['eboot_sha256'] == args.expected_eboot
            and stages[0]['eboot_sha256'] == before['runtime']['eboot_sha256']
            and stages[1]['eboot_sha256'] == args.expected_eboot,
        'same_known_street_fixture': stages[0]['startup_script_sha256'] in known_fixtures
            and stages[0]['startup_script_sha256'] == stages[1]['startup_script_sha256']
            and all(s['player_start'] == [-11300, -70950, 350, 0] for s in stages),
        'same_initial_references': bool(before['initial']) and before['initial'] == after['initial'],
        'same_shared_activation_order': shared >= 8 and
            [activation(r) for r in before['activated'][:shared]] ==
            [activation(r) for r in after['activated'][:shared]],
        'same_camera_and_fog': bool(a) and bool(b) and all(row.get(k) == b[0].get(k)
            for row in a + b for k in ('camera_name', 'perspective', 'viewport', 'near', 'far', 'fog_start', 'fog_scale')),
        'same_loading_policy': bool(before['policy']) and before['policy'] == after['policy'],
        'no_fatal_or_enomem': all(r['runtime']['fatal_lines'] == r['runtime']['cell_enomem_lines'] == 0
            for r in (before, after)),
    }
    # Objects stream into this view. Require consecutive positive samples, while
    # preserving every observed failure rather than assuming all bins are full.
    positive = [int(r.get('single_traversal_leaves', 0)) > 0 and
                int(r.get('single_traversal_submitted', 0)) > 0 for r in a]
    expected_rejections = []
    for frame in b:
        counts = reject_counts(before, frame['sample'])
        counts['2'] = counts.get('2', 0) - 1  # Only the transparent callback is admitted.
        expected_rejections.append({k: v for k, v in counts.items() if v})
    render = {
        'sixteen_distinct_main_frames_each': all(len(frames) == len({r['frame'] for r in frames}) == 16 for frames in (a, b)),
        'single_traversal_bin_once_per_main': bool(a) and all(r.get('single_traversal_bins') == '1' for r in a),
        'consecutive_samples_submit_transparent_leaves': any(x and y for x, y in zip(positive, positive[1:])),
        'terrain_water_sky_retained': bool(a) and all(r['terrain_base'] == r['terrain_weighted_base'] == '10'
            and r['terrain_blend'] == '29' and r['water'] == '1' and r['sky'] == '3' for r in a + b),
        'original_other_draw_floor_retained': bool(a) and all(int(r['other']) - int(r.get('single_traversal_submitted', 0)) >= 87 for r in a),
        'no_lowering_skips': bool(a) and all(r['skipped'] == '0' for r in a),
        'only_original_rejections_after_callback_removal': len(a) == len(b) == 16 and all(
            reject_counts(after, r['sample']) == expected and int(r['rejected']) == sum(expected.values())
            for r, expected in zip(a, expected_rejections)),
        'eighth_main_frame_captured': len(after['capture']) == 1 and after['capture'][0].get('captured') == '1'
            and after['capture'][0].get('main_terrain_frames') == '8'
            and after['capture'][0].get('frame') in {r['frame'] for r in a},
    }
    report = {
        'work_package': 'WP-1315', 'baseline': str(args.baseline), 'candidate': str(args.candidate),
        'baseline_stage': str(args.baseline_stage), 'candidate_stage': str(args.candidate_stage),
        'comparison_checks': common, 'render_checks': render,
        'sampled_transparent_routing_passed': all(common.values()) and all(render.values()),
        'before': summary(before), 'after': summary(after),
        'single_traversal_ranges': {k: range_of(a, k) if a and all(k in r for r in a) else None
            for k in ('single_traversal_bins', 'single_traversal_leaves', 'single_traversal_submitted')},
        'candidate_main_passes': a, 'candidate_rejections': after['rejections'],
        'expected_remaining_rejections_by_main_sample': expected_rejections,
        'shared_activation_count': shared,
        'capture_color_changed': before['hashes']['openmw_ps3_wp1298_nearby_frame.ppm'] !=
            after['hashes']['openmw_ps3_wp1298_nearby_frame.ppm'],
        'visual_review_required': True, 'all_transparent_effects_accepted': False,
        'all_nearby_rendering_accepted': False, 'physical_ps3_evidence': False,
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('comparison_checks', 'render_checks',
        'sampled_transparent_routing_passed', 'single_traversal_ranges', 'capture_color_changed')}, indent=2))
    return 0 if report['sampled_transparent_routing_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
