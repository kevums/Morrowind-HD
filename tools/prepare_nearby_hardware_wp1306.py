#!/usr/bin/env python3
"""Prepare the current nearby renderer for an isolated, save-safe hardware boot."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from patch_menu_upgrade_isolation_wp1292 import executable_ranges, LEGACY_ROUTE_NAMES
import stage_physical_video_handoff_wp939 as common

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/diagnostics/wp1304-nearby-first-skip-rpcs3-v1'
BASE_MANIFEST = '48d770bfd24bfe550440c7c786eddadfc28f89227f2f6e0726407a0401a4636f'
PREFIX = '/dev_hdd0/game/OMWP00010/USRDIR/openmw/'
EXCLUDED = set(LEGACY_ROUTE_NAMES) | {
    'wp1204-frame-packed-hardware-request.enabled',
    'wp1205-1080p-side-by-side-request.enabled',
    'wp1298-nearby-render-census.enabled',
    'wp1194-current-land-water-visual.enabled',
}
PROFILE = 'OPENMWPS3-W1306'
LOGS = {
    'wp470_entry': 'w1306_entry',
    'wp530_startup_trace': 'w1306_startup_trace',
    'wp625_handoff_trace': 'w1306_handoff_trace',
    'wp944_engine_constructor_trace': 'w1306_engine_constructor_trace',
    'wp946_sdl_initialization_trace': 'w1306_sdl_initialization_trace',
    'wp665_combined_load': 'w1306_combined_load',
    'wp1143_installed_runtime_root': 'wp1306_installed_runtime_root',
    'wp475_rsx_sink': 'w1306_rsx_sink',
    'wp480_frame_lifecycle': 'w1306_frame_lifecycle',
    'wp495_pregame_handoff': 'w1306_pregame_handoff',
    'wp936_rsx_init_trace': 'w1306_rsx_init_trace',
    'wp938_video_transition_trace': 'w1306_video_transition_trace',
    'wp940_video_confirmation_trace': 'w1306_video_confirmation_trace',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def base_entries():
    manifest = BASE / 'PAYLOAD-SHA256SUMS'
    if common.sha256_file(manifest) != BASE_MANIFEST:
        raise ValueError('WP1304 payload manifest changed')
    entries = []
    for line in manifest.read_text(encoding='utf-8-sig').splitlines():
        digest, relative = line.split('  ./', 1)
        path = Path(relative)
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Unsafe payload path')
        entries.append((digest, path))
    return entries


def kept(path):
    return path.name not in EXCLUDED and path.suffix.lower() != '.omwsave'


def isolate(data, expected_sha, enabled_names, package_number=1306):
    if not 1000 <= package_number <= 9999:
        raise ValueError('Isolation number must preserve four-digit string widths')
    if sha(data) != expected_sha:
        raise ValueError('Linked source identity changed')
    original = data
    code = executable_ranges(data)
    records = []

    def replace(old, new, count):
        nonlocal data
        old, new = old.encode('ascii'), new.encode('ascii')
        if len(old) != len(new) or data.count(old + b'\0') != count or new in data:
            raise ValueError('Unexpected replacement shape: ' + old.decode('ascii'))
        offsets = [m.start() for m in re.finditer(re.escape(old + b'\0'), data)]
        for offset in offsets:
            if any(offset < end and offset + len(old) > start for start, end in code):
                raise ValueError('Replacement overlaps executable code')
        data = data.replace(old + b'\0', new + b'\0')
        records.append({'old': old.decode(), 'new': new.decode(), 'offsets': offsets})

    replace('OPENMWPS3-INPUT', f'OPENMWPS3-W{package_number}', 1)
    for old, new in LOGS.items():
        replace('/dev_hdd0/tmp/openmw_ps3_' + old + '.txt',
                '/dev_hdd0/tmp/openmw_ps3_' + new.replace('1306', str(package_number)) + '.txt', 2 if old.startswith('wp665_') else 1)
    replace(PREFIX + 'session-mode.txt', PREFIX + f'session-{package_number}.txt', 1)
    pattern = rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)'
    probes = sorted(set(re.findall(pattern, data)))
    if len(probes) != 147:
        raise ValueError('Compiled diagnostic probe inventory changed')
    for raw in probes:
        path = raw.decode('ascii')
        if path.rsplit('/', 1)[1] not in enabled_names:
            replace(path, path.removesuffix('enabled') + f'w{package_number}of', data.count(raw + b'\0'))
    for name in EXCLUDED:
        if (PREFIX + name).encode('ascii') in data:
            raise ValueError('Excluded legacy diagnostic remains reachable: ' + name)
    if len(data) != len(original) or any(data[a:b] != original[a:b] for a, b in code):
        raise AssertionError('ELF code or layout changed')
    return data, {'source_sha256': expected_sha, 'linked_sha256': sha(data),
                  'bytes': len(data), 'executable_sections_verified': len(code),
                  'code_bytes_changed': False, 'layout_changed': False,
                  'compiled_absolute_probe_count': len(probes),
                  'allowed_packaged_sentinels': sorted(enabled_names),
                  'replacements': records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    patch = sub.add_parser('isolate')
    patch.add_argument('--linked', type=Path, required=True)
    patch.add_argument('--expected-linked', required=True)
    patch.add_argument('--output', type=Path, required=True)
    stage_parser = sub.add_parser('stage')
    stage_parser.add_argument('--native-root', type=Path, required=True)
    stage_parser.add_argument('--expected-eboot', required=True)
    stage_parser.add_argument('--host-tools', type=Path, required=True)
    stage_parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    entries = base_entries()
    enabled = {p.name for _, p in entries if kept(p) and p.name.endswith('.enabled')}
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.command == 'isolate':
        data, report = isolate(args.linked.read_bytes(), args.expected_linked, enabled)
        args.output.mkdir(parents=True)
        (args.output / 'openmw-wp1306-hardware-linked.elf').write_bytes(data)
        report.update({'work_package': 'WP-1306-NEARBY-HARDWARE-BOOT',
                       'fresh_profile': PROFILE, 'physical_ps3_evidence': False})
        (args.output / 'boot-isolation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({k:v for k,v in report.items() if k != 'replacements'}))
        return

    eboot = args.native_root / 'EBOOT.BIN'
    if common.sha256_file(eboot) != args.expected_eboot:
        raise ValueError('Hardware EBOOT changed')
    boot = json.loads((args.native_root / 'boot-isolation.json').read_text(encoding='utf-8'))
    if common.sha256_file(args.native_root / 'openmw-wp1306-hardware-linked.elf') != boot['linked_sha256']:
        raise ValueError('Isolated linked image changed')
    for digest, relative in entries:
        if common.sha256_file(BASE / 'stage' / relative) != digest:
            raise ValueError('WP1304 payload changed: ' + str(relative))
    stage = args.output / 'stage'
    stage.mkdir(parents=True)
    for _, relative in entries:
        if kept(relative):
            dest = stage / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BASE / 'stage' / relative, dest)
    shutil.copy2(eboot, stage / 'USRDIR/EBOOT.BIN')
    config = stage / 'USRDIR/openmw/openmw.cfg'
    lines = config.read_text(encoding='utf-8').splitlines()
    lines = [line for line in lines if not re.match(r'^(load-savegame|start|script-run)=', line)]
    if 'skip-menu=false' not in lines or 'new-game=false' not in lines:
        raise ValueError('Ordinary interactive menu settings missing')
    config.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    sentinel = 'USRDIR/openmw/wp1306-nearby-hardware-menu.enabled'
    (stage / sentinel).write_text('WP1306 nearby renderer; interactive main-menu boot\n', encoding='ascii')
    subprocess.run([sys.executable, str(args.host_tools / 'sfo.py'), '--title',
                    'OpenMW PS3 WP1306 Nearby Hardware Test', '--appid', 'OMWP00010',
                    '-f', str(ROOT / 'config/param-openmw-wp1306-nearby-hardware.xml'),
                    str(stage / 'PARAM.SFO')], check=True)
    blocked = {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1306of'}
    for path in stage.rglob('*'):
        if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()) or path.suffix.lower() in blocked:
            raise ValueError('Owner data, save, link or disabled diagnostic in package stage')
    output_entries = common.manifest_for(stage)
    manifest = args.output / 'PAYLOAD-SHA256SUMS'
    manifest.write_text(''.join(f'{digest}  ./{path.as_posix()}\n' for digest, path in output_entries), encoding='utf-8')
    report = {'work_package':'WP-1306-NEARBY-HARDWARE', 'version':'02.36',
              'eboot_sha256':args.expected_eboot, 'linked_sha256':boot['linked_sha256'],
              'payload_manifest_sha256':common.sha256_file(manifest), 'stage_files':len(output_entries),
              'stage_directories':sum(p.is_dir() for p in stage.rglob('*')),
              'config_sha256':common.sha256_file(config),
              'settings_sha256':common.sha256_file(stage / 'USRDIR/config/openmw/settings.cfg'),
              'sfo_sha256':common.sha256_file(stage / 'PARAM.SFO'),
              'eboot_bytes':eboot.stat().st_size, 'config_bytes':config.stat().st_size,
              'fresh_profile':PROFILE, 'passive_sentinel':sentinel,
              'boot':'main_menu', 'automatic_world_entry':False, 'full_goty_configured':True,
              'nearby_far_plane':4096, 'distant_terrain':False, 'object_paging':False,
              'owner_content_included':False, 'save_fixture_included':False,
              'physical_ps3_evidence':False, 'production_baseline_promoted':False}
    (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
