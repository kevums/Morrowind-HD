"""Game member 255, mwworld/cellstore.cpp: helper scripts of mods no longer keep whole cells loaded (v5.39, 2026-12-22).

    cd openmw-ps3 && python3 -B ../claude/v539/park/build255.py control          (WSL: reproduces 5.38's member)
    cd openmw-ps3 && python3 -B ../claude/v539/park/build255.py NAME             (the new unit)

Three mods attach a small script to people from their global script and leave it there, and the save keeps it:
  scripts/npcschedule_npc.lua      NPC Schedule, at night and in bad weather (ensureScript attaches it again when needed)
  scripts/watercraft/follower.lua  the boats, everybody near a boat under way (follower-scan.lua attaches it again)
  scripts/ps3aura/actor_hit.lua    AURA, everybody near the player while a taunt option is on (global.lua attaches it again
                                   since 5.39: claude/v539/release/stage)
Cell parking v6 refuses a cell in which somebody carries a script that only a global script attaches, so every such cell
stayed loaded for good: 26 to 28 cells with about 6,000 objects on the console (pulls 20261222-003500Z, -033220Z), 24 cells
with 5,856 in the two-hour soak, and each of them was written out in vain once a minute.

None of the three does anything without data of its own, so they are now dropped from the parked state like the built-in
actor scripts, unless one holds data (LUAD, LUAT, LUAC): then the cell stays loaded as before, and so does a cell in which
somebody with a script is hidden while NPC Schedule's is present. Scripts of other mods are refused as before.
Not kept in the parked state on purpose: script ids are translated by the loaded save's list when they are read back
(ScriptsConfiguration::mapId), which is only right for ids that come from that save.
Switch file USRDIR/config/park-schedule-off: as in 5.38.
The census line names what still holds cells: held=<script id>:<cells>, with "d" behind the id when it is the script's data.

Source: 5.38's member (claude-cell-search-v515-a = claude/v510/park e + claude/v515/cellsearch), then EDITS.
build255_a.py is the first version (NPC Schedule only, unit claude-cell-parking-v539-a, never linked).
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
    # Beside the reason of a refusal, and forgotten with it.
    ("""            static std::unordered_map<const CellStore*, unsigned char> cells;
            return cells;
        }
""", """            static std::unordered_map<const CellStore*, unsigned char> cells;
            return cells;
        }

        // Claude v5.39, for the census: the script a cell was refused for: twice its id, plus one when it holds data.
        std::unordered_map<const CellStore*, std::int32_t>& ps3HeldBy()
        {
            static std::unordered_map<const CellStore*, std::int32_t> held;
            return held;
        }
"""),
    ("""            ps3RefusedCells().erase(cell);
""", """            ps3RefusedCells().erase(cell);
            ps3HeldBy().erase(cell);
"""),
    # The switch, beside the one for all scripts.
    ("""        // One flag per Lua script id: true for a script that only a global script can attach (CUSTOM with no
""", """        // Claude v5.39 (claude/v539/park): scripts that a mod's global script attaches to people, that do nothing without
        // data of their own, and that the mod attaches again whenever it needs somebody. They do not keep a cell loaded.
        constexpr const char* sPs3HelperNames[]
            = { "scripts/npcschedule_npc.lua", "scripts/watercraft/follower.lua", "scripts/ps3aura/actor_hit.lua" };
        std::vector<bool> sPs3Helpers;          // one flag per script id; empty with USRDIR/config/park-schedule-off
        int sPs3ScheduleScript = -1;            // the first of them, whose mod also hides people
        std::size_t sPs3HelperParks = 0;        // parked cells in which somebody carried one
        std::size_t sPs3HelpersDropped = 0;     // how many were dropped

        bool ps3ParkHelpers()
        {
            std::FILE* const marker = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/park-schedule-off", "rb");
            if (marker != nullptr)
                std::fclose(marker);
            return marker == nullptr;
        }

        // One flag per Lua script id: true for a script that only a global script can attach (CUSTOM with no
"""),
    ("""                    custom.resize(conf.size());
""", """                    custom.resize(conf.size());
                    if (ps3ParkHelpers())
                        sPs3Helpers.resize(conf.size());
"""),
    ("""                            && script.mRecords.empty() && script.mRefs.empty();
                        count += custom[i] ? 1 : 0;
                    }
                    std::printf("OPENMW_PS3_CELL_PARK_LUA schema=1 scripts=%llu custom_only=%llu\\n",
                        static_cast<unsigned long long>(conf.size()), static_cast<unsigned long long>(count));
""", """                            && script.mRecords.empty() && script.mRefs.empty();
                        if (custom[i] && !sPs3Helpers.empty())
                            for (const char* const name : sPs3HelperNames)
                                if (script.mScriptPath.value() == name)
                                {
                                    custom[i] = false;
                                    sPs3Helpers[i] = true;
                                    ++helpers;
                                    if (name == sPs3HelperNames[0])
                                        sPs3ScheduleScript = static_cast<int>(i);
                                }
                        count += custom[i] ? 1 : 0;
                    }
                    std::printf("OPENMW_PS3_CELL_PARK_LUA schema=1 scripts=%llu custom_only=%llu helpers=%llu schedule=%d\\n",
                        static_cast<unsigned long long>(conf.size()), static_cast<unsigned long long>(count),
                        static_cast<unsigned long long>(helpers), sPs3ScheduleScript);
"""),
    ("""                    std::size_t count = 0;
                    for (std::size_t i = 0; i < conf.size(); ++i)
""", """                    std::size_t count = 0, helpers = 0;
                    for (std::size_t i = 0; i < conf.size(); ++i)
"""),
    ("""                    custom.clear();
""", """                    custom.clear();
                    sPs3Helpers.clear();
                    sPs3ScheduleScript = -1;
"""),
    ("""        unsigned char ps3StripLuaScripts(std::string& blob, const std::vector<bool>& custom, std::size_t& stripped)
        {
            stripped = 0;
""", """        // helpers: how many of them were sPs3HelperNames'; schedule: NPC Schedule's among them; holder: the script a
        // refusal is about, -1 for none.
        unsigned char ps3StripLuaScripts(std::string& blob, const std::vector<bool>& custom, std::size_t& stripped,
            std::size_t& helpers, bool& schedule, int& holder)
        {
            stripped = 0;
            helpers = 0;
            schedule = false;
            holder = -1;
"""),
    ("""                    if (id >= custom.size() || custom[id])
                        return Ps3RefuseLuaCustom;
""", """                    holder = static_cast<int>(id);
                    if (id >= custom.size() || custom[id])
                        return Ps3RefuseLuaCustom;
                    if (id < sPs3Helpers.size() && sPs3Helpers[id])
                    {
                        ++helpers;
                        schedule = schedule || holder == sPs3ScheduleScript;
                    }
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
""", """        std::size_t stripped = 0, helpers = 0;
        if (lua)
        {
            bool schedule = false;
            int holder = -1;
            unsigned char reason
                = ps3StripLuaScripts(blob, ps3CustomOnlyScripts(mStore), stripped, helpers, schedule, holder);
            // NPC Schedule must find whom it has hidden again. Their script holds data, which is refused already; this
            // is for a save in which that data got lost.
            if (reason == Ps3Parkable && schedule && hidden)
            {
                reason = Ps3RefuseLuaCustom;
                holder = sPs3ScheduleScript;
            }
            if (reason != Ps3Parkable)
            {
                ps3HeldBy()[this] = holder * 2 + (reason == Ps3RefuseLuaState ? 1 : 0);
                return refuse(reason);
            }
        }
"""),
    ("""        ps3RefusedCells().erase(this);
        sPs3ParkedBytes += bytes;
""", """        ps3RefusedCells().erase(this);
        ps3HeldBy().erase(this);
        sPs3ParkedBytes += bytes;
"""),
    ("""            ++sPs3LuaParks;
            sPs3LuaStripped += stripped;
""", """            ++sPs3LuaParks;
            sPs3LuaStripped += stripped;
            if (helpers != 0)
                ++sPs3HelperParks;
            sPs3HelpersDropped += helpers;
"""),
    ("""            const auto& refused = ps3RefusedCells();
            model->forEachLoadedCellStore([&](CellStore& cell) {
""", """            const auto& refused = ps3RefusedCells();
            std::pair<std::int32_t, unsigned> held[8] = {};     // script and data flag as in ps3HeldBy, cells
            model->forEachLoadedCellStore([&](CellStore& cell) {
"""),
    ("""                if (kind == static_cast<int>(WhyRefused) + static_cast<int>(Ps3RefuseMoved))
                {
""", """                if (kind == static_cast<int>(WhyRefused) + static_cast<int>(Ps3RefuseLuaState)
                    || kind == static_cast<int>(WhyRefused) + static_cast<int>(Ps3RefuseLuaCustom))
                    if (const auto by = ps3HeldBy().find(&cell); by != ps3HeldBy().end())
                        for (auto& slot : held)
                            if (slot.second == 0 || slot.first == by->second)
                            {
                                slot.first = by->second;
                                ++slot.second;
                                break;
                            }
                if (kind == static_cast<int>(WhyRefused) + static_cast<int>(Ps3RefuseMoved))
                {
"""),
    ("""            for (const Top& slot : top)
                if (slot.cell != nullptr && used > 0 && used < static_cast<int>(sizeof(line)))
""", """            if (sPs3HelperParks != 0 && used > 0 && used < static_cast<int>(sizeof(line)))
                used += std::snprintf(line + used, sizeof(line) - used, " helpers=%llu/%llu",
                    static_cast<unsigned long long>(sPs3HelperParks),
                    static_cast<unsigned long long>(sPs3HelpersDropped));
            for (const auto& slot : held)
                if (slot.second != 0 && used > 0 && used < static_cast<int>(sizeof(line)))
                    used += std::snprintf(line + used, sizeof(line) - used, " held=%d%s:%u", static_cast<int>(slot.first >> 1),
                        (slot.first & 1) != 0 ? "d" : "", slot.second);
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
                   description="Helper scripts of three mods without data do not keep a cell loaded; config/park-schedule-off: as before",
                   linked=False)
    (target / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, after, flush=True)


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
