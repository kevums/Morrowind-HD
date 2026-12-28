#!/usr/bin/env python3
"""Package only the exact WP1362 payload whose menu boot passed in RPCS3."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import prepare_menu_map_hardware_wp1362 as hardware
import stage_physical_video_handoff_wp939 as common


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-root', type=Path, required=True)
    parser.add_argument('--runtime-result', type=Path, required=True)
    parser.add_argument('--name-entry-result', type=Path, required=True)
    args = parser.parse_args()
    root = hardware.ROOT
    stage_root = args.stage_root.resolve()
    identity = json.loads((stage_root / 'result.json').read_text(encoding='utf-8'))
    runtime = json.loads(args.runtime_result.read_text(encoding='utf-8-sig'))
    name_entry = json.loads(args.name_entry_result.read_text(encoding='utf-8-sig'))
    if not all(name_entry[k] for k in ('closed_and_audited', 'ordinary_entry_checks_passed',
            'name_entry_verified', 'no_internal_chargen_automation', 'pixel_fnv_verified')):
        raise ValueError('Combined ordinary name-entry regression has not passed')
    if name_entry['eboot_sha256'] != identity['eboot_sha256']:
        raise ValueError('Name-entry executable differs from the hardware candidate')
    if not runtime['passed'] or not all(runtime['checks'].values()):
        raise ValueError('Hardware image has not passed menu boot')
    if runtime['eboot_sha256'] != identity['eboot_sha256'] or runtime['hardware_payload_manifest_sha256'] != identity['payload_manifest_sha256']:
        raise ValueError('Tested hardware payload identity mismatch')
    if common.sha256_file(stage_root / 'PAYLOAD-SHA256SUMS') != identity['payload_manifest_sha256']:
        raise ValueError('Hardware manifest changed after runtime')
    stage = stage_root / 'stage'
    if list(stage.rglob('*.omwsave')):
        raise ValueError('Hardware update includes a save fixture')
    env = os.environ.copy()
    values = {
        'WORK_PACKAGE':'WP1362', 'LABEL':'wp1362-v2.40-menu-map-name-entry',
        'TESTED_ROOT':str(stage_root), 'MANIFEST_SHA256':identity['payload_manifest_sha256'],
        'SFO_SHA256':identity['sfo_sha256'], 'EBOOT_SHA256':identity['eboot_sha256'],
        'CONFIG_SHA256':identity['config_sha256'], 'EBOOT_BYTES':identity['eboot_bytes'],
        'CONFIG_BYTES':identity['config_bytes'], 'EXPECTED_FILES':identity['stage_files'],
        'EXPECTED_DIRECTORIES':identity['stage_directories'],
        'EXPECTED_ITEMS':identity['stage_files'] + identity['stage_directories'],
        'NATIVE_MENU_MODE':1, 'EXPECTED_CONFIG_LINE':'skip-menu=false',
        'RUNTIME_ROOT':'/dev_hdd0/game/OMWP00010/USRDIR',
        'VARIANT_SENTINEL':identity['passive_sentinel'],
        'FORBID_PATHS':':'.join('USRDIR/openmw/' + name for name in sorted(hardware.EXCLUDED)),
        'STAGE_TOOL':str(root / 'tools/prepare_menu_map_hardware_wp1362.py'),
        'PACKAGE_SCRIPT':str(Path(__file__).resolve()),
    }
    env.update({'OPENMW_PS3_PHYSICAL_' + key:str(value) for key,value in values.items()})
    subprocess.run(['bash', str(root / 'scripts/package-physical-video-handoff-wp939.sh')], env=env, check=True)


if __name__ == '__main__':
    main()
