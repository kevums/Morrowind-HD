#!/usr/bin/env python3
"""Package the exact hardware image exercised by ordinary New Game input."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import prepare_movement_hardware_wp1366 as hardware
from stage_physical_video_handoff_wp939 import sha256_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-root', type=Path, required=True)
    args = parser.parse_args()
    root = hardware.ROOT
    stage_root = args.stage_root.resolve(strict=True)
    identity = json.loads((stage_root / 'result.json').read_bytes())
    assert identity['version'] == '02.41' and identity['controlled_game_objects'] == 38
    assert sha256_file(stage_root / 'PAYLOAD-SHA256SUMS') == identity['payload_manifest_sha256']
    for kind in ('prompts', 'movement'):
        # The early movement probe preceded the scripted tutorial; retain its failure.
        version = 2 if kind == 'movement' else 1
        review = json.loads((root / f'reports/input/wp1366-new-game-{kind}-review-v{version}.json').read_bytes())
        visual = json.loads((root / f'reports/input/wp1366-new-game-{kind}-visual-v{version}.json').read_bytes())
        assert all(review[k] for k in ('closed_and_audited', 'ordinary_entry_checks_passed',
            'name_entry_verified', 'no_internal_chargen_automation', 'pixel_fnv_verified'))
        assert review['eboot_sha256'] == visual['eboot_sha256'] == identity['eboot_sha256']
        assert visual['framebuffer_inspected'] and visual['scene_visibility_accepted']
        if kind == 'movement':
            assert review['movement_input_requested'] and visual['movement_visually_verified']
        runtime = json.loads((root / f'reports/runtime/wp1366-new-game-{kind}-rpcs3-{version:04d}/wp1366-new-game-visible-result.json').read_bytes())
        assert runtime['passed'] and all(runtime['checks'].values())
        assert runtime['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
        assert runtime['eboot_sha256'] == identity['eboot_sha256']
    native = json.loads((root / 'reports/input/wp1366-native-audit-v1.json').read_bytes())
    isolation = json.loads((root / 'reports/input/wp1366-isolation-recheck.json').read_bytes())
    assert native['verification_passed'] and isolation['passed']
    assert native['native_identity_sha256'] == isolation['native_identity_sha256'] == identity['native_identity_sha256']
    assert isolation['isolated_sha256'] == identity['linked_sha256']
    stage = stage_root / 'stage'
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path, 'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1366of'}
    values = {
        'WORK_PACKAGE': 'WP1366', 'LABEL': 'wp1366-v2.41-maps-new-game',
        'TESTED_ROOT': str(stage_root), 'MANIFEST_SHA256': identity['payload_manifest_sha256'],
        'SFO_SHA256': identity['sfo_sha256'], 'EBOOT_SHA256': identity['eboot_sha256'],
        'CONFIG_SHA256': identity['config_sha256'], 'EBOOT_BYTES': identity['eboot_bytes'],
        'CONFIG_BYTES': identity['config_bytes'], 'EXPECTED_FILES': identity['stage_files'],
        'EXPECTED_DIRECTORIES': identity['stage_directories'],
        'EXPECTED_ITEMS': identity['stage_files'] + identity['stage_directories'],
        'NATIVE_MENU_MODE': 1, 'EXPECTED_CONFIG_LINE': 'skip-menu=false',
        'RUNTIME_ROOT': '/dev_hdd0/game/OMWP00010/USRDIR',
        'VARIANT_SENTINEL': identity['passive_sentinel'],
        'FORBID_PATHS': ':'.join('USRDIR/openmw/' + name for name in sorted(hardware.EXCLUDED)),
        'STAGE_TOOL': str(root / 'tools/prepare_movement_hardware_wp1366.py'),
        'PACKAGE_SCRIPT': str(Path(__file__).resolve()),
    }
    env = os.environ.copy()
    env.update({'OPENMW_PS3_PHYSICAL_' + key: str(value) for key, value in values.items()})
    subprocess.run(['bash', str(root / 'scripts/package-physical-video-handoff-wp939.sh')], env=env, check=True)


if __name__ == '__main__':
    main()
