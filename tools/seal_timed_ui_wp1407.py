"""Recheck the completed runtime comparison and retain every calibration failure."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def digest(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return value

    def load(path):
        path = Path(path)
        if not path.is_absolute():
            path = ROOT/path
        digest(path)
        return json.loads(path.read_bytes())

    def check_references(report):
        for path, value in report.get('checked_files_sha256', {}).items():
            digest(path, value)

    for version in ('v1', 'v2'):
        review = load(f'reports/input/wp1407-control-mono-review-{version}.json')
        assert review['failed_checks'] == ['world_recovery_timing_samples']
        assert not review['scoped_checks_passed']
        check_references(review)

    accepted = []
    for role, mode, version in (
        ('control', 'mono', 'v3'), ('candidate', 'mono', 'v1'),
        ('control', 'frame-packed', 'v1'), ('candidate', 'frame-packed', 'v1')):
        review = load(f'reports/input/wp1407-{role}-{mode}-review-{version}.json')
        assert review['closed_and_audited'] and review['scoped_checks_passed']
        assert not review['generic_session_gate_passed']
        check_references(review)
        closure = load(Path(review['evidence'])/'host-closure.json')
        assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
        visual = load(f'reports/input/wp1407-{role}-{mode}-visual-{version}.json')
        assert visual['observed_after_runtime_closure'] and visual['inventory_seen_in_native_image']
        assert visual['world_recovery_accepted']
        if mode == 'frame-packed':
            assert visual['two_eye_regions_inspected']
        for row in visual['images']:
            assert row['visually_inspected']
            digest(row['path'], row['sha256'])
        accepted.append(dict(role=role, mode=mode, evidence=review['evidence'],
            eboot_sha256=review['eboot_sha256'], elapsed_seconds=review['elapsed_seconds'],
            menu_samples=review['groups']['inventory_open']['samples'],
            recovery_samples=review['groups']['after_inventory']['samples'], session_id=closure['session_id']))
    for mode in ('mono', 'frame-packed'):
        comparison = load(f'reports/input/wp1407-{mode}-comparison-v1.json')
        assert comparison['matched_fixture_and_schedule'] and not comparison['hardware_fps_verified']
        check_references(comparison)
    for version in ('v1', 'v2', 'v3', 'stereo'):
        derivation = load(f'reports/input/wp1407-runtime-tool-derivation-{version}.json')
        for row in derivation['derivations']:
            source, output = ROOT/row['source'], ROOT/row['output']
            digest(source, row['source_sha256'])
            digest(output, row['output_sha256'])
            text = source.read_text()
            for change in row['changes']:
                assert text.count(change['old']) == change['count']
                text = text.replace(change['old'], change['new'])
            assert text.encode() == output.read_bytes(), row['output']
    correction = load('reports/input/wp1407-comparison-tool-correction-v1.json')
    source, output = ROOT/correction['source'], ROOT/correction['output']
    digest(source, correction['source_sha256'])
    digest(output, correction['output_sha256'])
    text = source.read_text()
    for change in correction['changes']:
        assert text.count(change['old']) == 1
        text = text.replace(change['old'], change['new'])
    assert text.encode() == output.read_bytes()
    paths = [ROOT/'docs/wp1407-timed-menu-comparison.md', ROOT/'tools/capture_rpcs3_window_wp1370.py']
    for directory, pattern in (('scripts', '*wp1407*'), ('tools', '*wp1407*'),
                               ('tests/fixtures', 'wp1407*'), ('reports/input', 'wp1407*')):
        paths.extend(p for p in (ROOT/directory).glob(pattern) if p.is_file())
    for path in sorted(set(paths)):
        digest(path)
    output = ROOT/'reports/input/wp1407-completion-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1407', accepted_observations=accepted,
        calibrated_failures_preserved=2, tool_comparison_failure_preserved=True,
        mono_and_frame_packed_menu_recovery=True, executable_rebuilt=False,
        hardware_fps_verified=False, hardware_freeze_resolved=False, hardware_package_created=False,
        production_baseline_promoted=False, full_port_goal_complete=False,
        checked_files_sha256=checked), indent=2)+'\n').encode())
    print('WP1407_COMPLETION observations=4 preserved_calibration_failures=2 checked_files='+str(len(checked)))


if __name__ == '__main__':
    main()
