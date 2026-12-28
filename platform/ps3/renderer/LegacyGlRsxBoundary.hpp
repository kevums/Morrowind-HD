#pragma once

#include <cstdint>

namespace OpenMWPS3::Renderer
{
    struct LegacyGlBoundaryStats
    {
        std::uint32_t stateAssignments = 0;
        std::uint32_t queries = 0;
        std::uint32_t forwardedCommands = 0;
        std::uint32_t rejectedCommands = 0;
    };

    class LegacyGlCommandSink
    {
    public:
        virtual ~LegacyGlCommandSink() = default;
        virtual bool setViewport(int x, int y, int width, int height) = 0;
        virtual bool setScissor(int x, int y, int width, int height, bool enabled) = 0;
        virtual bool clear(std::uint32_t mask, const float color[4],
            double depth, std::uint32_t stencil) = 0;
        virtual bool flush(bool wait) = 0;
    };

    void installLegacyGlCommandSink(LegacyGlCommandSink* sink);
    [[nodiscard]] LegacyGlCommandSink* legacyGlCommandSink();
    void resetLegacyGlBoundary();
    [[nodiscard]] LegacyGlBoundaryStats legacyGlBoundaryStats();
}
