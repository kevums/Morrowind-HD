#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_ARC_DASH_MOVEMENT_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_ARC_DASH_MOVEMENT_HPP

#include "InputContracts.hpp"

namespace OpenMWPS3::Input
{
    // OpenMW's movement solver rotates actor-local movement by -yaw around Z.
    // ArcDash resolves in world metres/second, so this applies the exact
    // inverse rotation and converts to OpenMW units/second before queueing.
    bool openMwArcDashLocalVelocity(const Vec3& worldMetresPerSecond,
        float actorYawRadians, float unitsPerMetre, Vec3& output);
}

#endif
