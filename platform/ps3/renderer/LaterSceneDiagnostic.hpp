#pragma once

#include <array>
#include <atomic>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    // Independent of the original sixteen-frame census and eighth-frame image.
    // These are later observations, never an assertion that loading has settled.
    struct LaterSceneDiagnostic
    {
        static constexpr std::array<std::uint32_t, 3> SamplePasses { 32, 96, 192 };
        std::atomic<bool> enabled { false };
        std::atomic<std::uint32_t> postWindowMainPasses { 0 };

        void reset(bool requested)
        {
            enabled = requested;
            postWindowMainPasses = 0;
            mLastFrame = 0;
            mCaptureFrame = 0;
            mCaptureOrdinal = 0;
        }

        std::uint32_t beginPass(std::uint32_t frame, bool active, bool mainScene,
            std::uint32_t earlyMainFrames, std::uint32_t earlyLastFrame)
        {
            if (!enabled.load() || !active || !mainScene || earlyMainFrames != 16
                || frame == 0 || frame <= earlyLastFrame || postWindowMainPasses.load() >= SamplePasses.back()
                || mLastFrame.exchange(frame) == frame)
                return 0;
            const auto count = ++postWindowMainPasses;
            for (std::uint32_t i = 0; i < SamplePasses.size(); ++i)
                if (count == SamplePasses[i])
                    return i + 1;
            return 0;
        }

        void finishPass(std::uint32_t frame, std::uint32_t ordinal, bool terrainSubmitted)
        {
            if (!enabled.load() || !terrainSubmitted || ordinal == 0 || ordinal > SamplePasses.size()
                || frame != mLastFrame.load() || postWindowMainPasses.load() != SamplePasses[ordinal - 1])
                return;
            mCaptureFrame = frame;
            mCaptureOrdinal = ordinal;
        }

        std::uint32_t takeCaptureRequest(std::uint32_t frame)
        {
            const auto ordinal = mCaptureOrdinal.exchange(0);
            return enabled.load() && frame == mCaptureFrame.load() ? ordinal : 0;
        }

    private:
        std::atomic<std::uint32_t> mLastFrame { 0 };
        std::atomic<std::uint32_t> mCaptureFrame { 0 };
        std::atomic<std::uint32_t> mCaptureOrdinal { 0 };
    };

    inline LaterSceneDiagnostic laterSceneDiagnostic;
}
