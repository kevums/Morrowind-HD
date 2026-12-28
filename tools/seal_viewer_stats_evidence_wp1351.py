#!/usr/bin/env python3
"""Deduplicate and rehash the accepted closed viewer-statistics evidence."""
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
    expected = {}
    for name in ('wp1351-native-candidate-verification.json', 'wp1351-viewer-stats-routing.json',
                 'wp1351-viewer-stats-assessment.json', 'wp1351-runtime-review.json'):
        path = ROOT / 'reports/renderer' / name
        data = json.loads(path.read_bytes())
        if name == 'wp1351-runtime-review.json':
            assert not data['production_baseline_promoted'] and data['viewer_stats_runtime_accepted']
            assert data['diagnostic_only'] and data['closed_restored_payload_audited_lease_released']
        for p, h in data['checked_files_sha256'].items():
            resolved = str(local_path(p).resolve(strict=True))
            assert resolved not in expected or expected[resolved] == h
            expected[resolved] = h
        expected[str(path)] = digest(path)
    for p, h in expected.items():
        assert digest(Path(p)) == h, 'Evidence changed: ' + p
    report = dict(work_package='WP-1351', final_evidence_seal_passed=True, diagnostic_only=True,
        production_baseline='WP-1350', files_rehashed=len(expected), checked_files_sha256=expected)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1351_FINAL_EVIDENCE_SEAL_PASS files=' + str(len(expected)))


if __name__ == '__main__': main()
