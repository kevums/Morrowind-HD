#!/usr/bin/env python3
"""Inspect closed fixed-town evidence for the transparent-bin renderer change."""
import argparse
import json
from pathlib import Path

from compare_live_cache_town_wp1314 import load, range_of, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--expected-eboot', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Report must be new')
    before, after = load(args.baseline), load(args.candidate)
    b, a = before['main'], after['main']
    shared = min(len(before['activated']), len(after['activated']))
    activation = lambda row: [row.get(k) for k in ['id', 'distance', 'player_x', 'player_y']]
    comparison = {
        'closed_and_input_restored': all(all(run['runner'].get(k) is True for k in
            ['runtime_collected', 'runtime_stopped', 'input_state_restored', 'temporary_profile_removed'])
            for run in [before, after]),
        'expected_executables': before['runtime']['eboot_sha256'] ==
            '9e81f561fcff3f2e129b05aeddd24411b82e69e03055b108edff58cbc08e91e8'
            and after['runtime']['eboot_sha256'] == args.expected_eboot,
        'same_initial_references': bool(before['initial']) and before['initial'] == after['initial'],
        'same_shared_activation_order': shared >= 8 and
            [activation(r) for r in before['activated'][:shared]] ==
            [activation(r) for r in after['activated'][:shared]],
        'same_camera_and_fog': bool(a) and bool(b) and all(p.get(k) == b[0].get(k) for p in a + b
            for k in ['camera_name', 'perspective', 'viewport', 'near', 'far', 'fog_start', 'fog_scale']),
        'same_loading_policy': bool(before['policy']) and before['policy'] == after['policy'],
        'no_fatal_or_enomem': after['runtime']['fatal_lines'] == 0 and after['runtime']['cell_enomem_lines'] == 0,
    }
    rendering = {
        'sixteen_main_frames_each': all(len(frames) == len({r['frame'] for r in frames}) == 16 for frames in [a, b]),
        'single_traversal_bin_reached_once_per_main_pass': bool(a) and all(r.get('single_traversal_bins') == '1' for r in a),
        'new_bin_has_leaves_and_submissions': bool(a) and all(int(r.get('single_traversal_leaves', 0)) > 0
            and int(r.get('single_traversal_submitted', 0)) > 0 for r in a),
        'terrain_water_sky_retained': bool(a) and all(r['terrain_base'] == r['terrain_weighted_base'] == '7'
            and r['terrain_blend'] == '23' and r['water'] == '1' and r['sky'] == '3' for r in a),
        'original_other_draw_floor_retained': bool(a) and all(int(r['other']) - int(r.get('single_traversal_submitted', 0)) >= 101 for r in a),
        'no_lowering_skips': bool(a) and all(r['skipped'] == '0' for r in a),
        'only_two_known_remaining_extractor_rejections': bool(a) and all(r['rejected'] == '2' for r in a)
            and len(after['rejections']) == 2 * len(a)
            and all(sorted((r['reason'], r['count']) for r in after['rejections']
                if r['sample'] == frame['sample']) == [('2', '1'), ('6', '1')] for frame in a),
        'eighth_main_frame_captured': len(after['capture']) == 1
            and after['capture'][0].get('captured') == '1' and after['capture'][0].get('main_terrain_frames') == '8'
            and after['capture'][0].get('frame') in {r['frame'] for r in a},
    }
    report = {
        'work_package': 'WP-1315', 'baseline': str(args.baseline), 'candidate': str(args.candidate),
        'comparison_checks': comparison, 'render_checks': rendering,
        'sampled_transparent_routing_passed': all(comparison.values()) and all(rendering.values()),
        'before': summary(before), 'after': summary(after),
        'single_traversal_ranges': {k: range_of(a, k) if a and all(k in r for r in a) else None for k in
            ['single_traversal_bins', 'single_traversal_leaves', 'single_traversal_submitted']},
        'candidate_rejections': after['rejections'], 'candidate_main_passes': a,
        'shared_activation_count': shared,
        'final_residency_delta': int(after['residency']['last']['residents']) - int(before['residency']['last']['residents'])
            if after['residency']['last'] and before['residency']['last'] else None,
        'visual_review_required': True, 'all_transparent_effects_accepted': False,
        'first_person_depth_route_implemented': False, 'all_nearby_rendering_accepted': False,
        'physical_ps3_evidence': False,
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['comparison_checks', 'render_checks',
        'sampled_transparent_routing_passed', 'single_traversal_ranges', 'final_residency_delta']}, indent=2))
    return 0 if report['sampled_transparent_routing_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
