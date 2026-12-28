"""Game member 244, mwworld/worldmodel.cpp: a spent reference never takes the number of an item in use (v5.36, 2026-12-22).

    cd openmw-ps3 && python3 -B ../claude/v536/registry/build244.py NAME          (WSL, about 1 minute)

An item that is picked up keeps the number (RefNum) of the reference it was in its cell; that reference stays in the cell
with count 0. Reading the cell back registers it again, so the number then leads to the spent reference, and parking the
cell removes the number altogether: scripts that hold the item get "Object is not available" (console 5.31: the inventory
window's onFrame; RPCS3 run browse-v1). A deleted reference now leaves the number to another one that is still in use.
Switch file USRDIR/config/registry-spent-wins: as before.
Reproduces 5.35's member first (claude-cell-parking-v6). Output artifacts/diagnostics/NAME.
"""
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ['CLAUDE_PARK_VERSION'] = '6'
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT / 'openmw-ps3')
sys.path.insert(0, str(ROOT / 'openmw-ps3/tools'))
import claude_build_cell_parking as park   # noqa: E402

BEFORE = 'e1c67f9f0e57b719'
PARENT = park.DIAG / 'claude-cell-parking-v6/worldmodel-native-build.json'

OLD = """            throw std::logic_error("Ptr with nullptr mRef is not allowed to be registered");
#if defined(__PSL1GHT__)
"""
NEW = """            throw std::logic_error("Ptr with nullptr mRef is not allowed to be registered");
#if defined(__PSL1GHT__)
        if (ptr.mRef->isDeleted() && ps3SpentRefsYield())
        {
            // Claude v5.36: an item picked up keeps the number of the reference it was, which stays in its cell with
            // count 0. Reading that cell back must not take the number from the item (parking it would then remove it).
            const Ptr held = mPtrRegistry.getOrEmpty(ptr.getCellRef().getRefNum());
            if (!held.isEmpty() && held.mRef != ptr.mRef && !held.mRef->isDeleted())
            {
                static unsigned count = 0;
                if (++count <= 8)
                    std::printf("OPENMW_PS3_PTR_REGISTRY_KEPT count=%u ref=%s\\n", count,
                        ptr.getCellRef().getRefNum().toString("0x").c_str());
                ptr.mRef->mWorldModel = this;
                return;
            }
        }
"""
HELPER_AT = """    void WorldModel::registerPtr(const Ptr& ptr)
"""
HELPER = """#if defined(__PSL1GHT__)
    namespace
    {
        bool ps3SpentRefsYield()
        {
            static const bool yield = [] {
                std::FILE* const file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/registry-spent-wins", "rb");
                if (file == nullptr)
                    return true;
                std::fclose(file);
                return false;
            }();
            return yield;
        }
    }
#endif

"""


def main(name):
    out = park.DIAG / name
    assert not out.exists(), out
    unit = park.UNITS['worldmodel']
    source = unit['source']
    with TemporaryDirectory(dir=park.CACHE, prefix='claude-registry-') as temp:
        tree, recipe, mapping = park.workspace('worldmodel', temp)
        work = Path(temp) / 'objects'
        work.mkdir()
        obj = work / 'worldmodel.obj'
        park.compile_unit(tree, recipe, mapping, source, obj)
        assert park.digest(obj) == unit['control'], park.digest(obj)
        park.apply_native_patch(tree, tree / source, park.REHASH)
        park.apply_native_patch(tree, tree / 'apps/openmw/mwworld/ptrregistry.hpp', park.REHASH_HEADER)
        park.compile_unit(tree, recipe, mapping, source, obj)
        assert park.digest(obj) == unit['linked'], park.digest(obj)
        park.patch_header(tree)
        park.patch_worldmodel(tree)
        before, _ = park.compile_unit(tree, recipe, mapping, source, obj)
        shipped = json.loads(PARENT.read_text())['members'][0]['after_sha256']
        assert park.digest(obj) == shipped and shipped.startswith(BEFORE), park.digest(obj)
        print("reproduces 5.35's member 244", shipped, flush=True)
        park.edit(tree / source, [(OLD, NEW), (HELPER_AT, HELPER + HELPER_AT)])
        after, log = park.compile_unit(tree, recipe, mapping, source, obj)
        assert not [l for l in log.splitlines() if 'warning' in l and 'worldmodel.cpp' in l.split(' warning')[0]], log[-3000:]
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        assert changed == [source], changed
        out.mkdir()
        member = 'worldmodel.cpp.obj'
        shutil.copyfile(obj, out / member)
        shutil.copyfile(tree / source, out / 'worldmodel.cpp')
        row = dict(member=member, member_index=244, before_sha256=shipped, after_sha256=park.digest(obj), object_path=member,
                   changed_inputs=changed)
        receipt = dict(command_index=162, parent_receipt_sha256=park.digest(PARENT), members=[row],
                       description='A spent reference does not take the number of an item in use', linked=False)
        (out / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
        print(name, row['after_sha256'], flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
