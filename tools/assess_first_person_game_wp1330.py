#!/usr/bin/env python3
"""Assess closed same-street evidence, keeping callback and visual acceptance separate."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load, range_of
from assess_later_scene_wp1324 import verify_capture_join


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--expected-eboot', required=True)
    parser.add_argument('--require-hands', action='store_true')
    parser.add_argument('--expected-payload-count', type=int, choices=(410, 411), default=410)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    before, after = load(args.baseline), load(args.candidate)
    assert all(all(run['runner'].get(k) is True for k in ('runtime_collected', 'runtime_stopped',
        'input_state_restored', 'temporary_profile_removed')) for run in (before, after))
    assert after['runtime']['eboot_sha256'] == args.expected_eboot
    audit = json.loads((args.candidate / 'post-run-payload-audit.json').read_bytes())
    assert audit['passed'] and audit['payload_count'] == args.expected_payload_count and audit['owner_count'] == 6
    text = (args.candidate / 'TTY.log').read_text(errors='strict')
    rows = records(text, 'OPENMW_PS3_FIRST_PERSON_EXTRACTION')
    hands = [r for r in rows if r.get('kind') == 'hands']
    nonempty_hands = [r for r in hands if int(r['color_leaves']) > 0 or int(r['depth_leaves']) > 0]
    snapshots = [r for r in rows if int(r.get('snapshots', 0)) > 0]
    late = records(text, 'OPENMW_PS3_WP1324_LATE_RENDER_PASS')
    captures = records(text, 'OPENMW_PS3_WP1324_LATE_READBACK')
    joined, join_error = False, None
    try:
        verify_capture_join(after['main'], late, captures)
        joined = True
    except ValueError as error: join_error = str(error)
    checks = dict(expected_executable=True, closed_and_restored=True, staged_payloads_unchanged=True,
        no_fatal_or_enomem=after['runtime']['fatal_lines'] == after['runtime']['cell_enomem_lines'] == 0,
        sixteen_primary_samples=len(after['main']) == 16,
        same_camera_and_fog=bool(after['main']) and bool(before['main']) and all(
            p.get(k) == before['main'][0].get(k) for p in after['main'] + before['main']
            for k in ('camera_name', 'perspective', 'viewport', 'near', 'far', 'fog_start', 'fog_scale')),
        nearby_terrain_water_sky=bool(after['main']) and all(int(p['terrain_base']) > 0
            and int(p['terrain_blend']) > 0 and int(p['water']) > 0 and int(p['sky']) > 0 for p in after['main']),
        no_lowering_skips=bool(after['main']) and all(p['skipped'] == '0' for p in after['main'] + late),
        opaque_snapshot_route_observed=bool(snapshots),
        extraction_did_not_abort=bool(rows) and all(r.get('aborted') == '0' for r in rows),
        later_capture_joins=joined)
    hand_checks = dict(draw_input_requested=after['runner'].get('draw_weapon_input_requested') is True,
        draw_input_sent='WP1330_DRAW_BUTTON released=1' in (args.candidate / 'idle-pad.out').read_text(),
        hand_callback_observed=bool(hands),
        two_matching_nonempty_hand_passes=bool(nonempty_hands) and all(int(r['color_leaves']) > 0
            and r['color_leaves'] == r['depth_leaves'] and r['hand_bins'] == '1' and r['aborted'] == '0' for r in nonempty_hands))
    checked = {str(p.resolve()): sha(p) for p in args.candidate.iterdir() if p.is_file()}
    result = dict(work_package='WP-1330', candidate=str(args.candidate.resolve()), baseline=str(args.baseline.resolve()),
        checks=checks, hand_checks=hand_checks, hands_required=args.require_hands, expected_payload_count=args.expected_payload_count,
        sampled_callback_routing_passed=all(checks.values()) and (not args.require_hands or all(hand_checks.values())),
        first_person_rows=rows, nonempty_hand_rows=len(nonempty_hands), early_primary_passes=after['main'], late_primary_passes=late,
        late_join_error=join_error, early_rejections=after['rejections'],
        early_ranges={k: range_of(after['main'], k) if after['main'] else None for k in
            ('leaves', 'rejected', 'submitted', 'source_triangles', 'callback_us')},
        all_nearby_rendering_accepted=False, hand_visual_acceptance=False, frame_rate_proven=False,
        physical_ps3_evidence=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print('WP1330_GAME_ASSESSMENT routing=' + str(result['sampled_callback_routing_passed'])
        + ' snapshots=' + str(len(snapshots)) + ' hand_rows=' + str(len(hands)), flush=True)


if __name__ == '__main__':
    main()
