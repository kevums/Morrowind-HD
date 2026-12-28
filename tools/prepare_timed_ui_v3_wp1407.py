"""Preserve earlier observations and lengthen input across slow emulated frames."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def digest(path):
        path = Path(path).resolve(strict=True)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        checked[str(path)] = value
        return value

    previous = ROOT/'reports/input/wp1407-runtime-inputs-v2.json'
    for path, value in json.loads(previous.read_bytes()).items():
        assert digest(path) == value, path
    digest(previous)
    review_path = ROOT/'reports/input/wp1407-control-mono-review-v2.json'
    review = json.loads(review_path.read_bytes())
    assert review['closed_and_audited'] and review['failed_checks'] == ['world_recovery_timing_samples']
    digest(review_path)
    rows = []

    def derive(source, destination, edits):
        text = (ROOT/source).read_text()
        changes = []
        for old, new in edits:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))
        output = ROOT/destination
        assert not output.exists()
        if output.suffix == '.py':
            ast.parse(text)
        output.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=destination,
                         output_sha256=digest(output), changes=changes))

    derive('tests/fixtures/wp1407-timed-menu-sequence.json', 'tests/fixtures/wp1407-timed-menu-sequence-v3.json', [
        ('"at_seconds": 140', '"at_seconds": 145'),
        ('"at_seconds": 135', '"at_seconds": 140'),
        ('"at_seconds": 142', '"at_seconds": 147'),
        ('"at_seconds": 165', '"at_seconds": 162'),
        ('"duration_ms": 700', '"duration_ms": 2000'),
    ])
    derive('scripts/wp1407-timed-ui-pad.py', 'scripts/wp1407-timed-ui-pad-v3.py', [
        ("'at_seconds': 140", "'at_seconds': 145"),
        ("'at_seconds': 135", "'at_seconds': 140"),
        ("'at_seconds': 142", "'at_seconds': 147"),
        ("'at_seconds': 165", "'at_seconds': 162"),
        ("'duration_ms': 700", "'duration_ms': 2000"),
    ])
    for role in ('control', 'candidate'):
        derive(f'scripts/run-ui-{role}-rpcs3-wp1407.ps1', f'scripts/run-ui-{role}-v3-rpcs3-wp1407.ps1', [
            ('wp1407-timed-ui-pad.py', 'wp1407-timed-ui-pad-v3.py'),
            ('wp1407-timed-menu-sequence.json', 'wp1407-timed-menu-sequence-v3.json'),
        ])
    derive('tools/review_timed_ui_runtime_wp1407.py', 'tools/review_timed_ui_runtime_v3_wp1407.py', [
        ('wp1407-runtime-inputs-v1.json', 'wp1407-runtime-inputs-v3.json'),
        ('run-ui-{role}-rpcs3-wp1407.ps1', 'run-ui-{role}-v3-rpcs3-wp1407.ps1'),
        ('wp1407-timed-ui-pad.py', 'wp1407-timed-ui-pad-v3.py'),
        ('wp1407-timed-menu-sequence.json', 'wp1407-timed-menu-sequence-v3.json'),
    ])
    digest(__file__)
    path = ROOT/'reports/input/wp1407-runtime-tool-derivation-v3.json'
    assert not path.exists()
    path.write_bytes((json.dumps(dict(work_package='WP-1407', failed_review_sha256=digest(review_path),
        derivations=rows, executable_changed=False, earlier_failures_preserved=True,
        input_consumption_cause_proven=False), indent=2)+'\n').encode())
    digest(path)
    output = ROOT/'reports/input/wp1407-runtime-inputs-v3.json'
    assert not output.exists()
    output.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1407_V3_PREPARED longer_button_hold=1 executables_unchanged=1')


if __name__ == '__main__':
    main()
