#!/usr/bin/env python3
"""Package the accepted WP1342 executable with a fresh, isolated hardware menu."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import prepare_controller_hardware_wp1312 as prior
from patch_menu_upgrade_isolation_wp1292 import executable_ranges
import stage_physical_video_handoff_wp939 as common

ROOT = prior.ROOT
BASE = ROOT / 'artifacts/diagnostics/wp1312-controller-hardware-menu-save-safe'
BASE_MANIFEST = '28124a0b6bcdac7c1ab899ca493b5c0c3a06fe3660dbe9712aec0a7e60ba6cfa'
NATIVE = ROOT / 'artifacts/diagnostics/wp1342-rgba-copy-nativepack-v1'
NATIVE_IDENTITY = '25354b49e87fc550e476732d83a886967d6f82d5634f74bd647edede5a63fb84'
LINKED_SHA = '709775dc9551891709bc359a2f4cd018a257fc57e9aab16ce556d23ad2d1696a'
EXCLUDED = prior.EXCLUDED | {'wp1312-controller-reconnect.enabled',
                            'wp1324-later-scene-capture.enabled',
                            'wp1211-world-phase-timing.enabled'}
PREFIX = prior.previous.PREFIX


def write_json(path, value):
    path.write_bytes((json.dumps(value, indent=2) + '\n').encode())


def verified_entries():
    if common.sha256_file(BASE / 'PAYLOAD-SHA256SUMS') != BASE_MANIFEST:
        raise ValueError('Tested WP1312 manifest changed')
    entries = []
    for row in (BASE / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected, relative = row.split('  ./', 1)
        path = Path(relative)
        if path.is_absolute() or '..' in path.parts or common.sha256_file(BASE / 'stage' / path) != expected:
            raise ValueError('Invalid or changed WP1312 payload: ' + relative)
        if path.name not in EXCLUDED:
            entries.append(path)
    return entries


def isolate(data, enabled_names):
    if hashlib.sha256(data).hexdigest() != LINKED_SHA:
        raise ValueError('Accepted WP1342 linked identity changed')
    original = data
    code = executable_ranges(data)
    records = []

    def replace(old, new, count):
        nonlocal data
        old, new = old.encode('ascii'), new.encode('ascii')
        if len(old) != len(new) or data.count(old + b'\0') != count or new in data:
            raise ValueError('Unexpected replacement shape: ' + old.decode())
        offsets = [m.start() for m in re.finditer(re.escape(old + b'\0'), data)]
        for offset in offsets:
            if any(offset < end and offset + len(old) > start for start, end in code):
                raise ValueError('Replacement overlaps executable code')
        data = data.replace(old + b'\0', new + b'\0')
        records.append(dict(old=old.decode(), new=new.decode(), offsets=offsets))

    replace('OPENMWPS3-INPUT', 'OPENMWPS3-W1343', 1)
    for old, new in prior.previous.LOGS.items():
        replace('/dev_hdd0/tmp/openmw_ps3_' + old + '.txt',
                '/dev_hdd0/tmp/openmw_ps3_' + new.replace('1306', '1343') + '.txt',
                2 if old.startswith('wp665_') else 1)
    replace(PREFIX + 'session-mode.txt', PREFIX + 'session-1343.txt', 1)
    pattern = rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)'
    probes = sorted(set(re.findall(pattern, data)))
    # WP1324's later-scene readback is the sole addition to WP1312's inventory.
    if len(probes) != 148:
        raise ValueError('Compiled diagnostic probe inventory changed')
    for raw in probes:
        path = raw.decode()
        if path.rsplit('/', 1)[1] not in enabled_names:
            replace(path, path.removesuffix('enabled') + 'w1343of', data.count(raw + b'\0'))
    for name in EXCLUDED:
        if (PREFIX + name).encode() + b'\0' in data:
            raise ValueError('Excluded diagnostic remains reachable: ' + name)
    if len(data) != len(original) or any(data[a:b] != original[a:b] for a, b in code):
        raise AssertionError('ELF code or layout changed')
    return data, dict(work_package='WP-1343-HARDWARE-ISOLATION', source_sha256=LINKED_SHA,
        linked_sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
        executable_sections_verified=len(code), code_bytes_changed=False, layout_changed=False,
        compiled_absolute_probe_count=len(probes), allowed_packaged_sentinels=sorted(enabled_names),
        replacements=records, fresh_profile='OPENMWPS3-W1343',
        native_identity_sha256=NATIVE_IDENTITY, production_baseline='WP-1342',
        controlled_game_objects=33, physical_ps3_evidence=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    patch = sub.add_parser('isolate')
    patch.add_argument('--linked', type=Path, required=True)
    stage = sub.add_parser('stage')
    stage.add_argument('--native-root', type=Path, required=True)
    stage.add_argument('--expected-eboot', required=True)
    stage.add_argument('--host-tools', type=Path, required=True)
    for command in (patch, stage):
        command.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Output must be new')
    if common.sha256_file(NATIVE / 'candidate-identity.json') != NATIVE_IDENTITY:
        raise ValueError('WP1342 provenance changed')
    entries = verified_entries()
    if args.action == 'isolate':
        enabled = {p.name for p in entries if p.name.endswith('.enabled')}
        data, report = isolate(args.linked.read_bytes(), enabled)
        args.output.mkdir(parents=True)
        (args.output / 'openmw-wp1343-hardware-linked.elf').write_bytes(data)
        write_json(args.output / 'boot-isolation.json', report)
        print(json.dumps({k: v for k, v in report.items() if k != 'replacements'}))
        return
    eboot = args.native_root / 'EBOOT.BIN'
    boot = json.loads((args.native_root / 'boot-isolation.json').read_bytes())
    if common.sha256_file(eboot) != args.expected_eboot or common.sha256_file(
            args.native_root / 'openmw-wp1343-hardware-linked.elf') != boot['linked_sha256']:
        raise ValueError('Isolated native image changed')
    output = args.output / 'stage'
    output.mkdir(parents=True)
    for relative in entries:
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(BASE / 'stage' / relative, destination)
    shutil.copy2(eboot, output / 'USRDIR/EBOOT.BIN')
    sentinel = 'USRDIR/openmw/wp1343-nearby-hardware-menu.enabled'
    (output / sentinel).write_bytes(b'WP1343 carries WP1342 nearby rendering; interactive main-menu boot\n')
    subprocess.run([sys.executable, str(args.host_tools / 'sfo.py'), '--title',
        'OpenMW PS3 WP1343 Nearby Hardware Test', '--appid', 'OMWP00010', '-f',
        str(ROOT / 'config/param-openmw-wp1343-nearby-hardware.xml'), str(output / 'PARAM.SFO')], check=True)
    config = output / 'USRDIR/openmw/openmw.cfg'
    text = config.read_text()
    if not re.search(r'^skip-menu=false$', text, re.M) or not re.search(r'^new-game=false$', text, re.M) or re.search(r'^(load-savegame|script-run|start)=', text, re.M):
        raise ValueError('Menu-first config contract failed')
    blocked = {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1343of'}
    for path in output.rglob('*'):
        if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()) or path.suffix.lower() in blocked:
            raise ValueError('Owner content, save or disabled diagnostic in package')
    manifest = args.output / 'PAYLOAD-SHA256SUMS'
    rows = common.manifest_for(output)
    manifest.write_bytes(''.join(f'{h}  ./{p.as_posix()}\n' for h, p in rows).encode())
    identity = json.loads((BASE / 'result.json').read_bytes())
    identity.update(work_package='WP-1343-NEARBY-HARDWARE', version='02.38',
        eboot_sha256=args.expected_eboot, linked_sha256=boot['linked_sha256'],
        eboot_bytes=eboot.stat().st_size, payload_manifest_sha256=common.sha256_file(manifest),
        stage_files=len(rows), stage_directories=sum(p.is_dir() for p in output.rglob('*')),
        sfo_sha256=common.sha256_file(output / 'PARAM.SFO'), fresh_profile='OPENMWPS3-W1343',
        passive_sentinel=sentinel, source_manifest_sha256=BASE_MANIFEST,
        config_sha256=common.sha256_file(config), config_bytes=config.stat().st_size,
        production_baseline='WP-1342', native_identity_sha256=NATIVE_IDENTITY,
        global_map_rgba_copy=True, controlled_game_objects=33,
        physical_timeout_recovery_verified=False, hardware_fps_verified=False)
    write_json(args.output / 'result.json', identity)
    print(json.dumps(identity))


if __name__ == '__main__':
    main()
