#!/usr/bin/env python3
"""Carry the tested menu-first package forward with the reconnect executable."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

import prepare_nearby_hardware_wp1306 as previous
import stage_physical_video_handoff_wp939 as common

ROOT = previous.ROOT
BASE = ROOT / 'artifacts/diagnostics/wp1306-nearby-hardware-menu-save-safe'
BASE_MANIFEST = '5c4d443aeb76a5e20060a5d3799797774357ad8c709aca19b40245606eca560a'
EXCLUDED = previous.EXCLUDED | {
    'wp1306-nearby-hardware-menu.enabled',
    'wp1134-terrain-blend-third-exact.enabled',
    'wp1134-terrain-blend-third-write-normals.enabled',
}


def verified_entries():
    manifest = BASE / 'PAYLOAD-SHA256SUMS'
    if common.sha256_file(manifest) != BASE_MANIFEST:
        raise ValueError('Tested WP1306 hardware manifest changed')
    entries = []
    for row in manifest.read_text(encoding='utf-8').splitlines():
        sha, relative = row.split('  ./', 1)
        path = Path(relative)
        if path.is_absolute() or '..' in path.parts or common.sha256_file(BASE / 'stage' / path) != sha:
            raise ValueError('Invalid or changed WP1306 payload')
        if path.name not in EXCLUDED:
            entries.append(path)
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    isolate = sub.add_parser('isolate')
    isolate.add_argument('--linked', type=Path, required=True)
    isolate.add_argument('--expected-linked', required=True)
    stage = sub.add_parser('stage')
    stage.add_argument('--native-root', type=Path, required=True)
    stage.add_argument('--expected-eboot', required=True)
    stage.add_argument('--host-tools', type=Path, required=True)
    for command in [isolate, stage]:
        command.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Output must be new')
    entries = verified_entries()
    if args.action == 'isolate':
        enabled = {p.name for p in entries if p.name.endswith('.enabled')}
        data, report = previous.isolate(args.linked.read_bytes(), args.expected_linked, enabled, package_number=1312)
        for name in EXCLUDED:
            if (previous.PREFIX + name).encode() + b'\0' in data:
                raise ValueError('Excluded diagnostic remains reachable: ' + name)
        args.output.mkdir(parents=True)
        (args.output / 'openmw-wp1312-hardware-linked.elf').write_bytes(data)
        (args.output / 'boot-isolation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({k: v for k, v in report.items() if k != 'replacements'}))
        return
    eboot = args.native_root / 'EBOOT.BIN'
    boot = json.loads((args.native_root / 'boot-isolation.json').read_text(encoding='utf-8'))
    if common.sha256_file(eboot) != args.expected_eboot or common.sha256_file(
            args.native_root / 'openmw-wp1312-hardware-linked.elf') != boot['linked_sha256']:
        raise ValueError('Candidate native image changed')
    output = args.output / 'stage'
    output.mkdir(parents=True)
    for relative in entries:
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(BASE / 'stage' / relative, destination)
    shutil.copy2(eboot, output / 'USRDIR/EBOOT.BIN')
    sentinel = 'USRDIR/openmw/wp1312-controller-reconnect.enabled'
    (output / sentinel).write_text('WP1312 controller connection lifetime; main-menu boot\n', encoding='ascii')
    subprocess.run([sys.executable, str(args.host_tools / 'sfo.py'), '--title',
                    'OpenMW PS3 WP1312 Controller Reconnect', '--appid', 'OMWP00010',
                    '-f', str(ROOT / 'config/param-openmw-wp1312-controller-reconnect.xml'),
                    str(output / 'PARAM.SFO')], check=True)
    blocked = {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1312of'}
    for path in output.rglob('*'):
        if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()) or path.suffix.lower() in blocked:
            raise ValueError('Owner content, save or disabled diagnostic in package')
    manifest = args.output / 'PAYLOAD-SHA256SUMS'
    rows = common.manifest_for(output)
    manifest.write_text(''.join(f'{sha}  ./{path.as_posix()}\n' for sha, path in rows), encoding='utf-8')
    identity = json.loads((BASE / 'result.json').read_text(encoding='utf-8'))
    identity.update(work_package='WP-1312-CONTROLLER-HARDWARE', version='02.37',
                    eboot_sha256=args.expected_eboot, linked_sha256=boot['linked_sha256'],
                    eboot_bytes=eboot.stat().st_size, payload_manifest_sha256=common.sha256_file(manifest),
                    stage_files=len(rows), stage_directories=sum(p.is_dir() for p in output.rglob('*')),
                    sfo_sha256=common.sha256_file(output / 'PARAM.SFO'), fresh_profile='OPENMWPS3-W1312',
                    passive_sentinel=sentinel, source_manifest_sha256=BASE_MANIFEST,
                    legacy_third_layer_selection_retained=False, controller_unique_connection_ids=True,
                    physical_timeout_recovery_verified=False)
    (args.output / 'result.json').write_text(json.dumps(identity, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(identity))


if __name__ == '__main__':
    main()
