#!/usr/bin/env python3
"""Rehash accepted closed runtime and native evidence across Windows/WSL paths."""
import argparse
import json
from pathlib import Path
import re
from control_additive_fog_units_wp1319 import ROOT
from verify_restoration_manifest_wp1316 import digest


def local_path(value):
    if re.match(r'^[A-Za-z]:[\\/]', value):
        return Path('/mnt/' + value[0].lower() + '/' + value[3:].replace('\\', '/'))
    return Path(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    for name in ('wp1350-native-candidate-verification.json', 'wp1350-uniform-names-routing.json',
                 'wp1350-uniform-names-assessment.json', 'wp1350-runtime-review.json',
                 'wp1350-host-verification.json'):
        path = ROOT / 'reports/renderer' / name
        data = json.loads(path.read_bytes())
        if name == 'wp1350-runtime-review.json':
            assert data['production_baseline_promoted'] and data['prepared_names_runtime_accepted']
            assert data['closed_restored_payload_audited_lease_released']
        for p, expected in data['checked_files_sha256'].items():
            resolved = local_path(p).resolve(strict=True)
            assert digest(resolved) == expected, 'Evidence changed: ' + str(resolved)
            assert str(resolved) not in checked or checked[str(resolved)] == expected
            checked[str(resolved)] = expected
        checked[str(path)] = digest(path)
    report = dict(work_package='WP-1350', final_evidence_seal_passed=True,
        files_rehashed=len(checked), checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1350_FINAL_EVIDENCE_SEAL_PASS files=' + str(len(checked)))


if __name__ == '__main__': main()
