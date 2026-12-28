// Host test: the new whole-file read against the old one, on seekable, archive-like and unseekable streams.
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <string>
#include <streambuf>
namespace Files { using IStreamPtr = std::unique_ptr<std::istream>; }
struct FileHandle { Files::IStreamPtr mFilePtr; std::string mFileName; };
namespace sol { struct object { std::string s; }; template <class T> object make_object(void*, T v) { return {std::move(v)}; } }
using lua_State = void;
void printLargeDataMessage(FileHandle&, size_t) {}
size_t getBytesLeftInStream(Files::IStreamPtr& file)
{
    auto oldPos = file->tellg();
    file->seekg(0, std::ios_base::end);
    auto newPos = file->tellg();
    file->seekg(oldPos, std::ios_base::beg);
    return newPos - oldPos;
}
sol::object oldRead(lua_State* lua, FileHandle& file)
{
    std::ostringstream os;
    if (file.mFilePtr && file.mFilePtr->peek() != EOF)
        os << file.mFilePtr->rdbuf();
    auto result = os.str();
    return sol::make_object<std::string>(lua, std::move(result));
}
#include "read.gen.inc"
struct Dribble : std::streambuf   // no positions, a few bytes at a time
{
    std::string data; size_t at = 0; char buf[7];
    explicit Dribble(std::string d) : data(std::move(d)) {}
    int underflow() override
    {
        if (at >= data.size()) return traits_type::eof();
        size_t n = std::min(sizeof(buf), data.size() - at);
        data.copy(buf, n, at); at += n; setg(buf, buf, buf + n);
        return traits_type::to_int_type(buf[0]);
    }
};
struct Owner : std::istream { Dribble d; explicit Owner(std::string s) : std::istream(nullptr), d(std::move(s)) { rdbuf(&d); } };
int main()
{
    std::mt19937 r(5);
    int n = 0;
    for (int i = 0; i < 6000; ++i)
    {
        const size_t size = i < 50 ? i % 5 : r() % (i % 40 ? 5000 : 700000);
        std::string data(size, 0);
        for (auto& c : data) c = char(r());
        const int kind = r() % 3, before = size ? r() % (size + 1) : 0, state = r() % 9;
        const std::string path = "vfs-test.tmp";
        if (kind == 0) { std::ofstream(path, std::ios::binary) << data; }
        const auto open = [&]() -> Files::IStreamPtr {
            if (kind == 0) return std::make_unique<std::ifstream>(path, std::ios::binary);
            if (kind == 1) return std::make_unique<std::istringstream>(data, std::ios::binary);
            return std::make_unique<Owner>(data);
        };
        FileHandle a{open(), ""}, b{open(), ""};
        for (FileHandle* h : {&a, &b})
        {
            std::string skip(before, 0);
            h->mFilePtr->read(skip.data(), before);
            if (state == 0) h->mFilePtr->setstate(std::ios::failbit);
            if (state == 1) h->mFilePtr->setstate(std::ios::eofbit);
        }
        for (int again = 0; again < 2; ++again)
        {
            const std::string x = oldRead(nullptr, a).s, y = readFile(nullptr, b).s;
            assert(x == y);
            assert(a.mFilePtr->rdstate() == b.mFilePtr->rdstate());
            assert(kind == 2 || a.mFilePtr->tellg() == b.mFilePtr->tellg());
            if (again == 0 && state > 1) assert(x == data.substr(before));
        }
        ++n;
    }
    FileHandle none{nullptr, ""};
    assert(readFile(nullptr, none).s.empty());
    std::printf("PASS %d files, 3 kinds of streams\n", n);
    std::remove("vfs-test.tmp");
}
