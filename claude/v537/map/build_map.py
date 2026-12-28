"""Game member 18 (localmap.cpp) of the small-map fix. WSL:

    python3 -B claude/v537/map/build_map.py NAME            the fix (edits.py: local_map)
    python3 -B claude/v537/map/build_map.py NAME --shots    DIAGNOSTIC, never for a package: eight pictures in a row, each saved raw
    python3 -B claude/v537/map/build_map.py NAME --shots-slow   DIAGNOSTIC: three in a row and five more 25 frames apart

The recipe is that of openmw-ps3/tools/build_local_map_allocation_backoff.py; the shipped object must come back first."""
import json
import os
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path[:0] = [str(HERE), str(WORK / 'openmw-ps3/tools')]
import build_local_map_allocation_backoff as base
import edits
from build_caldera_scene_candidates import digest, replay_flags
from control_additive_fog_units_wp1319 import sdk_environment

SOURCE, HEADER = Path(base.SOURCE), base.HEADER


def main():
    name, slow = sys.argv[1], '--shots-slow' in sys.argv[2:]
    shots = slow or '--shots' in sys.argv[2:]
    out, pending = base.DIAG / name, base.DIAG / ('.' + name)
    assert not out.exists(), out
    parent = base.OUTPUT / 'native-build.json'
    shipped = json.loads(parent.read_bytes())['candidate_object_sha256']
    recipes = json.loads((base.DIAG / 'wp1711-alpha-cutout-current-native-root-v1/result.json').read_bytes())['units']
    recipe, = (row['recipe'] for row in recipes if row['recipe']['target'].endswith('/localmap.cpp.obj'))
    mapping = json.loads((base.VIEW / 'mapping.json').read_bytes())
    with TemporaryDirectory(dir=base.CACHE, prefix='local-map-537-') as folder:
        tree = Path(folder)
        for relative in set(mapping.values()):
            target = tree / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(base.VIEW / relative, target)
        base.apply_member_patch(tree, base.PATCHES / 'wp1711-bounded-local-map-fog.patch', SOURCE)
        base.apply_member_patch(tree, base.PATCHES / 'v408-map-publication-and-memory.patch', SOURCE)
        base.apply_member_patch(tree, base.PATCHES / 'wp1711-local-map-allocation-backoff.patch', HEADER)
        writer = Path('platform/ps3/osg/LocalMapFogPng.hpp')
        shutil.copyfile(base.ROOT / writer, tree / writer)
        flags = replay_flags(tree, recipe['command'], mapping)

        def compiled(variant):
            obj = tree / (variant + '.obj')
            subprocess.run([*flags, '-fdump-lang-class', '-c', tree / SOURCE, '-o', obj], cwd=tree,
                           env=sdk_environment(recipe['command']), check=True)
            classes, = tree.glob(f'{variant}*.class')
            size = re.search(r'Class OpenMWPS3::OSG::LocalMapCapture\n\s*size=(\d+) align=(\d+)', classes.read_text()).groups()
            return obj, digest(obj), tuple(map(int, size))

        _, control, layout = compiled('control')
        assert control == shipped, 'the shipped object did not come back'
        print('reproduced', control, layout, flush=True)
        old = {rel: (tree / rel).read_bytes().decode() for rel in (SOURCE, HEADER)}
        new = (edits.shots_slow if slow else edits.shots)(old[SOURCE], old[HEADER]) if shots else edits.local_map(old[SOURCE], old[HEADER])
        for rel, text in zip((SOURCE, HEADER), new):
            (tree / rel).unlink()          # a hard link into the recorded tree: never write through it
            (tree / rel).write_bytes(text.encode())
        obj, after, size = compiled('candidate')
        print('built', after, size, flush=True)
        # The drawing bridge has inlined code for this class: its members must stay where they are.
        assert shots or size == layout, (size, layout)
        pending.mkdir()
        shutil.copyfile(obj, pending / 'localmap.cpp.obj')
        for rel, text in zip((SOURCE, HEADER), new):
            (pending / rel.name).write_bytes(text.encode())
    row = dict(command_index=162, member_index=18, member='localmap.cpp.obj', object_path='localmap.cpp.obj',
               before_sha256=shipped, after_sha256=after)
    receipt = dict(command_index=162, parent_receipt_sha256=digest(parent), members=[row], control_reproduced=control,
                   sources={rel.name: sha256(text.encode()).hexdigest() for rel, text in zip((SOURCE, HEADER), new)},
                   capture_size_and_alignment=list(size), description=edits.SHOTS if shots else edits.LOCAL_MAP, linked=False)
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('published', name)


if __name__ == '__main__':
    assert __debug__
    main()
