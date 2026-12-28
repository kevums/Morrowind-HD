#include "GraphicsQualityPolicy.hpp"

#include <iostream>
#include <string_view>

namespace
{
    int gFailures = 0;

#define CHECK(condition)                                                        \
    do                                                                          \
    {                                                                           \
        if (!(condition))                                                       \
        {                                                                       \
            std::cerr << __FILE__ << ':' << __LINE__                            \
                      << ": check failed: " #condition << '\n';                 \
            ++gFailures;                                                        \
        }                                                                       \
    } while (false)
}

int main()
{
    using namespace OpenMWPS3::Renderer;

    CHECK(isValid(GraphicsQualityPreset::Performance));
    CHECK(isValid(GraphicsQualityPreset::Balanced));
    CHECK(isValid(GraphicsQualityPreset::Quality));
    CHECK(!isValid(static_cast<GraphicsQualityPreset>(3)));
    CHECK(adjacentGraphicsQualityPreset(
        GraphicsQualityPreset::Balanced, true)
        == GraphicsQualityPreset::Quality);
    CHECK(adjacentGraphicsQualityPreset(
        GraphicsQualityPreset::Performance, false)
        == GraphicsQualityPreset::Quality);
    CHECK(graphicsQualityPresetName(GraphicsQualityPreset::Balanced)
        == std::string_view("BALANCED"));

    const GraphicsQualityPresetDirectives performance
        = graphicsQualityPresetDirectives(
            GraphicsQualityPreset::Performance);
    const GraphicsQualityPresetDirectives balanced
        = graphicsQualityPresetDirectives(GraphicsQualityPreset::Balanced);
    const GraphicsQualityPresetDirectives quality
        = graphicsQualityPresetDirectives(GraphicsQualityPreset::Quality);
    CHECK(performance.maximumShadowCascades == 1);
    CHECK(performance.distantTerrainPercent == 50);
    CHECK(performance.distantObjectPercent == 50);
    CHECK(performance.waterRippleUpdateDivisor == 4);
    CHECK(!performance.presentationFilterAllowed);
    CHECK(balanced.maximumShadowCascades == 2);
    CHECK(balanced.distantTerrainPercent == 75);
    CHECK(balanced.distantObjectPercent == 75);
    CHECK(balanced.waterRippleUpdateDivisor == 2);
    CHECK(balanced.presentationFilterAllowed);
    CHECK(quality.maximumShadowCascades == 3);
    CHECK(quality.distantTerrainPercent == 100);
    CHECK(quality.distantObjectPercent == 100);
    CHECK(quality.waterRippleUpdateDivisor == 1);
    CHECK(quality.presentationFilterAllowed);
    return gFailures == 0 ? 0 : 1;
}
