#if !defined(__PSL1GHT__)
#error "The OpenMW performance-quality runtime is only for PSL1GHT Cell builds"
#endif

#include "OpenMwPerformanceRuntime.hpp"

#include "CombinedLoadPerformanceTelemetry.hpp"

#include <cstdio>
#include <cstdint>

#include <apps/openmw/mwbase/environment.hpp>
#include <apps/openmw/mwbase/world.hpp>
#include <apps/openmw/mwrender/renderingmanager.hpp>

namespace OpenMWPS3::Renderer
{
    namespace
    {
        std::uint8_t sAppliedTerrainPercent = 100;
        std::uint8_t sAppliedDistantObjectPercent = 100;
        std::uint8_t sAppliedWaterRippleUpdateDivisor = 1;
        bool sApplied = false;

        MWBase::World* world()
        {
            return MWBase::Environment::get().getWorld();
        }
    }

    void updateOpenMwPerformanceQuality()
    {
        MWBase::World* const activeWorld = world();
        if (activeWorld == nullptr)
            return;
        MWRender::RenderingManager* const rendering
            = activeWorld->getRenderingManager();
        if (rendering == nullptr)
            return;
        const CombinedLoadQualityDirectives directives
            = combinedLoadQualityDirectives();
        if (sApplied
            && sAppliedTerrainPercent == directives.distantTerrainPercent
            && sAppliedDistantObjectPercent
                == directives.distantObjectPercent
            && sAppliedWaterRippleUpdateDivisor
                == directives.waterRippleUpdateDivisor)
            return;
        rendering->setPs3TerrainViewDistanceScale(
            combinedLoadDistantTerrainScale(directives));
        activeWorld->setPs3DistantObjectQuality(
            directives.distantObjectPercent);
        rendering->setPs3WaterRippleUpdateDivisor(
            directives.waterRippleUpdateDivisor);
        sAppliedTerrainPercent = directives.distantTerrainPercent;
        sAppliedDistantObjectPercent = directives.distantObjectPercent;
        sAppliedWaterRippleUpdateDivisor
            = directives.waterRippleUpdateDivisor;
        sApplied = true;
        std::printf(
            "OPENMW_PS3_GRAPHICS_QUALITY_APPLIED schema=1 "
            "shadow_budget=%u terrain_budget_percent=%u "
            "water_ripple_divisor=%u filter_allowed=%u\n",
            static_cast<unsigned int>(directives.maximumShadowCascades),
            static_cast<unsigned int>(directives.distantTerrainPercent),
            static_cast<unsigned int>(directives.waterRippleUpdateDivisor),
            directives.presentationFilterAllowed ? 1U : 0U);
        std::fflush(stdout);
    }

    void clearOpenMwPerformanceQuality()
    {
        if (!sApplied)
            return;
        MWBase::World* const activeWorld = world();
        MWRender::RenderingManager* const rendering = activeWorld == nullptr
            ? nullptr : activeWorld->getRenderingManager();
        if (activeWorld != nullptr)
            activeWorld->setPs3DistantObjectQuality(100);
        if (rendering != nullptr)
        {
            rendering->setPs3TerrainViewDistanceScale(1.0F);
            rendering->setPs3WaterRippleUpdateDivisor(1);
        }
        sAppliedTerrainPercent = 100;
        sAppliedDistantObjectPercent = 100;
        sAppliedWaterRippleUpdateDivisor = 1;
        sApplied = false;
    }
}
