"""Game member 255, mwworld/cellstore.cpp: NPC Schedule no longer keeps whole cells loaded (v5.39, 2026-12-22).

    cd openmw-ps3 && python3 -B ../claude/v539/park/build255.py control          (WSL: reproduces 5.38's member)
    cd openmw-ps3 && python3 -B ../claude/v539/park/build255.py NAME             (the new unit)

NPC Schedule attaches scripts/npcschedule_npc.lua to people at night and never takes it off, and the save keeps it. Cell
parking v6 refuses a cell in which somebody carries a script that only a global script attaches, so every town visited at
night stayed loaded for good: 26 to 28 cells with about 6,000 objects on the console (pulls 20261222-003500Z, -033220Z),
24 cells with 5,856 in the two-hour soak, and each of them was written out in vain once a minute.

That script does nothing without data of its own (its onUpdate returns at once when it has no state), and the mod
attaches it again whenever it needs somebody (ensureScript). So it is now dropped from the parked state like the built-in
actor scripts, unless it holds data (LUAD, LUAT, LUAC): then the cell stays loaded as before, and so does a cell in which
somebody with a script is hidden while the script is present. Scripts of other mods are refused as before.
Not kept in the parked state on purpose: script ids are translated by the loaded save's list when they are read back
(ScriptsConfiguration::mapId), which is only right for ids that come from that save.
Switch file USRDIR/config/park-schedule-off: as in 5.38.

Source: 5.38's member (claude-cell-search-v515-a = claude/v510/park e + claude/v515/cellsearch), then EDITS.
"""
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'claude/v515/cellsearch'))
import build_search as search   # noqa: E402  (chdir to openmw-ps3, parking version 6)

park = search.park
SOURCE = 'apps/openmw/mwworld/cellstore.cpp'
PARENT = park.DIAG / 'claude-cell-search-v515-a/cellstore-native-build.json'

EDITS = [
    # The switch, beside the one for all scripts.
    ("""        // One flag per Lua script id: true for a script that only a global script can attach (CUSTOM with no
""", """        // Claude v5.39 (claude/v539/park): NPC Schedule's script for people. It does nothing without data of its own, and
        // the mod attaches it again whenever it needs somebody, so it does not keep a cell loaded. -1: not there, or
        // USRDIR/config/park-schedule-off.
        int sPs3ScheduleScript = -1;
        std::size_t sPs3ScheduleParks = 0;      // parked cells in which somebody carried it
        std::size_t sPs3ScheduleDropped = 0;    // people it was dropped from

        bool ps3ParkSchedule()
        {
            std::FILE* const marker = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/park-schedule-off", "rb");
            if (marker != nullptr)
                std::fclose(marker);
            return marker == nullptr;
        }

        // One flag per Lua script id: true for a script that only a global script can attach (CUSTOM with no
"""),
    ("""                            && script.mRecords.empty() && script.mRefs.empty();
                        count += custom[i] ? 1 : 0;
                    }
                    std::printf("OPENMW_PS3_CELL_PARK_LUA schema=1 scripts=%llu custom_only=%llu\\n",
                        static_cast<unsigned long long>(conf.size()), static_cast<unsigned long long>(count));
""", """                            && script.mRecords.empty() && script.mRefs.empty();
                        if (custom[i] && script.mScriptPath.value() == "scripts/npcschedule_npc.lua" && ps3ParkSchedule())
                        {
                            custom[i] = false;
                            sPs3ScheduleScript = static_cast<int>(i);
                        }
                        count += custom[i] ? 1 : 0;
                    }
                    std::printf("OPENMW_PS3_CELL_PARK_LUA schema=1 scripts=%llu custom_only=%llu schedule=%d\\n",
                        static_cast<unsigned long long>(conf.size()), static_cast<unsigned long long>(count),
                        sPs3ScheduleScript);
"""),
    ("""        unsigned char ps3StripLuaScripts(std::string& blob, const std::vector<bool>& custom, std::size_t& stripped)
        {
            stripped = 0;
""", """        // schedule: how many of them were NPC Schedule's.
        unsigned char ps3StripLuaScripts(
            std::string& blob, const std::vector<bool>& custom, std::size_t& stripped, std::size_t& schedule)
        {
            stripped = 0;
            schedule = 0;
"""),
    ("""                    if (id >= custom.size() || custom[id])
                        return Ps3RefuseLuaCustom;
""", """                    if (id >= custom.size() || custom[id])
                        return Ps3RefuseLuaCustom;
                    if (sPs3ScheduleScript >= 0 && id == static_cast<std::uint32_t>(sPs3ScheduleScript))
                        ++schedule;
"""),
    ("""        bool live = false, lua = false, door = false;
""", """        bool live = false, lua = false, door = false, hidden = false;
"""),
    ("""                if (ref.mData.getLuaScripts() != nullptr)
                    lua = true;
""", """                if (ref.mData.getLuaScripts() != nullptr)
                {
                    lua = true;
                    if (!ref.mData.isEnabled())
                        hidden = true;
                }
"""),
    ("""        std::size_t stripped = 0;
        if (lua)
        {
            const unsigned char reason = ps3StripLuaScripts(blob, ps3CustomOnlyScripts(mStore), stripped);
            if (reason != Ps3Parkable)
                return refuse(reason);
        }
""", """        std::size_t stripped = 0, schedule = 0;
        if (lua)
        {
            const unsigned char reason = ps3StripLuaScripts(blob, ps3CustomOnlyScripts(mStore), stripped, schedule);
            if (reason != Ps3Parkable)
                return refuse(reason);
            // The mod must find whom it has hidden again. Their script holds data, which is refused above; this is for
            // a save in which that data got lost.
            if (schedule != 0 && hidden)
                return refuse(Ps3RefuseLuaCustom);
        }
"""),
    ("""            ++sPs3LuaParks;
            sPs3LuaStripped += stripped;
""", """            ++sPs3LuaParks;
            sPs3LuaStripped += stripped;
            if (schedule != 0)
                ++sPs3ScheduleParks;
            sPs3ScheduleDropped += schedule;
"""),
    ("""            for (const Top& slot : top)
                if (slot.cell != nullptr && used > 0 && used < static_cast<int>(sizeof(line)))
""", """            if (sPs3ScheduleParks != 0 && used > 0 && used < static_cast<int>(sizeof(line)))
                used += std::snprintf(line + used, sizeof(line) - used, " schedule=%llu/%llu",
                    static_cast<unsigned long long>(sPs3ScheduleParks),
                    static_cast<unsigned long long>(sPs3ScheduleDropped));
            for (const Top& slot : top)
                if (slot.cell != nullptr && used > 0 && used < static_cast<int>(sizeof(line)))
"""),
]


def main(name):
    shipped = json.loads(PARENT.read_text())['members'][0]['after_sha256']
    assert shipped.startswith('8f6cf9576a6569c9'), shipped
    stock = park.patch_cellstore
    edits = [(search.OLD, search.NEW)]

    def patch(tree, scripts_tree):
        stock(tree, scripts_tree)
        park.edit(tree / SOURCE, edits)
        if name != 'control':
            park.edit(tree / SOURCE, EDITS)

    park.patch_cellstore = patch
    with TemporaryDirectory(dir=park.CACHE, prefix='claude-park255-') as temp:
        out = Path(temp) / 'out'
        row = search.v7.build(search.V510E_INC, out)['members'][0]
        after = park.digest(out / row['object_path'])
        assert after == row['after_sha256']
        if name == 'control':
            assert after == shipped, after
            print("reproduces 5.38's member 255", after, flush=True)
            return
        assert after != shipped
        target = park.DIAG / name
        assert not target.exists(), target
        target.mkdir()
        for file in (row['object_path'], 'cellstore.cpp', 'cellstore.hpp'):
            shutil.copyfile(out / file, target / file)
    old = (park.DIAG / 'claude-cell-search-v515-a/cellstore.hpp').read_bytes()
    assert (target / 'cellstore.hpp').read_bytes() == old, 'the header must not change'
    member = dict(member='cellstore.cpp.obj', member_index=255, before_sha256=shipped, after_sha256=after,
                  object_path=row['object_path'])
    receipt = dict(command_index=162, parent_receipt_sha256=park.digest(PARENT), members=[member],
                   description="NPC Schedule's script without data does not keep a cell loaded; config/park-schedule-off: as before",
                   linked=False)
    (target / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, after, flush=True)


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
