"""Seal the closed weapon and fixed-actor observations without accepting hardware FPS."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EBOOT = '06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee'


def main():
    output = ROOT/'reports/input/wp1409-completion-v1.json'
    assert not output.exists()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        value = hashlib.sha256(data).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return data

    def load(path): return json.loads(read(path))

    closure = load(ROOT/'reports/input/wp1409-runtime-closure-v1.json')
    assert closure['all_sessions_closed'] and closure['exclusive_lease_probe_passed']
    assert closure['lock_retained'] and not closure['rpcs3_running'] and not closure['controller_helpers_running']
    assert len(closure['observations']) == 6 and all(r['exit_code'] == 0 for r in closure['observations'])
    native = load(ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json')
    assert native['linked_candidate_sealed'] and native['isolated_eboot_sha256'] == EBOOT
    for path, expected in native['checked_files_sha256'].items(): read(path, expected)
    for kind in ('weapon', 'static'):
        frozen = load(ROOT/f'reports/input/wp1409-{kind}-inputs-v1.json')
        for path, expected in frozen.items(): read(path, expected)
        derivation = load(ROOT/f'reports/input/wp1409-{kind}-derivation-v1.json')
        for row in derivation['derivations']:
            text = read(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
            for change in row['changes']:
                assert text.count(change['old']) == change['count']
                text = text.replace(change['old'], change['new'])
            assert read(ROOT/row['output'], row['output_sha256']) == text.encode()
    observations, comparisons = {}, {}
    for mode, profile in (('mono', 0), ('frame-packed', 2)):
        for kind in ('weapon', 'static-control', 'static-candidate'):
            review = load(ROOT/f'reports/input/wp1409-{kind}-{mode}-review-v1.json')
            assert review['scoped_checks_passed'] and review['closed_and_audited']
            assert len(review['checks']) == 53 and all(review['checks'].values())
            assert review['display_profile'] == profile and len(review['images']) == 5
            assert not review['hardware_fps_verified'] and not review['physical_ps3_evidence']
            if kind != 'static-control': assert review['eboot_sha256'] == EBOOT
            if kind == 'weapon': assert review['checks']['drawn_first_person_extraction']
            for path, expected in review['checked_files_sha256'].items(): read(path, expected)
            observations[kind+'-'+mode] = dict(evidence=review['evidence'], checks=53,
                samples={k: v['samples'] for k, v in review['groups'].items()})
            read(ROOT/f'reports/input/wp1409-{kind}-{mode}-session-v1.out')
        comparison = load(ROOT/f'reports/renderer/wp1409-static-{mode}-comparison-v1.json')
        workload = load(ROOT/f'reports/renderer/wp1409-static-{mode}-workload-v1.json')
        for report in (comparison, workload):
            for path, expected in report['checked_files_sha256'].items(): read(path, expected)
        assert workload['final_residency_matches'] and workload['no_retirements_or_cache_clears']
        # The comparison targets the menu and its recovery. Keep a short or
        # changing pre-menu interval in the report without claiming a result.
        assert all(workload['groups'][name]['eligible_shapes'] > 0
                   for name in ('inventory_open', 'after_inventory'))
        comparisons[mode] = dict(groups=workload['groups'], paired_runs=1,
            final_residency_matches=True, no_retirements_or_cache_clears=True)
    visual = load(ROOT/'reports/input/wp1409-visual-review-v1.json')
    assert visual['inspected_only_after_closure'] and visual['both_weapon_modes_verified']
    assert len(visual['runs']) == 6
    for path, expected in visual['checked_files_sha256'].items(): read(path, expected)
    for root, pattern in (('tools', '*wp1409.py'), ('scripts', '*wp1409.ps1'),
                          ('scripts', '*wp1409-*.py'), ('tests/fixtures', 'wp1409-*')):
        for path in sorted((ROOT/root).glob(pattern)): read(path)
    read(ROOT/'docs/wp1409-weapon-static-runtime.md')
    read(__file__)
    result = dict(work_package='WP-1409', weapon_paths_verified=True,
        static_observations_verified=True, all_sessions_closed=True,
        candidate_eboot_sha256=EBOOT, observations=observations, comparisons=comparisons,
        generic_session_completion_verified=False, ai_state_read_directly=False,
        full_draw_identity_verified=False, hardware_fps_verified=False,
        physical_stereo_signaling_verified=False, hardware_freeze_resolved=False,
        production_baseline_promoted=False, full_port_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(f'WP1409_SEALED observations=6 scoped_checks=318 files={len(checked)} hardware_acceptance=0')


if __name__ == '__main__': main()
