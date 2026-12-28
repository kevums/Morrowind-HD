#pragma once
// Claude 2026-12-22 (v5.37): the list of all game files in about a fifth of its memory.
//
// VFS::Manager kept its 21,500 paths in a std::map: 2.5 MiB of tree nodes and strings. Here they stand one after the
// other in sorted order, each without the part it shares with the one before it; every sixteenth is whole, so that a
// search can jump there. Paths compare as std::string_view does, byte by byte and unsigned.
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace ClaudeFiles
{
    // Stored: an unsigned type that holds every pointer (32 bits on the PS3).
    template <class File, class Stored>
    class Index
    {
    public:
        static constexpr std::size_t Run = 16;

        void clear() { *this = Index(); }
        std::size_t size() const { return mFiles.size(); }
        std::size_t bytes() const
        {
            return mText.capacity() + mFiles.capacity() * sizeof(Stored) + mStarts.capacity() * sizeof(std::uint32_t);
        }
        // Room for exactly what `add` will be given.
        void reserve(std::size_t files, std::size_t text)
        {
            mFiles.reserve(files);
            mStarts.reserve(files / Run + 1);
            mText.reserve(text);
        }
        // What one more path takes, given the one before it (empty: the path starts a run).
        static std::size_t room(std::string_view path, std::string_view before)
        {
            const std::size_t same = shared(path, before);
            return width(same) + width(path.size() - same) + path.size() - same;
        }
        // In ascending order, each path once.
        void add(std::string_view path, File* file)
        {
            if (mFiles.size() % Run == 0)
            {
                mStarts.push_back(static_cast<std::uint32_t>(mText.size()));
                mLast.clear();
            }
            else if (!(std::string_view(mLast) < path))
                throw std::logic_error("file index out of order");
            const std::size_t same = shared(path, mLast);
            number(same);
            number(path.size() - same);
            mText.insert(mText.end(), path.begin() + static_cast<std::ptrdiff_t>(same), path.end());
            mLast.assign(path);
            const auto value = reinterpret_cast<std::uintptr_t>(file);
            if (static_cast<Stored>(value) != value)
                throw std::logic_error("file index: pointer out of range");
            mFiles.push_back(static_cast<Stored>(value));
        }
        void finish()
        {
            std::string().swap(mLast);
            mText.shrink_to_fit();
        }

        File* file(std::size_t at) const { return reinterpret_cast<File*>(static_cast<std::uintptr_t>(mFiles[at])); }
        File* find(std::string_view path) const
        {
            bool equal = false;
            const std::size_t at = lower(path, equal);
            return equal ? file(at) : nullptr;
        }
        // How many paths come before this one: std::map::lower_bound as a number.
        std::size_t lower(std::string_view path) const
        {
            bool equal = false;
            return lower(path, equal);
        }
        // each(std::string& path, File*) for the paths [first, last).
        template <class Each>
        void walk(std::size_t first, std::size_t last, Each&& each) const
        {
            if (first >= last)
                return;
            std::string path;
            const unsigned char* at = mText.data() + mStarts[first / Run];
            for (std::size_t i = first / Run * Run; i < last; ++i)
            {
                const std::size_t same = number(at), rest = number(at);
                path.resize(same);
                path.append(reinterpret_cast<const char*>(at), rest);
                at += rest;
                if (i >= first)
                    each(static_cast<const std::string&>(path), file(i));
            }
        }

    private:
        static std::size_t shared(std::string_view a, std::string_view b)
        {
            const std::size_t most = a.size() < b.size() ? a.size() : b.size();
            std::size_t n = 0;
            while (n < most && a[n] == b[n])
                ++n;
            return n;
        }
        // 0..254 in one byte, up to 65535 in three.
        static std::size_t width(std::size_t value) { return value < 255 ? 1 : 3; }
        void number(std::size_t value)
        {
            if (value < 255)
                mText.push_back(static_cast<unsigned char>(value));
            else if (value < 65536)
            {
                mText.push_back(255);
                mText.push_back(static_cast<unsigned char>(value >> 8));
                mText.push_back(static_cast<unsigned char>(value & 255));
            }
            else
                throw std::logic_error("file index: path too long");
        }
        static std::size_t number(const unsigned char*& at)
        {
            const std::size_t value = *at++;
            if (value < 255)
                return value;
            const std::size_t high = *at++, low = *at++;
            return high << 8 | low;
        }
        // Path number `run * Run`, whole.
        std::string_view head(std::size_t run) const
        {
            const unsigned char* at = mText.data() + mStarts[run];
            number(at);
            const std::size_t length = number(at);
            return std::string_view(reinterpret_cast<const char*>(at), length);
        }
        std::size_t lower(std::string_view path, bool& equal) const
        {
            // The last run whose head is not greater.
            std::size_t low = 0, high = mStarts.size();
            while (low < high)
            {
                const std::size_t middle = (low + high) / 2;
                if (path < head(middle))
                    high = middle;
                else
                    low = middle + 1;
            }
            if (low == 0)
                return 0;
            const std::size_t first = (low - 1) * Run, end = first + Run < size() ? first + Run : size();
            const unsigned char* at = mText.data() + mStarts[low - 1];
            // `fits`: how much of `path` the current entry starts with. Entries ascend, and none so far was equal or
            // greater, so one that shares more than that with its predecessor is smaller, too, and one that shares
            // less is greater.
            std::size_t fits = 0;
            for (std::size_t i = first; i < end; ++i)
            {
                const std::size_t same = number(at), rest = number(at);
                const char* text = reinterpret_cast<const char*>(at);
                at += rest;
                if (i != first)
                {
                    if (same > fits)
                        continue;
                    if (same < fits)
                        return i;
                }
                std::size_t n = 0;
                while (n < rest && fits < path.size() && text[n] == path[fits])
                {
                    ++n;
                    ++fits;
                }
                if (n == rest)
                {
                    if (fits == path.size())
                    {
                        equal = true;
                        return i;
                    }
                    continue;   // a beginning of `path`
                }
                if (fits == path.size() || static_cast<unsigned char>(path[fits]) < static_cast<unsigned char>(text[n]))
                    return i;
            }
            return end;
        }

        std::vector<unsigned char> mText;
        std::vector<Stored> mFiles;
        std::vector<std::uint32_t> mStarts;
        std::string mLast;
    };
}
