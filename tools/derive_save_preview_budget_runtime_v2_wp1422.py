"""Retain the first observation and prepare the printf-corrected observation."""
import ast
import json
from pathlib import Path
from prepare_save_preview_budget_wp1422 import ROOT, digest


def main():
    changes = []
    def write(source, destination, edits):
        source = ROOT/source
        text = source.read_text()
        for old, new in edits:
            assert old in text, old
            text = text.replace(old, new)
        target = ROOT/destination
        assert not target.exists(), target
        if target.suffix == '.py': ast.parse(text)
        target.write_bytes(text.encode())
        changes.append(dict(source=str(source), source_sha256=digest(source),
            destination=str(target), destination_sha256=digest(target), edits=edits))

    old = ROOT/'tools/prepare_save_preview_budget_runtime_wp1422.py'
    text = old.read_text()
    begin = text.index('    def derive(')
    end = text.index('    for name in (', begin)
    removed = text[begin:end]
    write('tools/prepare_save_preview_budget_runtime_wp1422.py',
          'tools/prepare_save_preview_budget_runtime_v2_wp1422.py', [
        (removed, "    for name in ('scripts/wp1422-vgamepad-ui.py', 'tools/prepare_save_preview_selection_wp1422.py', 'scripts/run-save-preview-budget-rpcs3-wp1422.ps1'):\n        watch(ROOT/name)\n"),
        ('isolated-nativepack-v1', 'isolated-nativepack-v2'),
        ('link-audit-v1.json', 'link-audit-v2.json'),
        ('runtime-fixture-v1', 'runtime-fixture-v2'),
        ('invoke-save-preview-budget-wp1422.ps1', 'invoke-save-preview-budget-v2-wp1422.ps1'),
        ('runtime-inputs-v1.json', 'runtime-inputs-v2.json')])
    write('scripts/invoke-save-preview-budget-wp1422.ps1',
          'scripts/invoke-save-preview-budget-v2-wp1422.ps1', [
        ('runtime-session-v1.out', 'runtime-session-v2.out'),
        ('runtime-fixture-v1', 'runtime-fixture-v2'),
        ('isolated-nativepack-v1', 'isolated-nativepack-v2'),
        ('link-audit-v1.json', 'link-audit-v2.json'),
        ('save-preview-live-0001', 'save-preview-live-0002'),
        ('runtime/wp1422-save-preview-0001', 'runtime/wp1422-save-preview-0002')])
    report = ROOT/'reports/input/wp1422-runtime-v2-derivation.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(changes=changes, generator_sha256=digest(__file__)), indent=2)+'\n').encode())


if __name__ == '__main__': main()
