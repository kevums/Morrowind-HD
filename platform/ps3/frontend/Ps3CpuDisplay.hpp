#ifndef OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_CPU_DISPLAY_HPP
#define OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_CPU_DISPLAY_HPP

#include "../input/PreGamePageRenderer.hpp"
#include "../rsx/RsxContext.hpp"

#include <array>
#include <cstdint>

namespace OpenMWPS3::Frontend
{
    class Ps3CpuDisplay
    {
    public:
        Ps3CpuDisplay() = default;
        ~Ps3CpuDisplay();

        Ps3CpuDisplay(const Ps3CpuDisplay&) = delete;
        Ps3CpuDisplay& operator=(const Ps3CpuDisplay&) = delete;

        bool initialize();
        Input::PreGamePixelSurface acquireFrame();
        bool present();
        Rsx::RsxContextHandle releaseRsxContext();
        void shutdown();

        std::uint32_t width() const noexcept { return mWidth; }
        std::uint32_t height() const noexcept { return mHeight; }
        std::int32_t lastNativeResult() const noexcept
        {
            return mLastNativeResult;
        }
        const char* lastStage() const noexcept { return mLastStage; }
        std::int32_t videoConfirmationResult() const noexcept
        {
            return mVideoConfirmationResult;
        }
        std::uint8_t videoConfirmationObservedState() const noexcept
        {
            return mVideoConfirmationObservedState;
        }
        std::uint8_t videoConfirmationObservedResolution() const noexcept
        {
            return mVideoConfirmationObservedResolution;
        }
        bool videoConfirmationStateAccepted() const noexcept
        {
            return mVideoConfirmationStateAccepted;
        }
        bool videoConfirmationResolutionMatched() const noexcept
        {
            return mVideoConfirmationResolutionMatched;
        }
        bool videoConfirmationAccepted() const noexcept
        {
            return mVideoConfirmationAccepted;
        }

    private:
        struct FrameBuffer
        {
            std::uint32_t* pixels = nullptr;
            std::uint32_t offset = 0;
        };

        std::array<FrameBuffer, 2> mFrameBuffers {};
        gcmContextData* mContext = nullptr;
        void* mHostMemory = nullptr;
        std::uint32_t mWidth = 0;
        std::uint32_t mHeight = 0;
        std::uint32_t mPitch = 0;
        std::uint8_t mRenderIndex = 0;
        std::uint32_t mCompletionValue = 1;
        std::int32_t mLastNativeResult = 0;
        std::int32_t mVideoConfirmationResult = -1;
        const char* mLastStage = "cold";
        std::uint8_t mVideoConfirmationObservedState = 0;
        std::uint8_t mVideoConfirmationObservedResolution = 0;
        bool mVideoConfirmationStateAccepted = false;
        bool mVideoConfirmationResolutionMatched = false;
        bool mVideoConfirmationAccepted = false;
        bool mInitialized = false;
        bool mFlipPending = false;

        bool fail(const char* stage, std::int32_t result);
        void releaseFrameBuffers();
        void resetDisplayState();
        void waitForFlip();
        void waitForIdle();
    };
}

#endif
