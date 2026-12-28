#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

#include "ExteriorHeapBudget.hpp"
#include "HeapGrowthGuard.hpp"

namespace OpenMWPS3::World
{
    // One persisted distance drives visibility and preparation. The preparation
    // band lies beyond the visible fog endpoint; retirement has separate hysteresis.
    struct ExteriorTraversal
    {
        static constexpr float Minimum = 2048.f;
        static constexpr float Maximum = 6144.f;
        static constexpr float PhysicsRadius = 2048.f;
        static constexpr float PhysicsRetirement = 2816.f;
        static constexpr float Preparation = 768.f;
        static constexpr float Retirement = 768.f;
        static constexpr float SweepSeconds = .25f;
        static constexpr std::int64_t WorkMicroseconds = 4000;
        static constexpr unsigned MaximumBatch = 12;
        static constexpr std::uint32_t SystemReserve = HeapGrowthGuard::Reserve;

        static float distance(float requested)
        {
            return std::isfinite(requested) ? std::clamp(requested, Minimum, Maximum) : 4096.f;
        }
        static float loadRadius(float requested) { return distance(requested) + Preparation; }
        static float retireRadius(float requested) { return loadRadius(requested) + Retirement; }
        static void fog(float requested, float& start, float& end)
        {
            const float limit = distance(requested);
            // Preserve weather/underwater semantics; exterior fair-weather fog
            // finishes at the actual selected visibility, not the old 1,229-unit cap.
            end = std::isfinite(end) && end > 0.f ? std::min(end, limit) : limit;
            start = std::isfinite(start) ? std::clamp(start, 0.f, end * .65f) : 0.f;
        }
        static std::uint64_t reusable(const ExteriorHeapSnapshot& heap)
        {
            if (heap.query != 0 || heap.arena > 256ULL * 1024 * 1024 || heap.free > heap.arena)
                return 0;
            // Count reusable malloc blocks once, alongside kernel pages. A
            // percentage discount makes an unchanged amount of free memory
            // appear to shrink permanently after the allocator grows its arena.
            // This is an aggregate budget, not a contiguous-allocation promise:
            // failed real insertions keep their bounded retry path. The 2 MiB
            // kernel floor and 8/12 MiB aggregate reserves remain independent.
            return std::min<std::uint64_t>(heap.free, 12ULL * 1024 * 1024);
        }
        static bool admit(const ExteriorHeapSnapshot& heap, bool preparingOnly)
        {
            // Arena growth can leave fewer than 4 MiB of unmapped pages even
            // after unloading frees more than 10 MiB inside malloc. Preserve
            // system pages, but admit reuse against the same aggregate budget.
            if (heap.query != 0 || heap.kernelFree < SystemReserve
                || heap.arena > 256ULL * 1024 * 1024 || heap.free > heap.arena)
                return false;
            const std::uint64_t reserve = (preparingOnly ? 12ULL : 8ULL) * 1024 * 1024;
            return heap.kernelFree + reusable(heap) >= reserve;
        }
    };
}
