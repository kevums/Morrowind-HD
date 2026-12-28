"""Correct the outdoor fixture without altering the failed WP1404 observation."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def digest(path):
        watch(path)
        return checked[str(Path(path).resolve())]

    old_inputs = ROOT/'reports/input/wp1404-composition-runtime-inputs-v1.json'
    for path, value in json.loads(watch(old_inputs)).items():
        watch(path, value)
    failure = json.loads(watch(ROOT/'reports/input/wp1404-frame-packed-review-v1.json'))
    assert failure['closed_and_audited'] and not failure['smoke_checks_passed']
    assert failure['failed_checks'] == ['capture_collected', 'four_automatic_frames',
        'frame_dimensions', 'nonblank_eyes', 'frame_packed_gap']
    base = ROOT/'artifacts/diagnostics/wp1404-composition-smoke-payload-v1'
    out = ROOT/'artifacts/diagnostics/wp1404-composition-smoke-payload-v2'
    assert not out.exists()
    old = ROOT/'artifacts/diagnostics/wp1379-main-scene-fixture-v1'
    old_manifest = watch(old/'PAYLOAD-SHA256SUMS',
        '1e5290b353246d66bcb9f69d338c04e9061c52c97c9d269660de672a45fb79aa')
    old_rows = {line.split('  ./', 1)[1]: line.split('  ./', 1)[0]
                for line in old_manifest.decode().splitlines()}
    user_config = 'USRDIR/config/openmw/openmw.cfg'
    script_path = 'USRDIR/openmw/wp1310-seyda-neen-startup.txt'
    user_bytes = watch(old/'stage'/user_config, old_rows[user_config])
    script_bytes = watch(old/'stage'/script_path, old_rows[script_path])
    assert user_bytes.decode().strip() == 'script-run=/dev_hdd0/game/OMWP00010/'+script_path
    assert script_bytes == watch(ROOT/'tests/fixtures/wp1330-seyda-neen-street-hands.txt')
    assert b'player->PositionCell -11300 -70950 350 0 "Seyda Neen"' in script_bytes
    payload = {}
    for line in watch(base/'PAYLOAD-SHA256SUMS').decode().splitlines():
        expected, relative = line.split('  ./', 1)
        assert not Path(relative).is_absolute() and '..' not in Path(relative).parts
        source = base/'stage'/relative
        raw = watch(source, expected)
        target = out/'stage'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative == user_config:
            assert raw.strip() == b''
            target.write_bytes(user_bytes)
        else:
            os.link(source, target)
        payload[relative] = digest(target)
    target = out/'stage'/script_path
    os.link(old/'stage'/script_path, target)
    payload[script_path] = digest(target)
    assert len(payload) == 402
    manifest = out/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{value}  ./{path}\n' for path, value in sorted(payload.items())).encode())
    old_identity = json.loads(watch(base/'result.json'))
    identity = {key: old_identity[key] for key in ('eboot_sha256', 'native_identity_sha256',
        'native_audit_sha256', 'fresh_profile', 'save_fixture', 'save_fixture_sha256')}
    identity.update(work_package='WP-1404-COMPOSITION-OUTDOOR-SMOKE', stage_files=402,
        payload_manifest_sha256=digest(manifest), source_payload_manifest_sha256=digest(base/'PAYLOAD-SHA256SUMS'),
        changed_payloads=[user_config], added_payloads=[script_path],
        config_sha256=payload['USRDIR/openmw/openmw.cfg'],
        config_bytes=(out/'stage/USRDIR/openmw/openmw.cfg').stat().st_size,
        user_config_sha256=payload[user_config], startup_script_sha256=payload[script_path],
        expected_saved_cell='Unknown Shipwreck, Cabin', expected_final_cell='Seyda Neen (-2, -9)',
        fixture_preparation_script=True, controller_commands=False,
        save_fixture_included=True, owner_content_included=False, distributable=False,
        immutable_payloads_hardlinked=True, executable_unchanged_from_wp1403=True,
        experimental_candidate=True, runtime_tested=False, physical_ps3_tested=False,
        hardware_freeze_resolved=False, hardware_package_promoted=False)
    (out/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode())
    digest(out/'result.json')

    derivations = json.loads(watch(ROOT/'reports/input/wp1404-runtime-tool-derivation-v1.json'))['derivations']

    def derive(source, destination, edits):
        text = watch(ROOT/source).decode().replace('\r\n', '\n')
        changes = []
        for old_text, new_text in edits:
            count = text.count(old_text)
            assert count == 1, (source, old_text, count)
            text = text.replace(old_text, new_text)
            changes.append(dict(old=old_text, new=new_text, count=count))
        path = ROOT/destination
        assert not path.exists()
        path.write_bytes(text.encode())
        if path.suffix == '.py':
            ast.parse(text)
        derivations.append(dict(source=source, output=destination, source_sha256=digest(ROOT/source),
            output_sha256=digest(path), changes=changes))

    fixture_check = """$userConfig = [IO.File]::ReadAllText((Join-Path $stage 'USRDIR/config/openmw/openmw.cfg'))
if ($userConfig.Trim() -cne 'script-run=/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1310-seyda-neen-startup.txt') { throw 'Outdoor startup configuration changed' }
if ((Hash-File (Join-Path $stage 'USRDIR/openmw/wp1310-seyda-neen-startup.txt')) -ne '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f') { throw 'Outdoor startup script changed' }
"""
    derive('scripts/run-composition-smoke-rpcs3-wp1404.ps1',
        'scripts/run-composition-smoke-v2-rpcs3-wp1404.ps1', [
            ('$ownerBefore = [ordered]@{}', fixture_check+'$ownerBefore = [ordered]@{}'),
            ('$captureBefore = @{}', "$captureNames += @('openmw_ps3_wp800_native_world_readback.txt','openmw_ps3_wp800_native_world_frame.ppm')\n$captureBefore = @{}"),
            ('    fixture_loaded = $tty.Contains(',
             '    exterior_loaded = $tty.Contains(\'Loading cell Seyda Neen (-2, -9)\')\n    fixture_loaded = $tty.Contains('),
        ])
    derive('tools/assess_composition_runtime_wp1404.py',
        'tools/assess_composition_runtime_v2_wp1404.py', [
            ('(401,6)', '(402,6)'),
            ('wp1404-composition-runtime-inputs-v1.json', 'wp1404-composition-runtime-inputs-v2.json'),
            ('scripts/run-composition-smoke-rpcs3-wp1404.ps1', 'scripts/run-composition-smoke-v2-rpcs3-wp1404.ps1'),
            ('wp1404-runtime-tool-derivation-v1.json', 'wp1404-runtime-tool-derivation-v2.json'),
        ])
    # Assessment helpers are part of the corrected prelaunch input seal too.
    for name in ('tools/analyze_ps3_stereo_ppm.py', 'tools/assess_map_menu_wp1355.py'):
        digest(ROOT/name)
    digest(__file__)
    derived = ROOT/'reports/input/wp1404-runtime-tool-derivation-v2.json'
    assert not derived.exists()
    derived.write_bytes((json.dumps(dict(work_package='WP-1404', derivations=derivations), indent=2)+'\n').encode())
    digest(derived)
    frozen = ROOT/'reports/input/wp1404-composition-runtime-inputs-v2.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1404_OUTDOOR_FIXTURE_PREPARED payloads=402 same_eboot=1 controller_commands=0')


if __name__ == '__main__':
    main()
