#!/usr/bin/env python3
"""Compile one observed scene unit after reproducing the WP1312 link exactly."""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path

from relink_controller_candidate_wp1312 import (
    ORIGINAL_SDL, ORIGINAL_SHA, CANDIDATE_SHA, digest,
)

SCENE_SHA = 'c8c5fefe9b59bd8e2caabca0a7734848a43d09f8138d2b4495f26a1870380185'
BASELINE_SHA = 'beed9ed2f4b0a1396f6a5656fdb435e6f5bbd193ea550fec2e8115927bc649f6'
SCENE_TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj'
LIB_TARGET = 'apps/openmw/libopenmw-lib.a'


def rule(build, target, wrapped=False):
    raw = subprocess.check_output(['ninja', '-C', str(build), '-t', 'commands', target], text=True).splitlines()[-1]
    command = shlex.split(raw)
    if wrapped:
        if command[:2] != [':', '&&'] or command[-2:] != ['&&', ':']:
            raise RuntimeError('Unrecognized wrapped rule')
        command = command[2:-2]
    if any(token in {'&&', '||', ';', '|', '>', '<'} for token in command):
        raise RuntimeError('Additional shell actions in rule')
    if Path(command[0]).name != 'ppu-g++' or command.count('-o') != 1:
        raise RuntimeError('Unrecognized compiler or output')
    return command


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--build-root', type=Path, required=True)
    p.add_argument('--sdl-archive', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    scene = args.source_root / 'apps/openmw/mwworld/scene.cpp'
    output = args.output.resolve()
    if output.parent.exists():
        p.error('Output directory must be new')
    if digest(scene) != SCENE_SHA or digest(ORIGINAL_SDL) != ORIGINAL_SHA or digest(args.sdl_archive) != CANDIDATE_SHA:
        raise RuntimeError('Source/SDL input identity changed')
    authoritative = [scene, ORIGINAL_SDL, args.build_root / 'openmw', args.build_root / LIB_TARGET, args.build_root / SCENE_TARGET]
    before = {str(path): digest(path) for path in authoritative}
    link = rule(args.build_root, 'openmw', True)
    out_index = link.index('-o') + 1
    if link[out_index] != 'openmw' or link.count(str(ORIGINAL_SDL)) != 1 or link.count(LIB_TARGET) != 1:
        raise RuntimeError('Unexpected original link inputs')
    link[link.index(str(ORIGINAL_SDL))] = str(args.sdl_archive.resolve())
    output.parent.mkdir(parents=True)
    control = output.parent / 'reproduced-wp1312-control.elf'
    link[out_index] = str(control)
    subprocess.run(link, cwd=args.build_root, check=True)
    if digest(control) != BASELINE_SHA:
        raise RuntimeError('Existing objects do not reproduce WP1312; full rebuild required')
    print('WP1313_BASELINE_REPRODUCED ' + BASELINE_SHA, flush=True)

    compile_cmd = rule(args.build_root, SCENE_TARGET)
    if compile_cmd.count(str(scene)) != 1 or compile_cmd[compile_cmd.index('-o') + 1] != SCENE_TARGET:
        raise RuntimeError('Unexpected scene compile rule')
    # Keep the source path unchanged, so compiler __FILE__ identities are stable.
    candidate_object = output.parent / 'scene.cpp.obj'
    compile_cmd[compile_cmd.index('-o') + 1] = str(candidate_object)
    for flag in ('-MF', '-MT'):
        if compile_cmd.count(flag) != 1:
            raise RuntimeError('Expected one dependency flag: ' + flag)
        compile_cmd[compile_cmd.index(flag) + 1] = str(candidate_object) + ('.d' if flag == '-MF' else '')
    subprocess.run(compile_cmd, cwd=args.build_root, check=True)
    if digest(candidate_object) != before[str(args.build_root / SCENE_TARGET)]:
        raise RuntimeError('Unmodified scene compile does not reproduce existing object')
    print('WP1313_SCENE_OBJECT_REPRODUCED ' + digest(candidate_object), flush=True)
    patch = root / 'overlays/openmw-0.51.0/wp1313-ps3-exterior-heap-census.patch'
    original = scene.read_bytes()
    original_stat = scene.stat()
    try:
        subprocess.run(['git', '-C', str(args.source_root), 'apply', '--check', '--recount', str(patch)], check=True)
        subprocess.run(['git', '-C', str(args.source_root), 'apply', '--recount', str(patch)], check=True)
        candidate_source_sha = digest(scene)
        subprocess.run(compile_cmd, cwd=args.build_root, check=True)
    finally:
        scene.write_bytes(original)
        os.utime(scene, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
        if digest(scene) != SCENE_SHA:
            raise RuntimeError('Scene restoration failed')
    archive = output.parent / 'libopenmw-lib.a'
    shutil.copyfile(args.build_root / LIB_TARGET, archive)
    ar = Path(compile_cmd[0]).with_name('ppu-ar')
    old_members = subprocess.check_output([str(ar), 't', str(archive)], text=True).splitlines()
    if old_members.count('scene.cpp.obj') != 1:
        raise RuntimeError('Expected unique scene archive member')
    subprocess.run([str(ar), 'r', str(archive), str(candidate_object)], check=True)
    if subprocess.check_output([str(ar), 't', str(archive)], text=True).splitlines() != old_members:
        raise RuntimeError('Archive member inventory changed')
    link[link.index(LIB_TARGET)] = str(archive)
    link[out_index] = str(output)
    subprocess.run(link, cwd=args.build_root, check=True)
    if {str(path): digest(path) for path in authoritative} != before:
        raise RuntimeError('Authoritative inputs changed')
    report = {'work_package': 'WP-1313', 'baseline_reproduced_exactly': True,
              'baseline_raw_sha256': BASELINE_SHA, 'candidate_raw_sha256': digest(output),
              'unmodified_scene_object_reproduced': True, 'candidate_scene_sha256': candidate_source_sha,
              'candidate_object_sha256': digest(candidate_object), 'candidate_archive_sha256': digest(archive),
              'patch_sha256': digest(patch), 'authoritative_inputs_unchanged': before,
              'candidate_link_command': link, 'scene_compile_command': compile_cmd,
              'candidate_sdl_sha256': CANDIDATE_SHA, 'memory_policy_changed': False}
    (output.parent / 'relink-identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    control.unlink()  # Exact duplicate of the retained WP1312 executable.
    print('WP1313_RELINK_PASS candidate=' + digest(output), flush=True)


if __name__ == '__main__':
    main()
