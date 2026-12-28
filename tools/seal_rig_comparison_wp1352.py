#!/usr/bin/env python3
"""Link the camera-comparison limitation to the already completed WP1352 seal."""
import json
from pathlib import Path
from control_additive_fog_units_wp1319 import ROOT
from seal_rig_work_evidence_wp1352 import local_path
from verify_restoration_manifest_wp1316 import digest


def main():
    parent = ROOT / 'reports/renderer/wp1352-final-evidence-seal.json'
    addendum = ROOT / 'reports/renderer/wp1352-camera-comparison.json'
    output = ROOT / 'reports/renderer/wp1352-comparison-addendum-seal.json'
    assert not output.exists()
    parent_sha = digest(parent)
    sealed = json.loads(parent.read_bytes())
    assert sealed['final_evidence_seal_passed'] and sealed['files_rehashed'] == 7459
    report = json.loads(addendum.read_bytes())
    assert report['within_run_rig_partition_accepted']
    assert not report['identical_camera_pose_proven'] and not report['identical_view_speedup_comparison_valid']
    assert report['pose_change_cause_unresolved'] and not report['production_baseline_promoted']
    checked = {str(parent): parent_sha, str(addendum): digest(addendum), str(Path(__file__).resolve()): digest(Path(__file__))}
    for name, h in report['checked_files_sha256'].items():
        p = local_path(name).resolve(strict=True)
        assert digest(p) == h and sealed['checked_files_sha256'][str(p)] == h
        checked[str(p)] = h
    assert digest(parent) == parent_sha
    output.write_bytes((json.dumps(dict(work_package='WP-1352', supplemental_seal_passed=True,
        parent_seal=str(parent), parent_seal_sha256=parent_sha, parent_files_rehashed=7459,
        camera_pose_limitation_recorded=True, within_run_partition_only=True,
        production_baseline='WP-1350', production_baseline_promoted=False,
        files_rehashed=len(checked), checked_files_sha256=checked), indent=2) + '\n').encode())
    print('WP1352_COMPARISON_ADDENDUM_SEAL_PASS parent_files=7459 checked=' + str(len(checked)))


if __name__ == '__main__': main()
