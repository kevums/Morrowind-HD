"""Stage the audited controller correction over the delivered menu-first payload."""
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

EBOOT = 'bcef0579241882a91bb57317664b1297e0e1bf082c1fdb74e691fedf744e378a'
BASE_MANIFEST = 'd787838752cff48830edc01e6ea1f495be35ed2411ed2ba18793ddb3268208ed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-tools',type=Path,required=True)
    args = parser.parse_args()
    base = ROOT/'artifacts/diagnostics/wp1381-main-scene-hardware-v1'
    out = ROOT/'artifacts/diagnostics/wp1385-controller-hardware-v1'
    isolated = ROOT/'artifacts/diagnostics/wp1383-controller-release-isolated-nativepack-v1'
    native = ROOT/'artifacts/diagnostics/wp1383-controller-release-nativepack-v1'
    audit_path = ROOT/'reports/renderer/wp1383-controller-release-native-audit-v1.json'
    assert not out.exists() and digest(base/'PAYLOAD-SHA256SUMS') == BASE_MANIFEST
    audit = json.loads(audit_path.read_bytes())
    boot = json.loads((isolated/'boot-isolation.json').read_bytes())
    identity = json.loads((native/'candidate-identity.json').read_bytes())
    isolation = json.loads((ROOT/'reports/input/wp1383-controller-release-isolation-v1.json').read_bytes())
    assert audit['work_package'] == identity['work_package'] == 'WP-1383'
    assert audit['verification_passed'] and audit['source_restored'] and isolation['isolation_exact'] and isolation['passed']
    assert audit['native_identity_sha256'] == boot['native_identity_sha256'] == isolation['native_identity_sha256'] == digest(native/'candidate-identity.json')
    assert boot['native_audit_sha256'] == digest(audit_path)
    assert audit['rebuilt_game_objects'] == 1 and audit['retained_game_objects'] == 42 and len(identity['units']) == 43
    assert digest(isolated/'openmw-wp1383-runtime-linked.elf') == boot['linked_sha256'] == isolation['isolated_sha256']
    assert digest(isolated/'EBOOT.BIN') == EBOOT and boot['fresh_profile'] == 'OPENMWPS3-W1383'
    comparison_path = ROOT/'reports/input/wp1384-controller-comparison-v1.json'
    assert digest(comparison_path) == 'e4d660d2b9363a71e669059ca972dc8471b28cee1ae6f14d663db3915af30061'
    comparison = json.loads(comparison_path.read_bytes())
    assert comparison['passed'] and comparison['candidate_post_menu_camera_stable']
    for name, sha in comparison['checked_files_sha256'].items():
        relative = Path(name.replace('\\','/'))
        assert not relative.is_absolute() and '..' not in relative.parts
        assert digest(ROOT/relative) == sha, name
    old = json.loads((base/'result.json').read_bytes())
    stage = out/'stage'
    names = set()
    for row in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected, relative = row.split('  ./',1)
        path = Path(relative)
        assert not path.is_absolute() and '..' not in path.parts and relative not in names
        names.add(relative)
        assert digest(base/'stage'/path) == expected
        if relative == old['passive_sentinel']:
            continue
        destination = stage/path
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(base/'stage'/path,destination)
    assert len(names) == 398
    shutil.copyfile(isolated/'EBOOT.BIN',stage/'USRDIR/EBOOT.BIN')
    sentinel = 'USRDIR/openmw/wp1385-controller-release.enabled'
    (stage/sentinel).write_bytes(b'WP1385 controller release correction; hardware freezes remain unconfirmed\n')
    subprocess.run([sys.executable,str(args.host_tools/'sfo.py'),'--title','OpenMW PS3 WP1385 Controller Release',
        '--appid','OMWP00010','-f',str(ROOT/'config/param-openmw-wp1385-controller.xml'),str(stage/'PARAM.SFO')],check=True)
    config = stage/'USRDIR/openmw/openmw.cfg'
    settings = stage/'USRDIR/config/openmw/settings.cfg'
    assert digest(config) == old['config_sha256'] and digest(settings) == old['settings_sha256']
    assert re.search(r'^skip-menu=false$',config.read_text(),re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true',config.read_text(),re.M)
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave'}
        assert not re.fullmatch(r'\.w\d+of',path.suffix)
    for name in EXCLUDED:
        assert not (stage/'USRDIR/openmw'/name).exists()
    rows = manifest_for(stage)
    assert len(rows) == 398 and sum(p.is_dir() for p in stage.rglob('*')) == 63
    manifest = out/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{p.as_posix()}\n' for h,p in rows).encode())
    info = dict(work_package='WP-1385-CONTROLLER-HARDWARE',version='02.47',stage_files=398,
        eboot_sha256=EBOOT,linked_sha256=boot['linked_sha256'],eboot_bytes=(isolated/'EBOOT.BIN').stat().st_size,
        payload_manifest_sha256=digest(manifest),source_manifest_sha256=BASE_MANIFEST,
        native_identity_sha256=audit['native_identity_sha256'],fresh_profile=boot['fresh_profile'],
        sfo_sha256=digest(stage/'PARAM.SFO'),passive_sentinel=sentinel,
        config_sha256=digest(config),config_bytes=config.stat().st_size,settings_sha256=digest(settings),
        controlled_game_objects=43,rebuilt_game_objects=1,retained_game_objects=42,
        controller_release_comparison_sha256=digest(comparison_path),
        native_executable_unchanged_from_wp1383=True,main_camera_clear_ownership=True,
        diagnostic_only=True,runtime_tested=False,hardware_package_promoted=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False)
    (out/'result.json').write_bytes((json.dumps(info,indent=2)+'\n').encode())
    print('WP1385_STAGE_PASS payloads=398 owner_content=0 configuration_preserved=1 executable_unchanged=1')


if __name__ == '__main__':
    main()
