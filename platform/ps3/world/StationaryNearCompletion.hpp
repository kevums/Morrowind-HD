#pragma once

namespace OpenMWPS3::World
{
    // The resident target still bounds ordinary stationary/far settling.
    // Finishing the near set is the only additional reason to keep loading.
    constexpr bool stationaryNearCompletionRequired(bool armed, unsigned residents,
        unsigned target, bool legacyWork, bool pendingNear)
    {
        return armed && residents >= target && !legacyWork && pendingNear;
    }

    constexpr bool stationaryCandidateAllowed(bool nearOnly, bool nearMixedDetail)
    {
        return !nearOnly || nearMixedDetail;
    }
}
