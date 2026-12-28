#include "Tes3mpRemoteActorMotion.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::Tes3mp
{
    bool isFinitePlayerTransform(const PlayerTransform& transform) noexcept
    {
        for (unsigned axis = 0; axis < 3; ++axis)
        {
            if (!std::isfinite(transform.position[axis])
                || !std::isfinite(transform.rotation[axis]))
                return false;
        }
        return true;
    }

    RemoteActorMotionStep stepRemoteActorMotion(const PlayerTransform& current,
        const PlayerTransform& target, const float frameSeconds) noexcept
    {
        RemoteActorMotionStep result;
        if (!isFinitePlayerTransform(target))
            return result;

        result.valid = true;
        result.transform = target;
        if (!isFinitePlayerTransform(current))
        {
            result.snapped = true;
            return result;
        }

        bool withinInterpolationDistance = true;
        for (unsigned axis = 0; axis < 3; ++axis)
        {
            if (std::fabs(target.position[axis] - current.position[axis])
                >= RemoteActorInterpolationDistance)
            {
                withinInterpolationDistance = false;
                break;
            }
        }
        if (!withinInterpolationDistance)
        {
            result.snapped = true;
            return result;
        }

        const float factor = std::clamp(
            frameSeconds * RemoteActorInterpolationRate, 0.0F, 1.0F);
        for (unsigned axis = 0; axis < 3; ++axis)
        {
            result.transform.position[axis] = current.position[axis]
                + (target.position[axis] - current.position[axis]) * factor;
        }
        return result;
    }
}
