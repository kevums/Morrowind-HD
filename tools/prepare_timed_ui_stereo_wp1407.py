"""Extend only the observation tail for the slower two-eye runtime check."""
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

    previous = ROOT/'reports/input/wp1407-runtime-inputs-v3.json'
    for path, value in json.loads(previous.read_bytes()).items():
        assert digest(path) == value, path
    digest(previous)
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

    derive('tests/fixtures/wp1407-timed-menu-sequence-v3.json', 'tests/fixtures/wp1407-timed-menu-sequence-stereo.json', [
        ('"at_seconds": 190', '"at_seconds": 240'),
    ])
    derive('scripts/wp1407-timed-ui-pad-v3.py', 'scripts/wp1407-timed-ui-pad-stereo.py', [
        ("'at_seconds': 190", "'at_seconds': 240"),
    ])
    for role in ('control', 'candidate'):
        derive(f'scripts/run-ui-{role}-v3-rpcs3-wp1407.ps1', f'scripts/run-ui-{role}-stereo-rpcs3-wp1407.ps1', [
            ('wp1407-timed-ui-pad-v3.py', 'wp1407-timed-ui-pad-stereo.py'),
            ('wp1407-timed-menu-sequence-v3.json', 'wp1407-timed-menu-sequence-stereo.json'),
        ])
    derive('tools/review_timed_ui_runtime_v3_wp1407.py', 'tools/review_timed_ui_runtime_stereo_wp1407.py', [
        ('wp1407-runtime-inputs-v3.json', 'wp1407-runtime-inputs-stereo.json'),
        ('run-ui-{role}-v3-rpcs3-wp1407.ps1', 'run-ui-{role}-stereo-rpcs3-wp1407.ps1'),
        ('wp1407-timed-ui-pad-v3.py', 'wp1407-timed-ui-pad-stereo.py'),
        ('wp1407-timed-menu-sequence-v3.json', 'wp1407-timed-menu-sequence-stereo.json'),
    ])
    digest(__file__)
    path = ROOT/'reports/input/wp1407-runtime-tool-derivation-stereo.json'
    assert not path.exists()
    path.write_bytes((json.dumps(dict(work_package='WP-1407', derivations=rows,
        executable_changed=False, only_schedule_change='finish 190 -> 240 seconds'), indent=2)+'\n').encode())
    digest(path)
    output = ROOT/'reports/input/wp1407-runtime-inputs-stereo.json'
    assert not output.exists()
    output.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1407_STEREO_PREPARED longer_observation_tail=1 executables_unchanged=1')


if __name__ == '__main__':
    main()
