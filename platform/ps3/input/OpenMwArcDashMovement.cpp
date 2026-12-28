#include "OpenMwArcDashMovement.hpp"

#include <cmath>

namespace OpenMWPS3::Input
{
    bool openMwArcDashLocalVelocity(const Vec3& worldMetresPerSecond,
        float actorYawRadians, float unitsPerMetre, Vec3& output)
    {
        if (!std::isfinite(worldMetresPerSecond.x)
            || !std::isfinite(worldMetresPerSecond.y)
            || !std::isfinite(worldMetresPerSecond.z)
            || !std::isfinite(actorYawRadians)
            || !std::isfinite(unitsPerMetre) || unitsPerMetre <= 0.0F)
        {
            output = {};
            return false;
        }

        const float cosine = std::cos(actorYawRadians);
        const float sine = std::sin(actorYawRadians);
        output = {
            (cosine * worldMetresPerSecond.x
                - sine * worldMetresPerSecond.y)
                * unitsPerMetre,
            (sine * worldMetresPerSecond.x
                + cosine * worldMetresPerSecond.y)
                * unitsPerMetre,
            worldMetresPerSecond.z * unitsPerMetre,
        };
        return std::isfinite(output.x) && std::isfinite(output.y)
            && std::isfinite(output.z);
    }
}
