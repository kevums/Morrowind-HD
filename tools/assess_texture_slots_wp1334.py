#!/usr/bin/env python3
"""Compare the texture-slot candidate with its closed, unchanged-policy census."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--baseline-assessment', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(p, expected=None):
        p = Path(p).resolve(strict=True)
        h = sha(p)
        if expected is not None and expected != h: raise ValueError('Changed evidence: '+str(p))
        checked[str(p)] = h
        return p
    def read(p): return json.loads(check(p).read_bytes())
    routing = read(args.routing_report)
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    native = read(args.native_audit)
    assert native['verification_passed'] and native['protected_originals_unchanged'] == 40
    evidence = Path(routing['candidate'])
    runner = read(evidence/'wp1310-runner-result.json')
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored'))
    executable_hashes = [h for p, h in native['checked_files_sha256'].items()
                         if p.endswith('/EBOOT.BIN')]
    assert executable_hashes == [runner['expected_eboot_sha256']]
    text = check(evidence/'TTY.log').read_text()
    counters = records(text, 'OPENMW_PS3_WP1333_RESOURCE_PASS')
    joined = []
    for later, name in ((0, 'early_primary_passes'), (1, 'late_primary_passes')):
        for scene in routing[name]:
            matches = [row for row in counters if row['main_scene'] == '1'
                       and int(row['later']) == later and row['sample'] == scene['sample']
                       and row['frame'] == scene['frame']]
            if len(matches) != 1: raise ValueError('Missing or ambiguous resource sample')
            row = {k: int(v) for k, v in matches[0].items()}
            assert row['geometry_uploads'] == int(scene['geometry_uploads'])
            assert row['texture_uploads'] == int(scene['texture_uploads'])
            assert row['texture_invalidations'] == row['texture_evictions'] + row['texture_image_changes']
            assert row['texture_evictions'] <= row['texture_uploads']
            assert row['texture_image_changes'] <= row['texture_uploads']
            assert row['texture_fallback_attempts'] >= row['texture_fallbacks']
            row.update(submitted=int(scene['submitted']), source_triangles=int(scene['source_triangles']),
                       callback_us=int(scene['callback_us']))
            joined.append(row)
    checks = dict(shared_game_scene_and_hands=routing['sampled_callback_routing_passed'],
                  sixteen_early_and_three_later=sum(r['later'] == 0 for r in joined) == 16
                      and sum(r['later'] == 1 for r in joined) == 3,
                  resource_samples_joined=len(joined) == 19)
    totals = {k: sum(r[k] for r in joined) for k in ('geometry_uploads', 'geometry_evictions',
        'texture_uploads', 'texture_evictions', 'texture_image_changes', 'texture_staging_bytes',
        'vertex_staging_bytes', 'texture_fallback_attempts', 'texture_fallbacks')}
    baseline = read(args.baseline_assessment)
    assert baseline['resource_census_passed'] and not baseline['cache_policy_changed']
    for p, h in baseline['checked_files_sha256'].items(): check(p, h)
    root = Path(__file__).resolve().parents[1]
    staged = read(args.stage/'result.json')
    assert staged['work_package'] == runner['work_package'] == 'WP-1334-NEARBY-TOWN'
    assert staged['eboot_sha256'] == runner['expected_eboot_sha256']
    assert not staged['distant_terrain_enabled'] and not staged['object_paging_enabled']
    check(args.stage/'stage/USRDIR/config/openmw/settings.cfg', sha(root/'artifacts/diagnostics/wp1333-resource-census-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg'))
    assert staged['startup_script_sha256'] == '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f'
    reservation = records(text, 'OPENMW_PS3_WP1168_UI_RESOURCE_RESERVATION')
    baseline_totals = baseline['sampled_totals']
    ratios = {k: totals[k]/baseline_totals[k] for k in ('texture_uploads', 'texture_evictions', 'texture_staging_bytes')}
    checks.update(runtime_texture_slots=len(reservation) == 1 and reservation[0]['texture_total'] == '385'
                      and reservation[0]['texture_world'] == '255' and reservation[0]['texture_ui'] == '130',
                  bounded_residency=all(r['texture_residents'] <= 255 and r['texture_bytes'] <= 67108864 for r in joined),
                  fewer_capacity_evictions=ratios['texture_evictions'] < 0.5,
                  fewer_uploads=ratios['texture_uploads'] < 0.5,
                  fewer_staged_bytes=ratios['texture_staging_bytes'] < 0.5,
                  no_changed_image_or_format_confounds=totals['texture_image_changes'] == 0
                      and totals['texture_fallback_attempts'] == 0)
    check(Path(__file__))
    report = dict(work_package='WP-1334', resource_census_passed=all(checks.values()), checks=checks,
        candidate=str(evidence), joined_resource_passes=joined, sampled_totals=totals,
        texture_residents_range=[min(r['texture_residents'] for r in joined), max(r['texture_residents'] for r in joined)],
        resident_texture_bytes_range=[min(r['texture_bytes'] for r in joined), max(r['texture_bytes'] for r in joined)],
        note='Totals cover 19 selected callbacks, not the whole run; upload bytes are successful native staging bytes.',
        cache_policy_changed=True, baseline_sampled_totals=baseline_totals, ratios_to_baseline=ratios,
        runtime_reservation=reservation, upload_work_reduction_passed=all(checks.values()), performance_gain_proven=False, frame_rate_targets_proven=False,
        physical_ps3_evidence=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1334_TEXTURE_SLOTS passed='+str(report['resource_census_passed']))
    print(json.dumps(totals))


if __name__ == '__main__': main()
