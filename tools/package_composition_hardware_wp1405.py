"""Package the WP1403 stereo candidate after closed WP1404 rendering checks.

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
LABEL = 'wp1405-v2.50-stereo-composition'
BASE = ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-hardware-v1'
OUT = ROOT/'artifacts/diagnostics/wp1405-stereo-composition-hardware-v1'
ISOLATED = ROOT/'artifacts/diagnostics/wp1403-composition-order-isolated-nativepack-v1'
HOST = Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
EBOOT = '036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66'
BASE_MANIFEST = '1539426fc763b42631e2b785fd3b0ef7060d3054dd6aa00d5396ab9616eca1d2'
AUDIT_SHA = '7aa14ddf412e6c075e176406345bcb5b7abeeb78f6e19f74972066c3a131e862'
SEAL_SHA = 'c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037'
NATIVE_SHA = '96bfe8e4530272f7d34af4f8d421d71e1bf3a072cd16302e4a2748ca9aeed4dc'
SENTINEL = 'USRDIR/openmw/wp1405-stereo-composition.enabled'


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

    seal = read(ROOT/'reports/input/wp1403-native-completion-seal-v1.json', SEAL_SHA)
    audit = read(ROOT/'reports/renderer/wp1403-composition-order-native-audit-v1.json', AUDIT_SHA)
    native = read(ROOT/'artifacts/diagnostics/wp1403-composition-order-nativepack-v1/candidate-identity.json', NATIVE_SHA)
    boot = read(ISOLATED/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1403-composition-order-isolation-v1.json')
    assert seal['candidate_sealed'] and seal['native_session_closed'] and not seal['runtime_tested']
    assert audit['verification_passed'] and audit['composition_patch_before_bind'] and audit['cell_load_diagnostics_retained']
    assert audit['source_restored'] and audit['png_error_copy_bound_fixed']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 44)
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == isolation['native_identity_sha256'] == NATIVE_SHA
    assert boot['native_audit_sha256'] == AUDIT_SHA and boot['fresh_profile'] == 'OPENMWPS3-W1403'
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert digest(ISOLATED/'openmw-wp1403-runtime-linked.elf') == boot['linked_sha256'] == isolation['isolated_sha256']
    assert digest(ISOLATED/'EBOOT.BIN') == seal['isolated_eboot_sha256'] == EBOOT
    for mode, profile, attempt, revision in (('frame-packed', 2, '0002', 'v2'), ('sequential', 3, '0001', 'v1')):
        review_path = ROOT/f'reports/input/wp1404-{mode}-review-{revision}.json'
        review = read(review_path)
        visual = read(ROOT/f'reports/input/wp1404-{mode}-visual-v1.json')
        evidence = ROOT/f'reports/runtime/wp1404-composition-{mode}-{attempt}'
        closed = read(evidence/'host-closure.json')
        scoped = read(evidence/'wp1404-composition-smoke-result.json')
        assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed'] and not closed['rpcs3_running']
        assert review['closed_and_audited'] and review['smoke_checks_passed'] and all(review['checks'].values())
        assert review['display_profile'] == profile and len(review['images']) == 4
        assert scoped['eboot_sha256'] == EBOOT and scoped['passed']
        assert visual['review_sha256'] == digest(review_path) and visual['observed_after_runtime_closure']
        assert len(visual['images']) == 4 and all(row['visually_inspected'] for row in visual['images'])
        for image in review['images']:
            png = (evidence/image['ppm']).with_suffix('.verified.png')
            assert digest(png) == image['png_sha256']
            assert any(row['sha256'] == image['png_sha256'] for row in visual['images'])
            checked[png.relative_to(ROOT).as_posix()] = digest(png)
    assert seal['composition_patch_before_bind'] and seal['cell_load_diagnostics_retained']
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
    (stage/SENTINEL).write_bytes(b'WP1405 composition constants before bind; retains WP1402 cell-load trace; hardware validation pending\n')
    subprocess.run([sys.executable, str(HOST/'sfo.py'), '--title', 'OpenMW PS3 WP1405 Stereo Composition',
                    '--appid', 'OMWP00010', '-f', str(ROOT/'config/param-openmw-wp1405-stereo-composition.xml'),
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
    identity = dict(work_package='WP-1405-HARDWARE', version='02.50', title_id='OMWP00010',
        eboot_sha256=EBOOT, eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'], native_identity_sha256=NATIVE_SHA,
        native_audit_sha256=AUDIT_SHA, fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS'), source_manifest_sha256=BASE_MANIFEST,
        stage_files=398, sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=SENTINEL,
        config_sha256=digest(config), config_bytes=config.stat().st_size, settings_sha256=digest(settings),
        controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,
        runtime_acceptance_passed=False, stereo_saved_world_smoke_passed=True, runtime_disposition='Frame-packed and sequential saved-world smoke checks pass; physical freezes remain unverified',
        hardware_freeze_resolved=False, physical_ps3_tested=False, diagnostic_only=False, experimental_candidate=True,
        owner_content_included=False, save_fixture_included=False, executable_unchanged_from_wp1403=True,
        checked_inputs_sha256=checked)
    write_json(OUT/'result.json', identity)
    values = dict(WORK_PACKAGE='WP1405', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'], SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT, CONFIG_SHA256=identity['config_sha256'], EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'], EXPECTED_FILES=398, EXPECTED_DIRECTORIES=63,
        EXPECTED_ITEMS=461, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    environment = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+key: str(value) for key, value in values.items()})
    print('WP1405_HARDWARE_STAGE_READY payloads=398 runtime_acceptance=0 native_changes=0', flush=True)
    subprocess.run(['bash', str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')], env=environment, check=True)


if __name__ == '__main__':
    main()
