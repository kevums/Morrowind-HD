"""Deliver the existing WP1402 executable on explicit request; runtime remains incomplete.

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
LABEL = 'wp1402-v2.49-cell-load-trace'
BASE = ROOT/'artifacts/diagnostics/wp1400-menu-focus-hardware-v1'
OUT = ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-hardware-v1'
ISOLATED = ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-isolated-nativepack-v1'
HOST = Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
EBOOT = 'f2e6d01ea011c224bda4a6a61df288ca74cf05e62049b00d2a7806e5edc1f09a'
BASE_MANIFEST = '7b678db77afbec7a8d5153b8d785f6195561b80a45a72f1d963a0e15cbfc79be'
AUDIT_SHA = 'f143e5b99a25076492ac1e79d00231260dc1eb4f01d813a43ee37229e0fbd9b1'
SEAL_SHA = '817290753b5a147cf0e459f4ca7dbc0c962618e30ce06d6ea5f82d2b9730ccbd'
NATIVE_SHA = '74f7f0aefd4ef57dcefc50ea658c4a776aca1763ba526b999b3790dd192b3936'
SENTINEL = 'USRDIR/openmw/wp1402-cell-load-trace.enabled'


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

    seal = read(ROOT/'reports/input/wp1402-completion-seal-v1.json', SEAL_SHA)
    audit = read(ROOT/'reports/renderer/wp1402-cell-load-trace-native-audit-v1.json', AUDIT_SHA)
    native = read(ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-nativepack-v1/candidate-identity.json', NATIVE_SHA)
    boot = read(ISOLATED/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1402-cell-load-trace-isolation-v1.json')
    assert seal['candidate_sealed'] and seal['native_session_closed'] and not seal['runtime_tested']
    assert audit['verification_passed'] and audit['bounded_cell_load_diagnostics']
    assert audit['source_restored'] and audit['png_error_copy_bound_fixed']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 44)
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == isolation['native_identity_sha256'] == NATIVE_SHA
    assert boot['native_audit_sha256'] == AUDIT_SHA and boot['fresh_profile'] == 'OPENMWPS3-W1402'
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert digest(ISOLATED/'openmw-wp1402-runtime-linked.elf') == boot['linked_sha256'] == isolation['isolated_sha256']
    assert digest(ISOLATED/'EBOOT.BIN') == seal['isolated_eboot_sha256'] == EBOOT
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
    (stage/SENTINEL).write_bytes(b'WP1402 bounded cell-load trace and retained map/save fixes; hardware validation pending\n')
    subprocess.run([sys.executable, str(HOST/'sfo.py'), '--title', 'OpenMW PS3 WP1402 Cell Load Trace',
                    '--appid', 'OMWP00010', '-f', str(ROOT/'config/param-openmw-wp1402-cell-load-trace.xml'),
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
    identity = dict(work_package='WP-1402-HARDWARE', version='02.49', title_id='OMWP00010',
        eboot_sha256=EBOOT, eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'], native_identity_sha256=NATIVE_SHA,
        native_audit_sha256=AUDIT_SHA, fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS'), source_manifest_sha256=BASE_MANIFEST,
        stage_files=398, sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=SENTINEL,
        config_sha256=digest(config), config_bytes=config.stat().st_size, settings_sha256=digest(settings),
        controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,
        runtime_acceptance_passed=False, runtime_disposition='Bounded cell-load diagnostic; runtime validation pending',
        hardware_freeze_resolved=False, physical_ps3_tested=False, diagnostic_only=True,
        owner_content_included=False, save_fixture_included=False, executable_unchanged_from_wp1402=True,
        checked_inputs_sha256=checked)
    write_json(OUT/'result.json', identity)
    values = dict(WORK_PACKAGE='WP1402', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'], SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT, CONFIG_SHA256=identity['config_sha256'], EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'], EXPECTED_FILES=398, EXPECTED_DIRECTORIES=63,
        EXPECTED_ITEMS=461, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    environment = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+key: str(value) for key, value in values.items()})
    print('WP1402_HARDWARE_STAGE_READY payloads=398 runtime_acceptance=0 native_changes=0', flush=True)
    subprocess.run(['bash', str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')], env=environment, check=True)


if __name__ == '__main__':
    main()
