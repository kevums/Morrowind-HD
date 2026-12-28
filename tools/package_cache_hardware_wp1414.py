"""Package the WP1413 cache as a hardware test after closed ordinary New Game checks.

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
LABEL = 'wp1414-v2.52-new-game-cache'
BASE = ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1'
OUT = ROOT/'artifacts/diagnostics/wp1414-new-game-cache-hardware-v1'
ISOLATED = ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-isolated-nativepack-v1'
HOST = Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
EBOOT = '38f80c4e39208563b011ed886bc1de26845bdf1522f6e9c547f3e48d698317d5'
BASE_MANIFEST = '1f6eb5b50df2588af049dad129cb1b889dbbeb57a95c8997baa3c5ed6351c607'
AUDIT_SHA = 'c2a620362e39b7c1cf7d43edfce640451c0b876d2c93126dcb4efb73d330402b'
SEAL_SHA = 'c9b736dce35cceb150cd2f291e9ce608a65a886631b25083d323d4d74be45ded'
NATIVE_SHA = 'ed1f551e126f5518f5b4e4ad83eaad3704310a225bb2c531bdf85063e7550c3f'
SENTINEL = 'USRDIR/openmw/wp1414-new-game-cache.enabled'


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

    seal = read(ROOT/'reports/input/wp1413-completion-v1.json', SEAL_SHA)
    audit = read(ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json', AUDIT_SHA)
    native = read(ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-nativepack-v1/candidate-identity.json', NATIVE_SHA)
    boot = read(ISOLATED/'boot-isolation.json')
    assert seal['all_owned_sessions_closed'] and seal['native_audit_passed']
    assert seal['first_interior_and_name_prompt_visually_verified'] and seal['scoped_runtime_checks']==62
    assert not seal['strict_comparison_passed'] and not seal['controlled_speedup_established']
    assert audit['verification_passed'] and audit['shared_reference_cache_verified'] and audit['cell_load_diagnostics_retained']
    assert audit['source_restored'] and audit['png_error_copy_bound_fixed']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(3,45)
    assert seal['native_identity_sha256']==audit['native_identity_sha256']==boot['native_identity_sha256']==NATIVE_SHA
    assert boot['native_audit_sha256']==AUDIT_SHA and boot['fresh_profile']=='OPENMWPS3-W1413'
    assert digest(ISOLATED/'openmw-wp1413-runtime-linked.elf')==boot['linked_sha256']
    assert digest(ISOLATED/'EBOOT.BIN')==seal['eboot_sha256']==EBOOT
    # Recheck every repository payload frozen by the closed observation. External
    # source/owner files are not package payloads; their prior native/runtime audits
    # remain bound by the sealed report hashes.
    sealed={}
    for path,expected in seal['checked_files_sha256'].items():
        normalized=path.replace(chr(92),'/')
        prefix='F:/DEV/OpenMW PS3/openmw-ps3/'
        if normalized.startswith(prefix):
            relative=normalized[len(prefix):]
            assert '..' not in Path(relative).parts
            assert digest(ROOT/relative)==expected,relative
            checked[relative]=expected;sealed[relative]=expected
    def sealed_read(relative):return read(ROOT/relative,sealed[relative])
    loader=sealed_read('reports/input/wp1413-loader-mono-review-v1.json')
    observation=sealed_read('reports/input/wp1413-cache-observation-v1.json')
    visual=sealed_read('reports/input/wp1413-visual-review-v1.json')
    closure=sealed_read('reports/runtime/wp1413-startup-ref-cache-mono-0001/host-closure.json')
    assert loader['scoped_checks_passed'] and len(loader['checks'])==62 and loader['eboot_sha256']==EBOOT
    assert observation['cache_accounting_passed'] and not observation['strict_comparison_passed']
    assert observation['native_eboot_sha256']==EBOOT and not observation['hardware_freeze_resolved']
    assert visual['first_interior_and_name_prompt_visually_verified'] and visual['inspected_after_runtime_closure']
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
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
    (stage/SENTINEL).write_bytes(b'WP1414 New Game reference cache; physical freeze and performance validation pending\n')
    subprocess.run([sys.executable, str(HOST/'sfo.py'), '--title', 'OpenMW PS3 WP1414 New Game Cache',
                    '--appid', 'OMWP00010', '-f', str(ROOT/'config/param-openmw-wp1414-new-game-cache.xml'),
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
    identity = dict(work_package='WP-1414-HARDWARE', version='02.52', title_id='OMWP00010',
        eboot_sha256=EBOOT, eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'], native_identity_sha256=NATIVE_SHA,
        native_audit_sha256=AUDIT_SHA, fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS'), source_manifest_sha256=BASE_MANIFEST,
        stage_files=398, sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=SENTINEL,
        config_sha256=digest(config), config_bytes=config.stat().st_size, settings_sha256=digest(settings),
        controlled_game_objects=48, rebuilt_game_objects=3, retained_game_objects=45,
        native_build_baseline='WP1412', delivery_baseline='WP1410',
        runtime_acceptance_passed=False, ordinary_new_game_passed=True, runtime_disposition='Ordinary mono New Game reached name prompt; strict timing comparison rejected; physical freeze and FPS unverified',
        hardware_freeze_resolved=False, physical_ps3_tested=False, sequential_candidate_retested=False, diagnostic_only=True, controlled_speedup_established=False, current_stereo_retested=False, experimental_candidate=True,
        owner_content_included=False, save_fixture_included=False, executable_unchanged_from_wp1413=True,
        checked_inputs_sha256=checked)
    write_json(OUT/'result.json', identity)
    values = dict(WORK_PACKAGE='WP1414', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'], SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT, CONFIG_SHA256=identity['config_sha256'], EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'], EXPECTED_FILES=398, EXPECTED_DIRECTORIES=63,
        EXPECTED_ITEMS=461, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    environment = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+key: str(value) for key, value in values.items()})
    print('WP1414_HARDWARE_STAGE_READY payloads=398 runtime_acceptance=0 native_changes=0', flush=True)
    subprocess.run(['bash', str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')], env=environment, check=True)


if __name__ == '__main__':
    main()
