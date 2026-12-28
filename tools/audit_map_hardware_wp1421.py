"""Independently verify every update payload and the retained WP1418 installation scope."""
import hashlib
import json
from pathlib import Path
import re
import struct

from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package, load_host_pkg

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'wp1421-v2.54-map-lighting'
EBOOT = 'a2a107adc0ad276347909215fcf918a2f5456e2a058d8ff7b6de0ae37d50bb5e'
INTRO_REL = 'USRDIR/userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik'
INTRO_SHA = 'e882bd7ee2b3c8b0f5848652f177c94812457c0ac0f2fb4087fa79933cbabd16'
CONTENT_ID = 'UP0001-OMWP00010_00-0000000000000000'


def main():
    output = ROOT/'reports/input/wp1421-hardware-package.json'; assert not output.exists()
    package = ROOT/'artifacts/updates'/LABEL
    source = ROOT/'artifacts/diagnostics/wp1421-map-lighting-hardware-v1'
    base = ROOT/'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1'
    checked = {}

    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = checked.get(str(path)) or hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return h

    def load(path, expected=None): check(path, expected); return json.loads(Path(path).read_bytes())
    identity = load(source/'result.json')
    assert identity['eboot_sha256'] == EBOOT and identity['version'] == '02.54'
    assert identity['fresh_profile'] == 'OPENMWPS3-W1420' and identity['private_owner_intro_only']
    assert identity['exact_closed_wp1420_executable'] and identity['nighttime_map_lighting_verified']
    assert not identity['physical_ps3_tested'] and not identity['hardware_freeze_resolved']
    assert not identity['current_binary_new_game_retested']
    for path, h in identity['checked_inputs_sha256'].items(): check(path, h)
    seal = load(ROOT/'reports/input/wp1420-completion-v1.json', identity['runtime_seal_sha256'])
    assert seal['all_owned_sessions_closed'] and seal['map_brightness_improvement_observed']
    review = load(ROOT/'reports/renderer/wp1420-map-candidate-review-v2.json')
    assert review['eboot_sha256'] == EBOOT and review['scoped_passed'] and not review['failed_checks']
    native = load(ROOT/'reports/renderer/wp1420-map-sun-link-audit-v1.json', identity['native_audit_sha256'])
    assert native['verification_passed'] and native['native_identity_sha256'] == identity['native_identity_sha256']
    isolated = ROOT/'artifacts/diagnostics/wp1420-map-sun-isolated-nativepack-v1'
    boot = load(isolated/'boot-isolation.json')
    assert boot['native_identity_sha256'] == identity['native_identity_sha256']
    assert boot['native_audit_sha256'] == identity['native_audit_sha256']
    check(isolated/'EBOOT.BIN', EBOOT)
    check(base/'PAYLOAD-SHA256SUMS', '5392f6c181d65296a004470c651b0afabe76f083b300c35181de33902e6a8649')
    original = {name: h for h, name in (line.split('  ./', 1) for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines())}
    check(source/'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    check(package/'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    current, sizes, prefixes = {}, {}, []
    for line in (source/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        h, name = line.split('  ./', 1); path = Path(name)
        assert not path.is_absolute() and '..' not in path.parts and name not in current
        for stage in (source/'stage', package/'stage'): check(stage/name, h)
        current[name] = h; sizes['/'+name] = (source/'stage'/name).stat().st_size
        prefixes.append(('/'+name, sizes['/'+name], h))
    assert len(original) == len(current) == 399
    assert set(original)-set(current) == {'USRDIR/openmw/wp1418-new-game-intro.enabled'}
    assert set(current)-set(original) == {'USRDIR/openmw/wp1421-map-lighting.enabled'}
    changed = sorted(name for name in original.keys() & current.keys() if original[name] != current[name])
    assert changed == ['PARAM.SFO', 'USRDIR/EBOOT.BIN']
    retained = sum(current.get(name) == h for name, h in original.items()); assert retained == 396
    for name, h in original.items(): check(base/'stage'/name, h)
    for stage in (source/'stage', package/'stage'):
        paths = list(stage.rglob('*'))
        assert {p.relative_to(stage).as_posix() for p in paths if p.is_file()} == set(current)
        assert sum(p.is_dir() for p in paths) == 68
        user_files = []
        for path in paths:
            assert not path.is_symlink()
            assert path.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave'}
            assert not re.fullmatch(r'\.w\d+of', path.suffix)
            if path.is_file() and 'userdata' in path.relative_to(stage).parts: user_files.append(path.relative_to(stage).as_posix())
        assert user_files == [INTRO_REL]
        check(stage/INTRO_REL, INTRO_SHA)
        config = (stage/'USRDIR/openmw/openmw.cfg').read_text()
        assert re.search(r'^skip-menu=false$', config, re.M)
        assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true', config, re.M)
        assert (stage/'USRDIR/config/openmw/openmw.cfg').read_text().strip() == ''
    assert sizes['/'+INTRO_REL] == 25969988
    check(ROOT.parent/'Morrowind/Video/mw_intro.bik', INTRO_SHA)
    sfo = sfo_strings((source/'stage/PARAM.SFO').read_bytes())
    assert sfo['TITLE_ID'] == 'OMWP00010' and sfo['APP_VER'] == sfo['VERSION'] == '02.54'
    assert sfo['CATEGORY'] == 'HG' and sfo['TITLE'] == 'OpenMW PS3 WP1421 Map Lighting'
    raw = package/f'openmw-ps3-{LABEL}-update.pkg'
    final = package/f'openmw-ps3-{LABEL}-update.gnpdrm.pkg'
    raw_result, inventory = inspect_raw_package(raw,
        load_host_pkg(Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')),
        expected_content_id=CONTENT_ID, expected_items=467, expected_files=399,
        expected_directories=68, expected_paths=['/'+name for name in current], forbidden_paths=[],
        expected_file_prefixes=prefixes)
    assert {p for kind, _, p in inventory if kind == 'file'} == set(sizes)
    for kind, size, path in inventory:
        if kind != 'file': continue
        expected = sizes[path]
        if path == '/USRDIR/EBOOT.BIN': expected = ((expected-0x30+63)&~63)+0x30
        assert size == expected, (path, size, expected)
    record = load(package/'PACKAGE-VERIFICATION.json')
    assert record['verified'] and record['raw_package_sha256'] == check(raw)
    final_hash = check(final); header = final.read_bytes()[:128]
    assert struct.unpack_from('>II', header) == (0x7f504b47, 0x80000001)
    assert header[48:96].rstrip(b'\0').decode() == CONTENT_ID
    assert struct.unpack_from('>Q', header, 24)[0] == final.stat().st_size == raw.stat().st_size
    assert final_hash != check(raw)
    for line in (package/'SHA256SUMS').read_text().splitlines():
        h, path = line.split('  ', 1); check(path, h)
    for path in (package/'SHA256SUMS', package/'PACKAGE-CONTENTS.txt', Path(__file__),
        ROOT/'tools/package_map_hardware_wp1421.py', ROOT/'config/param-openmw-wp1421-map-lighting.xml',
        ROOT/'reports/input/wp1421-hardware-package-v1.log'): check(path)
    result = dict(work_package='WP-1421-HARDWARE', version='02.54', title_id='OMWP00010',
        final_package=str(final), final_package_bytes=final.stat().st_size, final_package_sha256=final_hash,
        eboot_sha256=EBOOT, payload_manifest_sha256=identity['payload_manifest_sha256'],
        raw_package_verified=True, raw_payloads_verified=399, directories=68, items=467,
        finalized_header_verified=True, immutable_base_unchanged=True, unchanged_wp1418_payloads=retained,
        changed_payloads=changed, passive_label_replaced=True, fresh_profile='OPENMWPS3-W1420',
        exact_closed_wp1420_executable=True, nighttime_map_lighting_verified=True,
        prior_new_game_and_intro_code_retained=True, current_binary_new_game_retested=False,
        menu_first_config_unchanged=True, private_owner_intro_only=True, owner_intro_path=INTRO_REL,
        owner_intro_sha256=INTRO_SHA, no_save_fixture_or_capture_keys=True,
        physical_ps3_tested=False, hardware_freeze_resolved=False, current_stereo_retested=False,
        hardware_fps_verified=False, production_baseline_promoted=False, checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({key: value for key, value in result.items() if key != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
