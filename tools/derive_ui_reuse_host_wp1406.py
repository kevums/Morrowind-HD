#!/usr/bin/env python3
"""Derive the existing actual-body command recorder for the latest source base."""
import ast
import json
from pathlib import Path

from prepare_ui_reuse_current_wp1406 import ROOT, BASE, BASE_SHA, digest


def main():
    assert digest(BASE) == BASE_SHA
    source = ROOT/'tools/probe_ui_program_reuse_wp1373.py'
    output = ROOT/'tools/probe_ui_reuse_current_wp1406.py'
    report = ROOT/'reports/input/wp1406-host-tool-derivation-v1.json'
    assert not output.exists() and not report.exists()
    text = source.read_text()
    edits = [
        ('from prepare_ui_program_reuse_wp1373 import', 'from prepare_ui_reuse_current_wp1406 import'),
        ("work_package='WP-1373'", "work_package='WP-1406'"),
        ('WP1373_HOST_PASS', 'WP1406_HOST_PASS'),
        ("    watch(manifest['preparer'],manifest['preparer_sha256'])",
         "    watch(manifest['preparer'],manifest['preparer_sha256'])\n"
         "    for path, expected in manifest['checked_files_sha256'].items(): watch(path, expected)"),
    ]
    changes = []
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
        changes.append(dict(old=old, new=new, count=1))
    ast.parse(text)
    output.write_bytes(text.encode())
    report.write_bytes((json.dumps(dict(work_package='WP-1406', source=str(source),
        source_sha256=digest(source), output=str(output), output_sha256=digest(output),
        changes=changes, baseline_sha256=BASE_SHA, harness_unchanged=True,
        host_executed=False), indent=2)+'\n').encode())
    print('WP1406_HOST_TOOL_READY harness_unchanged=1', flush=True)


if __name__ == '__main__':
    main()
