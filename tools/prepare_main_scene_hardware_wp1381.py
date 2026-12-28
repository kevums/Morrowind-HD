#!/usr/bin/env python3
"""Stage the unchanged, audited WP1379 executable over the delivered menu payload."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from control_new_game_units_wp1375 import ROOT, digest
from prepare_nearby_hardware_wp1353 import EXCLUDED
from stage_physical_video_handoff_wp939 import manifest_for

BASE = ROOT/'artifacts/diagnostics/wp1375-new-game-hardware-v1'
BASE_MANIFEST = '86e1e14c0597239a1e7e3f6e333dd06cc02713993deac3f464c4f64bf8bd4479'
EBOOT = 'e303a73788b536ed98d2a15cf0f40403dfefcbac2ea6d5931edc407485f47623'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-tools', type=Path, required=True)
    args = parser.parse_args()
    out = ROOT/'artifacts/diagnostics/wp1381-main-scene-hardware-v1'
    isolated = ROOT/'artifacts/diagnostics/wp1379-main-scene-isolated-nativepack-v1'
    native = ROOT/'artifacts/diagnostics/wp1379-main-scene-nativepack-v1'
    audit_path = ROOT/'reports/renderer/wp1379-main-scene-native-audit-v1.json'
    assert not out.exists() and digest(BASE/'PAYLOAD-SHA256SUMS') == BASE_MANIFEST
    audit = json.loads(audit_path.read_bytes())
    boot = json.loads((isolated/'boot-isolation.json').read_bytes())
    identity = json.loads((native/'candidate-identity.json').read_bytes())
    isolation = json.loads((ROOT/'reports/input/wp1379-main-scene-isolation-recheck-v1.json').read_bytes())
    assert audit['work_package'] == identity['work_package'] == 'WP-1379'
    assert audit['verification_passed'] and audit['source_restored'] and isolation['isolation_exact'] and isolation['passed']
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == isolation['native_identity_sha256'] == digest(native/'candidate-identity.json')
    assert boot['native_audit_sha256'] == digest(audit_path)
    assert audit['rebuilt_game_objects'] == 3 and audit['retained_game_objects'] == 39 and len(identity['units']) == 42
    assert digest(isolated/'openmw-wp1379-runtime-linked.elf') == boot['linked_sha256'] == isolation['isolated_sha256']
    assert digest(isolated/'EBOOT.BIN') == EBOOT
    assert boot['fresh_profile'] == 'OPENMWPS3-W1379'
    old = json.loads((BASE/'result.json').read_bytes())
    stage = out/'stage'
    names = set()
    for line in (BASE/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ./', 1)
        path = Path(relative)
        assert not path.is_absolute() and '..' not in path.parts and relative not in names
        names.add(relative)
        assert digest(BASE/'stage'/path) == expected
        if relative == old['passive_sentinel']:
            continue
        destination = stage/path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE/'stage'/path, destination)
    assert len(names) == 398
    shutil.copyfile(isolated/'EBOOT.BIN', stage/'USRDIR/EBOOT.BIN')
    sentinel = 'USRDIR/openmw/wp1381-main-scene-clear.enabled'
    (stage/sentinel).write_bytes(b'WP1381 main-camera clear candidate; physical freezing remains unresolved\n')
    subprocess.run([sys.executable, str(args.host_tools/'sfo.py'), '--title', 'OpenMW PS3 WP1381 Main Scene Clear',
        '--appid', 'OMWP00010', '-f', str(ROOT/'config/param-openmw-wp1381-main-scene.xml'), str(stage/'PARAM.SFO')], check=True)
    assert digest(stage/'USRDIR/openmw/openmw.cfg') == old['config_sha256']
    assert digest(stage/'USRDIR/config/openmw/settings.cfg') == old['settings_sha256']
    config = (stage/'USRDIR/openmw/openmw.cfg').read_text()
    assert re.search(r'^skip-menu=false$', config, re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true', config, re.M)
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path, 'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave'}
        assert not re.fullmatch(r'\.w\d+of', path.suffix)
    for name in EXCLUDED:
        assert not (stage/'USRDIR/openmw'/name).exists()
    rows = manifest_for(stage)
    assert len(rows) == 398 and sum(p.is_dir() for p in stage.rglob('*')) == 63
    manifest = out/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{p.as_posix()}\n' for h, p in rows).encode())
    info = dict(old)
    info.update(work_package='WP-1381-MAIN-SCENE-HARDWARE', version='02.46',
        eboot_sha256=EBOOT, linked_sha256=boot['linked_sha256'], eboot_bytes=(isolated/'EBOOT.BIN').stat().st_size,
        payload_manifest_sha256=digest(manifest), source_manifest_sha256=BASE_MANIFEST,
        native_identity_sha256=audit['native_identity_sha256'], fresh_profile=boot['fresh_profile'],
        sfo_sha256=digest(stage/'PARAM.SFO'), passive_sentinel=sentinel,
        controlled_game_objects=42, rebuilt_game_objects=3, retained_game_objects=39,
        main_camera_clear_ownership=True, native_executable_unchanged_from_wp1379=True,
        diagnostic_only=True, runtime_tested=False, hardware_package_promoted=False,
        hardware_freeze_resolved=False, production_baseline_promoted=False)
    (out/'result.json').write_bytes((json.dumps(info, indent=2)+'\n').encode())
    print('WP1381_STAGE_PASS payloads=398 owner_content=0 configuration_preserved=1 executable_unchanged=1')


if __name__ == '__main__':
    main()
