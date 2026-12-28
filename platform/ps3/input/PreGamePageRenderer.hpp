#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_PAGE_RENDERER_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_PAGE_RENDERER_HPP

#include "PreGamePage.hpp"

#include <cstdint>

namespace OpenMWPS3::Input
{
    struct PreGamePixelSurface
    {
        std::uint32_t* pixels = nullptr;
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t pitchPixels = 0;
    };

    struct PreGameRenderResult
    {
        std::uint64_t fnv1a64 = 0;
        std::uint32_t foregroundPixels = 0;
        std::uint32_t highlightPixels = 0;
        bool rendered = false;
    };

    PreGameRenderResult renderPreGamePage(const PreGamePageState& state,
        const PreGamePixelSurface& surface);
}

#endif
