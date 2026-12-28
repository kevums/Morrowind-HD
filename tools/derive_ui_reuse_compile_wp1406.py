#!/usr/bin/env python3
"""Retarget the four-consumer transactional UI rebuild to the 45-object baseline."""
import ast
import json

from prepare_ui_reuse_current_wp1406 import ROOT, BASE, BASE_SHA, AUDIT_SHA, digest


def main():
    assert digest(BASE) == BASE_SHA
    source = ROOT/'tools/compile_ui_program_reuse_wp1373.py'
    output = ROOT/'tools/compile_ui_reuse_current_wp1406.py'
    report = ROOT/'reports/input/wp1406-compile-tool-derivation-v1.json'
    assert not output.exists() and not report.exists()
    text = source.read_text()
    edits = [
        ('prepare_ui_program_reuse_wp1373 import BASE, BASE_SHA, ROOT, digest',
         'prepare_ui_reuse_current_wp1406 import BASE, BASE_SHA, ROOT, AUDIT, AUDIT_SHA, digest'),
        ("read(ROOT/'reports/renderer/wp1372-rsx-wait-native-audit-v1.json')", 'read(AUDIT,AUDIT_SHA)'),
        ("'WP-1373'", "'WP-1406'"),
        ('len(units)==39', 'len(units)==45'),
        ('WP1373_', 'WP1406_'),
        ('rebuilt=4 retained=35', 'rebuilt=4 retained=41'),
        ("        watch(build/'build.ninja')",
         "        for name in ('build.ninja','.ninja_deps','.ninja_log'): watch(build/name)"),
        ("                        subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)",
         "                        preflight=isolated_compile(command,Path(str(obj)+'.preflight'))\n"
         "                        preflight[preflight.index('-c')]='-M'\n"
         "                        subprocess.run(preflight,cwd=unit['build'],env=sdk_environment(preflight),check=True)\n"
         "                        assert compiled_dependencies(Path(str(obj)+'.preflight'))==set(previous['dependency_paths'])\n"
         "                        prehashes={p:digest(p) for p in previous['dependency_paths']}\n"
         "                        subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)\n"
         "                        assert all(digest(p)==h for p,h in prehashes.items())"),
    ]
    changes = []
    for old, new in edits:
        count = text.count(old)
        assert count, old
        text = text.replace(old, new)
        changes.append(dict(old=old, new=new, count=count))
    ast.parse(text)
    output.write_bytes(text.encode())
    report.write_bytes((json.dumps(dict(work_package='WP-1406', source=str(source),
        source_sha256=digest(source), output=str(output), output_sha256=digest(output),
        changes=changes, baseline_sha256=BASE_SHA, baseline_audit_sha256=AUDIT_SHA,
        native_compile_executed=False), indent=2)+'\n').encode())
    print('WP1406_COMPILE_TOOL_READY expected_consumers=4 baseline_objects=45', flush=True)


if __name__ == '__main__':
    main()
