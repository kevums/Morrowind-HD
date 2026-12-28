#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_GRAPHICS_QUALITY_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_GRAPHICS_QUALITY_POLICY_HPP

#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class GraphicsQualityPreset : std::uint8_t
    {
        Performance = 0,
        Balanced,
        Quality,
    };

    struct GraphicsQualityPresetDirectives
    {
        std::uint8_t maximumShadowCascades = 2;
        std::uint8_t distantTerrainPercent = 75;
        std::uint8_t distantObjectPercent = 75;
        std::uint8_t waterRippleUpdateDivisor = 2;
        bool presentationFilterAllowed = true;
    };

    constexpr bool isValid(GraphicsQualityPreset preset)
    {
        return preset <= GraphicsQualityPreset::Quality;
    }

    constexpr GraphicsQualityPreset adjacentGraphicsQualityPreset(
        GraphicsQualityPreset preset, bool next)
    {
        if (!isValid(preset))
            return GraphicsQualityPreset::Balanced;
        constexpr std::uint8_t Count = 3;
        const std::uint8_t current = static_cast<std::uint8_t>(preset);
        const std::uint8_t offset = next ? 1U : Count - 1U;
        return static_cast<GraphicsQualityPreset>(
            (current + offset) % Count);
    }

    constexpr const char* graphicsQualityPresetName(
        GraphicsQualityPreset preset)
    {
        switch (preset)
        {
            case GraphicsQualityPreset::Performance: return "PERFORMANCE";
            case GraphicsQualityPreset::Balanced: return "BALANCED";
            case GraphicsQualityPreset::Quality: return "QUALITY";
        }
        return "INVALID";
    }

    constexpr GraphicsQualityPresetDirectives graphicsQualityPresetDirectives(
        GraphicsQualityPreset preset)
    {
        switch (preset)
        {
            case GraphicsQualityPreset::Performance:
                return { 1, 50, 50, 4, false };
            case GraphicsQualityPreset::Balanced:
                return { 2, 75, 75, 2, true };
            case GraphicsQualityPreset::Quality:
                return { 3, 100, 100, 1, true };
        }
        return { 1, 50, 50, 4, false };
    }
}

#endif
