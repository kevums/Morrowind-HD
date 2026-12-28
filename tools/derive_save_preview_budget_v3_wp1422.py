"""Correct the PS3 printf diagnostic and retain the earlier build evidence."""
import json
from pathlib import Path
from prepare_save_preview_budget_wp1422 import ROOT, digest


def main():
    rows = []
    def derive(source, output, edits):
        source = ROOT/source; text = source.read_text(); changes = []
        for old, new in edits:
            count = text.count(old); assert count, (str(source), old)
            text = text.replace(old, new); changes.append(dict(old=old, new=new, count=count))
        output = ROOT/output; assert not output.exists(); output.write_bytes(text.encode())
        rows.append(dict(source=str(source), source_sha256=digest(source), output=str(output), output_sha256=digest(output), changes=changes))
    derive('tools/prepare_save_preview_budget_wp1422.py', 'tools/prepare_save_preview_budget_v3_wp1422.py', [
        ('wp1422-save-preview-budget-source-v2', 'wp1422-save-preview-budget-source-v3'),
        ('workspace=%zu arena_peak=%zu ', 'workspace=%llu arena_peak=%llu '),
        ('decodeStats.workspaceBytes,\n            decodeStats.arenaHighWater,',
         'static_cast<unsigned long long>(decodeStats.workspaceBytes),\n            static_cast<unsigned long long>(decodeStats.arenaHighWater),')])
    derive('tools/check_save_preview_budget_wp1422.py', 'tools/check_save_preview_budget_v3_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('default=1)', 'default=3)')])
    derive('tools/check_save_preview_budget_edges_wp1422.py', 'tools/check_save_preview_budget_edges_v3_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('wp1422-save-preview-budget-host-v2', 'wp1422-save-preview-budget-host-v3'),
        ('wp1422-save-preview-budget-edges-v2', 'wp1422-save-preview-budget-edges-v3')])
    derive('tools/compile_save_preview_budget_wp1422.py', 'tools/compile_save_preview_budget_v2_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('wp1422-save-preview-budget-host-v2', 'wp1422-save-preview-budget-host-v3'),
        ('wp1422-save-preview-budget-native-objects-v1', 'wp1422-save-preview-budget-native-objects-v2')])
    derive('tools/audit_save_preview_budget_wp1422.py', 'tools/audit_save_preview_budget_v2_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('from compile_save_preview_budget_wp1422 import', 'from compile_save_preview_budget_v2_wp1422 import'),
        ('wp1422-save-preview-budget-edges-v2', 'wp1422-save-preview-budget-edges-v3'),
        ('wp1422-save-preview-budget-object-audit-v1', 'wp1422-save-preview-budget-object-audit-v2')])
    derive('tools/build_save_preview_budget_wp1422.py', 'tools/build_save_preview_budget_v2_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('wp1422-save-preview-budget-nativepack-v1', 'wp1422-save-preview-budget-nativepack-v2'),
        ('wp1422-save-preview-budget-link-v1', 'wp1422-save-preview-budget-link-v2'),
        ('wp1422-save-preview-budget-native-objects-v1', 'wp1422-save-preview-budget-native-objects-v2'),
        ('wp1422-save-preview-budget-object-audit-v1', 'wp1422-save-preview-budget-object-audit-v2'),
        ('openmw-wp1422-v1-raw.elf', 'openmw-wp1422-v2-raw.elf')])
    derive('scripts/link-save-preview-budget-wp1422.sh', 'scripts/link-save-preview-budget-v2-wp1422.sh', [
        ('build_save_preview_budget_wp1422', 'build_save_preview_budget_v2_wp1422'),
        ('wp1422-save-preview-budget-nativepack-v1', 'wp1422-save-preview-budget-nativepack-v2'),
        ('openmw-wp1422-v1-raw.elf', 'openmw-wp1422-v2-raw.elf')])
    derive('tools/prepare_save_preview_budget_native_wp1422.py', 'tools/prepare_save_preview_budget_native_v2_wp1422.py', [
        ('from prepare_save_preview_budget_wp1422 import', 'from prepare_save_preview_budget_v3_wp1422 import'),
        ('from build_save_preview_budget_wp1422 import', 'from build_save_preview_budget_v2_wp1422 import'),
        ('openmw-wp1422-v1-', 'openmw-wp1422-v2-'),
        ('wp1422-save-preview-budget-link-audit-v1', 'wp1422-save-preview-budget-link-audit-v2'),
        ('wp1422-save-preview-budget-isolated-nativepack-v1', 'wp1422-save-preview-budget-isolated-nativepack-v2')])
    p = ROOT/'reports/renderer/wp1422-printf-correction-derivation-v1.json'
    assert not p.exists(); p.write_text(json.dumps(dict(work_package='WP-1422', reason='PS3 printf rejects %zu; use supported %llu with matching casts', derivations=rows), indent=2)+'\n')
    print('WP1422_PRINTF_CORRECTION_TOOLS_READY')


if __name__ == '__main__': main()
