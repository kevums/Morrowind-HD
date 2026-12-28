"""Game member 255, mwworld/cellstore.cpp: a script never runs on for an object whose cell was put away (v5.40, 2026-12-23).

    cd openmw-ps3 && python3 -B ../claude/v540/park/build255.py control          (WSL: reproduces 5.39's member)
    cd openmw-ps3 && python3 -B ../claude/v540/park/build255.py NAME             (the new unit)

The world runs every script of its list of local scripts in every frame (Engine::executeLocalScripts). A cell that becomes
inactive leaves that list. But teleportNotPlayer (mwlua/objectbindings.cpp) adds a script without asking whether the cell is
active: for a new object that a mod places, and for a move within the same cell. Seen with the lanterns of the boats, which are
placed at nightfall. Upstream keeps the objects of a cell for good, so there such a script merely runs on. Cell parking frees
them, and then the script ran on freed memory: run folk-off (2026-12-23) crashed that way, folk-on showed the same first errors.

Now a cell's scripts leave the list right before its objects are freed: those of its objects (by address, because an object that
came back from another cell may stand in the list with that cell), those of the items that its people and containers carry, and
whatever else is listed with this cell. When the cell becomes active again, LocalScripts::addCell adds them, as for every cell.
Scripts of cells that stay loaded run on as before.
Switch file USRDIR/config/park-scripts-kept: as in 5.39 (it brings the fault back; for comparisons only).
Log: OPENMW_PS3_CELL_PARK_SCRIPT, one line for each script dropped (the first 100), and scripts_dropped= in the census line.

Source: 5.39's member (claude/v539/park/build255.py), then EDITS.
"""
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'claude/v539/park'))
import build255 as v539   # noqa: E402  (chdir to openmw-ps3, parking version 6; its own EDITS)

park, search = v539.park, v539.search
SOURCE = v539.SOURCE
RELEASED = park.DIAG / 'claude-cell-parking-v539-b/native-build.json'
HEADER = 'apps/openmw/mwworld/localscripts.hpp'      # not in this member's tree; worldimp's has the one the program is built with

EDITS = [
    ("""#include "inventorystore.hpp"
""", """#include "inventorystore.hpp"
#include "localscripts.hpp"
"""),
    ("""        std::size_t sPs3HelpersDropped = 0;     // how many were dropped
""", """        std::size_t sPs3HelpersDropped = 0;     // how many were dropped

        // Claude v5.40 (claude/v540/park): the world runs the scripts in its list of local scripts in every frame. Cells
        // that become inactive leave the list, but a mod's teleport (teleportNotPlayer in mwlua/objectbindings.cpp) adds
        // the script of a new object, or of one that stays in its cell, without asking whether the cell is active. Upstream
        // keeps those objects for good; parking frees them, and the script then ran on freed memory. So the scripts of a
        // cell leave the list before its objects are freed; LocalScripts::addCell adds them when it is active again.
        // USRDIR/config/park-scripts-kept leaves them there, as up to v5.39: for comparisons only, the fault is back then.
        std::size_t sPs3ScriptsDropped = 0;

        bool ps3DropScripts()
        {
            static const bool drop = [] {
                std::FILE* const marker = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/park-scripts-kept", "rb");
                if (marker != nullptr)
                    std::fclose(marker);
                return marker == nullptr;
            }();
            return drop;
        }
"""),
    ("""        const std::size_t bytes = blob.size() + ids.size() * sizeof(std::uint32_t);
        ps3ColdBlob(blob);
""", """        // Claude v5.40: nothing may run a script of an object that is about to be freed. By address, because an object
        // that came back from another cell may stand in the list with that cell, and a split stack of items with none.
        if (ps3DropScripts())
        {
            LocalScripts& running = MWBase::Environment::get().getWorld()->getLocalScripts();
            Misc::tupleForEach(mCellStoreImp->mRefLists, [&](auto& list) {
                using List = std::decay_t<decltype(list)>;
                if constexpr (!std::is_same_v<List, CellRefList<ESM::Static>>)
                    for (auto& ref : list.mList)
                    {
                        const Ptr ptr(&ref, this);
                        const ESM::RefId script = ptr.getClass().getScript(ptr);
                        if (!script.empty() && running.isRunning(script, ptr))
                        {
                            running.remove(ptr);
                            if (++sPs3ScriptsDropped <= 100)
                                std::printf("OPENMW_PS3_CELL_PARK_SCRIPT schema=1 cell=%.*s script=%s object=%s total=%llu\\n",
                                    static_cast<int>(getCell()->getDescription().size()),
                                    getCell()->getDescription().data(), script.toDebugString().c_str(),
                                    ref.mRef.getRefId().toDebugString().c_str(),
                                    static_cast<unsigned long long>(sPs3ScriptsDropped));
                        }
                        if constexpr (std::is_same_v<List, CellRefList<ESM::NPC>>
                            || std::is_same_v<List, CellRefList<ESM::Creature>>
                            || std::is_same_v<List, CellRefList<ESM::Container>>)
                            if (ref.mData.getCustomData() != nullptr)
                            {
                                LocalScripts::RetainedContainerScripts carried;
                                running.retainContainerScripts(ptr.getClass().getContainerStore(ptr), carried);
                                sPs3ScriptsDropped += carried.size();
                            }
                    }
            });
            running.clearCell(this);
        }
        const std::size_t bytes = blob.size() + ids.size() * sizeof(std::uint32_t);
        ps3ColdBlob(blob);
"""),
    ("""                    static_cast<unsigned long long>(sPs3HelpersDropped));
            for (const auto& slot : held)
""", """                    static_cast<unsigned long long>(sPs3HelpersDropped));
            if (sPs3ScriptsDropped != 0 && used > 0 && used < static_cast<int>(sizeof(line)))
                used += std::snprintf(line + used, sizeof(line) - used, " scripts_dropped=%llu",
                    static_cast<unsigned long long>(sPs3ScriptsDropped));
            for (const auto& slot : held)
"""),
]


def main(name):
    shipped = json.loads(v539.PARENT.read_text())['members'][0]['after_sha256']
    released = json.loads(RELEASED.read_text())['members'][0]
    assert released['before_sha256'] == shipped, 'both units replace the same member'
    stock = park.patch_cellstore
    edits = [(search.OLD, search.NEW)]

    def patch(tree, scripts_tree):
        stock(tree, scripts_tree)
        park.edit(tree / SOURCE, edits)
        park.edit(tree / SOURCE, v539.EDITS)
        if name != 'control':
            assert not (tree / HEADER).exists()
            shutil.copyfile(park.TREES / 'claude-tree-worldimp' / HEADER, tree / HEADER)
            park.edit(tree / SOURCE, EDITS)

    park.patch_cellstore = patch
    with TemporaryDirectory(dir=park.CACHE, prefix='claude-park255-') as temp:
        out = Path(temp) / 'out'
        row = search.v7.build(search.V510E_INC, out)['members'][0]
        after = park.digest(out / row['object_path'])
        assert after == row['after_sha256']
        if name == 'control':
            assert after == released['after_sha256'], after
            print("reproduces 5.39's member 255", after, flush=True)
            return
        assert after not in (shipped, released['after_sha256'])
        target = park.DIAG / name
        assert not target.exists(), target
        target.mkdir()
        for file in (row['object_path'], 'cellstore.cpp', 'cellstore.hpp'):
            shutil.copyfile(out / file, target / file)
    old = (park.DIAG / 'claude-cell-parking-v539-b/cellstore.hpp').read_bytes()
    assert (target / 'cellstore.hpp').read_bytes() == old, 'the header must not change'
    member = dict(member='cellstore.cpp.obj', member_index=255, before_sha256=shipped, after_sha256=after,
                  object_path=row['object_path'])
    receipt = dict(command_index=162, parent_receipt_sha256=park.digest(v539.PARENT), members=[member],
                   description="As claude-cell-parking-v539-b, and the scripts of a cell leave the list of running scripts before its "
                               "objects are freed; config/park-scripts-kept: as in 5.39",
                   linked=False)
    (target / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, after, flush=True)


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
