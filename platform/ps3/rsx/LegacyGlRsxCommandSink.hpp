#pragma once

#include "../renderer/LegacyGlRsxBoundary.hpp"

#include <cstdint>

namespace OpenMWPS3::Rsx
{
    class RsxRenderDevice;

    struct LegacyGlRsxSinkStats
    {
        std::uint32_t viewportCommands = 0;
        std::uint32_t scissorCommands = 0;
        std::uint32_t clearCommands = 0;
        std::uint32_t suppressedClearsAfterNativeWorld = 0;
        std::uint32_t flushCommands = 0;
        std::uint32_t finishCommands = 0;
        std::uint32_t rejectedCommands = 0;
        std::uint16_t viewportX = 0;
        std::uint16_t viewportY = 0;
        std::uint16_t viewportWidth = 0;
        std::uint16_t viewportHeight = 0;
        std::uint16_t scissorX = 0;
        std::uint16_t scissorY = 0;
        std::uint16_t scissorWidth = 0;
        std::uint16_t scissorHeight = 0;
        std::uint32_t clearColor = 0;
        std::uint32_t clearDepthStencil = 0;
        std::uint32_t clearMask = 0;
        bool scissorEnabled = false;
    };

    struct LegacyGlRsxProbeResult
    {
        Renderer::LegacyGlBoundaryStats boundary {};
        LegacyGlRsxSinkStats sink {};
        std::uint32_t backgroundPixel = 0;
        std::uint32_t scissorPixel = 0;
        std::uint32_t expectedBackground = 0;
        std::uint32_t expectedScissor = 0;
        std::uint32_t glError = 0;
        bool installed = false;
        bool coordinateConversionPassed = false;
        bool clearPackingPassed = false;
        bool readbackPassed = false;
        bool invalidCommandsRejected = false;
        bool noFlipSubmitted = false;
    };

    class LegacyGlRsxCommandSink final : public Renderer::LegacyGlCommandSink
    {
    public:
        explicit LegacyGlRsxCommandSink(RsxRenderDevice& device);
        ~LegacyGlRsxCommandSink() override;

        LegacyGlRsxCommandSink(const LegacyGlRsxCommandSink&) = delete;
        LegacyGlRsxCommandSink& operator=(const LegacyGlRsxCommandSink&) = delete;

        [[nodiscard]] bool install();
        void uninstall();
        [[nodiscard]] bool isInstalled() const;
        [[nodiscard]] LegacyGlRsxSinkStats stats() const;
        void resetStats();
        [[nodiscard]] bool runContractProbe(LegacyGlRsxProbeResult& result);

        bool setViewport(int x, int y, int width, int height) override;
        bool setScissor(int x, int y, int width, int height, bool enabled) override;
        bool clear(std::uint32_t mask, const float color[4],
            double depth, std::uint32_t stencil) override;
        bool flush(bool wait) override;

    private:
        [[nodiscard]] bool validRectangle(int x, int y, int width, int height) const;
        void reject();

        RsxRenderDevice& mDevice;
        LegacyGlRsxSinkStats mStats {};
    };
}
