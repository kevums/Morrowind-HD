#!/usr/bin/env python3
"""Reproduce a completed WP1316 raw ELF without changing build inputs."""
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from verify_restoration_manifest_wp1316 import digest


ORIGINAL_SDL = Path('/home/kevums/.cache/openmw-ps3/wp1054-sdl2-canonical-name-v2/prefix-ppu/lib/libSDL2.a')
CANDIDATE_SDL_SHA = '7f5b0d1b9a72ff75d7f7c61b03c49390c7d0f0f1170863c81089d8cf1016a6a4'


def check_restoration(report):
    entries = report['files']
    if report.get('work_package') != 'WP-1316' or report.get('passed') is not True or report.get('verified_input_count') != 39 \
            or len(entries) != 39 or len({row['path'] for row in entries}) != 39:
        raise RuntimeError('Expected a successful completed 39-input restoration audit')
    current = {row['path']: digest(Path(row['path'])) for row in entries}
    if any(current[row['path']] != row['expected_sha256'] for row in entries):
        raise RuntimeError('Restored input identity changed; do not run during a build')
    return current


def link_rule(build):
    raw = subprocess.check_output(['ninja', '-C', str(build), '-t', 'commands', 'openmw'], text=True).splitlines()[-1]
    command = shlex.split(raw)
    if command[:2] != [':', '&&'] or command[-2:] != ['&&', ':']:
        raise RuntimeError('Unrecognized link rule wrapper')
    command = command[2:-2]
    if any(token in {'&&', '||', ';', '|', '>', '<'} for token in command) \
            or Path(command[0]).name != 'ppu-g++' or command.count('-o') != 1 \
            or command[command.index('-o') + 1] != 'openmw':
        raise RuntimeError('Unrecognized PPU link command')
    return raw, command


def archive_members(path):
    """Read ordered GNU ar payload identities, excluding index/name tables."""
    data = path.read_bytes()
    if data[:8] != b'!<arch>\n':
        raise RuntimeError('Expected a normal GNU archive')
    offset, names, members = 8, b'', []
    while offset < len(data):
        header = data[offset:offset + 60]
        if len(header) != 60 or header[58:60] != b'`\n':
            raise RuntimeError('Invalid archive member header')
        size = int(header[48:58])
        body = data[offset + 60:offset + 60 + size]
        if size < 0 or len(body) != size:
            raise RuntimeError('Truncated archive member')
        name = header[:16].decode('ascii').strip()
        if name == '//':
            names = body
        elif name not in {'/', '/SYM64/'}:
            if name.startswith('/') and name[1:].isdecimal():
                start = int(name[1:])
                end = names.find(b'/\n', start)
                if start >= len(names) or end < 0:
                    raise RuntimeError('Invalid archive long-name offset')
                name = names[start:end].decode('utf-8')
            else:
                name = name.removesuffix('/')
            members.append((name, hashlib.sha256(body).hexdigest()))
        offset += 60 + size + size % 2
    if offset != len(data):
        raise RuntimeError('Invalid archive alignment')
    return members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', type=Path, required=True)
    parser.add_argument('--native-root', type=Path, required=True)
    parser.add_argument('--raw-name', required=True)
    parser.add_argument('--expected-raw-sha256', required=True)
    parser.add_argument('--osg-snapshot', type=Path, required=True)
    parser.add_argument('--sdl-archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if Path(args.raw_name).name != args.raw_name or not args.raw_name.endswith('-raw.elf') \
            or not re.fullmatch(r'[0-9a-f]{64}', args.expected_raw_sha256):
        parser.error('Expected a raw ELF basename and SHA-256 from the completed build')
    output = args.output.resolve()
    if output.exists():
        parser.error('Output directory must be new')
    raw_elf = args.native_root / args.raw_name
    restoration_path = args.native_root / 'FULL-RESTORATION-RECHECK.json'
    restoration = json.loads(restoration_path.read_text(encoding='utf-8'))
    before = check_restoration(restoration)
    if digest(raw_elf) != args.expected_raw_sha256 or not (args.native_root / 'EBOOT.BIN').is_file():
        raise RuntimeError('Expected the completed, finalized native build')
    if digest(args.sdl_archive) != CANDIDATE_SDL_SHA:
        raise RuntimeError('WP1312 controller archive changed')
    snapshot_path = args.osg_snapshot / 'identity.json'
    snapshot = json.loads(snapshot_path.read_text(encoding='utf-8'))
    records = snapshot['records']
    if snapshot.get('active_build_inputs_unchanged') is not True or len(records) != 2 \
            or {row['copy'] for row in records} != {'Geometry.cpp.obj', 'ReaderWriterDDS.cpp.obj'}:
        raise RuntimeError('Expected both preserved WP1316 OSG members')
    raw_rule, command = link_rule(args.build_root)
    sdk = Path(command[0]).parents[2]
    link_environment = dict(os.environ)
    # Match the completed producer's compiler/SDK selection explicitly. The PPU
    # driver requires PSL1GHT even when all library paths appear in the rule.
    link_environment.update(PS3DEV=str(sdk), PSL1GHT=str(sdk))
    link_environment['PATH'] = str(sdk / 'bin') + ':' + str(sdk / 'ppu/bin') + ':' + os.environ.get('PATH', '')
    required = [str(ORIGINAL_SDL)] + [row['archive'] for row in records]
    if any(command.count(path) != 1 for path in required):
        raise RuntimeError('Expected each replaced archive exactly once in the link')
    # Hash every explicit compiler, object and archive input. Implicit toolchain
    # inputs remain subject to the final byte-identical executable requirement.
    explicit = set()
    for token in command:
        if not token.startswith('-'):
            path = Path(token)
            path = path if path.is_absolute() else args.build_root / path
            if path.is_file():
                explicit.add(path.resolve())
    explicit.update({snapshot_path.resolve(), restoration_path.resolve(), raw_elf.resolve(),
                     args.sdl_archive.resolve(), (args.build_root / 'build.ninja').resolve()})
    explicit.update((args.osg_snapshot / row['copy']).resolve() for row in records)
    explicit_before = {str(path): digest(path) for path in sorted(explicit)}
    for row in records:
        if row.get('member_matches_object') is not True \
                or digest(args.osg_snapshot / row['copy']) != row['object_sha256'] \
                or digest(Path(row['object'])) != row['original_object_sha256']:
            raise RuntimeError('OSG snapshot or restored object identity changed')
    output.mkdir(parents=True)
    report = {'work_package': 'WP-1316', 'expected_raw_sha256': args.expected_raw_sha256,
        'baseline_reproduced_exactly': False, 'authoritative_inputs_unchanged': False,
        'restoration_report_sha256': digest(restoration_path),
        'snapshot_identity_sha256': digest(snapshot_path), 'link_rule_sha256': hashlib.sha256(raw_rule.encode()).hexdigest(),
        'archives': [], 'explicit_input_hashes': explicit_before,
        'sdk_environment': {key: link_environment[key] for key in ('PS3DEV', 'PSL1GHT')},
        'scope': 'Exact unchanged-link control only. Changed source/header consumers still require complete recompilation.'}
    ar = Path(command[0]).with_name('ppu-ar')
    control = output / 'reproduced-wp1316-control.elf'
    try:
        for row in records:
            source_archive = Path(row['archive'])
            archive = output / source_archive.name
            original_members = archive_members(source_archive)
            shutil.copyfile(source_archive, archive)
            members = subprocess.check_output([str(ar), 't', str(archive)], text=True).splitlines()
            if members.count(row['copy']) != 1:
                raise RuntimeError('Expected exactly one OSG archive member to replace')
            subprocess.run([str(ar), 'rD', str(archive), str((args.osg_snapshot / row['copy']).resolve())], check=True)
            expected_members = [(name, row['object_sha256'] if name == row['copy'] else sha)
                                for name, sha in original_members]
            if subprocess.check_output([str(ar), 't', str(archive)], text=True).splitlines() != members \
                    or archive_members(archive) != expected_members:
                raise RuntimeError('OSG reconstruction changed members beyond the preserved candidate object')
            # The original GNU archives contain timestamps, uid/gid and mode.
            # A deterministic replacement changes that metadata. Require exact
            # ordered member payloads here and the exact completed ELF below.
            report['archives'].append({'path': str(archive), 'sha256': digest(archive), 'member': row['copy'],
                'observed_build_archive_sha256': row['archive_sha256'],
                'archive_bytes_match_build_snapshot': digest(archive) == row['archive_sha256'],
                'ordered_member_payloads_match_expected': True, 'member_count': len(original_members)})
            command[command.index(row['archive'])] = str(archive)
        command[command.index(str(ORIGINAL_SDL))] = str(args.sdl_archive.resolve())
        command[command.index('-o') + 1] = str(control)
        report['control_link_command'] = command
        subprocess.run(command, cwd=args.build_root, env=link_environment, check=True)
        report['actual_raw_sha256'] = digest(control)
        report['baseline_reproduced_exactly'] = report['actual_raw_sha256'] == args.expected_raw_sha256
        if not report['baseline_reproduced_exactly']:
            raise RuntimeError('Native link does not reproduce the completed WP1316 ELF; reuse is not verified')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        checked = {**before, **explicit_before}
        current = {path: digest(Path(path)) if Path(path).is_file() else None for path in checked}
        report['changed_inputs'] = [{'path': path, 'expected_sha256': sha, 'actual_sha256': current[path]}
                                   for path, sha in checked.items() if current[path] != sha]
        report['authoritative_inputs_unchanged'] = not report['changed_inputs']
        (output / 'relink-control-identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if not report['authoritative_inputs_unchanged']:
        raise RuntimeError('Build input changed during the control link')
    # Remove only the proven byte-identical duplicate; retain small reconstructed
    # OSG archives and the exact command for the next isolated renderer iteration.
    control.unlink()
    print('WP1316_EXACT_RELINK_PASS sha256=' + args.expected_raw_sha256, flush=True)


if __name__ == '__main__':
    main()
