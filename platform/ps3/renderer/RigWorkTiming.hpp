#pragma once

#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>

namespace OpenMWPS3::Renderer
{
    struct RigWorkClock
    {
        static std::int64_t now()
        {
            return std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now().time_since_epoch()).count();
        }
    };

    // Diagnostic only. Windows are opened around the existing serial viewer
    // update/render traversals. No per-vertex clocks, allocations or GPU waits.
    template<class Clock = RigWorkClock>
    struct BasicRigWorkTiming
    {
        enum Phase : unsigned { Prelude, Bones, Matrices, Skin, Dirty, Apply, Cleanup, PhaseCount };
        enum Count : unsigned { CullCalls, Updated, Cached, Failed, BoundsCalls,
            BoneCount, Groups, Vertices, Normals, Tangents, CountCount };
        struct Data
        {
            std::array<std::atomic<std::uint64_t>, PhaseCount> phases {};
            std::array<std::atomic<std::uint64_t>, CountCount> counts {};
            std::atomic<std::uint64_t> cullUs { 0 }, boundsUs { 0 };
            std::atomic<bool> invalid { false };
            unsigned frame = 0;
            unsigned traversal = 0;
            bool visited = false;
        };
        inline static std::array<Data, 2> data {};
        inline static std::atomic<int> window { -1 };
        inline static std::atomic<unsigned> epoch { 0 }, activeScopes { 0 };

        class Window
        {
        public:
            Window(unsigned index, unsigned frame, unsigned traversal, bool enabled)
                : mIndex(index), mEnabled(enabled)
            {
                if (!enabled) return;
                const int previous = window.exchange(-1);
                auto& row = data[index];
                row.invalid = previous != -1 || activeScopes.load() != 0;
                if (previous >= 0) data[previous].invalid = true;
                ++epoch;
                for (auto& v : row.phases) v = 0;
                for (auto& v : row.counts) v = 0;
                row.cullUs = 0; row.boundsUs = 0;
                row.frame = frame; row.traversal = traversal; row.visited = true;
                window = static_cast<int>(index);
            }
            ~Window()
            {
                if (!mEnabled) return;
                if (window.exchange(-1) != static_cast<int>(mIndex) || activeScopes.load())
                    data[mIndex].invalid = true;
            }
            Window(const Window&) = delete;
            Window& operator=(const Window&) = delete;
        private:
            unsigned mIndex;
            bool mEnabled;
        };

        class Scope
        {
        public:
            Scope(unsigned traversal, bool bounds = false) : mBounds(bounds)
            {
                mWindow = window.load();
                if (mWindow < 0) return;
                mEpoch = epoch.load();
                const auto previous = activeScopes.fetch_add(1);
                mRow = &data[mWindow];
                if (previous || window.load() != mWindow || epoch.load() != mEpoch
                    || traversal != mRow->traversal) mRow->invalid = true;
                mStarted = mLast = Clock::now();
                mCounts[bounds ? BoundsCalls : CullCalls] = 1;
                if (!bounds) mCounts[Failed] = 1;
            }
            ~Scope()
            {
                if (!mRow) return;
                mark(mPhase);
                if (window.load() != mWindow || epoch.load() != mEpoch || mLast < mStarted)
                    mRow->invalid = true;
                else if (mBounds) mRow->boundsUs.fetch_add(mLast - mStarted);
                else
                {
                    mRow->cullUs.fetch_add(mLast - mStarted);
                    for (unsigned i = 0; i < PhaseCount; ++i) mRow->phases[i].fetch_add(mPhases[i]);
                }
                for (unsigned i = 0; i < CountCount; ++i) mRow->counts[i].fetch_add(mCounts[i]);
                --activeScopes;
            }
            void mark(Phase next)
            {
                if (!mRow) return;
                const auto tick = Clock::now();
                if (tick < mLast) mRow->invalid = true;
                else mPhases[mPhase] += tick - mLast;
                mLast = tick; mPhase = next;
            }
            void outcome(bool cached, std::uint64_t bones = 0)
            {
                if (!mRow) return;
                mCounts[Failed] = 0;
                mCounts[cached ? Cached : Updated] = 1;
                mCounts[BoneCount] = bones;
            }
            void group(std::uint64_t vertices, bool normals, bool tangents)
            {
                if (!mRow) return;
                ++mCounts[Groups]; mCounts[Vertices] += vertices;
                if (normals) mCounts[Normals] += vertices;
                if (tangents) mCounts[Tangents] += vertices;
            }
            Scope(const Scope&) = delete;
            Scope& operator=(const Scope&) = delete;
        private:
            Data* mRow = nullptr;
            int mWindow = -1;
            unsigned mEpoch = 0;
            bool mBounds;
            Phase mPhase = Prelude;
            std::int64_t mStarted = 0, mLast = 0;
            std::array<std::uint64_t, PhaseCount> mPhases {};
            std::array<std::uint64_t, CountCount> mCounts {};
        };

        static void report(unsigned sample, unsigned frame, unsigned endFrame, bool singleThreaded)
        {
            constexpr std::array<const char*, PhaseCount> PhaseNames {
                "prelude", "bones", "matrices", "skin", "dirty", "apply", "cleanup" };
            constexpr std::array<const char*, CountCount> CountNames {
                "cull_calls", "updated", "cached", "failed", "bounds_calls", "bones",
                "groups", "vertices", "normals", "tangents" };
            for (unsigned i = 0; i < data.size(); ++i)
            {
                const auto& row = data[i];
                const bool valid = singleThreaded && row.visited && row.frame == frame
                    && endFrame == frame && window.load() == -1 && !activeScopes.load() && !row.invalid.load();
                std::printf("OPENMW_PS3_WP1352_RIG_WORK schema=1 sample=%u frame=%u end_frame=%u "
                    "window=%s traversal=%u valid=%u active_scopes=%u cull_us=%llu bounds_us=%llu",
                    sample, frame, endFrame, i == 0 ? "update" : "render", row.traversal, valid ? 1U : 0U,
                    activeScopes.load(), static_cast<unsigned long long>(row.cullUs.load()),
                    static_cast<unsigned long long>(row.boundsUs.load()));
                for (unsigned j = 0; j < PhaseCount; ++j)
                    std::printf(" %s_us=%llu", PhaseNames[j], static_cast<unsigned long long>(row.phases[j].load()));
                for (unsigned j = 0; j < CountCount; ++j)
                    std::printf(" %s=%llu", CountNames[j], static_cast<unsigned long long>(row.counts[j].load()));
                std::printf("\n");
            }
        }
    };
    using RigWorkTiming = BasicRigWorkTiming<>;
}
