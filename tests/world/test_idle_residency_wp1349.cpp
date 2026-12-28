#include <platform/ps3/world/StationaryNearCompletion.hpp>

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

namespace
{
#include "Constants.inc"
    namespace World = OpenMWPS3::World;
    enum class Work { Idle, Near, Ordinary, Rebalance, Wide, Movement };
    template <bool Fixed> struct Model
    {
        float mPs3ExteriorResidencyElapsed = 0;
        unsigned scans = 0, updates = 0, nearMissing = 14, farMissing = 43, residents = 128;
        unsigned available = 13 * 1024 * 1024;
        double now = 0;
        std::vector<double> checkedAt;
        std::vector<unsigned> batches;
        void step(float duration, Work work = Work::Idle)
        {
            now += duration;
#include "Timing.inc"
            ++scans; checkedAt.push_back(now);
            const bool wideSeydaNeenSettling = work == Work::Wide;
            const bool stationaryLocalSettling = work == Work::Ordinary || work == Work::Movement;
            const bool cameraViewRebalance = work == Work::Rebalance;
            const bool stationaryNearOnly = World::stationaryNearCompletionRequired(true, residents, 124,
                wideSeydaNeenSettling || stationaryLocalSettling || cameraViewRebalance,
                work == Work::Near && nearMissing != 0);
            if constexpr (Fixed)
            {
#include "CandidateIdle.inc"
            }
            else
            {
#include "LegacyIdle.inc"
            }
#include "ActiveReset.inc"
            ++updates;
            unsigned loaded = 0;
            while (loaded < 8 && nearMissing != 0 && available >= 8 * 1024 * 1024)
            { --nearMissing; ++residents; ++loaded; available -= 64 * 1024; }
            if (!stationaryNearOnly)
                while (loaded < 8 && farMissing != 0 && available >= 12 * 1024 * 1024)
                { --farMissing; ++residents; ++loaded; available -= 64 * 1024; }
            if (loaded) batches.push_back(loaded);
        }
    };

    void idleCadence()
    {
        for (const unsigned fps : {4, 30, 60, 120})
        {
            Model<false> old; Model<true> candidate;
            const float dt = 1.f / fps;
            for (unsigned frame = 0; frame < fps * 10; ++frame)
            { old.step(dt); candidate.step(dt); }
            assert(old.updates == 0 && candidate.updates == 0);
            assert(candidate.scans >= 37 && candidate.scans <= 40);
            for (std::size_t i = 1; i < candidate.checkedAt.size(); ++i)
            {
                const double period = candidate.checkedAt[i] - candidate.checkedAt[i - 1];
                assert(period >= ps3ExteriorResidencyUpdateSeconds - 1e-6);
                assert(period <= ps3ExteriorResidencyUpdateSeconds + dt + 1e-6);
            }
            assert(fps == 4 ? old.scans == candidate.scans : old.scans > 6 * candidate.scans);
            std::printf("WP1349_IDLE_COUNTS fps=%u old=%u candidate=%u seconds=10\n", fps, old.scans, candidate.scans);
        }
        Model<true> boundary;
        boundary.step(.125f); assert(boundary.scans == 0);
        boundary.step(.125f); assert(boundary.scans == 1);
        boundary.step(0); assert(boundary.scans == 1);
        boundary.step(1.f); assert(boundary.scans == 2 && boundary.mPs3ExteriorResidencyElapsed == 0);
    }

    void loadingAndResponse()
    {
        Model<true> complete;
        for (unsigned i = 0; i < 120; ++i) complete.step(1.f / 60, Work::Near);
        assert((complete.batches == std::vector<unsigned>{8, 6}));
        assert(complete.residents == 142 && complete.nearMissing == 0 && complete.farMissing == 43);
        // A reference enabled immediately after an idle scan is noticed within
        // the existing interval plus one frame, rather than being cached away.
        while (complete.mPs3ExteriorResidencyElapsed != 0) complete.step(1.f / 60);
        ++complete.nearMissing;
        const double enabled = complete.now;
        while (complete.nearMissing) complete.step(1.f / 60, Work::Near);
        assert(complete.now - enabled <= .25 + 1. / 60 + 1e-6 && complete.residents == 143);

        Model<true> blocked; blocked.available = 8 * 1024 * 1024 - 1;
        for (unsigned i = 0; i < 60; ++i) blocked.step(1.f / 60, Work::Near);
        assert(blocked.nearMissing == 14 && blocked.batches.empty() && blocked.updates <= 4);
        blocked.available = 13 * 1024 * 1024;
        for (unsigned i = 0; i < 60; ++i) blocked.step(1.f / 60, Work::Near);
        assert((blocked.batches == std::vector<unsigned>{8, 6}) && blocked.farMissing == 43);

        for (const auto work : {Work::Ordinary, Work::Rebalance, Work::Wide, Work::Movement})
        {
            Model<false> old; Model<true> candidate;
            old.nearMissing = candidate.nearMissing = 0;
            for (unsigned frame = 0; frame < 60; ++frame)
            { old.step(1.f / 60, work); candidate.step(1.f / 60, work); }
            assert(old.checkedAt == candidate.checkedAt && old.batches == candidate.batches);
            assert(candidate.updates > 0 && candidate.farMissing < 43);
        }
        Model<true> moved;
        moved.nearMissing = 0;
        moved.step(.25f); assert(moved.updates == 0);
        for (unsigned i = 0; i < 15; ++i) moved.step(1.f / 60, Work::Movement);
        assert(moved.updates == 1 && moved.farMissing < 43);
    }
}

int main()
{
    idleCadence(); loadingAndResponse();
    std::puts("WP1349_IDLE_CADENCE_HOST_PASS actual_fragments=1 rates=4,30,60,120 boundary=1 near_batches=8,6 enable_after_idle=1 memory_resume=1 active_cadence_preserved=1 movement_response_bounded=1");
}
