"""Package the exact closed WP1422 executable over the retained WP1421 payload."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from package_intro_hardware_wp1418 import digest, entries, check_payload, HOST, SDK, INTRO, INTRO_SHA, INTRO_REL
from prepare_nearby_hardware_wp1353 import EXCLUDED

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'wp1423-v2.55-save-preview'
BASE = ROOT/'artifacts/diagnostics/wp1421-map-lighting-hardware-v1'
OUT = ROOT/'artifacts/diagnostics/wp1423-save-preview-hardware-v1'
ISOLATED = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v2'
EBOOT = 'a989beca111ea1c08f17256954cf60fe6eb74bac765a1340c249b902a5e19562'
BASE_MANIFEST = 'bca2f14afa56d286cc60fb00df0654ee764e615b76d83815a964c0de67400704'
NATIVE_SHA = '28d9094ad395ed3279220377922ef98a6e9923bc420c24e9ba0434d48e0274aa'
AUDIT_SHA = '8c862f4d44faa818feedda01607115b2ffc4722fc136e362c14ba46002290d7d'
SENTINEL = 'USRDIR/openmw/wp1423-save-preview.enabled'


def local(path):
    path = str(path).replace('\\', '/')
    if path.startswith('//wsl.localhost/Ubuntu-24.04/'):
        path = path[len('//wsl.localhost/Ubuntu-24.04'):]
    if len(path) > 2 and path[1:3] == ':/': path = '/mnt/'+path[0].lower()+path[2:]
    return Path(path)


def main():
    assert not OUT.exists() and not (ROOT/'artifacts/updates'/LABEL).exists()
    checked = {}

    def check(path, expected=None):
        path = local(path).resolve(strict=True)
        h = checked.get(str(path)) or digest(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    def load(path, expected=None): return json.loads(check(path, expected).read_bytes())
    seal_path = ROOT/'reports/input/wp1422-completion-v1.json'
    seal = load(seal_path)
    assert all(seal[key] for key in ('host_sanitizers_and_boundaries_passed', 'native_control_elf_reproduced_exactly',
        'closed_scoped_runtime_checks_passed', 'thumbnail_visually_verified', 'ordinary_load_and_return_observed',
        'all_owned_sessions_closed'))
    assert seal['closed_scoped_runtime_checks_passed'] == 56
    assert not seal['physical_ps3_tested'] and not seal['hardware_freeze_resolved']
    for path, h in seal['checked_files_sha256'].items(): check(path, h)
    audit_path = ROOT/'reports/renderer/wp1422-save-preview-budget-link-audit-v2.json'
    audit = load(audit_path, AUDIT_SHA)
    native = load(ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-nativepack-v2/candidate-identity.json', NATIVE_SHA)
    boot = load(ISOLATED/'boot-isolation.json')
    assert audit['verification_passed'] and audit['source_restored']
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == NATIVE_SHA
    assert boot['native_audit_sha256'] == AUDIT_SHA and boot['fresh_profile'] == 'OPENMWPS3-W1422'
    assert boot['code_sections_unchanged'] == 5 and boot['imports_passed']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 51)
    check(ISOLATED/'EBOOT.BIN', EBOOT)
    check(ISOLATED/'openmw-wp1422-runtime-linked.elf', boot['linked_sha256'])
    runtime = load(ROOT/'reports/renderer/wp1422-save-preview-review-v2.json')
    assert runtime['scoped_passed'] and not runtime['failed_checks'] and runtime['frame_fnv_verified'] and runtime['lossless_conversion_verified']
    assert runtime['eboot_sha256'] == EBOOT and runtime['checks_passed'] == runtime['checks_total'] == 56
    previous = load(ROOT/'reports/input/wp1421-hardware-package.json')
    assert previous['raw_package_verified'] and previous['finalized_header_verified']
    assert previous['payload_manifest_sha256'] == BASE_MANIFEST
    check(BASE/'PAYLOAD-SHA256SUMS', BASE_MANIFEST)
    original = entries(BASE); old = load(BASE/'result.json')
    assert len(original) == 399 and original['USRDIR/EBOOT.BIN'] == previous['eboot_sha256']
    check(INTRO, INTRO_SHA)
    stage = OUT/'stage'
    for name, h in original.items():
        check(BASE/'stage'/name, h)
        if name in ('USRDIR/EBOOT.BIN', 'PARAM.SFO', old['passive_sentinel']): continue
        destination = stage/name; destination.parent.mkdir(parents=True, exist_ok=True)
        os.link(BASE/'stage'/name, destination)
    os.link(ISOLATED/'EBOOT.BIN', stage/'USRDIR/EBOOT.BIN')
    (stage/SENTINEL).write_bytes(b'WP1423 private save-preview update; physical validation pending\n')
    config_xml = check(ROOT/'config/param-openmw-wp1423-save-preview.xml')
    check(HOST/'sfo.py'); check(HOST/'pkg.py')
    subprocess.run([sys.executable, str(HOST/'sfo.py'), '--title', 'OpenMW PS3 WP1423 Save Preview',
        '--appid', 'OMWP00010', '-f', str(config_xml), str(stage/'PARAM.SFO')], check=True)
    config = stage/'USRDIR/openmw/openmw.cfg'; text = config.read_text()
    assert re.search(r'^skip-menu=false$', text, re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true', text, re.M)
    assert 'fallback=Movies_New_Game,mw_intro.bik' in text
    assert 'data="/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/media"' in text
    assert (stage/'USRDIR/config/openmw/openmw.cfg').read_text().strip() == ''
    check_payload(stage)
    rows = [(digest(p), p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
    assert len(rows) == 399 and sum(p.is_dir() for p in stage.rglob('*')) == 68
    mf = OUT/'PAYLOAD-SHA256SUMS'; mf.write_bytes(''.join(h+'  ./'+name+'\n' for h, name in rows).encode())
    current = {name: h for h, name in rows}
    assert sorted(name for name in original.keys() & current.keys() if original[name] != current[name]) == ['PARAM.SFO', 'USRDIR/EBOOT.BIN']
    assert set(original)-set(current) == {old['passive_sentinel']} and set(current)-set(original) == {SENTINEL}
    package_script = check(ROOT/'scripts/package-physical-video-handoff-wp939.sh')
    check(ROOT/'tools/package_intro_hardware_wp1418.py'); check(__file__)
    identity = dict(work_package='WP-1423-HARDWARE', version='02.55', title_id='OMWP00010',
        eboot_sha256=EBOOT, eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'], native_identity_sha256=NATIVE_SHA, native_audit_sha256=AUDIT_SHA,
        runtime_seal_sha256=digest(seal_path), fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(mf), source_manifest_sha256=BASE_MANIFEST,
        stage_files=399, stage_directories=68, sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=SENTINEL,
        config_sha256=digest(config), config_bytes=config.stat().st_size,
        settings_sha256=digest(stage/'USRDIR/config/openmw/settings.cfg'),
        controlled_game_objects=52, rebuilt_game_objects=1, retained_game_objects=51,
        native_build_baseline='WP1420', delivery_baseline='WP1421', unchanged_delivery_payloads=396,
        exact_closed_wp1422_executable=True, thumbnail_display_verified=True, map_lighting_code_retained=True, current_map_lighting_retested=False,
        prior_new_game_and_intro_code_retained=True, current_binary_new_game_retested=False,
        owner_content_included=True, private_owner_intro_only=True, owner_intro_path=INTRO_REL,
        owner_intro_sha256=INTRO_SHA, owner_intro_bytes=(stage/INTRO_REL).stat().st_size,
        save_fixture_included=False, physical_ps3_tested=False, hardware_freeze_resolved=False,
        current_stereo_retested=False, hardware_fps_verified=False, production_baseline_promoted=False,
        checked_inputs_sha256=checked)
    (OUT/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode())
    values = dict(WORK_PACKAGE='WP1423', LABEL=LABEL, TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'], SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT, CONFIG_SHA256=identity['config_sha256'], EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'], EXPECTED_FILES=399, EXPECTED_DIRECTORIES=68,
        EXPECTED_ITEMS=467, NATIVE_MENU_MODE=1, EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR', VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(), PACKAGE_SCRIPT=Path(__file__).resolve())
    environment = dict(os.environ, PS3DEV=str(SDK), PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+k: str(v) for k, v in values.items()})
    print('WP1423_HARDWARE_STAGE_READY files=399 retained=396 native_rebuild=0', flush=True)
    subprocess.run(['bash', str(package_script)], env=environment, check=True)
    assert entries(BASE) == original
    for path, h in checked.items(): assert digest(path) == h, path
    print('WP1423_PACKAGE_PASS inputs_unchanged=1', flush=True)


if __name__ == '__main__':
    main()
