"""Correct the fixed observation sequence to open the full Map tab."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked, derivations = {}, []

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    original = json.loads(watch(ROOT/'reports/input/wp1420-map-runtime-inputs-v1.json').read_bytes())
    for path, h in original['checked_files_sha256'].items(): watch(path, h)
    schedule = [dict(at_seconds=180, kind='button', button='b', duration_ms=2000),
        dict(at_seconds=186, kind='trigger', trigger='left', duration_ms=500),
        dict(at_seconds=196, kind='capture'),
        dict(at_seconds=216, kind='button', button='b', duration_ms=2000),
        dict(at_seconds=240, kind='finish')]
    old_schedule = json.loads(watch(ROOT/'tests/fixtures/wp1420-night-map-sequence.json').read_bytes())
    path = ROOT/'tests/fixtures/wp1420-night-map-sequence-v2.json'
    assert not path.exists(); path.write_bytes((json.dumps(schedule, indent=2)+'\n').encode()); watch(path)

    def derive(source, output, edits):
        source = watch(ROOT/source); text = source.read_text(); changes = []
        for old, new in edits:
            count = text.count(old); assert count, (str(source), old)
            text = text.replace(old, new); changes.append(dict(old=old, new=new, count=count))
        output = ROOT/output; assert not output.exists()
        if output.suffix == '.py': ast.parse(text)
        output.write_bytes(text.encode()); watch(output)
        derivations.append(dict(source=str(source), output=str(output), changes=changes))

    derive('scripts/wp1420-map-sun-pad.py', 'scripts/wp1420-map-sun-pad-v2.py', [
        (repr(old_schedule), repr(schedule)),
        ("            if planned['kind'] == 'button':\n                pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_B); pad.update()",
         "            if planned['kind'] in {'button', 'trigger'}:\n"
         "                if planned['kind'] == 'button':\n"
         "                    pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_B)\n"
         "                else:\n"
         "                    assert planned['trigger'] == 'left'\n"
         "                    pad.left_trigger(value=255)\n"
         "                pad.update()")])
    for role in ('control', 'candidate'):
        derive(f'scripts/run-map-sun-{role}-rpcs3-wp1420.ps1',
            f'scripts/run-map-sun-{role}-v2-rpcs3-wp1420.ps1', [
                ('wp1420-map-sun-pad.py', 'wp1420-map-sun-pad-v2.py'),
                ('wp1420-night-map-sequence.json', 'wp1420-night-map-sequence-v2.json'),
                ('commands=4', 'commands=5'), ('Count -eq 4\n', 'Count -eq 5\n')])
    derive('scripts/invoke-map-sun-wp1420.ps1', 'scripts/invoke-map-sun-v2-wp1420.ps1', [
        ('-session-v1.out', '-session-v2.out'), ('-0001', '-0002'),
        ('run-map-sun-$Role-rpcs3-wp1420.ps1', 'run-map-sun-$Role-v2-rpcs3-wp1420.ps1'),
        ('-ObservationSeconds 420', '-ObservationSeconds 300')])
    derive('tools/review_map_sun_runtime_wp1420.py', 'tools/review_map_sun_runtime_v2_wp1420.py', [
        ('-0001', '-0002'), ('-review-v1.json', '-review-v2.json'),
        ('wp1420-map-runtime-inputs-v1.json', 'wp1420-map-runtime-inputs-v2.json'),
        ('run-map-sun-{args.role}-rpcs3-wp1420.ps1', 'run-map-sun-{args.role}-v2-rpcs3-wp1420.ps1'),
        ('wp1420-map-sun-pad.py', 'wp1420-map-sun-pad-v2.py'),
        ('wp1420-night-map-sequence.json', 'wp1420-night-map-sequence-v2.json')])
    watch(ROOT/'scripts/close-map-sun-wp1420.ps1'); watch(__file__)
    target = ROOT/'reports/input/wp1420-map-runtime-inputs-v2.json'; assert not target.exists()
    target.write_bytes((json.dumps(dict(work_package='WP-1420', checked_files_sha256=checked,
        derivations=derivations, fixture_payloads_unchanged=True, original_control_retained=True,
        original_control_showed_inventory_not_full_map=True, runtime_tested=False), indent=2)+'\n').encode())
    print('WP1420_MAP_V2_READY commands=5 full_map_trigger=left fixtures_unchanged=1')


if __name__ == '__main__':
    main()
