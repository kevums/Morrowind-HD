#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_ARC_DASH_RUNTIME_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_ARC_DASH_RUNTIME_HPP

namespace OpenMWPS3::Input
{
    // Runs after OpenMW mechanics and immediately before Bullet simulation.
    // The only locomotion output is World::queueMovement.
    void updateOpenMwArcDash(float deltaSeconds, bool paused);
    void clearOpenMwArcDash();
}

#endif
