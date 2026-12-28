"""Seal WP1390 closed evidence and the failed Load preview diagnosis."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/runtime/wp1390-full-route-0001'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def obj(path):
    return json.loads(Path(path).read_bytes())


def main():
    review_path = ROOT/'reports/input/wp1390-full-route-review-v1.json'
    review = obj(review_path)
    assert review['evidence_integrity_passed'] and not review['ordinary_reload_completed']
    assert len(review['checked_files_sha256']) == 1487
    for path, value in review['checked_files_sha256'].items():
        assert digest(path) == value, path
    audit = obj(EVIDENCE/'native-audit.json')
    boot = obj(EVIDENCE/'boot-isolation.json')
    identity = obj(EVIDENCE/'hardware-stage-identity.json')
    assert audit['verification_passed']
    assert digest(EVIDENCE/'native-audit.json') == digest(ROOT/'reports/renderer/wp1388-scene-clear-native-audit-v1.json')
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == identity['native_identity_sha256']
    assert audit['linked_sha256'] == boot['source_sha256']
    assert boot['native_audit_sha256'] == digest(EVIDENCE/'native-audit.json')
    assert boot['fresh_profile'] == identity['fresh_profile'] == 'OPENMWPS3-W1388'
    assert digest(ROOT/'artifacts/diagnostics/wp1388-scene-clear-isolated-nativepack-v1/EBOOT.BIN') == identity['eboot_sha256']
    source_root = '/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source/'
    source_evidence = {}
    for suffix, required in [
            ('apps/openmw/mwrender/screenshotmanager.cpp',
             ['mImage->readPixels(', 'mImage->scaleImage(mWidth, mHeight, 1)']),
            ('apps/openmw/mwgui/savegamedialog.cpp',
             ['mCurrentSlot->mProfile.mScreenshot', 'readerwriter->readImage(instream)',
              'texture->setImage(result.getImage())'])]:
        native_path = source_root + suffix
        path = Path('//wsl.localhost/Ubuntu-24.04'+native_path)
        assert digest(path) == audit['checked_files_sha256'][native_path]
        text = path.read_text()
        assert all(value in text for value in required)
        source_evidence[str(path)] = digest(path)
    manager = ROOT/'artifacts/diagnostics/wp1375-new-game-source-v2/candidate/apps/openmw/mwstate/statemanagerimp.cpp'
    native_path = '/mnt/f/' + manager.as_posix()[3:]
    assert digest(manager) == audit['checked_files_sha256'][native_path]
    assert 'int screenshotW = 259 * 2, screenshotH = 133 * 2;' in manager.read_text()
    source_evidence[str(manager)] = digest(manager)
    bridge = ROOT/'artifacts/diagnostics/wp1367-preview-native-source-v4/candidate/platform/ps3/osg/OsgMyGuiBridge.cpp'
    source_evidence[str(bridge)] = digest(bridge)
    assert digest(bridge) == audit['checked_files_sha256']['/mnt/f/' + bridge.as_posix()[3:]]
    assert 'mStagedPixels.resize(plan.nativeBytes / sizeof(std::uint32_t))' in bridge.read_text()
    replay_path = ROOT/'reports/input/wp1390-native-session-gate-replay-v1.json'
    replay = obj(replay_path)
    assert len(replay) == 10 and all(row['passed'] for row in replay)
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    assert digest(package) == '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02'
    python_paths = list((ROOT/'tools').glob('*wp1390*.py')) + [ROOT/'scripts/wp1390-vgamepad-ui.py']
    for path in python_paths:
        ast.parse(path.read_text(), filename=str(path))
    watched = python_paths + [review_path, replay_path, package,
        ROOT/'docs/wp1390-full-route-save-preview-failure.md', ROOT/'docs/current-handoff.md']
    report = dict(work_package='WP-1390', sealed_review_verified=True,
        reviewed_files_rehashed=len(review['checked_files_sha256']),
        native_audit_and_isolation_chain_verified=True,
        screenshot_call_path_sources_verified=source_evidence,
        original_failed_run_preserved=obj(EVIDENCE/'wp1390-full-route-result.json'),
        original_base_result_preserved=obj(EVIDENCE/'result.json'),
        preflight_native_session_gate_cases_passed=10,
        python_files_parsed=len(python_paths),
        latest_hardware_package_unchanged=True, physical_ps3_evidence=False,
        full_goal_status='active', hardware_freeze_resolved=False,
        checked_files_sha256={str(path):digest(path) for path in watched})
    output = ROOT/'reports/input/wp1390-completion-seal-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1390_COMPLETION_SEAL_PASS files=1487 runtime_gate=FAILED_preserved hardware_package=unchanged')


if __name__ == '__main__':
    main()
