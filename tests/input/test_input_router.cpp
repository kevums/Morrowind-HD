#include "InputRouter.hpp"

#include <cmath>
#include <limits>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    using namespace OpenMWPS3::Input;

    bool close(float left, float right)
    {
        return std::fabs(left - right) < 0.000001F;
    }

    MoveSample trackedMove(float confidence = 0.9F)
    {
        MoveSample result;
        result.connected = true;
        result.calibrated = true;
        result.pose.positionMetres = { 1.0F, 2.0F, 3.0F };
        result.pose.orientation = { 0.0F, 0.0F, 0.0F, 1.0F };
        result.pose.confidence = confidence;
        result.pose.trackingStatus = TrackingStatus::OpticalTracked;
        result.pose.sampleTimestampUs = 100;
        return result;
    }

    RawInputFrame moveFrame()
    {
        RawInputFrame result;
        result.timestampUs = 100;
        result.navigationConnected = true;
        result.navigationTransport
            = NavTransport::GemExternalPortAccessoryFallback;
        result.playStationEyeConnected = true;
        result.moves[0] = trackedMove();
        return result;
    }
}

int main()
{
    using namespace OpenMWPS3::Input;

    constexpr ProfileContract padContract
        = contractForProfile(InputProfile::DualShock3);
    constexpr ProfileContract singleContract
        = contractForProfile(InputProfile::MoveNavigation);
    constexpr ProfileContract dualContract
        = contractForProfile(InputProfile::DualMove);
    static_assert(padContract.fixedUiPanes && !padContract.headTracking);
    static_assert(singleContract.trackedHandCount == 1
        && singleContract.locomotion == LocomotionMode::NavigationStick);
    static_assert(dualContract.trackedHandCount == 2
        && dualContract.locomotion == LocomotionMode::ContinuousArcDashOnly);
    static_assert(!dualContract.permitsInstantTeleport
        && !dualContract.permitsTeleportBlackout);

    InputRouter padRouter;
    CHECK(padRouter.route({}).status == RouteStatus::NotStarted);
    const InputConfiguration padConfig
        = defaultConfiguration(InputProfile::DualShock3);
    CHECK(padRouter.start(padConfig) == RouteStatus::Ready);
    CHECK(padRouter.configuration().profile == InputProfile::DualShock3);

    RawInputFrame padFrame;
    padFrame.timestampUs = 1;
    CHECK(padRouter.route(padFrame).status == RouteStatus::DualShock3Required);
    padFrame.dualShock3Connected = true;
    padFrame.axes[static_cast<std::size_t>(AxisSource::PadLeftX)] = 0.5F;
    padFrame.axes[static_cast<std::size_t>(AxisSource::PadLeftY)] = -0.5F;
    padFrame.controls = controlBit(PhysicalControl::PadR1)
        | controlBit(PhysicalControl::PadCross);
    RoutedInput padFirst = padRouter.route(padFrame);
    CHECK(padFirst.status == RouteStatus::Ready);
    CHECK(close(padFirst.intent.locomotionAxes.x, 0.4117647F));
    CHECK(close(padFirst.intent.locomotionAxes.y, -0.4117647F));
    CHECK(padFirst.intent.attackHeld);
    CHECK(padFirst.intent.attackStart && !padFirst.intent.attackRelease);
    CHECK(padFirst.intent.activate);
    CHECK(!padFirst.freeMotionHands[0] && !padFirst.freeMotionHands[1]);

    padFrame.timestampUs = 2;
    RoutedInput padHeld = padRouter.route(padFrame);
    CHECK(padHeld.intent.attackHeld);
    CHECK(!padHeld.intent.attackStart && !padHeld.intent.activate);
    padFrame.timestampUs = 3;
    padFrame.controls = 0;
    const GameplayIntent padReleased = padRouter.route(padFrame).intent;
    CHECK(!padReleased.attackHeld && padReleased.attackRelease);
    padFrame.timestampUs = 2;
    CHECK(padRouter.route(padFrame).status == RouteStatus::TimestampRegressed);

    InputConfiguration singleConfig
        = defaultConfiguration(InputProfile::MoveNavigation);
    singleConfig.singleTrackedHand = Hand::Left;
    InputRouter singleRouter;
    CHECK(singleRouter.start(singleConfig) == RouteStatus::Ready);
    RawInputFrame singleFrame = moveFrame();
    singleFrame.navigationConnected = false;
    singleFrame.navigationTransport = NavTransport::None;
    CHECK(singleRouter.route(singleFrame).status
        == RouteStatus::NavigationControllerRequired);
    singleFrame.navigationConnected = true;
    singleFrame.navigationTransport = NavTransport::PadPeripheral;
    singleFrame.axes[static_cast<std::size_t>(AxisSource::NavigationX)] = 0.8F;
    singleFrame.axes[static_cast<std::size_t>(AxisSource::MovePrimaryAimX)] = 0.5F;
    RoutedInput singleUnclutched = singleRouter.route(singleFrame);
    CHECK(singleUnclutched.status == RouteStatus::Ready);
    CHECK(singleUnclutched.freeMotionHands[handIndex(Hand::Left)]);
    CHECK(!singleUnclutched.freeMotionHands[handIndex(Hand::Right)]);
    CHECK(close(singleUnclutched.hands[handIndex(Hand::Left)].positionMetres.x,
        1.0F));
    CHECK(singleUnclutched.intent.lookDelta.x == 0.0F);
    CHECK(singleUnclutched.intent.locomotionAxes.x > 0.0F);

    singleFrame.timestampUs = 101;
    singleFrame.controls = controlBit(PhysicalControl::NavL2);
    CHECK(singleRouter.route(singleFrame).intent.lookDelta.x > 0.0F);

    singleFrame.timestampUs = 102;
    singleFrame.controls = 0;
    singleFrame.moves[0].gestureAttack = true;
    singleFrame.moves[0].pose.confidence = 0.69F;
    RoutedInput suppressed = singleRouter.route(singleFrame);
    CHECK(suppressed.gestureAttackSuppressed);
    CHECK(!suppressed.intent.attackStart);
    singleFrame.timestampUs = 103;
    singleFrame.moves[0].pose.confidence = 0.9F;
    CHECK(singleRouter.route(singleFrame).intent.attackStart);
    singleFrame.timestampUs = 104;
    singleFrame.moves[0].pose.confidence = 0.2F;
    RoutedInput confidenceLost = singleRouter.route(singleFrame);
    CHECK(confidenceLost.gestureAttackSuppressed);
    CHECK(confidenceLost.intent.attackRelease);

    singleFrame.timestampUs = 105;
    singleFrame.controls = controlBit(PhysicalControl::MovePrimaryTrigger);
    RoutedInput buttonFallback = singleRouter.route(singleFrame);
    CHECK(buttonFallback.gestureAttackSuppressed);
    CHECK(buttonFallback.intent.attackStart);

    InputConfiguration dualConfig = defaultConfiguration(InputProfile::DualMove);
    dualConfig.dominantHand = Hand::Right;
    dualConfig.lookMode = LookMode::Snap;
    InputRouter dualRouter;
    CHECK(dualRouter.start(dualConfig) == RouteStatus::Ready);
    RawInputFrame dualFrame = moveFrame();
    dualFrame.navigationConnected = false;
    dualFrame.navigationTransport = NavTransport::None;
    dualFrame.moves[1] = trackedMove();
    dualFrame.moves[1].pose.positionMetres.x = -1.0F;
    dualFrame.controls = controlBit(PhysicalControl::MoveSecondaryMove)
        | controlBit(PhysicalControl::MoveSecondaryTriangle);
    RoutedInput aiming = dualRouter.route(dualFrame);
    CHECK(aiming.status == RouteStatus::Ready);
    CHECK(aiming.intent.arcDashAim && !aiming.intent.arcDashCommit);
    CHECK(aiming.intent.locomotionAxes.x == 0.0F
        && aiming.intent.locomotionAxes.y == 0.0F);
    CHECK(aiming.intent.lookDelta.x > 0.78F);
    CHECK(aiming.freeMotionHands[0] && aiming.freeMotionHands[1]);
    CHECK(close(aiming.hands[handIndex(Hand::Right)].positionMetres.x, 1.0F));
    CHECK(close(aiming.hands[handIndex(Hand::Left)].positionMetres.x, -1.0F));

    dualFrame.timestampUs = 101;
    dualFrame.controls = 0;
    RoutedInput committed = dualRouter.route(dualFrame);
    CHECK(!committed.intent.arcDashAim && committed.intent.arcDashCommit);

    InputConfiguration forbiddenDual = dualConfig;
    forbiddenDual.bindings.axes[forbiddenDual.bindings.axisCount++] = {
        AxisSource::NavigationX, AxisTarget::LocomotionX, 1.0F
    };
    CHECK(!isValid(forbiddenDual));
    CHECK(InputRouter {}.start(forbiddenDual)
        == RouteStatus::InvalidConfiguration);

    RawInputFrame invalid = moveFrame();
    invalid.axes[0] = std::numeric_limits<float>::quiet_NaN();
    CHECK(!isValid(invalid));
    return 0;
}
