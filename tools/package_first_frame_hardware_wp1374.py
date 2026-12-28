#!/usr/bin/env python3
"""Package the diagnostic image only after CLOSED mono, sequential and FP menu observations."""
import json
import os
from pathlib import Path
import subprocess

from prepare_nearby_hardware_wp1353 import EXCLUDED
from prepare_first_frame_progress_wp1374 import ROOT, digest


def main():
    stage_root=ROOT/'artifacts/diagnostics/wp1374-first-frame-hardware-v1'
    identity=json.loads((stage_root/'result.json').read_bytes())
    assert identity['version']=='02.44' and identity['diagnostic_only'] and not identity['hardware_freeze_resolved']
    assert digest(stage_root/'PAYLOAD-SHA256SUMS')==identity['payload_manifest_sha256']
    native=json.loads((ROOT/'reports/renderer/wp1374-first-frame-native-audit-v1.json').read_bytes())
    isolation=json.loads((ROOT/'reports/input/wp1374-isolation-recheck.json').read_bytes())
    assert native['verification_passed'] and isolation['passed'] and isolation['isolation_exact']
    assert native['native_identity_sha256']==isolation['native_identity_sha256']==identity['native_identity_sha256']
    visual=json.loads((ROOT/'reports/input/wp1374-menu-visual-v1.json').read_bytes())
    assert visual['framebuffers_inspected'] and visual['mono_menu_accepted'] and visual['frame_packed_menu_accepted'] and visual['sequential_menu_accepted']
    assert not visual['physical_ps3_evidence'] and not visual['hardware_freeze_resolved']
    for mode,profile in (('mono',0),('sequential',3),('frame-packed',2)):
        review_path=ROOT/f'reports/input/wp1374-{mode}-menu-review-v1.json'
        review=json.loads(review_path.read_bytes())
        assert digest(review_path)==visual['reviews'][mode]['review_sha256']
        assert all(review[k] for k in ('closed_and_audited','scoped_log_checks_passed','pixel_fnv_verified',
            'lossless_conversion_verified','first_presentation_checkpoints_verified','gpu_progress_verified','first_flip_completed'))
        assert review['display_profile']==profile and review['eboot_sha256']==identity['eboot_sha256']
        png=ROOT/f'reports/runtime/wp1374-{mode}-menu-rpcs3-0001/native-menu.png'
        assert digest(png)==review['png_sha256']==visual['reviews'][mode]['png_sha256']
        runtime=json.loads((ROOT/f'reports/runtime/wp1374-{mode}-menu-rpcs3-0001/wp1374-first-frame-menu-result.json').read_bytes())
        assert runtime['passed'] and all(runtime['checks'].values())
        assert runtime['hardware_payload_manifest_sha256']==identity['payload_manifest_sha256']
    stage=stage_root/'stage'
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1374of'}
    values={
        'WORK_PACKAGE':'WP1374','LABEL':'wp1374-v2.44-first-frame-gpu-diagnostic',
        'TESTED_ROOT':str(stage_root),'MANIFEST_SHA256':identity['payload_manifest_sha256'],
        'SFO_SHA256':identity['sfo_sha256'],'EBOOT_SHA256':identity['eboot_sha256'],
        'CONFIG_SHA256':identity['config_sha256'],'EBOOT_BYTES':identity['eboot_bytes'],
        'CONFIG_BYTES':identity['config_bytes'],'EXPECTED_FILES':398,'EXPECTED_DIRECTORIES':63,
        'EXPECTED_ITEMS':461,'NATIVE_MENU_MODE':1,'EXPECTED_CONFIG_LINE':'skip-menu=false',
        'RUNTIME_ROOT':'/dev_hdd0/game/OMWP00010/USRDIR','VARIANT_SENTINEL':identity['passive_sentinel'],
        'FORBID_PATHS':':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        'STAGE_TOOL':str(ROOT/'tools/prepare_first_frame_hardware_wp1374.py'),
        'PACKAGE_SCRIPT':str(Path(__file__).resolve()),
    }
    environment=dict(os.environ,PS3DEV='/home/kevums/.local/ps3dev-gcc13-da9c7f75',
        PS3_HOST_TOOLS='/home/kevums/.local/ps3dev-host-tools-e965e3d8')
    environment.update({'OPENMW_PS3_PHYSICAL_'+key:str(value) for key,value in values.items()})
    subprocess.run(['bash',str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')],env=environment,check=True)


if __name__=='__main__': main()
