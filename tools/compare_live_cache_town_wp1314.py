#!/usr/bin/env python3
"""Compare closed WP1313/WP1314 town runs for actual residency and heap changes."""
import argparse
import json
import re
from pathlib import Path

from compare_town_terrain_wp1311 import read, rows


def load(path):
    result = read(path)
    text = (path / 'TTY.log').read_text(encoding='utf-8', errors='replace')
    result['heap'] = [{k: int(v) for k, v in row.items()}
                      for row in rows(text, 'OPENMW_PS3_WP1313_EXTERIOR_HEAP')]
    # Reference IDs can contain spaces, e.g. "Imperial Guard".
    named_rows = lambda marker: [dict(re.findall(r'(\w+)=(.*?)(?= \w+=|$)', line))
        for line in text.splitlines() if line.startswith(marker + ' ')]
    result['activated'] = [r for r in named_rows('OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE') if r.get('event') == 'activate']
    result['initial'] = named_rows('OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED')
    result['policy'] = rows(text, 'OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL')
    return result


def range_of(samples, key):
    values = [int(r[key]) for r in samples]
    return [min(values), max(values)] if values else None


def summary(run):
    return {'runtime': {k: run['runtime'].get(k) for k in ['eboot_sha256', 'elapsed_seconds',
                'ppu_decoder', 'cell_enomem_lines', 'fatal_lines']},
            'residency': run['residency'], 'heap': run['heap'],
            'draw_ranges': {k: range_of(run['main'], k) for k in ['submitted', 'source_triangles',
                'terrain_base', 'terrain_blend', 'water', 'sky', 'other', 'rejected', 'skipped']},
            'activated_ids': [r['id'] for r in run['activated']],
            'hashes': run['hashes']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--expected-eboot', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Report must be new')
    before, after = load(args.baseline), load(args.candidate)
    b, a = before['main'], after['main']
    before51 = next((r for r in before['heap'] if r['residents'] == 51), None)
    after51 = next((r for r in after['heap'] if r['residents'] == 51), None)
    prefix_keys = ['id', 'distance', 'player_x', 'player_y']
    keys = lambda row: [row.get(key) for key in prefix_keys]
    common = {
        'closed_and_input_restored': all(all(run['runner'].get(k) is True for k in
            ['runtime_collected', 'runtime_stopped', 'input_state_restored', 'temporary_profile_removed']) for run in [before, after]),
        'expected_executables': before['runtime']['eboot_sha256'] ==
            'a1739fa5476552154e02c0692418e29cbfb7176197009dbd54f1e5627d34de22'
            and after['runtime']['eboot_sha256'] == args.expected_eboot,
        'same_initial_reference_ids': bool(before['initial']) and [r['id'] for r in before['initial']] == [r['id'] for r in after['initial']],
        'same_activation_prefix': bool(before['activated']) and [keys(r) for r in before['activated']] ==
            [keys(r) for r in after['activated'][:len(before['activated'])]],
        'same_camera_and_fog': bool(a) and bool(b) and all(p.get(k) == b[0].get(k) for p in a + b
            for k in ['camera_name', 'perspective', 'viewport', 'near', 'far', 'fog_start', 'fog_scale']),
        'same_reported_loading_reserves': bool(before['policy']) and before['policy'] == after['policy']
            and all(r.get('near_memory_floor') == '8388608' for r in after['policy']),
        'no_runtime_fatal_or_enomem': after['runtime']['fatal_lines'] == 0 and after['runtime']['cell_enomem_lines'] == 0,
    }
    memory = {
        'more_nearby_references_resident': bool(after['residency']['last']) and
            int(after['residency']['last']['residents']) > int(before['residency']['last']['residents']),
        'less_allocated_at_same_51_reference_phase': before51 is not None and after51 is not None
            and after51['allocated'] < before51['allocated'],
        'valid_allocator_census': bool(after['heap']) and all(r['query_result'] == 0 and
            r['arena'] == r['allocated'] + r['free'] for r in after['heap']),
    }
    render = {
        'sixteen_distinct_main_frames': len(a) == len({r['frame'] for r in a}) == 16,
        'nearby_terrain_water_sky_retained': bool(a) and all(r['terrain_base'] == r['terrain_weighted_base'] == '7'
            and r['terrain_blend'] == '23' and r['water'] == '1' and r['sky'] == '3' for r in a),
        'other_draws_retained': bool(a) and all(int(r['other']) >= 101 for r in a),
        'no_lowering_skips': bool(a) and all(r['skipped'] == '0' for r in a),
        'extractor_rejections_no_higher': bool(a) and all(int(r['rejected']) <= 3 for r in a),
        'captured_eighth_terrain_frame': len(after['capture']) == 1 and
            after['capture'][0].get('captured') == '1' and after['capture'][0].get('main_terrain_frames') == '8',
    }
    report = {'work_package': 'WP-1314', 'baseline': str(args.baseline), 'candidate': str(args.candidate),
              'comparison_checks': common, 'memory_checks': memory, 'render_checks': render,
              'memory_improvement_passed': all(common.values()) and all(memory.values()),
              'sampled_rendering_passed': all(render.values()),
              'allocated_bytes_saved_at_51_residents': before51['allocated'] - after51['allocated'] if before51 and after51 else None,
              'before': summary(before), 'after': summary(after),
              'cache_retention_policy_changed': True, 'loading_reserve_changed': False,
              'inherited_wp1313_policy_field_used_as_cache_policy_proof': False,
              'visual_review_required': True, 'all_nearby_rendering_accepted': False, 'physical_ps3_evidence': False}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['comparison_checks', 'memory_checks', 'render_checks',
        'memory_improvement_passed', 'sampled_rendering_passed', 'allocated_bytes_saved_at_51_residents']}, indent=2))
    return 0 if report['memory_improvement_passed'] and report['sampled_rendering_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
