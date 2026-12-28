#pragma once

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>

namespace OpenMWPS3::World
{
    // Streaming owns this limit. Rendering uses the same limit for the fog,
    // including when the hardware cannot afford the user's maximum distance.
    inline std::atomic<float> exteriorWorkingSetRadius { 2048.f };

    class ExteriorWorkingSet
    {
    public:
        static constexpr float MinimumRadius = 1536.f;
        static constexpr std::uint32_t PressureBytes = 12U * 1024 * 1024;
        static constexpr std::uint32_t RecoveryBytes = 16U * 1024 * 1024;

        float radius() const { return mRadius; }
        bool update(float elapsed, float requested, int memoryResult, std::uint32_t kernelFree)
        {
            const float old = mRadius;
            requested = std::isfinite(requested) ? std::clamp(requested, 2048.f, 4096.f) : 2048.f;
            elapsed = std::isfinite(elapsed) ? std::clamp(elapsed, 0.f, .5f) : 0.f;
            mRadius = std::min(mRadius, requested);
            mSinceReduction += elapsed;
            if (memoryResult != 0 || kernelFree < PressureBytes)
            {
                mRecoveryTime = 0.f;
                if (mSinceReduction >= .5f)
                {
                    mRadius = std::max(MinimumRadius, mRadius - 256.f);
                    mSinceReduction = 0.f;
                }
            }
            else if (kernelFree >= RecoveryBytes)
            {
                mRecoveryTime += elapsed;
                if (mRecoveryTime >= 2.f)
                {
                    mRadius = std::min(requested, mRadius + 128.f);
                    mRecoveryTime = 0.f;
                }
            }
            else
                mRecoveryTime = 0.f;
            return old != mRadius;
        }

        static float fogLimit(float radius)
        {
            return std::clamp(std::isfinite(radius) ? radius : MinimumRadius,
                MinimumRadius, 4096.f) * .8f;
        }
        static void constrainFog(float radius, float& start, float& end)
        {
            const float limit = fogLimit(radius);
            end = std::isfinite(end) && end > 0.f ? std::min(end, limit) : limit;
            start = std::isfinite(start) ? std::clamp(start, 0.f, end * .65f) : 0.f;
        }

    private:
        float mRadius = 2048.f;
        float mSinceReduction = .5f;
        float mRecoveryTime = 0.f;
    };
}
