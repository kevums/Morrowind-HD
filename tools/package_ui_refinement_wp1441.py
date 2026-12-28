"""Stage, package and verify every file in the combined hardware update."""
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

from build_ui_refinement_hardware_wp1441 import ROOT, ART, OUT as NATIVE, SDK, CONTENT_ID, digest
from package_intro_hardware_wp1418 import entries, check_payload, HOST
from prepare_nearby_hardware_wp1353 import EXCLUDED
from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package, load_host_pkg

BASE = ART / 'wp1436-exterior-heap-hardware-v1'
OUT = ART / 'wp1441-ui-refinement-hardware-v1'
LABEL = 'wp1441-v2.68-ui-refinement'
PACKAGE = ROOT / 'artifacts/updates' / LABEL
SENTINEL = 'USRDIR/openmw/wp1441-ui-refinement.enabled'


def main():
    assert not OUT.exists() and not PACKAGE.exists()
    native = json.loads((NATIVE / 'candidate-identity.json').read_text())
    assert native['passed'] and native['control_reproduced_exactly'] and native['inputs_unchanged']
    assert len(native['selected_units']) == 19 and not native['hardware_tested']
    assert digest(NATIVE / 'EBOOT.BIN') == native['eboot_sha256']
    baseline = json.loads((BASE / 'result.json').read_text())
    original = entries(BASE)
    assert len(original) == 399
    stage = OUT / 'stage'
    for name in original:
        if name in ('PARAM.SFO', 'USRDIR/EBOOT.BIN', baseline['passive_sentinel']):
            continue
        destination = stage / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / 'stage' / name, destination)
    shutil.copyfile(NATIVE / 'EBOOT.BIN', stage / 'USRDIR/EBOOT.BIN')
    (stage / SENTINEL).write_text('WP1441: UI, loading artwork, Mod Config and repeatable streaming hardware candidate\n')
    wallpapers = ART / 'wp1441-hdloading-wallpapers-v1'
    wallpaper_rows = json.loads((wallpapers / 'wallpapers.json').read_text())['wallpapers']
    assert len(wallpaper_rows) == 11
    for row in wallpaper_rows:
        source = wallpapers / row['path']
        assert digest(source) == row['sha256']
        data = source.read_bytes()
        assert struct.unpack_from('<HH', data, 12) == (512, 512) and data[16] == 24
        destination = stage / row['path']
        assert destination.is_file(), 'Expected to replace a placeholder splash'
        shutil.copyfile(source, destination)
    resources = ROOT / 'config/ui-wp1438'
    for name in ('openmw_ps3_menu.skin.xml', 'openmw_ps3_mod_config.layout'):
        destination = stage / 'USRDIR/openmw/resources/vfs/mygui' / name
        assert not destination.exists()
        shutil.copyfile(resources / name, destination)
    subprocess.run([sys.executable, str(HOST / 'sfo.py'), '--title', 'OpenMW PS3 WP1441 UI Refinements',
                    '--appid', 'OMWP00010', '-f', str(ROOT / 'config/param-openmw-wp1441-ui-refinement.xml'),
                    str(stage / 'PARAM.SFO')], check=True)
    assert (stage / 'PARAM.SFO').stat().st_size == 1040
    sfo = sfo_strings((stage / 'PARAM.SFO').read_bytes())
    assert sfo['APP_VER'] == sfo['VERSION'] == '02.68' and sfo['TITLE_ID'] == 'OMWP00010'
    config = stage / 'USRDIR/openmw/openmw.cfg'
    text = config.read_text()
    assert re.search(r'^skip-menu=false$', text, re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true', text, re.M)
    assert 'ps3-lowmem' in text and digest(config) == original['USRDIR/openmw/openmw.cfg']
    check_payload(stage)
    rows = {p.relative_to(stage).as_posix(): digest(p) for p in sorted(stage.rglob('*')) if p.is_file()}
    directories = sum(p.is_dir() for p in stage.rglob('*'))
    assert len(rows) == 401
    expected_changed = {'PARAM.SFO', 'USRDIR/EBOOT.BIN'} | {r['path'] for r in wallpaper_rows}
    assert {p for p in rows.keys() & original.keys() if rows[p] != original[p]} == expected_changed
    assert original.keys() - rows.keys() == {baseline['passive_sentinel']}
    assert rows.keys() - original.keys() == {SENTINEL,
        'USRDIR/openmw/resources/vfs/mygui/openmw_ps3_menu.skin.xml',
        'USRDIR/openmw/resources/vfs/mygui/openmw_ps3_mod_config.layout'}
    manifest = OUT / 'PAYLOAD-SHA256SUMS'
    manifest.write_text(''.join(h + '  ./' + p + '\n' for p, h in rows.items()))
    values = dict(WORK_PACKAGE='WP1441', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=digest(manifest), SFO_SHA256=rows['PARAM.SFO'], EBOOT_SHA256=rows['USRDIR/EBOOT.BIN'],
        CONFIG_SHA256=digest(config), EBOOT_BYTES=(stage / 'USRDIR/EBOOT.BIN').stat().st_size,
        CONFIG_BYTES=config.stat().st_size, EXPECTED_FILES=len(rows), EXPECTED_DIRECTORIES=directories,
        EXPECTED_ITEMS=len(rows) + directories, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/' + p for p in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    env = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    env.update({'OPENMW_PS3_PHYSICAL_' + k: str(v) for k, v in values.items()})
    print('WP1441: packaging 401 files, including 11 wallpapers and both new menu resources', flush=True)
    subprocess.run(['bash', str(ROOT / 'scripts/package-physical-video-handoff-wp939.sh')], env=env, check=True)
    raw = PACKAGE / f'openmw-ps3-{LABEL}-update.pkg'
    final = PACKAGE / f'openmw-ps3-{LABEL}-update.gnpdrm.pkg'
    prefixes = [('/' + name, (stage / name).stat().st_size, h) for name, h in rows.items()]
    verification, inventory = inspect_raw_package(raw, load_host_pkg(HOST), expected_content_id=CONTENT_ID,
        expected_items=len(rows) + directories, expected_files=len(rows), expected_directories=directories,
        expected_paths=['/' + p for p in rows], forbidden_paths=[], expected_file_prefixes=prefixes)
    assert {p for kind, size, p in inventory if kind == 'file'} == {'/' + p for p in rows}
    for kind, size, name in inventory:
        if kind != 'file':
            continue
        expected = (stage / name.lstrip('/')).stat().st_size
        if name == '/USRDIR/EBOOT.BIN':
            expected = ((expected - 0x30 + 63) & ~63) + 0x30
        assert size == expected, name
    header = final.read_bytes()[:128]
    assert struct.unpack_from('>II', header) == (0x7f504b47, 0x80000001)
    assert header[48:96].rstrip(b'\0').decode() == CONTENT_ID
    assert struct.unpack_from('>Q', header, 24)[0] == final.stat().st_size == raw.stat().st_size
    assert digest(final) != digest(raw)
    assert entries(BASE) == original
    for name, h in rows.items():
        assert digest(PACKAGE / 'stage' / name) == h
    report = dict(work_package='WP-1441', version='02.68', title_id='OMWP00010', passed=True,
        final_package=str(final), final_package_sha256=digest(final), final_package_bytes=final.stat().st_size,
        eboot_sha256=native['eboot_sha256'], native_identity_sha256=digest(NATIVE / 'candidate-identity.json'),
        payload_manifest_sha256=digest(manifest), raw_payloads_verified=len(rows), finalized_header_verified=True,
        directories=directories, changed_payloads=sorted(expected_changed), wallpapers=11, new_menu_resources=2,
        baseline_unchanged=True, no_saves_included=True, fresh_profile=native['fresh_profile'],
        native_units=19, rpcs3_run=False, hardware_tested=False)
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    (ROOT / 'reports/input/wp1441-hardware-package.json').write_text(json.dumps(report, indent=2) + '\n')
    (PACKAGE / 'HARDWARE-TEST.txt').write_text('''WP1441 v2.68 - UI refinement hardware test

Install the .gnpdrm.pkg over the existing OMWP00010 installation.
Your installed game data and saves are retained. No save files are packaged.
This build uses a fresh input/display selection profile (OPENMWPS3-W1440).

Includes WP1441 fixes and all prior WP1437-1439 changes over WP1436:
- native game cursor artwork decoded through the native RGBA/BC texture path;
- XMB keyboard only for editable text, not option dropdowns;
- all 11 HDLoading replacement wallpapers (512x512 PS3 textures);
- smaller, evenly spaced main menu labels below the Morrowind logo;
- Mod Config (TES3MP listed as incomplete, Lua pages supported);
- 2048-4096 view-distance controls, exterior fog and insertion retries.

Suggested hardware checks, starting at 720p 2D:
1. Verify the six menu labels stay below the logo at your display resolution.
   Open Mod Config, select TES3MP, then Back; verify normal menu actions.
2. Check option dropdowns without OSK; check save/name entry with OSK.
3. Load a save and repeat interior/exterior doors; inspect loading artwork.
4. Cross the Seyda Neen bridge, enter new areas, return, and repeat.
5. Change view distance while standing still; inspect scenery and fog.
6. Check arrow and resize cursors on inventory/settings windows.

TES3MP is a disabled placeholder, not working multiplayer.
Native compile, link, import, isolation and full package checks passed.
This package has not been run in RPCS3 or on hardware.

SHA256 ''' + digest(final) + '\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
