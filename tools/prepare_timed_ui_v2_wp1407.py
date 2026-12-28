"""Preserve the first timing failure and prepare an earlier, primed menu sequence."""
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
    previous = ROOT/'reports/input/wp1407-runtime-inputs-v1.json'
    for path, value in json.loads(previous.read_bytes()).items(): assert digest(path) == value, path
    digest(previous)
    review_path = ROOT/'reports/input/wp1407-control-mono-review-v1.json'
    review = json.loads(review_path.read_bytes())
    assert review['closed_and_audited'] and not review['scoped_checks_passed']
    assert review['failed_checks'] == ['world_recovery_timing_samples']
    assert review['groups']['inventory_open']['samples'] == 66
    digest(review_path)
    rows = []
    def derive(source, destination, edits):
        text = (ROOT/source).read_text()
        changes = []
        for old, new in edits:
            count = text.count(old); assert count, (source, old)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))
        output = ROOT/destination; assert not output.exists()
        if output.suffix == '.py': ast.parse(text)
        output.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=destination,
            output_sha256=digest(output), changes=changes))
    schedule_edits = [
        ('135', '128'), ('140', '132'), ('142', '134'), ('150', '140'), ('165', '155'),
    ]
    # A first button event may be consumed before the inventory action occurs.
    # Keep the prime as an explicit recorded command, never assume it succeeded.
    derive('tests/fixtures/wp1407-timed-menu-sequence.json', 'tests/fixtures/wp1407-timed-menu-sequence-v2.json',
        schedule_edits + [('[\n', '[\n  {"at_seconds": 125, "kind": "button", "button": "b", "duration_ms": 700},\n')])
    derive('scripts/wp1407-timed-ui-pad.py', 'scripts/wp1407-timed-ui-pad-v2.py', [
        ("        {'at_seconds': 135", "        {'at_seconds': 125, 'kind': 'button', 'button': 'b', 'duration_ms': 700},\n        {'at_seconds': 128"),
        ("{'at_seconds': 140", "{'at_seconds': 132"),
        ("{'at_seconds': 142", "{'at_seconds': 134"),
        ("{'at_seconds': 150", "{'at_seconds': 140"),
        ("{'at_seconds': 165", "{'at_seconds': 155"),
    ])
    for role in ('control', 'candidate'):
        derive(f'scripts/run-ui-{role}-rpcs3-wp1407.ps1', f'scripts/run-ui-{role}-v2-rpcs3-wp1407.ps1', [
            ('wp1407-timed-ui-pad.py', 'wp1407-timed-ui-pad-v2.py'),
            ('wp1407-timed-menu-sequence.json', 'wp1407-timed-menu-sequence-v2.json'),
            ('commands=6 finished=1', 'commands=7 finished=1'),
            ("-Filter '*.done.json').Count -eq 6", "-Filter '*.done.json').Count -eq 7"),
        ])
    derive('tools/review_timed_ui_runtime_wp1407.py', 'tools/review_timed_ui_runtime_v2_wp1407.py', [
        ('wp1407-runtime-inputs-v1.json', 'wp1407-runtime-inputs-v2.json'),
        ('run-ui-{role}-rpcs3-wp1407.ps1', 'run-ui-{role}-v2-rpcs3-wp1407.ps1'),
        ('wp1407-timed-ui-pad.py', 'wp1407-timed-ui-pad-v2.py'),
        ('wp1407-timed-menu-sequence.json', 'wp1407-timed-menu-sequence-v2.json'),
        ('six_scheduled_commands=len(commands) == 6', 'seven_scheduled_commands=len(commands) == 7'),
        ('commands=6 finished=1', 'commands=7 finished=1'),
    ])
    digest(__file__)
    path = ROOT/'reports/input/wp1407-runtime-tool-derivation-v2.json'; assert not path.exists()
    path.write_bytes((json.dumps(dict(work_package='WP-1407', failed_review_sha256=digest(review_path),
        derivations=rows, executable_changed=False, v1_preserved=True), indent=2)+'\n').encode())
    digest(path)
    output = ROOT/'reports/input/wp1407-runtime-inputs-v2.json'; assert not output.exists()
    output.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1407_V2_PREPARED earlier_menu_window=1 explicit_prime=1 executables_unchanged=1')


if __name__ == '__main__': main()
