"""Derive fresh boot isolation for the audited leaf-uniform executable."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    audit_path = ROOT/'reports/renderer/wp1408-leaf-uniform-batch-native-audit-v1.json'
    audit = json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['work_package'] == 'WP-1408'
    rows = []
    for source, output in (
        ('tools/isolate_ui_reuse_current_wp1406.py', 'tools/isolate_leaf_uniform_batch_wp1408.py'),
        ('tools/verify_ui_reuse_isolation_wp1406.py', 'tools/verify_leaf_uniform_isolation_wp1408.py'),
        ('scripts/isolate-ui-reuse-current-wp1406.sh', 'scripts/isolate-leaf-uniform-batch-wp1408.sh'),
    ):
        text = (ROOT/source).read_text()
        changes = []
        for old, new in (
            ('prepare_ui_reuse_current_wp1406', 'compile_leaf_uniform_batch_v2_wp1408'),
            ('wp1406-ui-reuse-current', 'wp1408-leaf-uniform-batch'),
            ('isolate_ui_reuse_current_wp1406.py', 'isolate_leaf_uniform_batch_wp1408.py'),
            ('openmw-wp1406', 'openmw-wp1408'),
            ('WP-1406', 'WP-1408'), ('WP1406_', 'WP1408_'),
            ('OPENMWPS3-W1406', 'OPENMWPS3-W1408'),
            ("'1369','1406'", "'1369','1408'"),
            ("'1369', '1406'", "'1369', '1408'"),
            ('current UI reuse candidate', 'leaf uniform candidate'),
            ('WP-1408-UI-REUSE', 'WP-1408-LEAF-UNIFORMS'),
            ('WP1408_UI_REUSE_', 'WP1408_LEAF_UNIFORMS_'),
        ):
            count = text.count(old)
            if count:
                text = text.replace(old, new)
                changes.append(dict(old=old, new=new, count=count))
        assert '1406' not in text
        destination = ROOT/output
        assert not destination.exists()
        if destination.suffix == '.py': ast.parse(text)
        destination.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=output,
            output_sha256=digest(destination), changes=changes))
    out = ROOT/'reports/input/wp1408-isolation-tool-derivation-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1408', native_audit_sha256=digest(audit_path),
        derivations=rows, isolation_executed=False), indent=2)+'\n').encode())
    print('WP1408_ISOLATION_TOOLS_READY files=3')


if __name__ == '__main__':
    main()
