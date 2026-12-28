#include "Ps3CpuDisplay.hpp"

#include <algorithm>
#include <cstring>
#include <unistd.h>

#include <rsx/gcm_sys.h>
#include <rsx/mm.h>
#include <sysutil/video.h>

namespace OpenMWPS3::Frontend
{
    Ps3CpuDisplay::~Ps3CpuDisplay()
    {
        shutdown();
    }

    bool Ps3CpuDisplay::fail(const char* stage, std::int32_t result)
    {
        mLastStage = stage;
        mLastNativeResult = result;
        return false;
    }

    bool Ps3CpuDisplay::initialize()
    {
        if (mInitialized)
            return true;

        mHostMemory = Rsx::allocateContextHostMemory();
        if (mHostMemory == nullptr)
            return fail("allocate_host_memory", -1);
        std::memset(mHostMemory, 0, Rsx::ContextHostMemoryBytes);

        std::int32_t result = rsxInit(&mContext,
            Rsx::ContextCommandBufferBytes,
            Rsx::ContextHostMemoryBytes, mHostMemory);
        if (result != 0 || mContext == nullptr)
            return fail("rsx_init", result != 0 ? result : -1);

        videoState state {};
        result = videoGetState(VIDEO_PRIMARY, 0, &state);
        if (result != 0
            || (state.state != 0 && state.state != VIDEO_STATE_ENABLED))
            return fail("video_get_state", result != 0 ? result : -1);

        videoResolution resolution {};
        result = videoGetResolution(state.displayMode.resolution, &resolution);
        if (result != 0 || resolution.width < 640 || resolution.height < 360)
            return fail("video_get_resolution", result != 0 ? result : -1);
        mWidth = resolution.width;
        mHeight = resolution.height;
        mPitch = mWidth * sizeof(std::uint32_t);

        videoConfiguration configuration {};
        configuration.resolution = state.displayMode.resolution;
        configuration.format = VIDEO_BUFFER_FORMAT_XRGB;
        configuration.aspect = state.displayMode.aspect;
        configuration.pitch = mPitch;
        // The SDOJ native presenter proved this conservative transition on
        // physical PS3: retire RSX work before changing scanout, then query
        // the configured mode before registering buffers against it.
        waitForIdle();
        result = videoConfigure(VIDEO_PRIMARY, &configuration, nullptr, 1);
        if (result != 0)
            return fail("video_configure", result);
        result = videoGetState(VIDEO_PRIMARY, 0, &state);
        mVideoConfirmationResult = result;
        mVideoConfirmationObservedState = state.state;
        mVideoConfirmationObservedResolution = state.displayMode.resolution;
        mVideoConfirmationStateAccepted = result == 0
            && (state.state == VIDEO_STATE_DISABLED
                || state.state == VIDEO_STATE_ENABLED);
        mVideoConfirmationResolutionMatched = result == 0
            && state.displayMode.resolution == configuration.resolution;
        // Physical WP1162 returned a successful query with a transient state
        // or resolution mismatch here. A successful videoConfigure is the
        // authoritative transition, matching the nonfatal confirmation rule
        // already used by the OpenMW RSX renderer since WP940.
        mVideoConfirmationAccepted = true;

        const std::size_t frameBytes
            = static_cast<std::size_t>(mPitch) * mHeight;
        for (std::uint8_t index = 0; index < mFrameBuffers.size(); ++index)
        {
            FrameBuffer& frame = mFrameBuffers[index];
            frame.pixels = static_cast<std::uint32_t*>(
                rsxMemalign(64, frameBytes));
            if (frame.pixels == nullptr)
                return fail("allocate_frame_buffer", -1);
            // XRGB is scanout-native here; a zero word is unambiguously black
            // on both the physical PS3 and RPCS3. The former low-byte 0xff
            // clear appeared as solid blue before the first OpenMW frame.
            std::fill_n(frame.pixels,
                frameBytes / sizeof(std::uint32_t), 0x00000000U);
            result = rsxAddressToOffset(frame.pixels, &frame.offset);
            if (result != 0)
                return fail("frame_buffer_offset", result);
            result = gcmSetDisplayBuffer(index, frame.offset, mPitch,
                mWidth, mHeight);
            if (result != 0)
                return fail("set_display_buffer", result);
        }

        gcmSetFlipMode(GCM_FLIP_VSYNC);
        gcmResetFlipStatus();
        mLastStage = "ready";
        mLastNativeResult = 0;
        mInitialized = true;
        return true;
    }

    Input::PreGamePixelSurface Ps3CpuDisplay::acquireFrame()
    {
        if (!mInitialized)
            return {};
        waitForFlip();
        return { mFrameBuffers[mRenderIndex].pixels, mWidth, mHeight,
            static_cast<std::uint32_t>(mPitch / sizeof(std::uint32_t)) };
    }

    bool Ps3CpuDisplay::present()
    {
        if (!mInitialized || mContext == nullptr || mFlipPending)
            return fail("present_state", -1);
        __asm__ volatile("sync" : : : "memory");
        const std::int32_t result = gcmSetFlip(mContext, mRenderIndex);
        if (result != 0)
            return fail("set_flip", result);
        rsxFlushBuffer(mContext);
        gcmSetWaitFlip(mContext);
        mFlipPending = true;
        mRenderIndex ^= 1U;
        return true;
    }

    void Ps3CpuDisplay::waitForFlip()
    {
        if (!mFlipPending)
            return;
        while (gcmGetFlipStatus() != 0)
            usleep(200);
        gcmResetFlipStatus();
        mFlipPending = false;
    }

    void Ps3CpuDisplay::waitForIdle()
    {
        if (mContext == nullptr)
            return;
        rsxFinish(mContext, mCompletionValue++);
    }

    void Ps3CpuDisplay::releaseFrameBuffers()
    {
        for (FrameBuffer& frame : mFrameBuffers)
        {
            if (frame.pixels != nullptr)
                rsxFree(frame.pixels);
            frame = {};
        }
    }

    void Ps3CpuDisplay::resetDisplayState()
    {
        mContext = nullptr;
        mHostMemory = nullptr;
        mWidth = 0;
        mHeight = 0;
        mPitch = 0;
        mRenderIndex = 0;
        mCompletionValue = 1;
        mInitialized = false;
        mFlipPending = false;
    }

    Rsx::RsxContextHandle Ps3CpuDisplay::releaseRsxContext()
    {
        if (!mInitialized || mContext == nullptr || mHostMemory == nullptr)
            return {};
        waitForFlip();
        waitForIdle();
        Rsx::RsxContextHandle handle;
        handle.context = mContext;
        handle.hostMemory = mHostMemory;
        handle.commandBufferBytes = Rsx::ContextCommandBufferBytes;
        handle.hostMemoryBytes = Rsx::ContextHostMemoryBytes;
        for (std::size_t index = 0; index < mFrameBuffers.size(); ++index)
        {
            FrameBuffer& frame = mFrameBuffers[index];
            handle.displayBuffers[index] = {
                frame.pixels,
                frame.offset,
                mPitch,
                static_cast<std::uint16_t>(mWidth),
                static_cast<std::uint16_t>(mHeight),
            };
            // Ownership transfers with the still-live GCM registration. The
            // renderer will reuse or replace it before any rsxFree call.
            frame = {};
        }
        resetDisplayState();
        return handle;
    }

    void Ps3CpuDisplay::shutdown()
    {
        if (mContext != nullptr)
        {
            waitForFlip();
            waitForIdle();
        }
        releaseFrameBuffers();
        Rsx::releaseContextHostMemory(mHostMemory);
        resetDisplayState();
    }
}
