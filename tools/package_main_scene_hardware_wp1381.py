#!/usr/bin/env python3
"""Package the exact CLOSED New Game candidate with retained GPU diagnostics."""
import json
import os
from pathlib import Path
import subprocess

from prepare_nearby_hardware_wp1353 import EXCLUDED
from control_new_game_units_wp1375 import ROOT, digest

LABEL = 'wp1381-v2.46-main-scene-clear'


def main():
    stage_root = ROOT/'artifacts/diagnostics/wp1381-main-scene-hardware-v1'
    identity = json.loads((stage_root/'result.json').read_bytes())
    # All display observations used this unchanged executable; fixtures differed.
    profile_reviews = (
        ('reports/input/wp1379-main-scene-frame-packed-review-v1.json', 2),
        ('reports/input/wp1379-main-scene-mono-review-v1.json', 0),
        ('reports/input/wp1380-sequential-review-v1.json', 3),
        ('reports/input/wp1380-sbs-review-v1.json', 4),
    )
    profile_seals = {'reports/input/wp1379-main-scene-frame-packed-review-v1.json': '40b38f05f94bb81330be9a852a329e2adecd6da4759d5855b00e0de873454978', 'reports/input/wp1379-main-scene-mono-review-v1.json': 'dfe8173b3d50f965ea82e4eee5ec207258382b8baf2821db8003e366165f25e6', 'reports/input/wp1380-sequential-review-v1.json': 'c1482a09603029fd9db47a24aa9a7896eb7d0fd0f97a05defad5a2ae1ac50353', 'reports/input/wp1380-sbs-review-v1.json': 'e06a96fe8ea4947b0ce1070edd0fdea3459fbf3105ae6420e53bd47b0fcd3737'}
    for relative, profile in profile_reviews:
        assert digest(ROOT/relative) == profile_seals[relative]
        evidence_review = json.loads((ROOT/relative).read_bytes())
        assert evidence_review['closed_and_audited'] and evidence_review['original_runner_passed']
        assert evidence_review['eboot_sha256'] == identity['eboot_sha256']
        assert evidence_review['display_profile'] == profile and evidence_review['scoped_checks'] == 40
        assert not evidence_review['original_failed_checks']
    assert identity['version'] == '02.46' and identity['diagnostic_only']
    assert not identity['hardware_freeze_resolved']
    assert digest(stage_root/'PAYLOAD-SHA256SUMS') == identity['payload_manifest_sha256']
    native = json.loads((ROOT/'reports/renderer/wp1379-main-scene-native-audit-v1.json').read_bytes())
    isolation = json.loads((ROOT/'reports/input/wp1379-main-scene-isolation-recheck-v1.json').read_bytes())
    assert native['verification_passed'] and isolation['passed'] and isolation['isolation_exact']
    assert native['native_identity_sha256'] == isolation['native_identity_sha256'] == identity['native_identity_sha256']
    review_path = ROOT/'reports/input/wp1381-new-game-review-v1.json'
    review = json.loads(review_path.read_bytes())
    visual = json.loads((ROOT/'reports/input/wp1381-new-game-visual-v1.json').read_bytes())
    assert visual['framebuffer_inspected'] and visual['starting_ship_visible']
    assert visual['review_sha256'] == digest(review_path)
    assert not visual['physical_ps3_evidence'] and not visual['hardware_freeze_resolved']
    assert all(review[k] for k in ('closed_and_audited','scoped_runtime_checks_passed',
        'ordinary_new_game_dispatch_complete','name_entry_verified','pixel_fnv_verified',
        'lossless_conversion_verified','first_flip_completed','durable_and_stdout_progress_match'))
    evidence = ROOT/'reports/runtime/wp1381-new-game-rpcs3-0001'
    assert review['eboot_sha256'] == identity['eboot_sha256']
    assert digest(evidence/'new-game-native.png') == review['png_sha256'] == visual['png_sha256']
    runtime = json.loads((evidence/'wp1381-new-game-result.json').read_bytes())
    assert runtime['passed'] and all(runtime['checks'].values())
    assert runtime['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    for path in (stage_root/'stage').rglob('*'):
        assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1379of'}
    values = {
        'WORK_PACKAGE':'WP1381','LABEL':LABEL,
        'TESTED_ROOT':str(stage_root),'MANIFEST_SHA256':identity['payload_manifest_sha256'],
        'SFO_SHA256':identity['sfo_sha256'],'EBOOT_SHA256':identity['eboot_sha256'],
        'CONFIG_SHA256':identity['config_sha256'],'EBOOT_BYTES':identity['eboot_bytes'],
        'CONFIG_BYTES':identity['config_bytes'],'EXPECTED_FILES':398,'EXPECTED_DIRECTORIES':63,
        'EXPECTED_ITEMS':461,'NATIVE_MENU_MODE':1,'EXPECTED_CONFIG_LINE':'skip-menu=false',
        'RUNTIME_ROOT':'/dev_hdd0/game/OMWP00010/USRDIR','VARIANT_SENTINEL':identity['passive_sentinel'],
        'FORBID_PATHS':':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        'STAGE_TOOL':str(ROOT/'tools/prepare_main_scene_hardware_wp1381.py'),
        'PACKAGE_SCRIPT':str(Path(__file__).resolve()),
    }
    environment = dict(os.environ,PS3DEV='/home/kevums/.local/ps3dev-gcc13-da9c7f75',
        PS3_HOST_TOOLS='/home/kevums/.local/ps3dev-host-tools-e965e3d8')
    environment.update({'OPENMW_PS3_PHYSICAL_'+key:str(value) for key,value in values.items()})
    subprocess.run(['bash',str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')],env=environment,check=True)


if __name__ == '__main__': main()
