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


old, new = functions('claude-cell-search-v515-a'), functions('claude-cell-parking-v539-a')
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
int sPs3ScheduleScript = -1;
""" + new['strip'] + """}
static void put32(std::string& s, std::uint32_t v) { for (int i = 0; i < 4; ++i) s.push_back(static_cast<char>((v >> (8 * i)) & 0xff)); }
static std::string blobOf(const std::string& refs)
{
    std::string b = "TES3"; put32(b, 8); put32(b, 0); put32(b, 0); b += "HEDRxxxx";
    b += "CSTA"; put32(b, refs.size()); put32(b, 0); put32(b, 0); return b + refs;
}
struct Expect { bool data = false; std::size_t schedule = 0, luas = 0; bool other = false; std::string without; };
// The reference answer, written separately from the function under test.
static Expect expect(const std::string& refs, std::uint32_t schedule, const std::vector<bool>& custom)
{
    Expect e;
    for (std::size_t p = 0; p < refs.size();)
    {
        const std::string name = refs.substr(p, 4);
        std::uint32_t n = 0, id = 0;
        for (int i = 3; i >= 0; --i) n = (n << 8) | static_cast<unsigned char>(refs[p + 4 + i]);
        if (name == "LUAS")
        {
            for (int i = 3; i >= 0; --i) id = (id << 8) | static_cast<unsigned char>(refs[p + 8 + i]);
            ++e.luas;
            if (id == schedule) ++e.schedule; else if (id >= custom.size() || custom[id]) e.other = true;
        }
        else
        {
            if (name.compare(0, 2, "LU") == 0) e.data = true;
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
        std::uint32_t schedule = 0xffffffff, count = 0;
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
                        if (d.compare(p + 8, 29, "scripts/npcschedule_npc.lua", 27) == 0 || std::string(d, p + 8, 27) == "scripts/npcschedule_npc.lua")
                            schedule = count;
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
        // custom-only as the game counts it: NPC Schedule's (shipped rule); Watercraft's two are attached by it as well
        std::vector<bool> before(count, false), after(count, false);
        if (schedule < count) before[schedule] = true;
        std::size_t cells = 0, refusedBefore = 0, refusedAfter = 0, freed = 0, people = 0, bytesIn = 0, bytesOut = 0, wrong = 0;
        for (const std::string& r : refs)
        {
            ++cells;
            const Expect e = expect(r, schedule, after);
            // the shipped function
            std::string b1 = blobOf(r); std::size_t s1 = 0;
            const unsigned char r1 = shipped::ps3StripLuaScripts(b1, before, s1);
            // the new one with its switch file: as shipped, byte for byte
            std::string b2 = blobOf(r); std::size_t s2 = 0, p2 = 0;
            fixed::sPs3ScheduleScript = -1;
            const unsigned char r2 = fixed::ps3StripLuaScripts(b2, before, s2, p2);
            if (r1 != r2 || b1 != b2 || s1 != s2 || p2 != 0) { ++wrong; std::printf("  switch: cell %zu differs\\n", cells); }
            // the new one
            std::string b3 = blobOf(r); std::size_t s3 = 0, p3 = 0;
            fixed::sPs3ScheduleScript = static_cast<int>(schedule);
            const unsigned char r3 = fixed::ps3StripLuaScripts(b3, after, s3, p3);
            const unsigned char want = e.data ? Ps3RefuseLuaState : Ps3Parkable;
            if (r3 != want) { ++wrong; std::printf("  cell %zu: reason %d, expected %d\\n", cells, r3, want); }
            if (r3 == Ps3Parkable && (b3 != blobOf(e.without) || s3 != e.luas || p3 != e.schedule)) { ++wrong; std::printf("  cell %zu: wrong bytes\\n", cells); }
            if (r3 != Ps3Parkable && b3 != blobOf(r)) { ++wrong; std::printf("  cell %zu: refused but changed\\n", cells); }
            if (e.schedule == 0 && (r1 != r3 || b1 != b3)) { ++wrong; std::printf("  cell %zu without the script differs\\n", cells); }
            refusedBefore += r1 != Ps3Parkable; refusedAfter += r3 != Ps3Parkable;
            if (r1 != Ps3Parkable && r3 == Ps3Parkable) { ++freed; people += p3; bytesIn += blobOf(r).size(); bytesOut += b3.size(); }
        }
        bad += wrong != 0;
        std::printf("%s script=%u cells=%zu refused %zu -> %zu, let go %zu (%zu people, %zu -> %zu bytes), errors %zu\\n",
            std::strrchr(argv[a], '/') + 1, schedule, cells, refusedBefore, refusedAfter, freed, people, bytesIn, bytesOut, wrong);
    }
    // made-up edge cases
    struct Case { const char* name; std::string refs; unsigned char want; };
    const auto sub = [](const char* n, const std::string& v) { std::string s = n; put32(s, v.size()); return s + v; };
    const auto id = [](std::uint32_t v) { std::string s; put32(s, v); return s; };
    const std::string obj = sub("OBJE", id(1));
    std::vector<bool> custom(10, false); custom[7] = true;
    fixed::sPs3ScheduleScript = 5;
    const Case cases[] = {
        { "script alone", obj + sub("LUAS", id(5)), Ps3Parkable },
        { "with data", obj + sub("LUAS", id(5)) + sub("LUAD", "abc"), Ps3RefuseLuaState },
        { "with a timer", obj + sub("LUAS", id(5)) + sub("LUAT", std::string(9, '\\0')), Ps3RefuseLuaState },
        { "beside another mod's", obj + sub("LUAS", id(5)) + sub("LUAS", id(7)), Ps3RefuseLuaCustom },
        { "unknown id", obj + sub("LUAS", id(10)), Ps3RefuseLuaCustom },
        { "id -1", obj + sub("LUAS", id(0xffffffffu)), Ps3RefuseLuaCustom },
        { "cut off", obj + sub("LUAS", id(5)).substr(0, 10), Ps3RefuseBlob },
        { "empty", std::string(), Ps3Parkable },
        { "second person has data", obj + sub("LUAS", id(5)) + obj + sub("LUAS", id(5)) + sub("LUAD", "x"), Ps3RefuseLuaState },
    };
    for (const Case& c : cases)
    {
        std::string b = blobOf(c.refs); std::size_t s = 0, p = 0;
        const unsigned char r = fixed::ps3StripLuaScripts(b, custom, s, p);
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
