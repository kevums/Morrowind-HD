"""Build the nine files of components/lua_ui with the changes of v5.36 as one unit (WSL only).

  python3 -B claude/v536/ui/build_ui.py --try       compile only
  python3 -B claude/v536/ui/build_ui.py NAME        compile and publish DIAG/NAME (link kind renderer:)

First the untouched files must give the shipped objects. Then a class laid out by the changed headers is compared with
one laid out by the upstream headers: other files of the game keep using the latter.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'build'))
sys.path.insert(0, str(HERE))
import component
import sources
from trees import DIAG, WORK, compile_one, digest

CLASSES = ('LuaWidget', 'LuaText', 'LuaTextEdit', 'LuaImage', 'LuaTileRect', 'LuaFlex', 'LuaContainer', 'LuaWindow',
           'WidgetExtension')
MEMBERS = ('mForcePosition', 'mForceSize', 'mForcedCoord', 'mAbsoluteCoord', 'mRelativeCoord', 'mAnchor', 'mPropagateEvents',
           'mVisible', 'mLua', 'mWidget', 'mChildren', 'mTemplateChildren', 'mSlot', 'mCallbacks', 'mLayout', 'mProperties',
           'mTemplateProperties', 'mExternal', 'mParent', 'mTemplateChild', 'mElementRoot')
LAYOUT = '''#include <map>
#include <memory>
#include <sstream>
#include <string>
#include <vector>
#include <MyGUI.h>
#include <sol/sol.hpp>
#include <components/lua/asyncpackage.hpp>
#include <components/lua/luastate.hpp>
#include <components/misc/color.hpp>
#include <osg/Vec2>
#pragma GCC diagnostic ignored "-Winvalid-offsetof"
#define private public
#define protected public
#include "container.hpp"
#include "flex.hpp"
#include "image.hpp"
#include "text.hpp"
#include "textedit.hpp"
#include "widget.hpp"
#include "window.hpp"
extern "C" const unsigned gLayout[] = {
''' + ''.join(f'    sizeof(LuaUi::{c}), alignof(LuaUi::{c}),\n' for c in CLASSES) \
    + ''.join(f'    offsetof(LuaUi::WidgetExtension, {m}),\n' for m in MEMBERS) + '''    offsetof(LuaUi::LuaText, mAutoSized), offsetof(LuaUi::LuaFlex, mArrange), offsetof(LuaUi::LuaContainer, mOuterSize),
    offsetof(LuaUi::LuaTextEdit, mAutoSize), offsetof(LuaUi::LuaWindow, mMoveResize), offsetof(LuaUi::LuaImage, mTileRect),
};
'''


def place(folder, files):
    beside = folder / 'components/lua_ui'
    beside.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        target = beside / name
        data = text.encode()
        if not target.exists() or target.read_bytes() != data:
            if target.exists():
                target.unlink()   # the tree is hard-linked to an older one
            target.write_bytes(data)


def layout(folder, flags):
    source = folder / 'components/lua_ui/layout_v536.cpp'
    source.write_text(LAYOUT)
    out = folder / 'layout.obj'
    compile_one(folder, flags, os.environ, source, out)
    objcopy = next(Path('/home/kevums/.local/ps3dev-gcc13-wp1064-os/ppu/bin').glob('*objcopy'))
    data = folder / 'layout.bin'
    subprocess.run([str(objcopy), '-O', 'binary', '--only-section=.rodata.gLayout', '--only-section=.rodata', str(out),
                    str(data)], check=True)
    raw = data.read_bytes()
    return [int.from_bytes(raw[i:i + 4], 'big') for i in range(0, len(raw), 4)]


def main(name):
    upstream = {p.name: p.read_bytes().replace(b'\r\n', b'\n').decode() for p in sources.UPSTREAM.iterdir()
                if p.suffix in ('.hpp', '.cpp')}
    control, flags_control = component.view('ui-control')
    place(control, upstream)
    tree, flags = component.view('ui-v536')
    changed = sources.everything()
    place(tree, upstream | changed)

    rows = component.members()
    index = {}
    for i, (member, h) in enumerate(rows):
        if member[:-4] in sources.SOURCES and i >= 384:
            index[member[:-4]] = (i, h)
    assert len(index) == len(sources.SOURCES), index

    def compile_in(folder, flags, stem):
        return compile_one(folder, flags, os.environ, folder / 'components/lua_ui' / stem, folder / (stem + '.obj'))

    names = list(sources.SOURCES)
    with ThreadPoolExecutor(6) as pool:
        after = dict(zip(names, pool.map(lambda n: compile_in(tree, flags, n), names)))
        before = dict(zip(names, pool.map(lambda n: compile_in(control, flags_control, n), names)))
        shapes = list(pool.map(lambda pair: layout(*pair), [(control, flags_control), (tree, flags)]))
    for n in names:
        print(f'{n:14} member {index[n][0]} shipped {index[n][1][:16]} control', 'SAME' if before[n] == index[n][1] else
              'DIFFERENT', 'new', after[n][:16], 'unchanged' if after[n] == before[n] else '')
        assert before[n] == index[n][1]
    count = 2 * len(CLASSES) + len(MEMBERS) + 6
    assert len(shapes[0]) >= count and shapes[0] == shapes[1], shapes
    print('layout: %d sizes and offsets equal' % count, dict(zip(CLASSES, shapes[0][0:2 * len(CLASSES):2])))
    if name == '--try':
        return
    out = DIAG / name
    assert not out.exists(), out
    pending = DIAG / ('.' + name)
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    members = []
    for n in names:
        if after[n] == before[n]:
            continue
        shutil.copyfile(tree / (n + '.obj'), pending / (n + '.obj'))
        members.append(dict(command_index=185, member_index=index[n][0], member=n + '.obj', object_path=n + '.obj',
                            before_sha256=index[n][1], after_sha256=after[n]))
    for n, text in changed.items():
        (pending / n).write_text(text, newline='\n', encoding='utf-8')
    receipt = dict(command_index=185, diagnostic=False, members=members, control_reproduced=before, optimized_for='speed',
                   note='script windows: needless layout passes left out, properties read without registry references, '
                        'events without handlers', layout_checked=count,
                   headers={str(p.relative_to(WORK)): digest(p) for p in
                            [HERE / 'sources.py', Path(__file__).resolve(), *sorted((HERE / 'new').iterdir())]},
                   sources={n: sha256(t.encode()).hexdigest() for n, t in changed.items()})
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('built', name, len(members), 'members')


if __name__ == '__main__':
    main(sys.argv[1])
