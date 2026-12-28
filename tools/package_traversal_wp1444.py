"""Stage, package and verify every file in the combined hardware update."""
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

from build_traversal_wp1444 import ROOT, ART, OUT as NATIVE, SDK, CONTENT_ID, digest
from package_intro_hardware_wp1418 import entries, check_payload, HOST
from prepare_nearby_hardware_wp1353 import EXCLUDED
from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package, load_host_pkg

BASE = ART / 'wp1436-exterior-heap-hardware-v1'
OUT = ART / 'wp1444-traversal-hardware-v6'
LABEL = 'wp1444-v2.71-traversal-r6'
PACKAGE = ROOT / 'artifacts/updates' / LABEL
SENTINEL = 'USRDIR/openmw/wp1444-traversal.enabled'
RUN = 'wp1444-traversal-candidate-0020'


def main():
    assert sys.argv[1:] in ([], ['--verify-existing'])
    verify_existing = sys.argv[1:] == ['--verify-existing']
    if verify_existing:
        assert OUT.is_dir() and PACKAGE.is_dir()
    else:
        assert not OUT.exists() and not PACKAGE.exists()
    native = json.loads((NATIVE / 'candidate-identity.json').read_text())
    assert native['passed'] and native['control_reproduced_exactly'] and native['inputs_unchanged']
    assert len(native['selected_units']) == 30 and not native['hardware_tested']
    assert digest(NATIVE / 'EBOOT.BIN') == native['eboot_sha256']
    runtime_dir = ROOT / 'reports/runtime' / RUN
    runtime = json.loads((runtime_dir / 'wp1444-traversal-result.json').read_text())
    review = json.loads((ROOT / 'reports/input' / (RUN + '-review.json')).read_text())
    render = json.loads((ROOT / 'reports/input' / (RUN + '-render.json')).read_text())
    audit = json.loads((runtime_dir / 'post-run-payload-audit.json').read_text())
    assert runtime['passed'] and all(runtime['checks'].values())
    assert audit['selected_rpcs3_stopped'] and review['process_closed']
    assert runtime['eboot_sha256'] == review['eboot_sha256'] == native['eboot_sha256']
    assert digest(runtime_dir / 'TTY.log') == review['tty_sha256']
    assert len(review['saves']) >= 3 and 6144 in review['saves'][0]['requested']
    assert all(s['last_visible_pending'] == 0 for s in review['saves'])
    assert int(render['summary']['routes']['0']['last']['skipped']) == 0
    capacity = json.loads((ART / 'wp1444-capacity-size-v1/result.json').read_text())
    assert capacity['passed'] and capacity['extra_metadata_bytes'] == 122504
    baseline = json.loads((BASE / 'result.json').read_text())
    original = entries(BASE)
    assert len(original) == 399
    stage = OUT / 'stage'
    for name in original:
        if name in ('PARAM.SFO', 'USRDIR/EBOOT.BIN', baseline['passive_sentinel']):
            continue
        destination = stage / name
        if not verify_existing:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(BASE / 'stage' / name, destination)
    if not verify_existing:
        shutil.copyfile(NATIVE / 'EBOOT.BIN', stage / 'USRDIR/EBOOT.BIN')
        (stage / SENTINEL).write_text('WP1444: distance-driven traversal; retains WP1443 and UI changes\n')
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
        if not verify_existing:
            shutil.copyfile(source, destination)
    resources = ROOT / 'config/ui-wp1438'
    for name in ('openmw_ps3_menu.skin.xml', 'openmw_ps3_mod_config.layout'):
        destination = stage / 'USRDIR/openmw/resources/vfs/mygui' / name
        if not verify_existing:
            assert not destination.exists()
            shutil.copyfile(resources / name, destination)
    if not verify_existing:
        subprocess.run([sys.executable, str(HOST / 'sfo.py'), '--title', 'OpenMW PS3 WP1444 Exterior Streaming',
                        '--appid', 'OMWP00010', '-f', str(ROOT / 'config/param-openmw-wp1444-traversal.xml'),
                        str(stage / 'PARAM.SFO')], check=True)
    assert (stage / 'PARAM.SFO').stat().st_size == 1040
    sfo = sfo_strings((stage / 'PARAM.SFO').read_bytes())
    assert sfo['APP_VER'] == sfo['VERSION'] == '02.71' and sfo['TITLE_ID'] == 'OMWP00010'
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
    manifest_text = ''.join(h + '  ./' + p + '\n' for p, h in rows.items())
    if verify_existing:
        assert manifest.read_text() == manifest_text
    else:
        manifest.write_text(manifest_text)
    tested = entries(ART / 'wp1444-traversal-diagnostic-v17')
    assert rows == tested, 'Packaged payload must match the observed runtime stage'
    values = dict(WORK_PACKAGE='WP1444', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=digest(manifest), SFO_SHA256=rows['PARAM.SFO'], EBOOT_SHA256=rows['USRDIR/EBOOT.BIN'],
        CONFIG_SHA256=digest(config), EBOOT_BYTES=(stage / 'USRDIR/EBOOT.BIN').stat().st_size,
        CONFIG_BYTES=config.stat().st_size, EXPECTED_FILES=len(rows), EXPECTED_DIRECTORIES=directories,
        EXPECTED_ITEMS=len(rows) + directories, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/' + p for p in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    env = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    env.update({'OPENMW_PS3_PHYSICAL_' + k: str(v) for k, v in values.items()})
    print('WP1444: verifying existing package' if verify_existing else
          'WP1444: packaging 401 files, including 11 wallpapers and both new menu resources', flush=True)
    if not verify_existing:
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
    report = dict(work_package='WP-1444', version='02.71', title_id='OMWP00010', passed=True,
        final_package=str(final), final_package_sha256=digest(final), final_package_bytes=final.stat().st_size,
        eboot_sha256=native['eboot_sha256'], native_identity_sha256=digest(NATIVE / 'candidate-identity.json'),
        payload_manifest_sha256=digest(manifest), raw_payloads_verified=len(rows), finalized_header_verified=True,
        directories=directories, changed_payloads=sorted(expected_changed), wallpapers=11, new_menu_resources=2,
        baseline_unchanged=True, no_saves_included=True, fresh_profile=native['fresh_profile'],
        native_units=len(native['selected_units']), rpcs3_run=True, hardware_tested=False,
        closed_runtime=RUN, runtime_report_sha256=digest(runtime_dir / 'wp1444-traversal-result.json'),
        tty_sha256=review['tty_sha256'], extra_resource_metadata_bytes=capacity['extra_metadata_bytes'])
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    (ROOT / 'reports/input/wp1444-hardware-package-v6.json').write_text(json.dumps(report, indent=2) + '\n')
    (PACKAGE / 'HARDWARE-TEST.txt').write_text("""WP1444 v2.71 - exterior streaming hardware candidate

Install the .gnpdrm.pkg over the existing OMWP00010 installation.
Installed game data and saves are retained; no saves are in the package.
Fresh input/display selection profile: OPENMWPS3-W1444. Start at 720p 2D.

Includes all WP1441 UI/cursor/keyboard/menu/HDLoading changes.
Changes over WP1443:
- View-distance slider spans 2048-6144 units and directly controls streaming/fog.
- Scenery prepares 768 units beyond the visible range, with unloading hysteresis.
- General scenery loading replaces the old hand-picked far-object categories.
- Distant pure statics draw without far collision shapes; they gain collision
  before the player or nearby actors approach them.
- Native geometry weakly observes CPU assets, and cache cleanup reuses free
  allocator blocks instead of relying only on unused kernel pages.
- Streaming runs between frame updates without an arbitrary resident-object cap.
- All WP1441 UI and loading-screen assets remain included.
- Hidden UI batches release unused vertex storage; native observations show
  roughly 9 MiB less retained UI data. Loose-file paths also use less memory.
- World cache tables hold 1,024 geometries and 512 textures, within the same
  GPU byte budgets, to reduce repeated uploads as the visible area changes.
- Water draws after terrain overlays, correcting the missing shoreline surface.
  This is still basic animated water; advanced reflection/refraction is pending.
- World/terrain shaders use radial fog, tied to the selected viewing distance,
  with corrected native view-coordinate interpolation so fog is actually visible.

Hardware test:
1. Load your existing hill-facing kevy save on your console.
2. Walk across the bridge and over the hill; check new trees/plants/creatures.
3. Turn around, return to town, then repeat; check buildings reappear.
4. Enter and leave a building, then repeat the route.
5. Adjust view distance while standing still; check the scenery/fog boundary.
   In Options, Square focuses Draw Distance; D-pad Left/Right adjusts it.

Native compile/link/import/package audits and real-OSG ASan/UBSan tests pass.
Host tests exercise 4096 ownership/reclamation cycles; they are not gameplay.
See the separate runtime report for RPCS3 repeated-route observations.
Physical PS3 behavior still needs confirmation. Stereo is unchanged.

SHA256 """ + digest(final) + '\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
