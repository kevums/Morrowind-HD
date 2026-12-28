"""Host test of the changed strip function: the shipped (5.38) and the new one, both cut out of their real sources, on every
cell record of real saves (class: host fixture).

    python3 -B make.py WORKDIR SAVE...          (WSL; writes WORKDIR/test.cpp, builds it, runs it on the saves)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DIAG = ROOT / 'openmw-ps3/artifacts/diagnostics'


def cut(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a)]


def functions(folder):
    text = (DIAG / folder / 'cellstore.cpp').read_text(encoding='utf-8').replace('\r\n', '\n')
    return dict(
        little=cut(text, '        std::uint32_t ps3LittleEndian32(', '        // The blob is a TES3 header'),
        payload=cut(text, '        bool ps3ParkedPayload(', '        std::uint64_t ps3ParkNowUs()'),
        reasons=cut(text, '        enum Ps3Refusal : unsigned char', '        const char* const sPs3RefusalNames'),
        strip=cut(text, '        unsigned char ps3StripLuaScripts(', '    bool CellStore::ps3IsParked()').rsplit('    }\n', 1)[0])


old, new = functions('claude-cell-search-v515-a'), functions('claude-cell-parking-v539-b')
assert old['payload'] == new['payload'] and old['reasons'] == new['reasons'] and old['little'] == new['little']
SOURCE = """#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
""" + new['little'] + new['payload'] + new['reasons'] + """
namespace shipped {
""" + old['strip'] + """}
namespace fixed {
std::vector<bool> sPs3Helpers;
int sPs3ScheduleScript = -1;
""" + new['strip'] + """}
static void put32(std::string& s, std::uint32_t v) { for (int i = 0; i < 4; ++i) s.push_back(static_cast<char>((v >> (8 * i)) & 0xff)); }
static std::string blobOf(const std::string& refs)
{
    std::string b = "TES3"; put32(b, 8); put32(b, 0); put32(b, 0); b += "HEDRxxxx";
    b += "CSTA"; put32(b, refs.size()); put32(b, 0); put32(b, 0); return b + refs;
}
struct Expect { bool data = false; std::size_t helpers = 0, luas = 0; bool other = false, schedule = false; std::string without; int want = Ps3Parkable, holder = -1; };
// The reference answer, written separately from the function under test. Order matters: the first script or data in the way decides.
static Expect expect(const std::string& refs, int schedule, const std::vector<bool>& custom, const std::vector<bool>& helpers)
{
    Expect e;
    int last = -1;
    for (std::size_t p = 0; p < refs.size();)
    {
        const std::string name = refs.substr(p, 4);
        std::uint32_t n = 0, id = 0;
        for (int i = 3; i >= 0; --i) n = (n << 8) | static_cast<unsigned char>(refs[p + 4 + i]);
        if (name == "LUAS")
        {
            for (int i = 3; i >= 0; --i) id = (id << 8) | static_cast<unsigned char>(refs[p + 8 + i]);
            ++e.luas;
            last = static_cast<int>(id);
            const bool helper = id < helpers.size() && helpers[id];
            if (helper) ++e.helpers;
            if (last == schedule) e.schedule = true;
            if (!helper && (id >= custom.size() || custom[id])) { e.other = true; if (e.want == Ps3Parkable) { e.want = Ps3RefuseLuaCustom; e.holder = last; } }
        }
        else
        {
            if (name.compare(0, 2, "LU") == 0) { e.data = true; if (e.want == Ps3Parkable) { e.want = Ps3RefuseLuaState; e.holder = last; } }
            e.without += refs.substr(p, 8 + n);
        }
        p += 8 + n;
    }
    return e;
}
int main(int argc, char** argv)
{
    int bad = 0;
    for (int a = 1; a < argc; ++a)
    {
        std::ifstream in(argv[a], std::ios::binary);
        const std::string d((std::istreambuf_iterator<char>(in)), {});
        int schedule = -1; std::uint32_t count = 0;
        std::vector<bool> before, after, helpers;       // custom-only as shipped, custom-only now, helper scripts
        std::vector<std::string> refs;
        for (std::size_t at = 0; at + 16 <= d.size();)
        {
            const std::size_t size = ps3LittleEndian32(d, at + 4), end = at + 16 + size;
            if (d.compare(at, 4, "LUAM") == 0)
                for (std::size_t p = at + 16; p + 8 <= end;)
                {
                    const std::size_t n = ps3LittleEndian32(d, p + 4);
                    if (d.compare(p, 4, "LUAP") == 0)
                    {
                        std::string path = d.substr(p + 8, n);
                        while (!path.empty() && path.back() == '\\0') path.pop_back();
                        // The scripts of this game that nothing but a global script attaches (CUSTOM in the .omwscripts files)
                        bool helper = false, only = false;
                        for (const char* name : { "scripts/npcschedule_npc.lua", "scripts/watercraft/follower.lua", "scripts/ps3aura/actor_hit.lua" })
                            helper = helper || path == name;
                        for (const char* name : { "scripts/omw/console/local.lua", "scripts/inventoryextenderredone/autoequip.lua",
                                 "scripts/watercraft/passenger.lua", "scripts/watercraft/test-follower.lua", "scripts/watercraft/ripple-source.lua" })
                            only = only || path == name;
                        before.push_back(helper || only); after.push_back(only); helpers.push_back(helper);
                        if (path == "scripts/npcschedule_npc.lua") schedule = static_cast<int>(count);
                        ++count;
                    }
                    p += 8 + n;
                }
            if (d.compare(at, 4, "CSTA") == 0)
            {   // the references start at the first OBJE; what stands before it is the cell's own state
                std::size_t p = at + 16;
                while (p + 8 <= end && d.compare(p, 4, "OBJE") != 0) p += 8 + ps3LittleEndian32(d, p + 4);
                refs.push_back(d.substr(p, end - p));
            }
            at = end;
        }
        std::size_t cells = 0, refusedBefore = 0, refusedAfter = 0, freed = 0, people = 0, bytesIn = 0, bytesOut = 0, wrong = 0;
        for (const std::string& r : refs)
        {
            ++cells;
            const Expect e = expect(r, schedule, after, helpers);
            // the shipped function
            std::string b1 = blobOf(r); std::size_t s1 = 0;
            const unsigned char r1 = shipped::ps3StripLuaScripts(b1, before, s1);
            // the new one with its switch file: as shipped, byte for byte
            std::string b2 = blobOf(r); std::size_t s2 = 0, p2 = 0; bool q2 = false; int h2 = -1;
            fixed::sPs3ScheduleScript = -1; fixed::sPs3Helpers.clear();
            const unsigned char r2 = fixed::ps3StripLuaScripts(b2, before, s2, p2, q2, h2);
            if (r1 != r2 || b1 != b2 || s1 != s2 || p2 != 0 || q2) { ++wrong; std::printf("  switch: cell %zu differs\\n", cells); }
            // the new one
            std::string b3 = blobOf(r); std::size_t s3 = 0, p3 = 0; bool q3 = false; int h3 = -1;
            fixed::sPs3ScheduleScript = schedule; fixed::sPs3Helpers = helpers;
            const unsigned char r3 = fixed::ps3StripLuaScripts(b3, after, s3, p3, q3, h3);
            if (r3 != e.want) { ++wrong; std::printf("  cell %zu: reason %d, expected %d\\n", cells, r3, e.want); }
            if (r3 != Ps3Parkable && h3 != e.holder) { ++wrong; std::printf("  cell %zu: held by %d, expected %d\\n", cells, h3, e.holder); }
            if (r3 == Ps3Parkable && (b3 != blobOf(e.without) || s3 != e.luas || p3 != e.helpers || q3 != e.schedule)) { ++wrong; std::printf("  cell %zu: wrong bytes\\n", cells); }
            if (r3 != Ps3Parkable && b3 != blobOf(r)) { ++wrong; std::printf("  cell %zu: refused but changed\\n", cells); }
            if (e.helpers == 0 && (r1 != r3 || b1 != b3)) { ++wrong; std::printf("  cell %zu without the script differs\\n", cells); }
            refusedBefore += r1 != Ps3Parkable; refusedAfter += r3 != Ps3Parkable;
            if (r1 != Ps3Parkable && r3 == Ps3Parkable) { ++freed; people += p3; bytesIn += blobOf(r).size(); bytesOut += b3.size(); }
        }
        bad += wrong != 0;
        std::printf("%s script=%d cells=%zu refused %zu -> %zu, let go %zu (%zu people, %zu -> %zu bytes), errors %zu\\n",
            std::strrchr(argv[a], '/') + 1, schedule, cells, refusedBefore, refusedAfter, freed, people, bytesIn, bytesOut, wrong);
    }
    // made-up edge cases
    struct Case { const char* name; std::string refs; unsigned char want; };
    const auto sub = [](const char* n, const std::string& v) { std::string s = n; put32(s, v.size()); return s + v; };
    const auto id = [](std::uint32_t v) { std::string s; put32(s, v); return s; };
    const std::string obj = sub("OBJE", id(1));
    std::vector<bool> custom(10, false); custom[7] = true;
    fixed::sPs3ScheduleScript = 5; fixed::sPs3Helpers.assign(10, false); fixed::sPs3Helpers[5] = fixed::sPs3Helpers[3] = true;
    const Case cases[] = {
        { "script alone", obj + sub("LUAS", id(5)), Ps3Parkable },
        { "with data", obj + sub("LUAS", id(5)) + sub("LUAD", "abc"), Ps3RefuseLuaState },
        { "with a timer", obj + sub("LUAS", id(5)) + sub("LUAT", std::string(9, '\\0')), Ps3RefuseLuaState },
        { "beside another mod's", obj + sub("LUAS", id(5)) + sub("LUAS", id(7)), Ps3RefuseLuaCustom },
        { "unknown id", obj + sub("LUAS", id(10)), Ps3RefuseLuaCustom },
        { "id -1", obj + sub("LUAS", id(0xffffffffu)), Ps3RefuseLuaCustom },
        { "cut off", obj + sub("LUAS", id(5)).substr(0, 10), Ps3RefuseBlob },
        { "empty", std::string(), Ps3Parkable },
        { "another helper", obj + sub("LUAS", id(3)), Ps3Parkable },
        { "another helper's data", obj + sub("LUAS", id(3)) + sub("LUAD", "abc"), Ps3RefuseLuaState },
        { "both helpers, one person", obj + sub("LUAS", id(3)) + sub("LUAS", id(5)), Ps3Parkable },
        { "second person has data", obj + sub("LUAS", id(5)) + obj + sub("LUAS", id(5)) + sub("LUAD", "x"), Ps3RefuseLuaState },
    };
    for (const Case& c : cases)
    {
        std::string b = blobOf(c.refs); std::size_t s = 0, p = 0; bool q = false; int h = -1;
        const unsigned char r = fixed::ps3StripLuaScripts(b, custom, s, p, q, h);
        const bool ok = r == c.want; bad += !ok;
        std::printf("case %-24s reason %d expected %d %s\\n", c.name, r, c.want, ok ? "ok" : "WRONG");
    }
    std::printf(bad ? "FAILED\\n" : "PASSED\\n");
    return bad != 0;
}
"""
work = Path(sys.argv[1])
work.mkdir(parents=True, exist_ok=True)
(work / 'test.cpp').write_text(SOURCE)
subprocess.run(['g++', '-std=c++20', '-O1', '-g', '-fsanitize=address,undefined', '-Wall', '-o', str(work / 'test'), str(work / 'test.cpp')], check=True)
sys.exit(subprocess.run([str(work / 'test'), *sys.argv[2:]]).returncode)
