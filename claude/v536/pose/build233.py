"""Member 233 (mwworld/scene.cpp) for 5.36, on Codex's shipped source (splitscreen-stall-scene-528-a). WSL:

    python3 -B claude/v536/pose/build233.py NAME [CHANGE...]      CHANGE: functions of edits.py, in this order

claude/v536/scene/build233.py with further changes on top; without any it makes the same object (claude-scene-v536-a).

Codex's object must come out of his source first, with exactly the flags and headers the candidate gets (the recipe of
claude/v521/scene/scene_s.py). One change: the census of ordinary scene children answers to a new switch file.
5.13 to 5.35 shipped config/ordinary-census. That file turns the census on and, since 5.26, also the full timing of
the cells' cull (two or three clock reads per child, about 1,000-1,500 a frame in towns), which the 5.26 sampling was
made to avoid. An update cannot delete a file on the console, so the switch gets another name: ordinary-census-on.
"""
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
sys.path[:0] = [str(HERE), str(ROOT / 'tools')]
import edits
from claude_build_exterior_reground import (BOUNDS, CACHE, DIAG, REL, REPLAY, apply_declaration, compile_scene, digest,
                                            replay_flags)

PARENT = DIAG / "splitscreen-stall-scene-528-a"
OLD = 'std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/ordinary-census", "rb");'
NEW = 'std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/ordinary-census-on", "rb");'
NOTE = '    // Claude v5.13: the cells\' ordinary children by cost (USRDIR/config/ordinary-census), for ORDINARY_TOP lines.\n'


def edit(text):
    assert text.count(OLD) == 1 and text.count(NOTE) == 1
    text = text.replace(OLD, NEW).replace(NOTE, NOTE.replace('ordinary-census)', 'ordinary-census-on; before 5.36 ordinary-census)'))
    for change in sys.argv[2:]:
        text = getattr(edits, change)(text)
    return text


def main(name):
    out = DIAG / name
    assert not out.exists(), out
    base = json.loads((PARENT / 'native-build.json').read_bytes())
    assert digest(PARENT / 'scene.cpp') == base['candidate_source_sha256']
    assert digest(PARENT / 'scene.cpp.obj') == base['candidate_object_sha256']
    arrival = json.loads((DIAG / 'claude-exterior-arrival-v48/native-build.json').read_bytes())
    stock = json.loads((DIAG / 'ps3-city-exterior-visible-activators/native-build.json').read_bytes())
    recipe = json.loads((CACHE / '233.json').read_bytes())
    mapping = json.loads((CACHE / '233/mapping.json').read_bytes())
    with TemporaryDirectory(dir=CACHE.parent, prefix='v536-scene-') as tmp:
        work = Path(tmp)
        tree = work / 'tree'
        shutil.copytree(REPLAY, tree, copy_function=os.link)
        source = tree / REL
        source.unlink()
        shutil.copyfile(PARENT / 'scene.cpp', source)
        for rel, expected in (stock['added_compiler_inputs'] | arrival['added_repository_headers']).items():
            dst = tree / rel
            dst.unlink(missing_ok=True)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(BOUNDS if rel.endswith('ps3-owned-exterior-bounds.inc') else ROOT / rel, dst)
            if rel.endswith('PerformanceExteriorRange.hpp'):
                apply_declaration(tree, dst, ROOT / 'overlays/openmw-0.51.0/v406-768-exterior-range.patch')
            assert digest(dst) == expected, rel
        fallback, = (CACHE.parent / 'wp430-final/osg/source').glob('OpenSceneGraph-*/include')
        flags = [*replay_flags(tree, recipe['command'], mapping), '-idirafter', str(fallback)]
        control = work / 'control.obj'
        known, _ = compile_scene(tree, flags, recipe['command'], control)
        assert digest(control) == base['candidate_object_sha256'], digest(control)
        print('reproduced', digest(control), flush=True)
        raw = source.read_bytes().decode('utf-8')
        source.write_bytes(edit(raw).encode('utf-8'))
        candidate = work / 'scene.cpp.obj'
        actual, _ = compile_scene(tree, flags, recipe['command'], candidate)
        assert {k for k in actual.keys() | known.keys() if actual.get(k) != known.get(k)} == {str(source)}
        out.mkdir()
        shutil.copyfile(candidate, out / candidate.name)
        shutil.copyfile(source, out / 'scene.cpp')
        result = dict(command_index=162, member_index=233, member=candidate.name, target=base['target'],
                      control_reproduced=True, control_source_sha256=base['candidate_source_sha256'],
                      control_object_sha256=digest(control), candidate_source_sha256=digest(source),
                      candidate_object_sha256=digest(candidate), parent_receipt_sha256=digest(PARENT / 'native-build.json'),
                      edit_script_sha256=digest(Path(__file__)), edits_sha256=digest(HERE / "edits.py"), changes=sys.argv[2:], object_path=candidate.name, diagnostic=False,
                      checked_compiler_inputs=len(actual), changed_compiler_inputs=[str(REL)],
                      description="5.35's scene; the ordinary-children census and the full cull timing answer to "
                                  "config/ordinary-census-on, no longer to the shipped file ordinary-census")
        (out / 'native-build.json').write_text(json.dumps(result, indent=2) + '\n')
        print('built', name, result['candidate_object_sha256'])


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
