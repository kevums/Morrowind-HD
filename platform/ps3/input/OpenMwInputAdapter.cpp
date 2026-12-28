#include "OpenMwInputAdapter.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr std::size_t channelIndex(OpenMwActionChannel channel)
        {
            return static_cast<std::size_t>(channel);
        }

        float centred(float value)
        {
            return (std::clamp(value, -1.0F, 1.0F) + 1.0F) * 0.5F;
        }

        bool active(float value, float neutral)
        {
            return std::fabs(value - neutral) > 0.000001F;
        }
    }

    RouteStatus OpenMwInputAdapter::start(
        const InputConfiguration& configuration)
    {
        stop();
        if (!isValid(configuration))
            return RouteStatus::InvalidConfiguration;
        mConfiguration = configuration;
        mStarted = true;
        return RouteStatus::Ready;
    }

    void OpenMwInputAdapter::stop()
    {
        mConfiguration = {};
        mStarted = false;
    }

    OpenMwActionFrame OpenMwInputAdapter::neutralFrame(
        RouteStatus status) const
    {
        OpenMwActionFrame result;
        result.status = status;
        result.profile = mConfiguration.profile;
        result.values[channelIndex(OpenMwActionChannel::MoveForwardBackward)]
            = 0.5F;
        result.values[channelIndex(OpenMwActionChannel::MoveLeftRight)]
            = 0.5F;
        result.values[channelIndex(OpenMwActionChannel::LookUpDown)] = 0.5F;
        result.values[channelIndex(OpenMwActionChannel::LookLeftRight)]
            = 0.5F;
        result.nativeChannelsEnabled
            = mConfiguration.profile != InputProfile::DualShock3;
        if (result.nativeChannelsEnabled)
            result.authoritative.fill(true);
        return result;
    }

    OpenMwActionFrame OpenMwInputAdapter::update(
        const MotionRoutedInput& input)
    {
        if (!mStarted)
            return {};
        OpenMwActionFrame result = neutralFrame(input.routed.status);
        if (mConfiguration.profile == InputProfile::DualShock3
            || input.routed.status != RouteStatus::Ready)
            return result;

        const GameplayIntent& intent = input.routed.intent;
        result.values[channelIndex(OpenMwActionChannel::GameMenu)]
            = intent.menu ? 1.0F : 0.0F;
        result.values[channelIndex(OpenMwActionChannel::Activate)]
            = intent.activate ? 1.0F : 0.0F;
        result.values[channelIndex(OpenMwActionChannel::Use)]
            = intent.attackHeld ? 1.0F : 0.0F;
        result.values[channelIndex(OpenMwActionChannel::Jump)]
            = intent.jumpHeld ? 1.0F : 0.0F;
        result.values[channelIndex(OpenMwActionChannel::Sneak)]
            = intent.crouchHeld ? 1.0F : 0.0F;
        result.values[channelIndex(
            OpenMwActionChannel::MoveForwardBackward)]
            = centred(intent.locomotionAxes.y);
        result.values[channelIndex(OpenMwActionChannel::MoveLeftRight)]
            = centred(intent.locomotionAxes.x);

        if (mConfiguration.lookMode == LookMode::Snap)
            result.snapYawRadians = intent.lookDelta.x;
        else
        {
            result.values[channelIndex(OpenMwActionChannel::LookUpDown)]
                = centred(intent.lookDelta.y);
            result.values[channelIndex(OpenMwActionChannel::LookLeftRight)]
                = centred(intent.lookDelta.x);
        }

        const std::array<HandPose, 2> fixedViewmodelPoses {};
        result.handPresentation = composeHandPresentation(mConfiguration,
            input.routed, fixedViewmodelPoses);
        result.combat = input.combat;
        result.blockHeld = intent.block;
        result.arcDashAim = intent.arcDashAim;
        result.arcDashCommit = intent.arcDashCommit;
        result.joystickActivity
            = active(result.values[channelIndex(OpenMwActionChannel::GameMenu)], 0.0F)
            || active(result.values[channelIndex(OpenMwActionChannel::Activate)], 0.0F)
            || active(result.values[channelIndex(OpenMwActionChannel::Use)], 0.0F)
            || active(result.values[channelIndex(OpenMwActionChannel::Jump)], 0.0F)
            || active(result.values[channelIndex(OpenMwActionChannel::Sneak)], 0.0F)
            || active(result.values[channelIndex(OpenMwActionChannel::MoveForwardBackward)], 0.5F)
            || active(result.values[channelIndex(OpenMwActionChannel::MoveLeftRight)], 0.5F)
            || active(result.values[channelIndex(OpenMwActionChannel::LookUpDown)], 0.5F)
            || active(result.values[channelIndex(OpenMwActionChannel::LookLeftRight)], 0.5F)
            || result.snapYawRadians != 0.0F || result.blockHeld
            || result.arcDashAim || result.arcDashCommit;
        return result;
    }
}
