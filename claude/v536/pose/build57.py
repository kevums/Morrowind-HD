"""Component member 57 (sceneutil/riggeometry.cpp) for 5.36, on 5.35's claude-skin-v499. WSL:

    python3 -B claude/v536/pose/build57.py NAME

The whole chain is compiled again first and every known object has to come back: the library's, the two older patches',
claude-skin-v499 (what 5.35 links); then the candidate with skin() from edits.py.
"""
import difflib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'keys'), str(HERE.parent / 'build'), str(HERE.parents[2] / 'openmw-ps3/tools')]
import edits
from build import publish                                                        # claude/v536/keys/build.py
from build_steady_render_position import CACHE, DIAG, ROOT, build_unit, digest

REL = 'components/sceneutil/riggeometry.cpp'
V496 = HERE.parents[1] / 'v496/rig'
V499 = HERE.parents[1] / 'v499'
LINKED = '2fbd6f12fd3bba0d90f33a1966a354d1d49f09ae9a9ef9900aa9af5a10779819'       # claude-skin-v499


def v499_source():
    text = (V496 / 'b' / REL).read_bytes().decode()
    anchor = '}\n#endif\n\nnamespace SceneUtil'
    assert text.count(anchor) == 1
    return text.replace(anchor, '}\n\n' + (V499 / 'skin_cleanup.inc').read_text() + '\n#endif\n\nnamespace SceneUtil')


def main(name):
    old = v499_source()
    new = edits.skin(old)
    overlays = ROOT / 'overlays/openmw-0.51.0'
    recipe = CACHE / 'city-riggeometry.json'
    prior = [('first_candidate', overlays / 'wp1711-skin-buffers-on-cull.patch',
              'ff32c5a228652f82d5a647378affbe05323d61bc57840e7e982851faccd7973f'),
             ('private_metadata', overlays / 'wp1711-skin-buffers-private-metadata.patch',
              'b8264bc390794fe8274868dc6113279f4e4f55c0e3f887f5f3a1e5af22d4f9b6'),
             ('v499', V499 / 'claude-skin-v499.patch', LINKED)]
    with TemporaryDirectory(prefix='skin-v536-') as tmp:
        patch = Path(tmp) / 'skin.patch'
        patch.write_text(''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'a/' + REL, 'b/' + REL)))
        out = Path(tmp) / 'out'
        build_unit(REL, patch, CACHE / 'city-riggeometry', json.loads(recipe.read_bytes()), recipe, 'libcomponents.a', 185, 57,
                   '99b1ab9e106a9dec1e9814e4e84189c316abc0d89cadc1175db6883e3c7bd774', out, prior, followup_stage='v499')
        row, = json.loads((out / 'native-build.json').read_bytes())['members']
        assert row['before_sha256'] == LINKED
        publish(name, 57, row['member'], LINKED, out / row['member'], row['after_sha256'], {'riggeometry.cpp': new}, edits.SKIN)


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
