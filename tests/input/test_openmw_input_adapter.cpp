#include "OpenMwInputAdapter.hpp"
#include "GameplaySidebandBinding.hpp"
#include "OpenMwHandPresentationTransform.hpp"

#include <cmath>
#include <cstddef>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    using namespace OpenMWPS3::Input;

    constexpr std::size_t index(OpenMwActionChannel channel)
    {
        return static_cast<std::size_t>(channel);
    }

    bool close(float left, float right)
    {
        return std::fabs(left - right) < 0.000001F;
    }

    MotionRoutedInput readySingleMove()
    {
        MotionRoutedInput result;
        result.routed.status = RouteStatus::Ready;
        result.routed.freeMotionHands[handIndex(Hand::Right)] = true;
        HandPose& pose = result.routed.hands[handIndex(Hand::Right)];
        pose.orientation.w = 1.0F;
        pose.confidence = 1.0F;
        pose.trackingStatus = TrackingStatus::OpticalTracked;
        return result;
    }
}

int main()
{
    using namespace OpenMWPS3::Input;

    OpenMwInputAdapter adapter;
    CHECK(adapter.update({}).status == RouteStatus::NotStarted);

    const InputConfiguration pad
        = defaultConfiguration(InputProfile::DualShock3);
    CHECK(adapter.start(pad) == RouteStatus::Ready);
    MotionRoutedInput padInput;
    padInput.routed.status = RouteStatus::Ready;
    padInput.routed.intent.activate = true;
    const OpenMwActionFrame padFrame = adapter.update(padInput);
    CHECK(padFrame.status == RouteStatus::Ready);
    CHECK(!padFrame.nativeChannelsEnabled);
    for (bool authoritative : padFrame.authoritative)
        CHECK(!authoritative);
    adapter.stop();

    InputConfiguration single
        = defaultConfiguration(InputProfile::MoveNavigation);
    single.singleTrackedHand = Hand::Right;
    single.lookMode = LookMode::Smooth;
    CHECK(adapter.start(single) == RouteStatus::Ready);
    MotionRoutedInput routed = readySingleMove();
    routed.routed.intent.locomotionAxes = { 0.5F, -0.75F };
    routed.routed.intent.lookDelta = { -0.25F, 0.75F };
    routed.routed.intent.activate = true;
    routed.routed.intent.attackHeld = true;
    routed.routed.intent.jumpHeld = true;
    routed.routed.intent.crouchHeld = true;
    routed.routed.intent.block = true;
    routed.combat.attackType = AttackType::Slash;
    routed.combat.charge01 = 0.75F;
    routed.combat.motionDriven = true;
    OpenMwActionFrame frame = adapter.update(routed);
    CHECK(frame.status == RouteStatus::Ready);
    CHECK(frame.nativeChannelsEnabled);
    for (bool authoritative : frame.authoritative)
        CHECK(authoritative);
    CHECK(close(frame.values[index(OpenMwActionChannel::Activate)], 1.0F));
    CHECK(close(frame.values[index(OpenMwActionChannel::Use)], 1.0F));
    CHECK(close(frame.values[index(OpenMwActionChannel::Jump)], 1.0F));
    CHECK(close(frame.values[index(OpenMwActionChannel::Sneak)], 1.0F));
    CHECK(close(frame.values[index(OpenMwActionChannel::MoveLeftRight)], 0.75F));
    CHECK(close(frame.values[index(OpenMwActionChannel::MoveForwardBackward)], 0.125F));
    CHECK(close(frame.values[index(OpenMwActionChannel::LookLeftRight)], 0.375F));
    CHECK(close(frame.values[index(OpenMwActionChannel::LookUpDown)], 0.875F));
    CHECK(frame.blockHeld && frame.joystickActivity);
    CHECK(frame.handPresentation.status == HandPresentationStatus::Ready);

    clearGameplaySideband();
    CHECK(!gameplaySidebandBinding().published);
    CHECK(!publishGameplaySideband({}, 7));
    CHECK(publishGameplaySideband(frame, 7));
    GameplaySidebandBinding sideband = gameplaySidebandBinding();
    CHECK(sideband.published);
    CHECK(sideband.configurationGeneration == 7);
    CHECK(sideband.sequence != 0);
    CHECK(sideband.actions.combat.attackType == AttackType::Slash);
    CHECK(sideband.actions.blockHeld);
    const std::uint64_t publishedSequence = sideband.sequence;
    clearGameplaySideband();
    sideband = gameplaySidebandBinding();
    CHECK(!sideband.published);
    CHECK(sideband.sequence > publishedSequence);

    OpenMwHandTarget handTarget;
    CHECK(openMwHandTarget(
        frame.handPresentation.hands[handIndex(Hand::Right)], Hand::Right,
        handTarget));
    CHECK(handTarget.tracked);
    CHECK(close(handTarget.positionUnits.x, 0.0F));
    CHECK(close(handTarget.positionUnits.y, 0.0F));
    CHECK(close(handTarget.positionUnits.z, 0.0F));
    CHECK(close(handTarget.orientation.z, 0.70710678F));
    CHECK(close(handTarget.orientation.w, 0.70710678F));
    CHECK(!openMwHandTarget(
        frame.handPresentation.hands[handIndex(Hand::Left)], Hand::Left,
        handTarget));

    routed.routed.status = RouteStatus::PrimaryMoveRequired;
    frame = adapter.update(routed);
    CHECK(frame.status == RouteStatus::PrimaryMoveRequired);
    CHECK(close(frame.values[index(OpenMwActionChannel::Use)], 0.0F));
    CHECK(close(frame.values[index(OpenMwActionChannel::MoveLeftRight)], 0.5F));
    CHECK(frame.nativeChannelsEnabled && !frame.joystickActivity);

    InputConfiguration dual = defaultConfiguration(InputProfile::DualMove);
    dual.lookMode = LookMode::Snap;
    CHECK(adapter.start(dual) == RouteStatus::Ready);
    MotionRoutedInput dualInput;
    dualInput.routed.status = RouteStatus::Ready;
    dualInput.routed.freeMotionHands = { true, true };
    for (HandPose& pose : dualInput.routed.hands)
    {
        pose.orientation.w = 1.0F;
        pose.confidence = 1.0F;
        pose.trackingStatus = TrackingStatus::OpticalTracked;
    }
    dualInput.routed.intent.lookDelta.x = 0.7853981633974483F;
    dualInput.routed.intent.arcDashCommit = true;
    frame = adapter.update(dualInput);
    CHECK(close(frame.snapYawRadians, 0.7853981633974483F));
    CHECK(close(frame.values[index(OpenMwActionChannel::LookLeftRight)], 0.5F));
    CHECK(frame.arcDashCommit);
    CHECK(frame.handPresentation.status == HandPresentationStatus::Ready);
    return 0;
}
