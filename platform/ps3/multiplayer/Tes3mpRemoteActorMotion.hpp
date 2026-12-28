#pragma once

#include "Tes3mpPlayerState.hpp"

namespace OpenMWPS3::Tes3mp
{
    constexpr float RemoteActorInterpolationDistance = 80.0F;
    constexpr float RemoteActorInterpolationRate = 15.0F;

    struct RemoteActorMotionStep
    {
        PlayerTransform transform;
        bool valid = false;
        bool snapped = false;
    };

    bool isFinitePlayerTransform(const PlayerTransform& transform) noexcept;
    RemoteActorMotionStep stepRemoteActorMotion(const PlayerTransform& current,
        const PlayerTransform& target, float frameSeconds) noexcept;
}
