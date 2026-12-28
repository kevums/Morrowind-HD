#!/usr/bin/env python3
"""Package the exact CLOSED New Game candidate with retained GPU diagnostics."""
import json
import os
from pathlib import Path
import subprocess

from prepare_nearby_hardware_wp1353 import EXCLUDED
from control_new_game_units_wp1375 import ROOT, digest

LABEL = 'wp1375-v2.45-new-game-gpu-diagnostic'


def main():
    stage_root = ROOT/'artifacts/diagnostics/wp1375-new-game-hardware-v1'
    identity = json.loads((stage_root/'result.json').read_bytes())
    assert identity['version'] == '02.45' and identity['diagnostic_only']
    assert not identity['hardware_freeze_resolved']
    assert digest(stage_root/'PAYLOAD-SHA256SUMS') == identity['payload_manifest_sha256']
    native = json.loads((ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json').read_bytes())
    isolation = json.loads((ROOT/'reports/input/wp1375-isolation-recheck-v1.json').read_bytes())
    assert native['verification_passed'] and isolation['passed'] and isolation['isolation_exact']
    assert native['native_identity_sha256'] == isolation['native_identity_sha256'] == identity['native_identity_sha256']
    review_path = ROOT/'reports/input/wp1375-new-game-review-v1.json'
    review = json.loads(review_path.read_bytes())
    visual = json.loads((ROOT/'reports/input/wp1375-new-game-visual-v1.json').read_bytes())
    assert visual['framebuffer_inspected'] and visual['starting_ship_visible']
    assert visual['review_sha256'] == digest(review_path)
    assert not visual['physical_ps3_evidence'] and not visual['hardware_freeze_resolved']
    assert all(review[k] for k in ('closed_and_audited','scoped_runtime_checks_passed',
        'ordinary_new_game_dispatch_complete','name_entry_verified','pixel_fnv_verified',
        'lossless_conversion_verified','first_flip_completed','durable_and_stdout_progress_match'))
    evidence = ROOT/'reports/runtime/wp1375-new-game-rpcs3-0001'
    assert review['eboot_sha256'] == identity['eboot_sha256']
    assert digest(evidence/'new-game-native.png') == review['png_sha256'] == visual['png_sha256']
    runtime = json.loads((evidence/'wp1375-new-game-result.json').read_bytes())
    assert runtime['passed'] and all(runtime['checks'].values())
    assert runtime['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    for path in (stage_root/'stage').rglob('*'):
        assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1375of'}
    values = {
        'WORK_PACKAGE':'WP1375','LABEL':LABEL,
        'TESTED_ROOT':str(stage_root),'MANIFEST_SHA256':identity['payload_manifest_sha256'],
        'SFO_SHA256':identity['sfo_sha256'],'EBOOT_SHA256':identity['eboot_sha256'],
        'CONFIG_SHA256':identity['config_sha256'],'EBOOT_BYTES':identity['eboot_bytes'],
        'CONFIG_BYTES':identity['config_bytes'],'EXPECTED_FILES':398,'EXPECTED_DIRECTORIES':63,
        'EXPECTED_ITEMS':461,'NATIVE_MENU_MODE':1,'EXPECTED_CONFIG_LINE':'skip-menu=false',
        'RUNTIME_ROOT':'/dev_hdd0/game/OMWP00010/USRDIR','VARIANT_SENTINEL':identity['passive_sentinel'],
        'FORBID_PATHS':':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        'STAGE_TOOL':str(ROOT/'tools/prepare_new_game_hardware_wp1375.py'),
        'PACKAGE_SCRIPT':str(Path(__file__).resolve()),
    }
    environment = dict(os.environ,PS3DEV='/home/kevums/.local/ps3dev-gcc13-da9c7f75',
        PS3_HOST_TOOLS='/home/kevums/.local/ps3dev-host-tools-e965e3d8')
    environment.update({'OPENMW_PS3_PHYSICAL_'+key:str(value) for key,value in values.items()})
    subprocess.run(['bash',str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')],env=environment,check=True)


if __name__ == '__main__': main()
