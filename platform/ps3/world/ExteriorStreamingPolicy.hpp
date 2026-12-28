#pragma once

#include <cmath>
#include <cstdint>

namespace OpenMWPS3::World
{
    struct ExteriorStreamingPolicy
    {
        static constexpr float UpdateSeconds = 0.05F;
        static constexpr unsigned PressureBatch = 4;
        static constexpr unsigned ReplacementBatch = 8;
        static constexpr std::int64_t BatchMicroseconds = 3000;
        static constexpr float ProtectedRadius = 1024.0F;
        static constexpr float ReplacementGap = 512.0F;

        // Replace farther scenery only for a nearer pending reference. The gap
        // prevents a stationary set from endlessly exchanging equally near items.
        static bool canReplace(float residentSquared, float pendingSquared,
            bool actor, bool collisionSkeleton)
        {
            if (actor || collisionSkeleton || !std::isfinite(residentSquared)
                || !std::isfinite(pendingSquared) || pendingSquared < 0.0F)
                return false;
            const float pendingLimit = std::sqrt(pendingSquared) + ReplacementGap;
            const float limit = pendingLimit > ProtectedRadius ? pendingLimit : ProtectedRadius;
            return residentSquared > limit * limit;
        }

        // Always allow one object: an individual insertion cannot be preempted.
        static bool batchComplete(unsigned activated, bool pressure, std::int64_t elapsed)
        {
            return activated != 0 && ((pressure && activated >= PressureBatch)
                || elapsed >= BatchMicroseconds);
        }
    };
}
