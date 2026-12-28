"""Build the released physical page printer in WSL (run from openmw-ps3).

python3 -B ../claude/reader451/build_native.py
--graph-rebind produces the separate diagnostic material-traversal variant.
"""
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / 'openmw-ps3'
sys.path.insert(0,str(ROOT/'tools'))
from build_steady_render_position import CACHE, DIAG, BASE_ID, digest
from claude_build_cell_parking import compile_unit

SOURCE = 'apps/openmw/mwlua/luamanagerimp.cpp'
MEMBER = 'luamanagerimp.cpp.obj'
BASE = DIAG/'claude-luasync-v1'
CACHE_REBIND = '--graph-rebind' not in sys.argv
HEADER = HERE/('surface_cache.hpp' if CACHE_REBIND else 'surface.hpp')
OUT = DIAG/('v451-reader-texture-cache' if CACHE_REBIND else 'v451-reader-surfaces')
TREE = Path.home()/'.cache/openmw-ps3/claude-tree-luamanager'
API = r'''
            sol::table folio = view.newTable();
            folio["open"] = [this](std::string font) {
                if (font.size()>1024*1024) return;
                addAction([font=std::move(font)] { MorrowRead::printer.open(font); }, "Prepare held book pages");
            };
            folio["paint"] = [this](std::string left, std::string right, int brightness) {
                if (left.size()>32768 || right.size()>32768) return;
                addAction([left=std::move(left),right=std::move(right),brightness] {
                    MorrowRead::printer.paint(left,right,brightness);
                }, "Print held book pages");
            };
            folio["turn"] = [this](std::string glyphs, int brightness) {
                if (glyphs.size()>32768) return;
                addAction([glyphs=std::move(glyphs),brightness] {
                    MorrowRead::printer.printTurningLeaf(glyphs,brightness);
                }, "Print turning leaf");
            };
            folio["close"] = [this] {
                addAction([] { MorrowRead::printer.close(); }, "Put away held book pages");
            };
            folio["syncAttachment"] = [this] {
                addAction([] { MorrowRead::printer.syncAttachment(); }, "Bind print to newly equipped folio");
            };
            mPlayerPackages["openmw.morrowread"] = LuaUtil::makeReadOnly(folio);
'''


def build():
    recipe=json.loads((TREE/'recipe.json').read_bytes())
    mapping=json.loads((TREE/'mapping.json').read_bytes())
    parent=json.loads((BASE/'native-build.json').read_bytes())
    out = Path(os.environ.get('MORROWREAD_BUILD_CACHE',str(CACHE/('v451-folio-cache-unit' if CACHE_REBIND else 'v451-folio-unit'))))
    out.mkdir(parents=True,exist_ok=True)
    tree=out/'src'
    if not tree.exists():
        for rel in set(mapping.values()):
            target=tree/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(TREE/rel,target)
        (tree/SOURCE).unlink()
    def compile(name):
        try:
            return compile_unit(tree,recipe,mapping,SOURCE,out/name)
        except RuntimeError as error:
            print(str(error),flush=True)
            raise
    control=out/'v450-control.obj'
    old=(BASE/Path(SOURCE).name).read_bytes()
    proven=CACHE/'v451-folio-unit/v450-control.obj'
    if CACHE_REBIND and not control.exists() and proven.exists() and digest(proven)==parent['candidate_object_sha256']:
        shutil.copyfile(proven,control)
    if not control.exists() or digest(control)!=parent['candidate_object_sha256']:
        (tree/SOURCE).write_bytes(old)
        compile(control.name)
    assert digest(control)==parent['candidate_object_sha256']
    print('v4.50 Lua manager control',digest(control),flush=True)
    original=old.decode().replace('\r\n','\n')
    anchor='            mPlayerPackages = initPlayerPackages(localContext);'
    assert original.count(anchor)==1
    source=original.replace('#include <cstdio>','#include <cstdio>\n#include "folio/surface.hpp"')
    source=source.replace(anchor,anchor+'\n'+API)
    (tree/SOURCE).write_text(source)
    (tree/'folio').mkdir(exist_ok=True)
    shutil.copyfile(HEADER,tree/'folio/surface.hpp')
    # The parent member already uses the local OSG/Image ABI. Bring in only the
    # resource-manager declarations reached by the new ImageManager call.
    for candidate in ('imagemanager','resourcemanager','objectcache'):
        rel=f'components/resource/{candidate}.hpp'
        port=Path.home()/'.cache/openmw-ps3/v393-menu-transition/loadingscreen'/rel
        if port.is_file():
            shutil.copyfile(port,tree/rel)
            continue
        if not (tree/rel).is_file():
            src=ROOT/'upstream/openmw'/rel
            if src.is_file(): shutil.copyfile(src,tree/rel)
    # Include closure for newly referenced native resource headers.
    for trial in range(24):
        try:
            deps,log=compile_unit(tree,recipe,mapping,SOURCE,out/'folio.obj')
            break
        except RuntimeError as exc:
            missing=re.search(r'fatal error: ([^:]+): No such file or directory',str(exc))
            if not missing: raise
            name=missing[1]
            if not name.startswith(('osg','components/')):
                sourceDir=re.search(r'([^\n:]+):[0-9]+:[0-9]+: fatal error:',str(exc))
                if not sourceDir: raise
                to=(Path(sourceDir[1].strip()).parent/name).resolve()
                if not to.is_relative_to(tree): raise
                name=to.relative_to(tree).as_posix()
            src=next((p for p in (ROOT/'upstream/openmw'/name,HERE.parents[1]/'.cache/OpenSceneGraph-3.6.5/include'/name,
                                    DIAG/'wp1711-native-header-candidates-root-v5/002/source'/name)
                      if p.is_file()),None)
            if not src: raise
            target=tree/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,target)
            print('added declaration',name,flush=True)
    else: raise RuntimeError('Native include closure incomplete')
    OUT.mkdir(exist_ok=True)
    shutil.copyfile(out/'folio.obj',OUT/MEMBER)
    receipt=dict(command_index=162,parent_identity_sha256=BASE_ID,parent_receipt_sha256=digest(BASE/'native-build.json'),
                 members=[dict(member_index=160,member=MEMBER,before_sha256=digest(control),after_sha256=digest(OUT/MEMBER),object_path=MEMBER)],
                 source_sha256=digest(tree/SOURCE),surface_sha256=digest(HEADER),control_reproduced=True)
    (OUT/'native-build.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(OUT,digest(OUT/MEMBER),flush=True)


if __name__=='__main__':
    build()
