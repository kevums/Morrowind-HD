// The compact list against the original one: both are the same VFS::Manager class of edit.py's text; the second manager alive
// keeps the original map.
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <random>
#include <set>
#include <sstream>
#include <components/vfs/archive.hpp>
#include <components/vfs/file.hpp>
#include <components/vfs/manager.hpp>
#include <components/vfs/recursivedirectoryiterator.hpp>
bool claudeFilesOriginal = false;
#define CHECK(x) do { if (!(x)) { std::printf("WRONG line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

struct Fake : VFS::File
{
    std::string name;
    int number;
    Files::IStreamPtr open() override { return Files::IStreamPtr(new std::istringstream(name + "#" + std::to_string(number))); }
    std::filesystem::file_time_type getLastModified() const override
    {
        return std::filesystem::file_time_type(std::chrono::nanoseconds(number * 1000000007LL));
    }
    std::string getStem() const override { return "stem " + std::to_string(number); }
};
struct FakeArchive : VFS::Archive
{
    std::vector<Fake>& files;
    std::string label;
    FakeArchive(std::vector<Fake>& f, std::string l) : files(f), label(std::move(l)) {}
    void listResources(VFS::FileMap& out) override { for (Fake& f : files) out[VFS::Path::Normalized(f.name)] = &f; }
    bool contains(VFS::Path::NormalizedView name) const override
    {
        for (const Fake& f : files) if (VFS::Path::Normalized(f.name) == name) return true;
        return false;
    }
    std::string getDescription() const override { return label; }
};
template <class F> std::string answer(F&& f)
{
    try { return f(); } catch (const std::exception& e) { return std::string("throws ") + e.what(); }
}
std::string text(const Files::IStreamPtr& p)
{
    if (!p) return "none";
    std::stringstream s; s << p->rdbuf(); return s.str();
}
std::string list(const VFS::RecursiveDirectoryRange& r)
{
    std::string out;
    for (const VFS::Path::Normalized& p : r) { out += p.value(); out += '\n'; }
    return out;
}
int main(int argc, char** argv)
{
    std::map<std::string, std::vector<Fake>> archives;
    std::vector<std::string> order, all;
    std::ifstream in(argv[1]);
    std::string line;
    int number = 0;
    while (std::getline(in, line))
    {
        const auto tab = line.find('\t');
        const std::string where = line.substr(0, tab);
        if (!archives.count(where)) order.push_back(where);
        Fake f; f.name = line.substr(tab + 1); f.number = ++number;
        all.push_back(f.name);
        archives[where].push_back(std::move(f));
    }
    const unsigned rounds = argc > 2 ? std::atoi(argv[2]) : 1;
    std::size_t asked = 0;
    for (unsigned round = 0; round < rounds; ++round)
    {
        std::mt19937 rng(round * 977 + 5);
        auto pick = [&](std::size_t n) { return std::size_t(rng() % n); };
        // Round 0: the game's own archives. Later ones: random names of a tiny alphabet, long shared beginnings, long paths.
        std::vector<std::vector<Fake>> made;
        std::vector<std::string> names;
        if (round == 0)
        {
            for (const auto& o : order) made.push_back(archives[o]);
            names = all;
        }
        else
        {
            made.resize(1 + pick(4));
            const std::size_t count = round % 5 == 1 ? pick(40) : pick(3000);
            std::string base;
            for (std::size_t i = 0; i < count; ++i)
            {
                std::string n = base.substr(0, base.empty() ? 0 : pick(base.size() + 1));
                const std::size_t more = pick(12) == 0 ? 200 + pick(700) : pick(9);
                for (std::size_t k = 0; k < more; ++k) n += "aAbB/\\.\xe9\xff z_"[pick(12)];
                base = n;
                Fake f; f.name = n; f.number = int(i);
                names.push_back(n);
                made[pick(made.size())].push_back(f);
            }
        }
        claudeFilesOriginal = false;
        VFS::Manager compact, original;
        for (auto& m : made)
        {
            compact.addArchive(std::make_unique<FakeArchive>(m, "a" + std::to_string(&m - made.data())));
            original.addArchive(std::make_unique<FakeArchive>(m, "a" + std::to_string(&m - made.data())));
        }
        compact.buildIndex();
        claudeFilesOriginal = round & 1;
        original.buildIndex();   // the first manager owns the compact list; this one keeps the map
        CHECK(list(compact.getRecursiveDirectoryIterator()) == list(original.getRecursiveDirectoryIterator()));
        const std::size_t many = round == 0 ? names.size() * 3 : 4000;
        std::vector<std::pair<VFS::RecursiveDirectoryRange, std::string>> held;   // like a script's iterator
        for (std::size_t i = 0; i < many; ++i)
        {
            std::string n = names.empty() ? std::string() : names[round == 0 && i < names.size() ? i : pick(names.size())];
            switch (i < names.size() && round == 0 ? 0 : pick(8))
            {
                case 1: n = n.substr(0, pick(n.size() + 1)); break;
                case 2: n += char('a' + pick(26)); break;
                case 3: if (!n.empty()) n[pick(n.size())] = "ab/.\xff "[pick(6)]; break;
                case 4: if (!n.empty()) n.erase(pick(n.size()), 1); break;
                case 5: n = "\\" + n; break;
                default: break;
            }
            const VFS::Path::Normalized path(n);
            const VFS::Path::NormalizedView view(path);
            CHECK(compact.exists(path) == original.exists(path));
            CHECK(compact.exists(view) == original.exists(view));
            CHECK(text(compact.find(view)) == text(original.find(view)));
            CHECK(answer([&] { return text(compact.get(path)); }) == answer([&] { return text(original.get(path)); }));
            CHECK(answer([&] { return text(compact.get(view)); }) == answer([&] { return text(original.get(view)); }));
            CHECK(answer([&] { return compact.getStem(view); }) == answer([&] { return original.getStem(view); }));
            CHECK(answer([&] { return std::to_string(compact.getLastModified(view).time_since_epoch().count()); })
                == answer([&] { return std::to_string(original.getLastModified(view).time_since_epoch().count()); }));
            if (i % (round == 0 ? 401 : 23) == 0)
            {
                std::string part = n.substr(0, pick(n.size() + 1));
                if (!part.empty() && VFS::Path::Normalized(part).value().empty())
                {
                    // Only separators: the original changes the byte in front of an empty string there. On the PS3 that byte is the
                    // lowest one of the string's length, which gives "\0" and with it an empty list.
                    CHECK(list(compact.getRecursiveDirectoryIterator(std::string_view(part))).empty());
                    part.clear();
                }
                // The original adds 1 to the last byte; after 0xff that makes 0 and a range without an end. No file name ends so.
                while (!part.empty() && VFS::Path::Normalized(part).value().ends_with('\xff')) part.pop_back();
                if (!part.empty() && VFS::Path::Normalized(part).value().empty()) part.clear();
                const std::string want = list(original.getRecursiveDirectoryIterator(std::string_view(part)));
                const VFS::RecursiveDirectoryRange got = compact.getRecursiveDirectoryIterator(std::string_view(part));
                CHECK(list(got) == want);
                const VFS::Path::Normalized clean(part);
                CHECK(list(compact.getRecursiveDirectoryIterator(VFS::Path::NormalizedView(clean)))
                    == list(original.getRecursiveDirectoryIterator(VFS::Path::NormalizedView(clean))));
                if (held.size() < 60) held.emplace_back(got, want);
            }
            asked += 7;
        }
        for (const auto& [range, want] : held) CHECK(list(range) == want);
        if (round % 3 == 1)   // one more archive on top, built again without a reset
        {
            std::vector<Fake> more;
            for (std::size_t i = 0; i < names.size(); i += 5)
            {
                Fake f; f.name = names[i] + "+"; f.number = int(100000 + i);
                more.push_back(f);
                f.name = names[i]; f.number = int(200000 + i);   // the newer archive wins
                more.push_back(f);
            }
            compact.addArchive(std::make_unique<FakeArchive>(more, "more"));
            original.addArchive(std::make_unique<FakeArchive>(more, "more"));
            claudeFilesOriginal = false; compact.buildIndex(); original.buildIndex();
            CHECK(list(compact.getRecursiveDirectoryIterator()) == list(original.getRecursiveDirectoryIterator()));
            for (std::size_t i = 0; i < 500 && !names.empty(); ++i)
            {
                const VFS::Path::Normalized path(names[pick(names.size())] + (pick(2) ? "+" : ""));
                CHECK(text(compact.find(VFS::Path::NormalizedView(path))) == text(original.find(VFS::Path::NormalizedView(path))));
                const std::string part = path.value().substr(0, 1 + pick(path.value().size() + 1));
                if (part.empty() || part.back() == '\xff' || VFS::Path::Normalized(part).value().empty()) continue;
                CHECK(list(compact.getRecursiveDirectoryIterator(std::string_view(part)))
                    == list(original.getRecursiveDirectoryIterator(std::string_view(part))));
            }
            compact.reset(); original.reset();   // before `more` goes
        }
        if (round % 3 == 0)   // built again with fewer archives, as after a change of the data files
        {
            compact.reset(); original.reset();
            CHECK(list(compact.getRecursiveDirectoryIterator()).empty());
            if (!names.empty()) CHECK(!compact.exists(VFS::Path::Normalized(names[0])));
            compact.addArchive(std::make_unique<FakeArchive>(made[0], "a"));
            original.addArchive(std::make_unique<FakeArchive>(made[0], "a"));
            claudeFilesOriginal = false; compact.buildIndex(); original.buildIndex();
            CHECK(list(compact.getRecursiveDirectoryIterator()) == list(original.getRecursiveDirectoryIterator()));
        }
    }
    std::printf("all %zu answers equal, %u lists\n", asked, rounds);
}
