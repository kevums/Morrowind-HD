"""Seal immutable comparison inputs; never inspect live guest data."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = [Path(__file__), ROOT/'tools/prepare_controller_runtime_wp1384.py',
        ROOT/'tools/controller_chord_wp1384.py', ROOT/'tests/input/test_controller_chord_wp1384.py',
        ROOT/'scripts/run-game-shell-rpcs3-wp1370.ps1',ROOT/'scripts/invoke-shared-rpcs3.ps1',
        ROOT/'scripts/rpcs3-process-guard.ps1',ROOT/'tools/capture_rpcs3_printwindow_wp1370.py',
        ROOT/'tools/prepare_rpcs3_virtual_pad_profile.py',
        ROOT/'tools/write_ps3_pregame_display_record_wp1209.py']
    generated = ROOT/'artifacts/diagnostics/wp1384-controller-release-tools-v1'
    derivation = json.loads((generated/'derivation.json').read_bytes())
    for name, sha in derivation['inputs'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == sha
        paths.append(ROOT/name)
    for name, sha in derivation['outputs'].items():
        assert hashlib.sha256((generated/name).read_bytes()).hexdigest() == sha
        paths.append(generated/name)
    paths.append(generated/'derivation.json')
    for fixture in ['wp1379-main-scene-fixture-v1','wp1384-controller-candidate-fixture-v1']:
        base = ROOT/'artifacts/diagnostics'/fixture
        paths.extend([base/'result.json',base/'PAYLOAD-SHA256SUMS'])
        for row in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
            sha, name = row.split('  ./')
            path = (base/'stage'/name).resolve(strict=True)
            assert path.is_relative_to(base/'stage')
            assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    for version, label in [(1379,'main-scene'),(1383,'controller-release')]:
        native = ROOT/f'artifacts/diagnostics/wp{version}-{label}-isolated-nativepack-v1'
        paths.extend([native/'EBOOT.BIN', native/'boot-isolation.json',
            ROOT/f'reports/renderer/wp{version}-{label}-native-audit-v1.json'])
    report = dict(work_package='WP-1384', immutable_inputs_sha256={
        str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))})
    target = ROOT/'reports/input/wp1384-controller-runtime-inputs-v1.json'
    with target.open('xb') as stream:
        stream.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=True, files=len(report['immutable_inputs_sha256']))))


if __name__ == '__main__':
    main()
