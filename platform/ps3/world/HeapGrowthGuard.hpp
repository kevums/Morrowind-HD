#pragma once

#include <cstdint>
#include <limits>

namespace OpenMWPS3::World
{
    // Match WP962's 128 KiB regions. Heap reuse never calls sbrk; guard only
    // growth, leaving system pages available for I/O and other LV2 users.
    struct HeapGrowthGuard
    {
        static constexpr std::uint64_t Region = 128U * 1024;
        static constexpr std::uint64_t Reserve = 2U * 1024 * 1024;

        static bool allow(int query, std::uint32_t available, std::int64_t increment)
        {
            if (increment <= 0) return true;
            const auto bytes = static_cast<std::uint64_t>(increment);
            const auto rounded = ((bytes + Region - 1) / Region) * Region;
            return query == 0 && available >= Reserve && rounded <= available - Reserve;
        }
    };
}
