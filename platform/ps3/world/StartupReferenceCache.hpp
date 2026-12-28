#pragma once

#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <new>
#include <string_view>
#if defined(__PSL1GHT__)
#include <sys/systime.h>
#endif

namespace OpenMWPS3::World
{
    // A negative hint only: a possible match always takes the original lookup.
    // Storage and cell-pointer keys live only within synchronous New Game startup.
    class StartupReferenceCache
    {
    public:
        static constexpr std::size_t Slots = 4096;
        struct Entry
        {
            const void* cell = nullptr;
            const void* contexts = nullptr;
            std::uint32_t contextCount = 0;
            bool complete = false;
            std::uint32_t bits[32] {};
        };
        static_assert(sizeof(Entry) * Slots <= 640 * 1024);
        struct Stats
        {
            std::uint64_t queries = 0, negatives = 0, maybeHits = 0, builds = 0;
            std::uint64_t published = 0, abandoned = 0, collisions = 0, names = 0, errors = 0;
            bool allocated = false;
        };
        using Allocate = Entry* (*)();
        static Entry* allocateEntries() noexcept { return new (std::nothrow) Entry[Slots] {}; }
        explicit StartupReferenceCache(Allocate allocate = allocateEntries) noexcept : mAllocate(allocate) {}

        // StringRefId uses ASCII case-insensitive equality. Leave high bytes and
        // embedded NULs unchanged, and hash the complete view (no interning).
        static std::uint32_t fingerprint(std::string_view name) noexcept
        {
            std::uint32_t hash = 2166136261u;
            for (unsigned char c : name)
            {
                if (c >= 'A' && c <= 'Z') c += 'a' - 'A';
                hash = (hash ^ c) * 16777619u;
            }
            return hash;
        }
        static void add(Entry& entry, std::uint32_t hash) noexcept
        {
            for (unsigned shift : {0u, 10u})
            {
                const auto bit = (hash >> shift) & 1023u;
                entry.bits[bit >> 5] |= std::uint32_t(1) << (bit & 31);
            }
        }
        static bool maybe(const Entry& entry, std::uint32_t hash) noexcept
        {
            for (unsigned shift : {0u, 10u})
            {
                const auto bit = (hash >> shift) & 1023u;
                if (!(entry.bits[bit >> 5] & (std::uint32_t(1) << (bit & 31)))) return false;
            }
            return true;
        }
        static std::size_t slot(const void* cell) noexcept
        {
            auto value = reinterpret_cast<std::uintptr_t>(cell);
            value ^= value >> 4;
            value ^= value >> 13;
            value ^= value >> 23;
            return value & (Slots - 1);
        }
        bool active() const noexcept { return mActive; }
        const Stats& stats() const noexcept { return mStats; }
        std::string_view observe(std::string_view name) noexcept
        {
            if (mCollector)
            {
                add(*mCollector, fingerprint(name));
                ++mStats.names;
            }
            return name;
        }

        class Scope
        {
        public:
            explicit Scope(StartupReferenceCache& cache) noexcept : mCache(cache), mOwner(!cache.mActive)
            {
                if (mOwner)
                {
                    const int saved = errno;
                    cache.mActive = true;
                    cache.mStats = {};
                    cache.mEntries = cache.mAllocate();
                    cache.mStats.allocated = cache.mEntries != nullptr;
#if defined(__PSL1GHT__)
                    mBegin = sysGetSystemTime();
#endif
                    errno = saved;
                }
            }
            ~Scope()
            {
                if (mOwner)
                {
                    const int saved = errno;
                    delete[] mCache.mEntries;
                    mCache.mEntries = nullptr;
                    mCache.mCollector = nullptr;
                    mCache.mActive = false;
#if defined(__PSL1GHT__)
                    mCache.writeSummary(mBegin, sysGetSystemTime());
#endif
                    errno = saved;
                }
            }
            Scope(const Scope&) = delete;
            Scope& operator=(const Scope&) = delete;
        private:
            StartupReferenceCache& mCache;
            bool mOwner;
#if defined(__PSL1GHT__)
            std::uint64_t mBegin = 0;
#endif
        };

        class Probe
        {
        public:
            Probe(StartupReferenceCache& cache, const void* cell, const void* contexts,
                std::size_t contextCount, std::string_view id, bool stringId = true) noexcept
                : mCache(cache), mPrevious(cache.mCollector)
            {
                cache.mCollector = nullptr;
                if (!cache.mActive || !cache.mEntries || mPrevious || !stringId || contextCount > UINT32_MAX)
                    return;
                ++cache.mStats.queries;
                Entry& entry = cache.mEntries[slot(cell)];
                if (entry.cell != cell || entry.contexts != contexts || entry.contextCount != contextCount)
                {
                    cache.mStats.collisions += entry.cell != nullptr;
                    entry = {};
                    entry.cell = cell;
                    entry.contexts = contexts;
                    entry.contextCount = static_cast<std::uint32_t>(contextCount);
                }
                if (entry.complete)
                {
                    mAbsent = !maybe(entry, fingerprint(id));
                    if (mAbsent) ++cache.mStats.negatives;
                    else ++cache.mStats.maybeHits;
                    return;
                }
                // An early match or failed previous scan must never publish a
                // partial filter. Begin a new complete scan, retaining its key.
                for (auto& bits : entry.bits) bits = 0;
                mEntry = &entry;
                cache.mCollector = mEntry;
                ++cache.mStats.builds;
            }
            bool definitelyAbsent() const noexcept { return mAbsent; }
            void failed() noexcept { mFailed = true; ++mCache.mStats.errors; }
            void complete() noexcept
            {
                if (mEntry && !mFailed && !mPublished)
                {
                    mEntry->complete = true;
                    mPublished = true;
                    ++mCache.mStats.published;
                }
            }
            ~Probe()
            {
                if (mEntry && !mPublished) ++mCache.mStats.abandoned;
                mCache.mCollector = mPrevious;
            }
            Probe(const Probe&) = delete;
            Probe& operator=(const Probe&) = delete;
        private:
            StartupReferenceCache& mCache;
            Entry* mPrevious = nullptr;
            Entry* mEntry = nullptr;
            bool mAbsent = false, mFailed = false, mPublished = false;
        };

    private:
#if defined(__PSL1GHT__)
        void writeSummary(std::uint64_t begin, std::uint64_t end) noexcept
        {
            if (std::FILE* out = std::fopen("/dev_hdd0/tmp/openmw_ps3_w1413_reference_cache.txt", "wb"))
            {
                std::setvbuf(out, nullptr, _IONBF, 0);
                std::fprintf(out, "OPENMW_PS3_STARTUP_REF_CACHE schema=1 begin_us=%llu end_us=%llu "
                    "allocated=%u bytes=%u released=1 queries=%llu negatives=%llu maybe=%llu builds=%llu "
                    "published=%llu abandoned=%llu collisions=%llu names=%llu errors=%llu\n",
                    static_cast<unsigned long long>(begin), static_cast<unsigned long long>(end),
                    mStats.allocated ? 1u : 0u, static_cast<unsigned>(sizeof(Entry) * Slots),
                    static_cast<unsigned long long>(mStats.queries), static_cast<unsigned long long>(mStats.negatives),
                    static_cast<unsigned long long>(mStats.maybeHits), static_cast<unsigned long long>(mStats.builds),
                    static_cast<unsigned long long>(mStats.published), static_cast<unsigned long long>(mStats.abandoned),
                    static_cast<unsigned long long>(mStats.collisions), static_cast<unsigned long long>(mStats.names),
                    static_cast<unsigned long long>(mStats.errors));
                std::fclose(out);
            }
        }
#endif
        Allocate mAllocate;
        Entry* mEntries = nullptr;
        Entry* mCollector = nullptr;
        Stats mStats;
        bool mActive = false;
    };

    inline StartupReferenceCache& startupReferenceCache()
    {
        static StartupReferenceCache cache;
        return cache;
    }
}
