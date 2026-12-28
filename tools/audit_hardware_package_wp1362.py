#!/usr/bin/env python3
"""Verify the finalized WP1362 update against its tested, owner-free payload."""
import json
from pathlib import Path
import struct

import prepare_menu_map_hardware_wp1362 as hardware
from stage_physical_video_handoff_wp939 import sha256_file


def sfo_strings(data):
    magic, version, keys, values, count = struct.unpack_from('<4sIIII', data)
    assert magic == b'\x00PSF' and version == 0x101
    result = {}
    for i in range(count):
        key, kind, length, capacity, offset = struct.unpack_from('<HHIII', data, 20 + i * 16)
        name = data[keys + key:data.index(b'\0', keys + key)].decode('ascii')
        assert length <= capacity and values + offset + capacity <= len(data)
        if kind == 0x0204:
            result[name] = data[values + offset:values + offset + length].rstrip(b'\0').decode('utf-8')
    return result


def main():
    root = hardware.ROOT
    label = 'wp1362-v2.40-menu-map-name-entry'
    package_root = root / 'artifacts/updates' / label
    source = root / 'artifacts/diagnostics/wp1362-menu-map-hardware'
    output = root / 'reports/input/wp1362-hardware-package.json'
    assert not output.exists()
    checked = {}
    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = sha256_file(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path
    def read(path): return json.loads(check(path).read_bytes())
    identity = read(source / 'result.json')
    menu = read(root / 'reports/input/wp1362-hardware-menu.json')
    isolation = read(root / 'reports/renderer/wp1362-isolation-recheck.json')
    native = read(root / 'reports/renderer/wp1362-native-audit.json')
    name_entry = read(root / 'reports/input/wp1363-new-game-visible-review.json')
    name_visual = read(root / 'reports/input/wp1363-visual-review.json')
    menu_comparison = read(root / 'reports/renderer/wp1361-ui-clip-comparison.json')
    menu_visual = read(root / 'reports/renderer/wp1361-visual-review.json')
    raw = read(package_root / 'PACKAGE-VERIFICATION.json')
    assert identity['version'] == '02.40' and identity['production_baseline'] == 'WP-1350'
    assert menu['passed'] and len(menu['checks']) == 36 and all(menu['checks'].values())
    assert menu['eboot_sha256'] == identity['eboot_sha256']
    assert menu['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert native['verification_passed'] and native['protected_originals_unchanged'] == 45
    assert name_entry['eboot_sha256'] == identity['eboot_sha256']
    assert all(name_entry[k] for k in ('closed_and_audited', 'ordinary_entry_checks_passed',
        'name_entry_verified', 'no_internal_chargen_automation', 'pixel_fnv_verified'))
    assert name_visual['scene_visibility_accepted'] and name_visual['eboot_sha256'] == identity['eboot_sha256']
    assert menu_comparison['closed_same_tab_comparison'] and menu_comparison['menu_batches_reaching_geometry_reduced']
    assert menu_comparison['menu_ui_submission_time_improved'] and menu_comparison['menu_capacity_evictions_absent']
    assert menu_visual['menu_visibility_preserved'] and menu_visual['global_map_visible']
    assert raw['verified'] and (raw['files'], raw['directories'], raw['items']) == (398, 63, 461)
    assert raw['content_id'] == 'UP0001-OMWP00010_00-0000000000000000'
    manifest = check(source / 'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    check(package_root / 'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    rows = manifest.read_text().splitlines(); assert len(rows) == 398
    expected_files = set()
    for line in rows:
        h, name = line.split('  ./', 1)
        rel = Path(name); assert not rel.is_absolute() and '..' not in rel.parts
        expected_files.add(name)
        check(source / 'stage' / rel, h); check(package_root / 'stage' / rel, h)
    for stage in (source / 'stage', package_root / 'stage'):
        files = {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()}
        assert files == expected_files and len(files) == 398
        for p in stage.rglob('*'):
            assert not p.is_symlink() and not (hasattr(p, 'is_junction') and p.is_junction())
            assert p.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1362of'}
        for name in hardware.EXCLUDED: assert not (stage / 'USRDIR/openmw' / name).exists()
    strings = sfo_strings((package_root / 'stage/PARAM.SFO').read_bytes())
    assert strings['TITLE_ID'] == 'OMWP00010' and strings['APP_VER'] == strings['VERSION'] == '02.40'
    assert strings['CATEGORY'] == 'HG'
    raw_pkg = check(package_root / f'openmw-ps3-{label}-update.pkg', raw['raw_package_sha256'])
    final = check(package_root / f'openmw-ps3-{label}-update.gnpdrm.pkg')
    assert final.stat().st_size == raw_pkg.stat().st_size == raw['package_bytes']
    assert final.read_bytes()[:4] == b'\x7fPKG' and sha256_file(final) != sha256_file(raw_pkg)
    for name in ('PACKAGE-CONTENTS.txt', 'SHA256SUMS'): check(package_root / name)
    for name in ('reports/renderer/wp1362-hardware-finalize-v1.log', 'reports/renderer/wp1362-hardware-package-v1.log',
                 'tools/prepare_menu_map_hardware_wp1362.py', 'tools/package_menu_map_hardware_wp1362.py',
                 'tools/audit_hardware_package_wp1362.py', 'config/param-openmw-wp1362-menu-map.xml'):
        check(root / name)
    report = dict(work_package='WP-1362', version='02.40', production_baseline='WP-1350', hardware_package_promoted=True,
        game_code_changed=True, menu_review_passed=True, menu_checks=36, title_id=strings['TITLE_ID'],
        ordinary_name_entry_verified=True, full_chargen_accepted=False, local_maps_fixed=False,
        menu_optimization_rpcs3_verified=True, global_map_visibility_rpcs3_verified=True,
        final_package=str(final), final_package_bytes=final.stat().st_size, final_package_sha256=sha256_file(final),
        raw_package_verified=True, payloads=398, directories=63, items=461, source_and_package_stage_unchanged=True,
        owner_content_included=False, save_fixture_included=False, physical_ps3_evidence=False,
        hardware_fps_verified=False, physical_timeout_recovery_verified=False,
        eboot_sha256=identity['eboot_sha256'], payload_manifest_sha256=identity['payload_manifest_sha256'],
        fresh_profile=identity['fresh_profile'], checked_files_sha256=checked)
    hardware.write_json(output, report)
    print(json.dumps({k:v for k,v in report.items() if k != 'checked_files_sha256'}))


if __name__ == '__main__': main()
