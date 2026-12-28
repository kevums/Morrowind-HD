#pragma once

#include <cstdint>

namespace OpenMWPS3::World
{
    // Owned by the scene thread. Recovery is limited to one attempt per explicit
    // exterior entry; a permanently blocked update must not flush every frame.
    class ExteriorTransitionRecovery
    {
    public:
        struct Memory
        {
            int result = -1;
            std::uint32_t available = 0;
        };
        struct Admission
        {
            Memory before;
            Memory after;
            bool recovered = false;
            bool allowed = false;
        };

        void begin()
        {
            ++mGeneration;
            mRecoveryAvailable = true;
        }
        std::uint32_t generation() const { return mGeneration; }

        template <class Query, class Reclaim>
        Admission admit(std::uint32_t floor, Query&& query, Reclaim&& reclaim)
        {
            Admission result;
            result.before = result.after = query();
            if (result.before.result == 0 && result.before.available < floor && mRecoveryAvailable)
            {
                // Consume before calling reclaim, including if it throws.
                mRecoveryAvailable = false;
                result.recovered = true;
                reclaim();
                result.after = query();
            }
            result.allowed = result.after.result == 0 && result.after.available >= floor;
            return result;
        }

    private:
        std::uint32_t mGeneration = 0;
        bool mRecoveryAvailable = false;
    };
}
