#if !defined(__PSL1GHT__)
#error "The legacy GL/RSX command sink is only for PSL1GHT Cell builds"
#endif

#include "LegacyGlRsxCommandSink.hpp"

#include "RsxRenderDevice.hpp"
#include "../compat/LegacyGlAbi.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>

extern "C"
{
    void APIENTRY glClear(GLbitfield mask);
    void APIENTRY glClearColor(GLfloat r, GLfloat g, GLfloat b, GLfloat a);
    void APIENTRY glClearDepth(GLdouble depth);
    void APIENTRY glClearStencil(GLint stencil);
    void APIENTRY glDisable(GLenum capability);
    void APIENTRY glEnable(GLenum capability);
    void APIENTRY glFinish();
    void APIENTRY glFlush();
    GLenum APIENTRY glGetError();
    void APIENTRY glScissor(GLint x, GLint y, GLsizei width, GLsizei height);
    void APIENTRY glViewport(GLint x, GLint y, GLsizei width, GLsizei height);
}

namespace OpenMWPS3::Rsx
{
    namespace
    {
        constexpr std::uint32_t SupportedClearMask
            = GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT;

        std::uint8_t colorByte(float value)
        {
            const float clamped = std::clamp(value, 0.0F, 1.0F);
            return static_cast<std::uint8_t>(clamped * 255.0F + 0.5F);
        }

        std::uint32_t packColor(const float color[4])
        {
            return (static_cast<std::uint32_t>(colorByte(color[3])) << 24)
                | (static_cast<std::uint32_t>(colorByte(color[0])) << 16)
                | (static_cast<std::uint32_t>(colorByte(color[1])) << 8)
                | static_cast<std::uint32_t>(colorByte(color[2]));
        }

        std::uint32_t packDepthStencil(double depth, std::uint32_t stencil)
        {
            const double clamped = std::clamp(depth, 0.0, 1.0);
            const auto depth24 = static_cast<std::uint32_t>(
                clamped * 16777215.0 + 0.5);
            return (depth24 << 8) | (stencil & 0xffU);
        }
    }

    LegacyGlRsxCommandSink::LegacyGlRsxCommandSink(RsxRenderDevice& device)
        : mDevice(device)
    {
    }

    LegacyGlRsxCommandSink::~LegacyGlRsxCommandSink()
    {
        uninstall();
    }

    bool LegacyGlRsxCommandSink::install()
    {
        if (!mDevice.mInitialized || mDevice.mContext == nullptr)
            return false;
        Renderer::installLegacyGlCommandSink(this);
        return Renderer::legacyGlCommandSink() == this;
    }

    void LegacyGlRsxCommandSink::uninstall()
    {
        if (Renderer::legacyGlCommandSink() == this)
            Renderer::installLegacyGlCommandSink(nullptr);
    }

    bool LegacyGlRsxCommandSink::isInstalled() const
    {
        return Renderer::legacyGlCommandSink() == this;
    }

    LegacyGlRsxSinkStats LegacyGlRsxCommandSink::stats() const
    {
        return mStats;
    }

    void LegacyGlRsxCommandSink::resetStats()
    {
        mStats = {};
    }

    bool LegacyGlRsxCommandSink::validRectangle(
        int x, int y, int width, int height) const
    {
        if (!mDevice.mInitialized || mDevice.mContext == nullptr
            || x < 0 || y < 0 || width < 0 || height < 0)
            return false;
        const std::uint64_t right = static_cast<std::uint64_t>(x)
            + static_cast<std::uint64_t>(width);
        const std::uint64_t top = static_cast<std::uint64_t>(y)
            + static_cast<std::uint64_t>(height);
        return right <= mDevice.mWidth && top <= mDevice.mHeight
            && right <= 65535U && top <= 65535U;
    }

    void LegacyGlRsxCommandSink::reject()
    {
        ++mStats.rejectedCommands;
    }

    bool LegacyGlRsxCommandSink::setViewport(int x, int y, int width, int height)
    {
        if (!validRectangle(x, y, width, height))
        {
            reject();
            return false;
        }
        const auto rsxY = static_cast<std::uint16_t>(
            mDevice.mHeight - static_cast<std::uint32_t>(y + height));
        mStats.viewportX = static_cast<std::uint16_t>(x);
        mStats.viewportY = rsxY;
        mStats.viewportWidth = static_cast<std::uint16_t>(width);
        mStats.viewportHeight = static_cast<std::uint16_t>(height);
        ++mStats.viewportCommands;
        mDevice.setViewport(mStats.viewportX, mStats.viewportY,
            mStats.viewportWidth, mStats.viewportHeight);
        return true;
    }

    bool LegacyGlRsxCommandSink::setScissor(
        int x, int y, int width, int height, bool enabled)
    {
        if (enabled && !validRectangle(x, y, width, height))
        {
            reject();
            return false;
        }
        mStats.scissorEnabled = enabled;
        if (enabled)
        {
            mStats.scissorX = static_cast<std::uint16_t>(x);
            mStats.scissorY = static_cast<std::uint16_t>(
                mDevice.mHeight - static_cast<std::uint32_t>(y + height));
            mStats.scissorWidth = static_cast<std::uint16_t>(width);
            mStats.scissorHeight = static_cast<std::uint16_t>(height);
        }
        else
        {
            mStats.scissorX = 0;
            mStats.scissorY = 0;
            mStats.scissorWidth = static_cast<std::uint16_t>(mDevice.mWidth);
            mStats.scissorHeight = static_cast<std::uint16_t>(mDevice.mHeight);
        }
        ++mStats.scissorCommands;
        rsxSetScissor(mDevice.mContext, mStats.scissorX, mStats.scissorY,
            mStats.scissorWidth, mStats.scissorHeight);
        return true;
    }

    bool LegacyGlRsxCommandSink::clear(std::uint32_t mask,
        const float color[4], double depth, std::uint32_t stencil)
    {
        if (!mDevice.mInitialized || mDevice.mContext == nullptr || color == nullptr
            || !std::isfinite(depth) || (mask & ~SupportedClearMask) != 0)
        {
            reject();
            return false;
        }

        const std::uint32_t worldDraws
            = mDevice.mNativeWorld.stats().worldDrawsSubmitted;
        if (mDevice.mGameFrameActive
            && worldDraws > mDevice.mGameFrameWorldDrawBaseline)
        {
            ++mStats.suppressedClearsAfterNativeWorld;
            if (mStats.suppressedClearsAfterNativeWorld == 1)
            {
                std::printf(
                    "OPENMW_PS3_LEGACY_CLEAR_SUPPRESSED schema=1 mask=0x%08x "
                    "world_draws=%u baseline=%u\n",
                    mask, worldDraws, mDevice.mGameFrameWorldDrawBaseline);
            }
            return true;
        }

        std::uint32_t rsxMask = 0;
        if ((mask & GL_COLOR_BUFFER_BIT) != 0)
        {
            mStats.clearColor = packColor(color);
            rsxSetClearColor(mDevice.mContext, mStats.clearColor);
            rsxMask |= GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A;
        }
        if ((mask & (GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT)) != 0)
        {
            mStats.clearDepthStencil = packDepthStencil(depth, stencil);
            rsxSetClearDepthStencil(mDevice.mContext, mStats.clearDepthStencil);
            if ((mask & GL_DEPTH_BUFFER_BIT) != 0)
                rsxMask |= GCM_CLEAR_Z;
            if ((mask & GL_STENCIL_BUFFER_BIT) != 0)
                rsxMask |= GCM_CLEAR_S;
        }
        mStats.clearMask = rsxMask;
        ++mStats.clearCommands;
        if (rsxMask != 0)
            rsxClearSurface(mDevice.mContext, rsxMask);
        return true;
    }

    bool LegacyGlRsxCommandSink::flush(bool wait)
    {
        if (!mDevice.mInitialized || mDevice.mContext == nullptr)
        {
            reject();
            return false;
        }
        ++mStats.flushCommands;
        if (wait)
        {
            ++mStats.finishCommands;
            mDevice.waitForIdle();
        }
        else
            rsxFlushBuffer(mDevice.mContext);
        return true;
    }

    bool LegacyGlRsxCommandSink::runContractProbe(LegacyGlRsxProbeResult& result)
    {
        result = {};
        if (!mDevice.mInitialized || mDevice.mContext == nullptr)
            return false;

        uninstall();
        Renderer::resetLegacyGlBoundary();
        resetStats();
        const std::uint32_t renderIndexBefore = mDevice.mRenderIndex;
        const bool flipPendingBefore = mDevice.mFlipPending;
        result.installed = install();
        if (!result.installed)
            return false;

        mDevice.waitForFlip();
        mDevice.setSurface(mDevice.mRenderIndex);
        mDevice.setDrawState();

        glViewport(11, 22, 640, 360);
        glDisable(GL_SCISSOR_TEST);
        glClearColor(16.0F / 255.0F, 32.0F / 255.0F,
            48.0F / 255.0F, 1.0F);
        glClearDepth(1.0);
        glClearStencil(0);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT);

        glEnable(GL_SCISSOR_TEST);
        glScissor(100, 80, 200, 160);
        glClearColor(64.0F / 255.0F, 128.0F / 255.0F,
            192.0F / 255.0F, 1.0F);
        glClearDepth(0.25);
        glClearStencil(0x5a);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT);
        glFlush();
        glFinish();
        result.glError = glGetError();

        mDevice.transferFrameToReadback(mDevice.mRenderIndex);
        mDevice.waitForIdle();
        mDevice.flushReadbackCache();
        result.backgroundPixel = mDevice.readRawPixel(50, 50);
        result.scissorPixel = mDevice.readRawPixel(150, 550);
        result.expectedBackground = 0xff102030U;
        result.expectedScissor = 0xff4080c0U;

        result.boundary = Renderer::legacyGlBoundaryStats();
        result.sink = stats();
        result.coordinateConversionPassed = result.sink.viewportX == 11
            && result.sink.viewportY == 338
            && result.sink.viewportWidth == 640
            && result.sink.viewportHeight == 360
            && result.sink.scissorEnabled
            && result.sink.scissorX == 100
            && result.sink.scissorY == 480
            && result.sink.scissorWidth == 200
            && result.sink.scissorHeight == 160;
        result.clearPackingPassed = result.sink.clearColor == result.expectedScissor
            && result.sink.clearDepthStencil == 0x4000005aU
            && result.sink.clearMask
                == (GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_Z | GCM_CLEAR_S);
        result.readbackPassed = result.backgroundPixel == result.expectedBackground
            && result.scissorPixel == result.expectedScissor;

        const bool invalidViewport = !setViewport(-1, 0, 1, 1);
        constexpr float Black[4] = { 0.0F, 0.0F, 0.0F, 1.0F };
        const bool invalidClear = !clear(0x80000000U, Black, 1.0, 0);
        result.invalidCommandsRejected = invalidViewport && invalidClear
            && mStats.rejectedCommands == 2;
        result.sink = stats();
        result.noFlipSubmitted = mDevice.mRenderIndex == renderIndexBefore
            && mDevice.mFlipPending == flipPendingBefore;

        mDevice.setViewport(0, 0, static_cast<std::uint16_t>(mDevice.mWidth),
            static_cast<std::uint16_t>(mDevice.mHeight));
        rsxSetScissor(mDevice.mContext, 0, 0,
            static_cast<std::uint16_t>(mDevice.mWidth),
            static_cast<std::uint16_t>(mDevice.mHeight));
        uninstall();

        return result.glError == GL_NO_ERROR
            && result.boundary.rejectedCommands == 0
            && result.coordinateConversionPassed
            && result.clearPackingPassed
            && result.readbackPassed
            && result.invalidCommandsRejected
            && result.noFlipSubmitted;
    }
}
