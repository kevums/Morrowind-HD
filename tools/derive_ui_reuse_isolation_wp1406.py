#!/usr/bin/env python3
"""Give the audited UI candidate a fresh boot profile using fixed-length isolation."""
import ast
import json

from prepare_ui_reuse_current_wp1406 import ROOT, BASE_SHA, digest


def main():
    audit_path = ROOT/'reports/renderer/wp1406-ui-reuse-current-native-audit-v1.json'
    audit = json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['work_package'] == 'WP-1406'
    rows = []
    for source, destination in (
        ('tools/isolate_composition_order_wp1403.py', 'tools/isolate_ui_reuse_current_wp1406.py'),
        ('tools/verify_composition_order_isolation_wp1403.py', 'tools/verify_ui_reuse_isolation_wp1406.py'),
        ('scripts/isolate-composition-order-wp1403.sh', 'scripts/isolate-ui-reuse-current-wp1406.sh'),
    ):
        text = (ROOT/source).read_text()
        edits = [
            ('prepare_composition_order_wp1403', 'prepare_ui_reuse_current_wp1406'),
            ('wp1403-composition-order', 'wp1406-ui-reuse-current'),
            ('openmw-wp1403', 'openmw-wp1406'),
            ('WP-1403', 'WP-1406'), ('WP1403_', 'WP1406_'),
            ('OPENMWPS3-W1403', 'OPENMWPS3-W1406'),
            ("'1369','1403'", "'1369','1406'"),
            ("'1369', '1403'", "'1369', '1406'"),
            ('isolate_composition_order_wp1403.py', 'isolate_ui_reuse_current_wp1406.py'),
            ('composition-order candidate', 'current UI reuse candidate'),
            ('WP-1406-COMPOSITION-ORDER', 'WP-1406-UI-REUSE'),
            ('WP1406_COMPOSITION_ORDER_', 'WP1406_UI_REUSE_'),
        ]
        changes = []
        for old, new in edits:
            count = text.count(old)
            if count:
                text = text.replace(old, new)
                changes.append(dict(old=old, new=new, count=count))
        assert 'wp1403' not in text and 'WP1403' not in text and 'W1403' not in text
        output = ROOT/destination
        assert not output.exists()
        if output.suffix == '.py':
            ast.parse(text)
        output.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=destination,
            output_sha256=digest(output), changes=changes))
    report = ROOT/'reports/input/wp1406-isolation-tool-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1406', baseline_sha256=BASE_SHA,
        native_audit_sha256=digest(audit_path), derivations=rows, isolation_executed=False), indent=2)+'\n').encode())
    print('WP1406_ISOLATION_TOOLS_READY files=3', flush=True)


if __name__ == '__main__':
    main()
