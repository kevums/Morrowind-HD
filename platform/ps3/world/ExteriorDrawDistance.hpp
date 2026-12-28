#pragma once

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::World
{
    struct ExteriorDrawDistance
    {
        static constexpr float Minimum = 2048.f;
        static constexpr float Maximum = 4096.f;
        static float bounded(float requested)
        {
            return std::isfinite(requested) ? std::clamp(requested, Minimum, Maximum) : Minimum;
        }
        static float activation(float requested, float qualityLimit)
        {
            return std::min(bounded(requested), bounded(qualityLimit));
        }
        static void constrainFog(float requested, float& start, float& end)
        {
            const float limit = bounded(requested);
            end = std::isfinite(end) && end > 0.f ? std::min(end, limit) : limit;
            start = std::isfinite(start) ? std::clamp(start, 0.f, end * 0.75f) : 0.f;
        }
    };

    // A broken mesh must not permanently occupy the first slot of every batch.
    // Retry transient failures, while allowing the rest of the scene to settle.
    struct ExteriorInsertRetry
    {
        float remaining = 0.f;
        void update(float seconds)
        {
            if (std::isfinite(seconds) && seconds > 0.f)
                remaining = std::max(0.f, remaining - seconds);
        }
        bool ready() const { return remaining <= 0.f; }
        void failed() { remaining = 2.f; }
        void reset() { remaining = 0.f; }
    };
}
