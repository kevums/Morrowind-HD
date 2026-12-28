#pragma once

#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>

namespace OpenMWPS3::OSG
{
    enum class LeafPhase : unsigned
    {
        Entry, StateEnter, Route, Geometry, Bindings, Raster, Lighting, View,
        Indices, DrawPrepare, SinkEmit, StateExit, Count
    };

    // Local to one serialized world callback. Phases do not overlap; sink
    // emission includes downstream shader/resource work. No GPU waits.
    struct LeafPhaseTotals
    {
        static constexpr unsigned Count = static_cast<unsigned>(LeafPhase::Count);
        std::array<std::uint64_t, Count> usecs {};
        std::array<unsigned, Count> entries {};
        std::uint64_t totalUsecs = 0;
        unsigned leaves = 0;
        unsigned active = 0;
        bool valid = true;

        void report(unsigned frame) const
        {
            constexpr std::array<const char*, Count> Names {
                "entry", "state_enter", "route", "geometry", "bindings", "raster", "lighting", "view",
                "indices", "draw_prepare", "sink_emit", "state_exit"
            };
            std::printf("OPENMW_PS3_WP1338_LEAF_PHASES schema=1 osg_frame=%u valid=%u active=%u leaves=%u total_us=%llu",
                frame, valid && active == 0 ? 1U : 0U, active, leaves,
                static_cast<unsigned long long>(totalUsecs));
            for (unsigned i = 0; i < Count; ++i)
                std::printf(" %s_us=%llu %s_entries=%u", Names[i],
                    static_cast<unsigned long long>(usecs[i]), Names[i], entries[i]);
            std::printf("\n");
        }
    };

    struct LeafPhaseClock
    {
        static std::int64_t now()
        {
            return std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now().time_since_epoch()).count();
        }
    };

    template <class Clock = LeafPhaseClock>
    class BasicLeafPhaseScope
    {
    public:
        explicit BasicLeafPhaseScope(LeafPhaseTotals* totals) : mTotals(totals)
        {
            if (mTotals == nullptr) return;
            if (mTotals->active++ != 0) mTotals->valid = false;
            ++mTotals->entries[static_cast<unsigned>(mPhase)];
            mLast = Clock::now();
        }

        void mark(LeafPhase next)
        {
            if (mTotals == nullptr) return;
            sample();
            mPhase = next;
            ++mTotals->entries[static_cast<unsigned>(mPhase)];
        }

        ~BasicLeafPhaseScope()
        {
            if (mTotals == nullptr) return;
            sample();
            mTotals->totalUsecs += mTotal;
            ++mTotals->leaves;
            --mTotals->active;
        }

        BasicLeafPhaseScope(const BasicLeafPhaseScope&) = delete;
        BasicLeafPhaseScope& operator=(const BasicLeafPhaseScope&) = delete;

    private:
        void sample()
        {
            const auto tick = Clock::now();
            if (tick < mLast) mTotals->valid = false;
            else
            {
                const auto elapsed = static_cast<std::uint64_t>(tick - mLast);
                mTotals->usecs[static_cast<unsigned>(mPhase)] += elapsed;
                mTotal += elapsed;
            }
            mLast = tick;
        }
        LeafPhaseTotals* mTotals;
        LeafPhase mPhase = LeafPhase::Entry;
        std::int64_t mLast = 0;
        std::uint64_t mTotal = 0;
    };

    using LeafPhaseScope = BasicLeafPhaseScope<>;
}
