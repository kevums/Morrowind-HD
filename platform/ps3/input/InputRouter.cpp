#include "InputRouter.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr std::size_t actionIndex(IntentAction action)
        {
            return static_cast<std::size_t>(action);
        }

        constexpr std::size_t axisIndex(AxisSource source)
        {
            return static_cast<std::size_t>(source);
        }

        bool finite(float value)
        {
            return std::isfinite(value);
        }

        bool validTrackingStatus(TrackingStatus status)
        {
            return status >= TrackingStatus::Unavailable
                && status <= TrackingStatus::Lost;
        }

        bool validHandPose(const HandPose& pose)
        {
            return finite(pose.positionMetres.x) && finite(pose.positionMetres.y)
                && finite(pose.positionMetres.z) && finite(pose.orientation.x)
                && finite(pose.orientation.y) && finite(pose.orientation.z)
                && finite(pose.orientation.w)
                && finite(pose.linearVelocityMetresPerSecond.x)
                && finite(pose.linearVelocityMetresPerSecond.y)
                && finite(pose.linearVelocityMetresPerSecond.z)
                && finite(pose.angularVelocityRadiansPerSecond.x)
                && finite(pose.angularVelocityRadiansPerSecond.y)
                && finite(pose.angularVelocityRadiansPerSecond.z)
                && finite(pose.confidence) && pose.confidence >= 0.0F
                && pose.confidence <= 1.0F
                && validTrackingStatus(pose.trackingStatus);
        }

        float deadzone(float value, float threshold)
        {
            const float magnitude = std::fabs(value);
            if (magnitude <= threshold)
                return 0.0F;
            const float scaled = (magnitude - threshold) / (1.0F - threshold);
            const float clamped = std::min(scaled, 1.0F);
            return value < 0.0F ? -clamped : clamped;
        }

        bool opticalEnoughForGesture(const MoveSample& move, float threshold)
        {
            return move.connected && move.calibrated
                && move.pose.confidence >= threshold
                && (move.pose.trackingStatus == TrackingStatus::OpticalTracked
                    || move.pose.trackingStatus
                        == TrackingStatus::OpticalPredicted);
        }

        void addDigital(BindingTable& table, PhysicalControl control,
            IntentAction action)
        {
            table.digital[table.digitalCount++] = { control, action };
        }

        void addAxis(BindingTable& table, AxisSource source, AxisTarget target,
            float scale = 1.0F)
        {
            table.axes[table.axisCount++] = { source, target, scale };
        }
    }

    BindingTable defaultBindings(InputProfile profile)
    {
        BindingTable result;
        switch (profile)
        {
            case InputProfile::DualShock3:
                addDigital(result, PhysicalControl::PadCross,
                    IntentAction::Activate);
                addDigital(result, PhysicalControl::PadR1, IntentAction::Attack);
                addDigital(result, PhysicalControl::PadL1, IntentAction::Block);
                addDigital(result, PhysicalControl::PadTriangle,
                    IntentAction::Jump);
                addDigital(result, PhysicalControl::PadL3, IntentAction::Crouch);
                addDigital(result, PhysicalControl::PadStart, IntentAction::Menu);
                addAxis(result, AxisSource::PadLeftX, AxisTarget::LocomotionX);
                addAxis(result, AxisSource::PadLeftY, AxisTarget::LocomotionY);
                addAxis(result, AxisSource::PadRightX, AxisTarget::LookX);
                addAxis(result, AxisSource::PadRightY, AxisTarget::LookY);
                break;
            case InputProfile::MoveNavigation:
                addDigital(result, PhysicalControl::MovePrimaryMove,
                    IntentAction::Activate);
                addDigital(result, PhysicalControl::MovePrimaryTrigger,
                    IntentAction::Attack);
                addDigital(result, PhysicalControl::NavL1, IntentAction::Block);
                addDigital(result, PhysicalControl::NavCross, IntentAction::Jump);
                addDigital(result, PhysicalControl::NavL3, IntentAction::Crouch);
                addDigital(result, PhysicalControl::MovePrimaryStart,
                    IntentAction::Menu);
                addDigital(result, PhysicalControl::NavL2,
                    IntentAction::LookClutch);
                addDigital(result, PhysicalControl::NavDpadLeft,
                    IntentAction::SnapTurnLeft);
                addDigital(result, PhysicalControl::NavDpadRight,
                    IntentAction::SnapTurnRight);
                addAxis(result, AxisSource::NavigationX,
                    AxisTarget::LocomotionX);
                addAxis(result, AxisSource::NavigationY,
                    AxisTarget::LocomotionY);
                addAxis(result, AxisSource::MovePrimaryAimX, AxisTarget::LookX);
                addAxis(result, AxisSource::MovePrimaryAimY, AxisTarget::LookY);
                break;
            case InputProfile::DualMove:
                addDigital(result, PhysicalControl::MovePrimaryMove,
                    IntentAction::Activate);
                addDigital(result, PhysicalControl::MovePrimaryTrigger,
                    IntentAction::Attack);
                addDigital(result, PhysicalControl::MoveSecondaryTrigger,
                    IntentAction::Block);
                addDigital(result, PhysicalControl::MovePrimaryCross,
                    IntentAction::Jump);
                addDigital(result, PhysicalControl::MovePrimaryCircle,
                    IntentAction::Crouch);
                addDigital(result, PhysicalControl::MovePrimaryStart,
                    IntentAction::Menu);
                addDigital(result, PhysicalControl::MoveSecondaryMove,
                    IntentAction::ArcDashAim);
                addDigital(result, PhysicalControl::MoveSecondaryCross,
                    IntentAction::LookClutch);
                addDigital(result, PhysicalControl::MoveSecondarySquare,
                    IntentAction::SnapTurnLeft);
                addDigital(result, PhysicalControl::MoveSecondaryTriangle,
                    IntentAction::SnapTurnRight);
                addAxis(result, AxisSource::MoveSecondaryAimX,
                    AxisTarget::LookX);
                addAxis(result, AxisSource::MoveSecondaryAimY,
                    AxisTarget::LookY);
                break;
        }
        return result;
    }

    InputConfiguration defaultConfiguration(InputProfile profile)
    {
        InputConfiguration result;
        result.profile = profile;
        result.bindings = defaultBindings(profile);
        return result;
    }

    bool isValid(const InputConfiguration& configuration)
    {
        if (configuration.profile > InputProfile::DualMove
            || configuration.dominantHand > Hand::Right
            || configuration.singleTrackedHand > Hand::Right
            || configuration.lookMode > LookMode::Smooth
            || !finite(configuration.axisDeadzone)
            || configuration.axisDeadzone < 0.0F
            || configuration.axisDeadzone >= 1.0F
            || !finite(configuration.gestureAttackMinimumConfidence)
            || configuration.gestureAttackMinimumConfidence < 0.0F
            || configuration.gestureAttackMinimumConfidence > 1.0F
            || !finite(configuration.snapTurnDegrees)
            || configuration.snapTurnDegrees <= 0.0F
            || configuration.snapTurnDegrees > 180.0F
            || configuration.bindings.digitalCount
                > BindingTable::MaximumDigitalBindings
            || configuration.bindings.axisCount
                > BindingTable::MaximumAxisBindings)
            return false;

        for (std::size_t index = 0;
             index < configuration.bindings.digitalCount; ++index)
        {
            const DigitalBinding& binding = configuration.bindings.digital[index];
            if (binding.control >= PhysicalControl::Count
                || binding.action >= IntentAction::Count)
                return false;
        }
        for (std::size_t index = 0; index < configuration.bindings.axisCount;
             ++index)
        {
            const AxisBinding& binding = configuration.bindings.axes[index];
            if (binding.source >= AxisSource::Count
                || binding.target > AxisTarget::LookY
                || !finite(binding.scale))
                return false;
            if (configuration.profile == InputProfile::DualMove
                && (binding.target == AxisTarget::LocomotionX
                    || binding.target == AxisTarget::LocomotionY))
                return false;
        }
        return true;
    }

    bool isValid(const RawInputFrame& frame)
    {
        if (frame.navigationTransport
            > NavTransport::GemExternalPortAccessoryFallback)
            return false;
        if (frame.navigationConnected
            != (frame.navigationTransport != NavTransport::None))
            return false;
        for (const float axis : frame.axes)
        {
            if (!finite(axis) || axis < -1.0F || axis > 1.0F)
                return false;
        }
        for (const MoveSample& move : frame.moves)
        {
            if (!validHandPose(move.pose))
                return false;
            if (!move.connected && move.calibrated)
                return false;
        }
        const std::uint64_t validControls
            = controlBit(PhysicalControl::Count) - std::uint64_t { 1 };
        return (frame.controls & ~validControls) == 0;
    }

    RouteStatus profileReadiness(const InputConfiguration& configuration,
        const RawInputFrame& frame)
    {
        if (!isValid(configuration))
            return RouteStatus::InvalidConfiguration;
        if (!isValid(frame))
            return RouteStatus::InvalidFrame;

        switch (configuration.profile)
        {
            case InputProfile::DualShock3:
                return frame.dualShock3Connected ? RouteStatus::Ready
                                                  : RouteStatus::DualShock3Required;
            case InputProfile::MoveNavigation:
                if (!frame.playStationEyeConnected)
                    return RouteStatus::PlayStationEyeRequired;
                if (!frame.moves[0].connected)
                    return RouteStatus::PrimaryMoveRequired;
                if (!frame.moves[0].calibrated)
                    return RouteStatus::PrimaryMoveCalibrationRequired;
                if (!frame.navigationConnected)
                    return RouteStatus::NavigationControllerRequired;
                return RouteStatus::Ready;
            case InputProfile::DualMove:
                if (!frame.playStationEyeConnected)
                    return RouteStatus::PlayStationEyeRequired;
                if (!frame.moves[0].connected)
                    return RouteStatus::PrimaryMoveRequired;
                if (!frame.moves[1].connected)
                    return RouteStatus::SecondaryMoveRequired;
                if (!frame.moves[0].calibrated)
                    return RouteStatus::PrimaryMoveCalibrationRequired;
                if (!frame.moves[1].calibrated)
                    return RouteStatus::SecondaryMoveCalibrationRequired;
                return RouteStatus::Ready;
        }
        return RouteStatus::InvalidConfiguration;
    }

    RouteStatus InputRouter::start(const InputConfiguration& configuration)
    {
        stop();
        if (!isValid(configuration))
            return RouteStatus::InvalidConfiguration;
        mConfiguration = configuration;
        mStarted = true;
        return RouteStatus::Ready;
    }

    void InputRouter::stop()
    {
        mConfiguration = {};
        mPreviousActions.fill(false);
        mLastTimestampUs = 0;
        mHaveTimestamp = false;
        mPreviousAttackHeld = false;
        mPreviousArcDashAim = false;
        mStarted = false;
    }

    RouteStatus InputRouter::readiness(const RawInputFrame& frame) const
    {
        return profileReadiness(mConfiguration, frame);
    }

    bool InputRouter::actionHeld(const RawInputFrame& frame,
        IntentAction action) const
    {
        for (std::size_t index = 0;
             index < mConfiguration.bindings.digitalCount; ++index)
        {
            const DigitalBinding& binding = mConfiguration.bindings.digital[index];
            if (binding.action == action
                && (frame.controls & controlBit(binding.control)) != 0)
                return true;
        }
        return false;
    }

    RoutedInput InputRouter::route(const RawInputFrame& frame)
    {
        RoutedInput result;
        if (!mStarted)
            return result;
        if (!isValid(frame))
        {
            result.status = RouteStatus::InvalidFrame;
            return result;
        }
        if (mHaveTimestamp && frame.timestampUs < mLastTimestampUs)
        {
            result.status = RouteStatus::TimestampRegressed;
            return result;
        }
        result.status = readiness(frame);
        if (result.status != RouteStatus::Ready)
            return result;

        const ProfileContract contract = contractForProfile(mConfiguration.profile);
        if (contract.trackedHandCount == 1)
        {
            const std::size_t tracked = handIndex(mConfiguration.singleTrackedHand);
            result.hands[tracked] = frame.moves[0].pose;
            result.freeMotionHands[tracked] = true;
        }
        else if (contract.trackedHandCount == 2)
        {
            const std::size_t dominant = handIndex(mConfiguration.dominantHand);
            const std::size_t other = handIndex(oppositeHand(mConfiguration.dominantHand));
            result.hands[dominant] = frame.moves[0].pose;
            result.hands[other] = frame.moves[1].pose;
            result.freeMotionHands[dominant] = true;
            result.freeMotionHands[other] = true;
        }

        std::array<bool, static_cast<std::size_t>(IntentAction::Count)> actions {};
        for (std::size_t index = 0; index < actions.size(); ++index)
            actions[index] = actionHeld(frame, static_cast<IntentAction>(index));

        const MoveSample& attackingMove = frame.moves[0];
        const bool gestureConfidenceOk = opticalEnoughForGesture(attackingMove,
            mConfiguration.gestureAttackMinimumConfidence);
        const bool gestureHeld = contract.trackedHandCount != 0
            && attackingMove.gestureAttack && gestureConfidenceOk;
        result.gestureAttackSuppressed = contract.trackedHandCount != 0
            && attackingMove.gestureAttack && !gestureConfidenceOk;

        const bool attackHeld = actions[actionIndex(IntentAction::Attack)]
            || gestureHeld;
        result.intent.attackHeld = attackHeld;
        result.intent.attackStart = attackHeld && !mPreviousAttackHeld;
        result.intent.attackRelease = !attackHeld && mPreviousAttackHeld;
        result.intent.block = actions[actionIndex(IntentAction::Block)];
        result.intent.activate = actions[actionIndex(IntentAction::Activate)]
            && !mPreviousActions[actionIndex(IntentAction::Activate)];
        result.intent.jumpHeld = actions[actionIndex(IntentAction::Jump)];
        result.intent.jump = actions[actionIndex(IntentAction::Jump)]
            && !mPreviousActions[actionIndex(IntentAction::Jump)];
        result.intent.crouchHeld = actions[actionIndex(IntentAction::Crouch)];
        result.intent.crouch = actions[actionIndex(IntentAction::Crouch)]
            && !mPreviousActions[actionIndex(IntentAction::Crouch)];
        result.intent.menuHeld = actions[actionIndex(IntentAction::Menu)];
        result.intent.menu = actions[actionIndex(IntentAction::Menu)]
            && !mPreviousActions[actionIndex(IntentAction::Menu)];

        const bool arcDashAim = actions[actionIndex(IntentAction::ArcDashAim)];
        if (contract.locomotion == LocomotionMode::ContinuousArcDashOnly)
        {
            result.intent.arcDashAim = arcDashAim;
            result.intent.arcDashCommit = !arcDashAim && mPreviousArcDashAim;
        }

        const bool lookClutched = actions[actionIndex(IntentAction::LookClutch)];
        for (std::size_t index = 0; index < mConfiguration.bindings.axisCount;
             ++index)
        {
            const AxisBinding& binding = mConfiguration.bindings.axes[index];
            float value = deadzone(frame.axes[axisIndex(binding.source)],
                mConfiguration.axisDeadzone) * binding.scale;
            const bool lookAxis = binding.target == AxisTarget::LookX
                || binding.target == AxisTarget::LookY;
            if (lookAxis && mConfiguration.profile != InputProfile::DualShock3)
            {
                if (mConfiguration.lookMode == LookMode::Snap
                    || (mConfiguration.lookMode == LookMode::Clutch
                        && !lookClutched))
                    value = 0.0F;
            }
            switch (binding.target)
            {
                case AxisTarget::LocomotionX:
                    result.intent.locomotionAxes.x += value;
                    break;
                case AxisTarget::LocomotionY:
                    result.intent.locomotionAxes.y += value;
                    break;
                case AxisTarget::LookX:
                    result.intent.lookDelta.x += value;
                    break;
                case AxisTarget::LookY:
                    result.intent.lookDelta.y += value;
                    break;
            }
        }
        result.intent.locomotionAxes.x
            = std::clamp(result.intent.locomotionAxes.x, -1.0F, 1.0F);
        result.intent.locomotionAxes.y
            = std::clamp(result.intent.locomotionAxes.y, -1.0F, 1.0F);

        if (mConfiguration.lookMode == LookMode::Snap
            && mConfiguration.profile != InputProfile::DualShock3)
        {
            constexpr float Pi = 3.14159265358979323846F;
            const float snapRadians = mConfiguration.snapTurnDegrees * Pi / 180.0F;
            const bool snapLeft = actions[actionIndex(IntentAction::SnapTurnLeft)];
            const bool snapRight = actions[actionIndex(IntentAction::SnapTurnRight)];
            if (snapLeft && !mPreviousActions[actionIndex(IntentAction::SnapTurnLeft)])
                result.intent.lookDelta.x -= snapRadians;
            if (snapRight && !mPreviousActions[actionIndex(IntentAction::SnapTurnRight)])
                result.intent.lookDelta.x += snapRadians;
        }

        mPreviousActions = actions;
        mPreviousAttackHeld = attackHeld;
        mPreviousArcDashAim = arcDashAim;
        mLastTimestampUs = frame.timestampUs;
        mHaveTimestamp = true;
        return result;
    }
}
