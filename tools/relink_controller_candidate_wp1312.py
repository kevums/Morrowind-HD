#!/usr/bin/env python3
"""Reuse objects only after they reproduce the exact tested WP1311 executable."""
import argparse
import hashlib
import json
import shlex
import subprocess
from pathlib import Path

BASELINE_SHA = '09758f507388223b757820f4a216afe68aec74e34aa36254cc9f11983acccfc2'
ORIGINAL_SDL = Path('/home/kevums/.cache/openmw-ps3/wp1054-sdl2-canonical-name-v2/prefix-ppu/lib/libSDL2.a')
ORIGINAL_SHA = '03775cd2b1e5524d92386353895ed75905e71f9a27169e43dedbb5eb9bc78de7'
CANDIDATE_SHA = '7f5b0d1b9a72ff75d7f7c61b03c49390c7d0f0f1170863c81089d8cf1016a6a4'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', type=Path, required=True)
    parser.add_argument('--sdl-archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.output.parent.exists():
        parser.error('Output directory must be new')
    if digest(ORIGINAL_SDL) != ORIGINAL_SHA or digest(args.sdl_archive) != CANDIDATE_SHA:
        raise RuntimeError('SDL archive identity changed')
    authoritative_before = digest(args.build_root / 'openmw')
    command_text = subprocess.check_output(
        ['ninja', '-C', str(args.build_root), '-t', 'commands', 'openmw'], text=True).splitlines()[-1]
    command = shlex.split(command_text)
    if command[:2] != [':', '&&'] or command[-2:] != ['&&', ':']:
        raise RuntimeError('Unrecognized link rule wrapper')
    command = command[2:-2]
    if any(token in {'&&', '||', ';', '|', '>', '<'} for token in command):
        raise RuntimeError('Link rule contains additional shell actions')
    if Path(command[0]).name != 'ppu-g++' or command.count('-o') != 1:
        raise RuntimeError('Unrecognized PPU link command')
    output_index = command.index('-o') + 1
    if command[output_index] != 'openmw' or command.count(str(ORIGINAL_SDL)) != 1:
        raise RuntimeError('Unexpected output or SDL selection')
    sdl_index = command.index(str(ORIGINAL_SDL))
    args.output.parent.mkdir(parents=True)
    control = args.output.parent / 'reproduced-wp1311-control.elf'
    command[output_index] = str(control)
    subprocess.run(command, cwd=args.build_root, check=True)
    control_sha = digest(control)
    if control_sha != BASELINE_SHA:
        raise RuntimeError(f'Existing objects do not reproduce WP1311: {control_sha}; full rebuild required')
    command[output_index] = str(args.output)
    command[sdl_index] = str(args.sdl_archive.resolve())
    subprocess.run(command, cwd=args.build_root, check=True)
    if digest(ORIGINAL_SDL) != ORIGINAL_SHA or digest(args.build_root / 'openmw') != authoritative_before:
        raise RuntimeError('Authoritative build changed during isolated links')
    report = {'work_package': 'WP-1312', 'baseline_reproduced_exactly': True,
              'baseline_raw_sha256': control_sha, 'candidate_raw_sha256': digest(args.output),
              'original_sdl_sha256': ORIGINAL_SHA, 'candidate_sdl_sha256': CANDIDATE_SHA,
              'authoritative_openmw_unchanged': True, 'authoritative_sdl_unchanged': True,
              'link_rule_sha256': hashlib.sha256(command_text.encode()).hexdigest(),
              'changed_link_input': str(ORIGINAL_SDL), 'candidate_link_command': command,
              'source_compilation_skipped_only_after_exact_baseline_reproduction': True}
    (args.output.parent / 'relink-identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    control.unlink()  # Exact duplicate of the already retained WP1311 baseline.
    print('WP1312_RELINK_PASS baseline=' + control_sha + ' candidate=' + report['candidate_raw_sha256'])


if __name__ == '__main__':
    main()
