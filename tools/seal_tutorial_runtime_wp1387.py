"""Seal the closed tutorial observation without declaring visual or hardware success."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return data

    review_path = ROOT/'reports/input/wp1387-tutorial-recovery-review-v1.json'
    review = json.loads(watch(review_path))
    assert review['closed_and_audited'] and review['evidence_integrity_passed']
    assert not review['original_runner_passed'] and not review['generic_session_gate_passed']
    assert review['original_checks_passed'] == 48 and review['original_check_count'] == 50
    assert review['full_chargen_visually_completed'] and not review['save_reload_visual_passed']
    assert not review['physical_ps3_evidence'] and not review['hardware_freeze_resolved']
    for path, digest in review['checked_files_sha256'].items():
        watch(path, digest)

    derivation_path = ROOT/'tools/derive_pad_recovery_wp1387.py'
    spec = importlib.util.spec_from_file_location('wp1387_recovery_derivation', derivation_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Run the exact pure derivation in a dedicated temporary root. No device,
    # queue, emulator or existing profile is opened by this derivation.
    with tempfile.TemporaryDirectory(prefix='wp1387-reconstruct-') as directory:
        temporary = Path(directory).resolve(strict=True)
        module.ROOT = temporary
        (temporary/'scripts').mkdir()
        (temporary/'reports/input').mkdir(parents=True)
        (temporary/'scripts/wp1387-vgamepad-ui.py').write_bytes(
            watch(ROOT/'scripts/wp1387-vgamepad-ui.py'))
        with contextlib.redirect_stdout(io.StringIO()):
            module.main()
        assert (temporary/'scripts/wp1387-vgamepad-recovery.py').read_bytes() == watch(
            ROOT/'scripts/wp1387-vgamepad-recovery.py')
        assert (temporary/'reports/input/wp1387-pad-recovery-derivation.json').read_bytes() == watch(
            ROOT/'reports/input/wp1387-pad-recovery-derivation.json')

    test = ROOT/'tests/input/check_pad_recovery_wp1387.py'
    completed = subprocess.run([sys.executable, str(test)], cwd=ROOT, check=True,
                               capture_output=True, text=True)
    assert not completed.stderr and completed.stdout.strip() == (
        'WP1387_PAD_RECOVERY_TEST_PASS transient_retry persistent_denial prefix_integrity no_replay')
    paths = [test, derivation_path, Path(__file__), ROOT/'tools/prepare_boot_selection_wp1386.py',
             ROOT/'docs/current-handoff.md', ROOT/'docs/wp1387-tutorial-runtime.md']
    for folder, pattern in (('tools', '*wp1387.py'), ('scripts', '*wp1387.ps1'),
                            ('scripts', 'wp1387-*.py'), ('reports/input', 'wp1387-*.json')):
        paths.extend((ROOT/folder).glob(pattern))
    for path in sorted(set(paths)):
        data = watch(path)
        if path.suffix == '.py':
            compile(data, str(path), 'exec')

    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package, '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    result = dict(work_package='WP-1387', evidence_sealed=True, full_port_goal_status='active',
        original_runner_passed=False, visual_reload_passed=False, physical_ps3_evidence=False,
        ordinary_chargen_visually_completed=True, latest_hardware_package='WP1385 v2.47 unchanged',
        original_generated_tools_reconstructed=5, recovery_helper_reconstructed=True,
        recovery_test_output=completed.stdout.strip(),
        checked_file_count=len(checked), checked_files_sha256=checked)
    output = ROOT/'reports/input/wp1387-completion-seal-v1.json'
    with output.open('xb') as stream:
        stream.write((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: v for k, v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
