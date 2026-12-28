"""Seal the closed WP1389 comparison and its native/payload identities."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def obj(path):
    return json.loads(Path(path).read_bytes())


def main():
    review_path = ROOT/'reports/input/wp1389-reload-comparison-v1.json'
    review = obj(review_path)
    assert review['evidence_integrity_passed']
    for path, expected in review['checked_files_sha256'].items():
        assert digest(path) == expected, path
    manifests = []
    configs = []
    originals = {}
    for role, version, label in [('control', 1386, 'tutorial-prompts'), ('candidate', 1388, 'scene-clear')]:
        stage = ROOT/f'artifacts/diagnostics/wp1389-reload-{role}-payload-v1'
        evidence = ROOT/f'reports/runtime/wp1389-reload-{role}-0001'
        identity = obj(stage/'result.json')
        copied_identity = obj(evidence/'hardware-stage-identity.json')
        assert identity == copied_identity
        rows = {}
        for line in (stage/'PAYLOAD-SHA256SUMS').read_text().splitlines():
            value, path = line.split('  ./', 1)
            assert path not in rows
            rows[path] = value
        assert len(rows) == 398
        manifests.append(rows)
        configs.append({key:identity[key] for key in ('config_sha256','settings_sha256','save_fixture_sha256','sfo_sha256')})
        audit = obj(evidence/'native-audit.json')
        boot = obj(evidence/'boot-isolation.json')
        assert audit['verification_passed']
        assert digest(evidence/'native-audit.json') == digest(ROOT/f'reports/renderer/wp{version}-{label}-native-audit-v1.json')
        assert digest(evidence/'boot-isolation.json') == digest(ROOT/f'artifacts/diagnostics/wp{version}-{label}-isolated-nativepack-v1/boot-isolation.json')
        assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == identity['native_identity_sha256']
        assert audit['linked_sha256'] == boot['source_sha256']
        assert boot['native_audit_sha256'] == digest(evidence/'native-audit.json')
        assert boot['fresh_profile'] == identity['fresh_profile'] == f'OPENMWPS3-W{version}'
        assert rows['USRDIR/EBOOT.BIN'] == identity['eboot_sha256']
        assert digest(ROOT/f'artifacts/diagnostics/wp{version}-{label}-isolated-nativepack-v1/EBOOT.BIN') == identity['eboot_sha256']
        result = obj(evidence/'wp1389-reload-result.json')
        assert not result['passed'] and not result['inherited_base_passed']
        originals[role] = dict(result=result, result_sha256=digest(evidence/'wp1389-reload-result.json'),
                               base_result=obj(evidence/'result.json'))
    assert manifests[0].keys() == manifests[1].keys()
    differences = [path for path in manifests[0] if manifests[0][path] != manifests[1][path]]
    assert differences == ['USRDIR/EBOOT.BIN'] and configs[0] == configs[1]
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    assert digest(package) == '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02'
    python_paths = sorted((ROOT/'tools').glob('*wp1389*.py')) + [ROOT/'scripts/wp1389-vgamepad-ui.py']
    for path in python_paths:
        ast.parse(path.read_text(), filename=str(path))
    documents = [ROOT/'docs/current-handoff.md', ROOT/'docs/wp1389-scene-reload-comparison.md']
    watched = python_paths + documents + [review_path, package]
    result = dict(work_package='WP-1389', sealed_comparison_verified=True,
        reviewed_files_rehashed=len(review['checked_files_sha256']),
        native_audit_and_isolation_chains_verified=True,
        matching_stage_files=398, payload_differences=differences,
        matching_configuration_and_save=True, python_files_parsed=len(python_paths),
        original_failures_preserved=originals,
        latest_hardware_package_unchanged=True, physical_ps3_evidence=False,
        full_goal_status='active', hardware_freeze_resolved=False,
        checked_files_sha256={str(path):digest(path) for path in watched})
    output = ROOT/'reports/input/wp1389-completion-seal-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1389_COMPLETION_SEAL_PASS rehashed='+str(result['reviewed_files_rehashed'])
          +' payload_difference=EBOOT_only original_run_gates=FAILED_preserved hardware_package=unchanged')


if __name__ == '__main__':
    main()
