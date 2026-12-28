"""Prepare controller-driven first-person checks of the unchanged WP1408 executable."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked, derivations = {}, []

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def digest(path): return checked[str(watch(path))]

    seal = json.loads(watch(ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json').read_bytes())
    assert seal['linked_candidate_sealed'] and seal['bounded_observations_verified']
    for path, value in seal['checked_files_sha256'].items(): watch(path,value)
    assert seal['isolated_eboot_sha256'] == '06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee'

    def derive(source, output, edits):
        text = watch(ROOT/source).read_text()
        changes=[]
        for old,new in edits:
            count=text.count(old)
            assert count,(source,old)
            text=text.replace(old,new)
            changes.append(dict(old=old,new=new,count=count))
        destination=ROOT/output
        assert not destination.exists()
        if destination.suffix=='.py': ast.parse(text)
        destination.write_bytes(text.encode())
        derivations.append(dict(source=source,source_sha256=digest(ROOT/source),output=output,
            output_sha256=digest(destination),changes=changes))

    derive('tests/fixtures/wp1407-timed-menu-sequence-v3.json','tests/fixtures/wp1409-weapon-sequence.json',[
        ('"button": "b"','"button": "x"'),('"inventory"','"drawn-weapon"'),
        ('"at_seconds": 150','"at_seconds": 175'),('"at_seconds": 162','"at_seconds": 185'),
        ('"world-recovery"','"sheathed-weapon"'),('"at_seconds": 190','"at_seconds": 240')])
    derive('scripts/wp1407-timed-ui-pad-v3.py','scripts/wp1409-weapon-pad.py',[
        ('fixed menu sequence','fixed weapon sequence'),("'button': 'b'","'button': 'x'"),
        ("'inventory'","'drawn-weapon'"),("'at_seconds': 150","'at_seconds': 175"),
        ("'at_seconds': 162","'at_seconds': 185"),("'world-recovery'","'sheathed-weapon'"),
        ("'at_seconds': 190","'at_seconds': 240"),('XUSB_GAMEPAD_B','XUSB_GAMEPAD_X'),
        ('WP1407','WP1409')])
    derive('scripts/run-uniform-candidate-mono-rpcs3-wp1408.ps1','scripts/run-weapon-rpcs3-wp1409.ps1',[
        ('# WP1407: fixed host-timed inventory sequence;', '# WP1409: fixed host-timed draw/sheathe sequence;'),
        ('wp1407-timed-ui-pad-v3.py','wp1409-weapon-pad.py'),('WP1407','WP1409'),
        ('wp1407-timed-menu-sequence-v3.json','wp1409-weapon-sequence.json'),
        ('WP-1408-UNIFORM-RUNTIME','WP-1409-WEAPON-RUNTIME'),
        ('wp1408-uniform-runtime-result.json','wp1409-weapon-runtime-result.json')])
    extra = """    hands = [r for r in records(tty, 'OPENMW_PS3_FIRST_PERSON_EXTRACTION') if r['kind'] == 'hands']
    hand_success = bool(hands) and all(int(r['hand_bins']) > 0 and int(r['color_leaves']) > 0
        and int(r['depth_leaves']) > 0 and r['unsupported'] == '0' and r['aborted'] == '0' for r in hands)
"""
    derive('tools/review_uniform_runtime_mono_wp1408.py','tools/review_weapon_runtime_wp1409.py',[
        ('Review closed timed-menu evidence, preserving missing samples and visual limits.',
         'Review closed controller-driven weapon evidence without treating inventory previews as hands.'),
        ('wp1408-uniform-runtime-result.json','wp1409-weapon-runtime-result.json'),
        ('wp1408-runtime-inputs-v1.json','wp1409-weapon-inputs-v1.json'),
        ("f'scripts/run-uniform-{role}-mono-rpcs3-wp1408.ps1'","'scripts/run-weapon-rpcs3-wp1409.ps1'"),
        ('wp1407-timed-ui-pad-v3.py','wp1409-weapon-pad.py'),
        ('wp1407-timed-menu-sequence-v3.json','wp1409-weapon-sequence.json'),
        ("('inventory', 'world-recovery')","('drawn-weapon', 'sheathed-weapon')"),
        ("    checks = dict(scoped['checks'])",extra+"    checks = dict(scoped['checks'])"),
        ("menu_timing_samples=groups.get('inventory_open', {}).get('samples', 0) >= 20,\n        world_recovery_timing_samples=groups.get('after_inventory', {}).get('samples', 0) >= 10,",
         "drawn_first_person_extraction=hand_success,\n        no_inventory_opened=not menu,"),
        ('WP1407','WP1409'),("work_package='WP-1408'","work_package='WP-1409'"),
        ('WP1408_CLOSED_REVIEW','WP1409_WEAPON_REVIEW'),
        ('preview_captures=records(tty,', 'hand_extractions=hands, drawn_weapon_pixels_verified=False,\n        preview_captures=records(tty,')])
    derive('scripts/close-uniform-observation-wp1408.ps1','scripts/close-weapon-observation-wp1409.ps1',[
        ('wp1407-timed-ui-pad','wp1409-weapon-pad'),("work_package='WP-1408'","work_package='WP-1409'"),
        ('WP1408_CLOSED','WP1409_WEAPON_CLOSED')])
    watch(__file__)
    report=ROOT/'reports/input/wp1409-weapon-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1409',derivations=derivations,
        source_candidate=seal['isolated_eboot_sha256'],native_rebuilt=False,
        inventory_validation_replaced_by_first_person_extraction=True,visual_verification_pending=True),indent=2)+'\n').encode())
    watch(report)
    out=ROOT/'reports/input/wp1409-weapon-inputs-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print('WP1409_WEAPON_READY unchanged_eboot=1 commands=6')


if __name__=='__main__': main()
