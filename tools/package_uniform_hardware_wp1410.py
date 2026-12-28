"""Package the WP1408 renderer after closed ordinary, first-person and fixed-actor checks.

No source build, runtime launch, owner content, save fixture or capture key is used.
The previous delivered payload is retained except EBOOT, SFO and its passive label.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from prepare_nearby_hardware_wp1353 import EXCLUDED

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'wp1410-v2.51-renderer-update'
BASE = ROOT/'artifacts/diagnostics/wp1405-stereo-composition-hardware-v1'
OUT = ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1'
ISOLATED = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-isolated-nativepack-v1'
HOST = Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
EBOOT = '06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee'
BASE_MANIFEST = 'f9a32a623dd266d3425a932168b550cd583b30f4ceb4c399c5fa2a99fa893f4c'
AUDIT_SHA = '3ecdae5282f69b8a9ff8871e1753ce6f78577c8ea13676f8d59578cd91551c82'
SEAL_SHA = '181e2e23763dacb49d9c22ea67e9fa54f70cb7f09220780771e4be13d0f44f19'
NATIVE_SHA = 'e29a0b7eeff54b8c3779d13471ffe8636ce3f58cca511f02ed60409bc4f61c22'
SENTINEL = 'USRDIR/openmw/wp1410-renderer-update.enabled'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path.write_bytes((json.dumps(value, indent=2)+'\n').encode())


def entries(directory):
    result = {}
    for row in (directory/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected, name = row.split('  ./', 1)
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts and name not in result
        assert digest(directory/'stage'/relative) == expected, name
        result[name] = expected
    stage = directory/'stage'
    assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} == set(result)
    return result


def check_payload(stage):
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path, 'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave'}
        assert not re.fullmatch(r'\.w\d+of', path.suffix)
        assert 'userdata' not in path.relative_to(stage).parts
    for name in EXCLUDED:
        assert not (stage/'USRDIR/openmw'/name).exists()


def main():
    assert not OUT.exists() and not (ROOT/'artifacts/updates'/LABEL).exists()
    checked = {}

    def read(path, expected=None):
        value = digest(path)
        assert expected is None or value == expected, str(path)
        checked[path.relative_to(ROOT).as_posix()] = value
        return json.loads(path.read_bytes())

    seal = read(ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json', SEAL_SHA)
    audit = read(ROOT/'reports/renderer/wp1408-leaf-uniform-batch-native-audit-v1.json', AUDIT_SHA)
    native = read(ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-nativepack-v1/candidate-identity.json', NATIVE_SHA)
    boot = read(ISOLATED/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1408-leaf-uniform-isolation-v1.json')
    assert seal['linked_candidate_sealed'] and seal['bounded_observations_verified']
    assert audit['verification_passed'] and audit['retained_composition_order'] and audit['cell_load_diagnostics_retained']
    assert audit['source_restored'] and audit['png_error_copy_bound_fixed']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 44)
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == isolation['native_identity_sha256'] == NATIVE_SHA
    assert boot['native_audit_sha256'] == AUDIT_SHA and boot['fresh_profile'] == 'OPENMWPS3-W1408'
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert digest(ISOLATED/'openmw-wp1408-runtime-linked.elf') == boot['linked_sha256'] == isolation['isolated_sha256']
    assert digest(ISOLATED/'EBOOT.BIN') == seal['isolated_eboot_sha256'] == EBOOT
    runtime = read(ROOT/'reports/input/wp1409-completion-v1.json', 'f3ee9db1cb432b7b76979f60a97eac649ad8c656f89e21b8b68e7f0be91999a2')
    assert runtime['weapon_paths_verified'] and runtime['static_observations_verified'] and runtime['all_sessions_closed']
    assert runtime['candidate_eboot_sha256'] == EBOOT and not runtime['hardware_fps_verified']
    sealed = {path.replace(chr(92), '/').split('/openmw-ps3/', 1)[1]: expected
              for path, expected in runtime['checked_files_sha256'].items()}
    def sealed_read(path):
        return read(path, sealed[path.relative_to(ROOT).as_posix()])
    for mode, profile in (('mono', 0), ('frame-packed', 2)):
        for prefix in ('weapon', 'static-candidate'):
            review = sealed_read(ROOT/f'reports/input/wp1409-{prefix}-{mode}-review-v1.json')
            assert review['scoped_checks_passed'] and review['closed_and_audited']
            assert review['eboot_sha256'] == EBOOT and review['display_profile'] == profile
            assert len(review['images']) == 5
            evidence = ROOT/f'reports/runtime/wp1409-{prefix}-{mode}-0001'
            closed = sealed_read(evidence/'host-closure.json')
            assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed'] and not closed['rpcs3_running']
            if prefix == 'weapon': assert review['checks']['drawn_first_person_extraction']
    visual = sealed_read(ROOT/'reports/input/wp1409-visual-review-v1.json')
    assert visual['inspected_only_after_closure'] and visual['both_weapon_modes_verified']
    for path, expected in visual['checked_files_sha256'].items():
        relative = path.replace(chr(92), '/').split('/openmw-ps3/', 1)[1]
        assert digest(ROOT/relative) == expected
        checked[relative] = expected
    assert digest(BASE/'PAYLOAD-SHA256SUMS') == BASE_MANIFEST
    old = read(BASE/'result.json')
    original = entries(BASE)
    assert len(original) == 398
    check_payload(BASE/'stage')
    stage = OUT/'stage'
    for name in original:
        if name in ('PARAM.SFO', old['passive_sentinel']):
            continue
        source = ISOLATED/'EBOOT.BIN' if name == 'USRDIR/EBOOT.BIN' else BASE/'stage'/name
        destination = stage/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        # These retained payloads are immutable; no writable runtime uses this stage.
        os.link(source, destination)
    (stage/SENTINEL).write_bytes(b'WP1410 renderer update: UI program reuse and per-leaf uniform selection; hardware validation pending\n')
    subprocess.run([sys.executable, str(HOST/'sfo.py'), '--title', 'OpenMW PS3 WP1410 Renderer Update',
                    '--appid', 'OMWP00010', '-f', str(ROOT/'config/param-openmw-wp1410-renderer-update.xml'),
                    str(stage/'PARAM.SFO')], check=True)
    config = stage/'USRDIR/openmw/openmw.cfg'
    settings = stage/'USRDIR/config/openmw/settings.cfg'
    assert digest(config) == old['config_sha256'] and digest(settings) == old['settings_sha256']
    assert re.search(r'^skip-menu=false$', config.read_text(), re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true', config.read_text(), re.M)
    check_payload(stage)
    rows = [(digest(p), p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
    assert len(rows) == 398 and sum(p.is_dir() for p in stage.rglob('*')) == 63
    (OUT/'PAYLOAD-SHA256SUMS').write_bytes(''.join(f'{h}  ./{name}\n' for h, name in rows).encode())
    identity = dict(work_package='WP-1410-HARDWARE', version='02.51', title_id='OMWP00010',
        eboot_sha256=EBOOT, eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'], native_identity_sha256=NATIVE_SHA,
        native_audit_sha256=AUDIT_SHA, fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS'), source_manifest_sha256=BASE_MANIFEST,
        stage_files=398, sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=SENTINEL,
        config_sha256=digest(config), config_bytes=config.stat().st_size, settings_sha256=digest(settings),
        controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,
        native_build_baseline='WP1406', delivery_baseline='WP1405',
        runtime_acceptance_passed=False, mono_frame_packed_rendering_passed=True, runtime_disposition='Mono/frame-packed world, inventory and drawn weapons checked; physical freezes and FPS unverified',
        hardware_freeze_resolved=False, physical_ps3_tested=False, sequential_candidate_retested=False, diagnostic_only=False, experimental_candidate=True,
        owner_content_included=False, save_fixture_included=False, executable_unchanged_from_wp1408=True,
        checked_inputs_sha256=checked)
    write_json(OUT/'result.json', identity)
    values = dict(WORK_PACKAGE='WP1410', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'], SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT, CONFIG_SHA256=identity['config_sha256'], EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'], EXPECTED_FILES=398, EXPECTED_DIRECTORIES=63,
        EXPECTED_ITEMS=461, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    environment = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+key: str(value) for key, value in values.items()})
    print('WP1410_HARDWARE_STAGE_READY payloads=398 runtime_acceptance=0 native_changes=0', flush=True)
    subprocess.run(['bash', str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')], env=environment, check=True)


if __name__ == '__main__':
    main()
