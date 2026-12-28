#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_HAND_PRESENTATION_TRANSFORM_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_HAND_PRESENTATION_TRANSFORM_HPP

#include "HandPresentation.hpp"

namespace OpenMWPS3::Input
{
    struct OpenMwHandTarget
    {
        Vec3 positionUnits {};
        Quaternion orientation {};
        Vec3 modelAnchorOffsetUnits { 15.0F, 0.0F, 0.0F };
        bool tracked = false;
    };

    // Player-space Move uses X right, Y up, and -Z forward at its calibrated
    // aim identity. OpenMW scene space uses X right, Y forward, and Z up.
    // The fixed base rotation aligns Morrowind's first-person hand mesh with
    // the controller pose; physical traces remain the tuning authority.
    bool openMwHandTarget(const DisplayedHand& displayed, Hand hand,
        OpenMwHandTarget& output, float unitsPerMetre = 69.99125109F);
}

#endif
