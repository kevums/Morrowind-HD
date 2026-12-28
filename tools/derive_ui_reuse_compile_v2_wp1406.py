#!/usr/bin/env python3
"""Skip self-copies in the expanded retained-source set, preserving the failed attempt."""
import ast
import json

from prepare_ui_reuse_current_wp1406 import ROOT, BASE_SHA, digest


def main():
    failed_path = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-native-objects-v1/compiler-result.json'
    failed = json.loads(failed_path.read_bytes())
    assert failed['baseline_sha256'] == BASE_SHA and failed['source_restored'] and failed['inputs_unchanged']
    assert not failed['objects'] and 'SameFileError' in failed['error']
    source = ROOT/'tools/compile_ui_reuse_current_wp1406.py'
    output = ROOT/'tools/compile_ui_reuse_current_v2_wp1406.py'
    report = ROOT/'reports/input/wp1406-compile-v2-tool-derivation-v1.json'
    assert not output.exists() and not report.exists()
    text = source.read_text()
    old = '                for p,source in controls.items(): shutil.copyfile(source,p)'
    new = '                for p,source in controls.items():\n                    if Path(p).resolve()!=source.resolve(): shutil.copyfile(source,p)'
    assert text.count(old) == 1
    text = text.replace(old, new)
    ast.parse(text)
    output.write_bytes(text.encode())
    report.write_bytes((json.dumps(dict(work_package='WP-1406', source=str(source),
        source_sha256=digest(source), output=str(output), output_sha256=digest(output),
        changes=[dict(old=old, new=new, count=1)], failed_attempt=str(failed_path),
        failed_attempt_sha256=digest(failed_path), failed_attempt_restored=True,
        baseline_sha256=BASE_SHA, native_compile_executed=False), indent=2)+'\n').encode())
    print('WP1406_COMPILE_V2_TOOL_READY self_copy_guard=1 failed_attempt_preserved=1', flush=True)


if __name__ == '__main__':
    main()
