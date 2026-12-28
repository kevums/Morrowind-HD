"""Audit the WP1414 update without promoting emulator checks to hardware acceptance."""
import hashlib
import json
from pathlib import Path
import re
import struct

from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package, load_host_pkg

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'wp1414-v2.52-new-game-cache'
EBOOT = '38f80c4e39208563b011ed886bc1de26845bdf1522f6e9c547f3e48d698317d5'
CONTENT_ID = 'UP0001-OMWP00010_00-0000000000000000'


def main():
    output = ROOT/'reports/input/wp1414-hardware-package.json'
    assert not output.exists()
    package = ROOT/'artifacts/updates'/LABEL
    source = ROOT/'artifacts/diagnostics/wp1414-new-game-cache-hardware-v1'
    base = ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1'
    checked = {}

    def check(path, expected=None):
        path = Path(path)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return value

    def read(path):
        check(path)
        return json.loads(path.read_bytes())

    identity = read(source/'result.json')
    assert identity['eboot_sha256'] == EBOOT and identity['version'] == '02.52'
    assert identity['fresh_profile'] == 'OPENMWPS3-W1413'
    assert identity['ordinary_new_game_passed']
    assert not identity['runtime_acceptance_passed'] and not identity['hardware_freeze_resolved']
    for name, expected in identity['checked_inputs_sha256'].items():
        check(ROOT/name, expected)
    check(ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-isolated-nativepack-v1/EBOOT.BIN', EBOOT)
    check(base/'PAYLOAD-SHA256SUMS', '1f6eb5b50df2588af049dad129cb1b889dbbeb57a95c8997baa3c5ed6351c607')
    original = {row.split('  ./', 1)[1]: row.split('  ./', 1)[0]
                for row in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines()}
    check(source/'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    check(package/'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    names, prefixes, sizes = set(), [], {}
    for row in (source/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        value, name = row.split('  ./', 1)
        path = Path(name)
        assert not path.is_absolute() and '..' not in path.parts and name not in names
        names.add(name)
        for stage in (source/'stage', package/'stage'):
            check(stage/name, value)
        sizes['/'+name] = (source/'stage'/name).stat().st_size
        prefixes.append(('/'+name, sizes['/'+name], value))
    assert len(names) == 398
    assert set(original)-names == {'USRDIR/openmw/wp1410-renderer-update.enabled'}
    assert names-set(original) == {'USRDIR/openmw/wp1414-new-game-cache.enabled'}
    changed = []
    for name, expected in original.items():
        check(base/'stage'/name, expected)
        if name in names and check(source/'stage'/name) != expected:
            changed.append(name)
    assert sorted(changed) == ['PARAM.SFO', 'USRDIR/EBOOT.BIN']
    for stage in (source/'stage', package/'stage'):
        assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} == names
        for p in stage.rglob('*'):
            assert not p.is_symlink() and not (hasattr(p, 'is_junction') and p.is_junction())
            assert p.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave'}
            assert not re.fullmatch(r'\.w\d+of', p.suffix)
            assert 'userdata' not in p.relative_to(stage).parts
    sfo = sfo_strings((source/'stage/PARAM.SFO').read_bytes())
    assert sfo['TITLE_ID'] == 'OMWP00010' and sfo['APP_VER'] == sfo['VERSION'] == '02.52'
    assert sfo['CATEGORY'] == 'HG' and sfo['TITLE'] == 'OpenMW PS3 WP1414 New Game Cache'
    raw = package/f'openmw-ps3-{LABEL}-update.pkg'
    final = package/f'openmw-ps3-{LABEL}-update.gnpdrm.pkg'
    raw_result, inventory = inspect_raw_package(raw,
        load_host_pkg(Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')),
        expected_content_id=CONTENT_ID, expected_items=461, expected_files=398,
        expected_directories=63, expected_paths=['/'+name for name in names],
        forbidden_paths=[], expected_file_prefixes=prefixes)
    assert {path for kind, _, path in inventory if kind == 'file'} == set(sizes)
    for kind, size, path in inventory:
        if kind != 'file':
            continue
        expected = sizes[path]
        # Pinned pkg.py pads NPDRM SELF size to a 64-byte boundary after its 0x30-byte header.
        if path == '/USRDIR/EBOOT.BIN':
            expected = ((expected-0x30+63) & ~63)+0x30
        assert size == expected, (path, size, expected)
    raw_record = read(package/'PACKAGE-VERIFICATION.json')
    assert raw_record['verified'] and raw_record['raw_package_sha256'] == check(raw)
    final_hash = check(final)
    header = final.read_bytes()[:128]
    assert struct.unpack_from('>II', header) == (0x7f504b47, 0x80000001)
    assert header[48:96].rstrip(b'\0').decode() == CONTENT_ID
    assert struct.unpack_from('>Q', header, 24)[0] == final.stat().st_size == raw.stat().st_size
    assert final_hash != check(raw)
    for row in (package/'SHA256SUMS').read_text().splitlines():
        expected, name = row.split('  ', 1)
        check(Path(name), expected)
    for path in (package/'SHA256SUMS', package/'PACKAGE-CONTENTS.txt',
                 ROOT/'tools/package_cache_hardware_wp1414.py', Path(__file__),
                 ROOT/'config/param-openmw-wp1414-new-game-cache.xml',
                 ROOT/'reports/input/wp1414-hardware-package-v1.log'):
        check(path)
    result = dict(work_package='WP-1414-HARDWARE', version='02.52', title_id='OMWP00010',
        final_package=str(final), final_package_bytes=final.stat().st_size, final_package_sha256=final_hash,
        eboot_sha256=EBOOT, payload_manifest_sha256=identity['payload_manifest_sha256'],
        raw_package_verified=True, raw_payloads_verified=398, directories=63, items=461,
        finalized_header_verified=True, immutable_base_unchanged=True,
        unchanged_base_payloads=395, changed_payloads=changed, passive_label_replaced=True,
        fresh_profile='OPENMWPS3-W1413', diagnostic_only=True, controlled_speedup_established=False, current_stereo_retested=False, experimental_candidate=True, executable_unchanged_from_wp1413=True,
        owner_content_included=False, save_fixture_included=False, runtime_acceptance_passed=False,
        ordinary_new_game_passed=True,
        runtime_disposition=identity['runtime_disposition'], hardware_freeze_resolved=False,
        physical_ps3_tested=False, sequential_candidate_retested=False, production_baseline_promoted=False, checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({key: value for key, value in result.items() if key != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
