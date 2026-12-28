#include "ArcDash.hpp"
#include "OpenMwArcDashMovement.hpp"
#include "OpenMwArcDashWorldRay.hpp"

#include <cmath>
#include <cstdint>
#include <limits>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return 1 + (__LINE__ - 1) % 255; \
    } while (false)

namespace
{
    using namespace OpenMWPS3::Input;

    constexpr float FrameSeconds = 1.0F / 60.0F;

    Vec3 add(const Vec3& left, const Vec3& right)
    {
        return { left.x + right.x, left.y + right.y,
            left.z + right.z };
    }

    Vec3 multiply(const Vec3& value, float scale)
    {
        return { value.x * scale, value.y * scale, value.z * scale };
    }

    float distance(const Vec3& left, const Vec3& right)
    {
        const float x = left.x - right.x;
        const float y = left.y - right.y;
        const float z = left.z - right.z;
        return std::sqrt(x * x + y * y + z * z);
    }

    float magnitude(const Vec3& value)
    {
        return std::sqrt(value.x * value.x + value.y * value.y
            + value.z * value.z);
    }

    class FlatWorld final : public IArcDashWorld
    {
    public:
        ArcDashHit castAimSegment(
            const Vec3& from, const Vec3& to) override
        {
            ++aimCasts;
            if (invalidAimResult)
            {
                ArcDashHit result;
                result.hit = true;
                result.fraction = 2.0F;
                return result;
            }
            ArcDashHit result;
            if (noGround)
                return result;
            const float fromHeight = from.z - groundZ;
            const float toHeight = to.z - groundZ;
            if (fromHeight < 0.0F || toHeight > 0.0F)
                return result;
            const float denominator = fromHeight - toHeight;
            if (denominator <= 0.0F)
                return result;
            result.hit = true;
            result.fraction = fromHeight / denominator;
            result.positionMetres = {
                from.x + (to.x - from.x) * result.fraction,
                from.y + (to.y - from.y) * result.fraction,
                groundZ,
            };
            result.normal = steepSurface ? Vec3 { -1.0F, 0.0F, 0.1F }
                                         : Vec3 { 0.0F, 0.0F, 1.0F };
            result.surface = landingSurface;
            return result;
        }

        bool capsuleClear(const Vec3&, float, float) override
        {
            ++clearanceQueries;
            return clearance;
        }

        ArcDashNavigationStatus findNavigationPath(const Vec3& start,
            const Vec3& destination, float, float,
            ArcDashPath& output) override
        {
            ++navigationQueries;
            output = {};
            if (navigationStatus != ArcDashNavigationStatus::Success)
                return navigationStatus;
            if (invalidPath)
            {
                output.pointCount = 1;
                output.points[0] = start;
                return navigationStatus;
            }
            if (nonFinitePath)
            {
                output.pointCount = 2;
                output.points[0] = start;
                output.points[1] = destination;
                output.points[1].x
                    = std::numeric_limits<float>::quiet_NaN();
                return navigationStatus;
            }
            if (longPath)
            {
                output.pointCount = 3;
                output.points[0] = start;
                output.points[1] = { -10.0F, 0.0F, start.z };
                output.points[2] = destination;
                return navigationStatus;
            }
            output.pointCount = 2;
            output.points[0] = start;
            output.points[1] = destination;
            return navigationStatus;
        }

        ArcDashHit sweepCapsule(const Vec3& from, const Vec3& to,
            float radius, float) override
        {
            ++capsuleSweeps;
            if (invalidSweepResult)
            {
                ArcDashHit result;
                result.hit = true;
                result.fraction = -1.0F;
                return result;
            }
            ArcDashHit result;
            if (!wallEnabled || to.x <= from.x)
                return result;
            const float collisionX = wallX - radius;
            if (from.x > collisionX || to.x < collisionX)
                return result;
            result.hit = true;
            result.fraction = (collisionX - from.x) / (to.x - from.x);
            result.positionMetres = {
                collisionX, from.y, from.z
                    + (to.z - from.z) * result.fraction,
            };
            result.normal = { -1.0F, 0.0F, 0.0F };
            result.surface = ArcDashSurface::WalkableWorld;
            return result;
        }

        ArcDashNavigationStatus navigationStatus
            = ArcDashNavigationStatus::Success;
        ArcDashSurface landingSurface = ArcDashSurface::WalkableWorld;
        bool clearance = true;
        bool steepSurface = false;
        bool invalidAimResult = false;
        bool invalidSweepResult = false;
        bool noGround = false;
        bool invalidPath = false;
        bool nonFinitePath = false;
        bool longPath = false;
        bool wallEnabled = false;
        float groundZ = 0.0F;
        float wallX = 1.0F;
        unsigned int aimCasts = 0;
        unsigned int clearanceQueries = 0;
        unsigned int navigationQueries = 0;
        unsigned int capsuleSweeps = 0;
    };

    ArcDashFrameInput frame(const Vec3& playerCentre)
    {
        ArcDashFrameInput result;
        result.playerCapsuleCentreMetres = playerCentre;
        result.deltaSeconds = FrameSeconds;
        result.devicesReady = true;
        result.aimRay.available = true;
        result.aimRay.originMetres = { 0.0F, 0.0F, 1.5F };
        result.aimRay.direction = { 1.0F, 0.0F, 0.0F };
        result.aimRay.confidence = 1.0F;
        return result;
    }

    bool safePolicy(const ArcDashOutput& output)
    {
        return output.playerVisible && !output.screenBlackout
            && !output.instantRelocation;
    }

    int translatedPlayerTravel(Hand dominant, float yaw, float frameSeconds,
        Vec3 expectedOrigin, Vec3 expectedDirection)
    {
        const Vec3 eye { 1000.0F, -2000.0F, 13.6F };
        auto config = defaultConfiguration(InputProfile::DualMove);
        config.dominantHand = dominant;
        const Hand offHand = oppositeHand(dominant);
        HandPresentation hands;
        hands.status = HandPresentationStatus::Ready;
        auto& tracked = hands.interactionRays[handIndex(offHand)];
        tracked.hand = offHand;
        tracked.available = true;
        tracked.originMetres = { 0.28F, -0.35F, -0.42F };
        tracked.direction = { 0.0F, 0.0F, -1.0F };

        FlatWorld world;
        world.groundZ = 12.0F;
        ArcDashController controller;
        CHECK(controller.start(config) == ArcDashStatus::Ready);
        auto input = frame({ eye.x, eye.y, world.groundZ + 0.93F });
        input.deltaSeconds = frameSeconds;
        input.intent.arcDashAim = true;
        input.aimRay = selectArcDashAimRay(config, hands);
        // v3.92 casts from a player-local point near (0, 0) against this remote cell's world geometry.
        CHECK(controller.update(input, world).preview.status != ArcDashTargetStatus::Valid);
        input.aimRay = openMwArcDashWorldRay(input.aimRay, eye, yaw);
        CHECK(input.aimRay.hand == offHand && input.aimRay.available);
        CHECK(distance(input.aimRay.originMetres, expectedOrigin) < 0.001F);
        CHECK(distance(input.aimRay.direction, expectedDirection) < 0.001F);
        auto step = controller.update(input, world);
        CHECK(step.preview.status == ArcDashTargetStatus::Valid && safePolicy(step));
        CHECK(distance(step.preview.aimPoints[0], expectedOrigin) < 0.001F);
        const Vec3 destination = step.preview.landingCapsuleCentreMetres;
        input.intent.arcDashAim = false;
        input.intent.arcDashCommit = true;
        step = controller.update(input, world);
        CHECK(step.event == ArcDashEvent::TraversalStarted && safePolicy(step));
        input.intent.arcDashCommit = false;
        step = controller.update(input, world);
        CHECK(step.queueOrdinaryMovement && safePolicy(step));
        CHECK(step.requestedWorldVelocityMetresPerSecond.x * expectedDirection.x
            + step.requestedWorldVelocityMetresPerSecond.y * expectedDirection.y > 0.0F);
        unsigned int frames = 0;
        const ArcDashSettings settings;
        while (step.queueOrdinaryMovement && frames < 300)
        {
            const Vec3 displacement = multiply(step.requestedWorldVelocityMetresPerSecond, frameSeconds);
            CHECK(magnitude(displacement) <= settings.traversalSpeedMetresPerSecond * frameSeconds + 0.001F);
            input.playerCapsuleCentreMetres = add(input.playerCapsuleCentreMetres, displacement);
            step = controller.update(input, world);
            CHECK(safePolicy(step));
            ++frames;
        }
        CHECK(frames > 2 && step.event == ArcDashEvent::TraversalCompleted);
        CHECK(distance(input.playerCapsuleCentreMetres, destination) <= settings.arrivalToleranceMetres);
        return 0;
    }
}

int main()
{
    using namespace OpenMWPS3::Input;
    CHECK(translatedPlayerTravel(Hand::Right, 0.0F, 1.0F / 60.0F,
        { 1000.28F, -1999.58F, 13.25F }, { 0, 1, 0 }) == 0);
    CHECK(translatedPlayerTravel(Hand::Left, 1.57079633F, 1.0F / 30.0F,
        { 1000.42F, -2000.28F, 13.25F }, { 1, 0, 0 }) == 0);

    constexpr ArcDashPolicy policy = arcDashPolicy();
    static_assert(policy.dualMoveOnly && policy.continuousMotion
        && policy.playerRemainsVisible && !policy.permitsInstantRelocation
        && !policy.permitsScreenBlackout);

    Vec3 localVelocity;
    CHECK(openMwArcDashLocalVelocity(
        { 1.0F, -2.0F, 0.5F }, 0.0F, 70.0F, localVelocity));
    CHECK(std::fabs(localVelocity.x - 70.0F) < 0.0001F);
    CHECK(std::fabs(localVelocity.y + 140.0F) < 0.0001F);
    CHECK(std::fabs(localVelocity.z - 35.0F) < 0.0001F);
    constexpr float HalfPi = 1.57079632679489661923F;
    CHECK(openMwArcDashLocalVelocity(
        { 1.0F, 0.0F, 0.0F }, HalfPi, 70.0F, localVelocity));
    CHECK(std::fabs(localVelocity.x) < 0.0001F);
    CHECK(std::fabs(localVelocity.y - 70.0F) < 0.0001F);
    CHECK(std::fabs(localVelocity.z) < 0.0001F);
    CHECK(!openMwArcDashLocalVelocity({ 1.0F, 0.0F, 0.0F }, 0.0F,
        0.0F, localVelocity));
    CHECK(std::fabs(localVelocity.x) < 0.0001F);

    ArcDashSettings settings;
    CHECK(isValid(settings));
    settings.maximumSlideIterations = 0;
    CHECK(!isValid(settings));
    settings = {};
    settings.maximumPathDeviationMetres = 0.25F;
    CHECK(!isValid(settings));
    settings = {};

    ArcDashController rejected;
    CHECK(rejected.start(defaultConfiguration(InputProfile::DualShock3))
        == ArcDashStatus::InvalidConfiguration);

    const InputConfiguration dual
        = defaultConfiguration(InputProfile::DualMove);
    CHECK(arcDashAimHand(dual) == Hand::Left);
    ArcDashController controller;
    CHECK(controller.start(dual) == ArcDashStatus::Ready);
    CHECK(controller.aimHand() == Hand::Left);
    FlatWorld world;
    Vec3 player { 0.0F, 0.0F, 0.93F };
    ArcDashFrameInput input = frame(player);
    input.intent.arcDashAim = true;
    ArcDashOutput output = controller.update(input, world);
    CHECK(output.status == ArcDashStatus::Ready);
    CHECK(output.phase == ArcDashPhase::Aiming);
    CHECK(output.event == ArcDashEvent::AimUpdated);
    CHECK(output.preview.status == ArcDashTargetStatus::Valid);
    CHECK(output.preview.aimPointCount > 2);
    CHECK(output.preview.navigationPath.pointCount == 2);
    CHECK(output.preview.landingCapsuleCentreMetres.x > 3.0F);
    CHECK(output.renderPreview && !output.queueOrdinaryMovement);
    CHECK(safePolicy(output));
    CHECK(world.aimCasts > 1 && world.navigationQueries == 1);

    const Vec3 destination = output.preview.landingCapsuleCentreMetres;
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    output = controller.update(input, world);
    CHECK(output.phase == ArcDashPhase::Traversing);
    CHECK(output.event == ArcDashEvent::TraversalStarted);
    CHECK(!output.queueOrdinaryMovement);

    InputConfiguration leftDominant = dual;
    leftDominant.dominantHand = Hand::Left;
    ArcDashController handedController;
    CHECK(handedController.start(leftDominant) == ArcDashStatus::Ready);
    CHECK(handedController.aimHand() == Hand::Right);
    ArcDashFrameInput wrongHandFrame
        = frame({ 0.0F, 0.0F, 0.93F });
    wrongHandFrame.intent.arcDashAim = true;
    output = handedController.update(wrongHandFrame, world);
    CHECK(output.status == ArcDashStatus::InvalidFrame);
    wrongHandFrame.aimRay.hand = Hand::Right;
    output = handedController.update(wrongHandFrame, world);
    CHECK(output.preview.status == ArcDashTargetStatus::Valid);

    HandPresentation handPresentation;
    handPresentation.status = HandPresentationStatus::Ready;
    handPresentation.interactionRays[handIndex(Hand::Left)].hand
        = Hand::Left;
    handPresentation.interactionRays[handIndex(Hand::Left)].available = true;
    handPresentation.interactionRays[handIndex(Hand::Right)].hand
        = Hand::Right;
    handPresentation.interactionRays[handIndex(Hand::Right)].available = true;
    CHECK(selectArcDashAimRay(dual, handPresentation).hand == Hand::Left);
    CHECK(selectArcDashAimRay(leftDominant, handPresentation).hand
        == Hand::Right);
    CHECK(safePolicy(output));

    input.intent.arcDashCommit = false;
    unsigned int movementFrames = 0;
    bool completed = false;
    for (unsigned int index = 0; index < 300; ++index)
    {
        input.playerCapsuleCentreMetres = player;
        output = controller.update(input, world);
        CHECK(safePolicy(output));
        if (output.queueOrdinaryMovement)
        {
            const Vec3 displacement = multiply(
                output.requestedWorldVelocityMetresPerSecond,
                input.deltaSeconds);
            CHECK(magnitude(displacement)
                <= settings.traversalSpeedMetresPerSecond
                        * settings.maximumDeltaSeconds
                    + 0.0001F);
            player = add(player, displacement);
            ++movementFrames;
        }
        if (output.event == ArcDashEvent::TraversalCompleted)
        {
            completed = true;
            break;
        }
    }
    CHECK(completed);
    CHECK(movementFrames > 2);
    CHECK(distance(player, destination)
        <= settings.arrivalToleranceMetres + 0.0001F);
    CHECK(controller.phase() == ArcDashPhase::Idle);

    ArcDashController clampedDelta;
    FlatWorld clampedWorld;
    CHECK(clampedDelta.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.deltaSeconds = 0.2F;
    input.intent.arcDashAim = true;
    CHECK(clampedDelta.update(input, clampedWorld).preview.status
        == ArcDashTargetStatus::Valid);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    CHECK(clampedDelta.update(input, clampedWorld).event
        == ArcDashEvent::TraversalStarted);
    input.intent.arcDashCommit = false;
    output = clampedDelta.update(input, clampedWorld);
    CHECK(output.queueOrdinaryMovement);
    CHECK(magnitude(output.requestedWorldVelocityMetresPerSecond)
            * input.deltaSeconds
        <= settings.traversalSpeedMetresPerSecond
                * settings.maximumDeltaSeconds
            + 0.0001F);

    ArcDashController blocked;
    FlatWorld blockedWorld;
    CHECK(blocked.start(dual) == ArcDashStatus::Ready);
    player = { 0.0F, 0.0F, 0.93F };
    input = frame(player);
    input.intent.arcDashAim = true;
    CHECK(blocked.update(input, blockedWorld).preview.status
        == ArcDashTargetStatus::Valid);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    CHECK(blocked.update(input, blockedWorld).event
        == ArcDashEvent::TraversalStarted);
    blockedWorld.wallEnabled = true;
    input.intent.arcDashCommit = false;
    bool cancelled = false;
    for (unsigned int index = 0; index < 120; ++index)
    {
        input.playerCapsuleCentreMetres = player;
        output = blocked.update(input, blockedWorld);
        if (output.queueOrdinaryMovement)
            player = add(player,
                multiply(output.requestedWorldVelocityMetresPerSecond,
                    input.deltaSeconds));
        CHECK(player.x <= blockedWorld.wallX
                - settings.capsuleRadiusMetres
            + 0.001F);
        if (output.event == ArcDashEvent::Cancelled)
        {
            CHECK(output.cancelReason
                == ArcDashCancelReason::DynamicObstacle);
            cancelled = true;
            break;
        }
    }
    CHECK(cancelled);

    ArcDashController invalidTargets;
    CHECK(invalidTargets.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    FlatWorld steepWorld;
    steepWorld.steepSurface = true;
    CHECK(invalidTargets.update(input, steepWorld).preview.status
        == ArcDashTargetStatus::SurfaceTooSteep);
    FlatWorld occupiedWorld;
    occupiedWorld.clearance = false;
    CHECK(invalidTargets.update(input, occupiedWorld).preview.status
        == ArcDashTargetStatus::LandingClearanceBlocked);
    FlatWorld noPathWorld;
    noPathWorld.navigationStatus = ArcDashNavigationStatus::NoPath;
    CHECK(invalidTargets.update(input, noPathWorld).preview.status
        == ArcDashTargetStatus::NavigationRejected);
    FlatWorld partialPathWorld;
    partialPathWorld.navigationStatus
        = ArcDashNavigationStatus::PartialPath;
    CHECK(invalidTargets.update(input, partialPathWorld).preview.status
        == ArcDashTargetStatus::NavigationRejected);
    FlatWorld unavailableNavigationWorld;
    unavailableNavigationWorld.navigationStatus
        = ArcDashNavigationStatus::Unavailable;
    CHECK(invalidTargets.update(input, unavailableNavigationWorld)
              .preview.status
        == ArcDashTargetStatus::NavigationUnavailable);
    FlatWorld invalidPathWorld;
    invalidPathWorld.invalidPath = true;
    CHECK(invalidTargets.update(input, invalidPathWorld).preview.status
        == ArcDashTargetStatus::NavigationPathInvalid);
    FlatWorld nonFinitePathWorld;
    nonFinitePathWorld.nonFinitePath = true;
    CHECK(invalidTargets.update(input, nonFinitePathWorld).preview.status
        == ArcDashTargetStatus::NavigationPathInvalid);
    FlatWorld longPathWorld;
    longPathWorld.longPath = true;
    CHECK(invalidTargets.update(input, longPathWorld).preview.status
        == ArcDashTargetStatus::NavigationPathTooLong);
    FlatWorld preflightBlockedWorld;
    preflightBlockedWorld.wallEnabled = true;
    CHECK(invalidTargets.update(input, preflightBlockedWorld).preview.status
        == ArcDashTargetStatus::NavigationPathBlocked);
    FlatWorld unsupportedWorld;
    unsupportedWorld.landingSurface = ArcDashSurface::Actor;
    CHECK(invalidTargets.update(input, unsupportedWorld).preview.status
        == ArcDashTargetStatus::UnsupportedSurface);
    FlatWorld waterWorld;
    waterWorld.landingSurface = ArcDashSurface::Water;
    CHECK(invalidTargets.update(input, waterWorld).preview.status
        == ArcDashTargetStatus::Valid);

    ArcDashSettings drySettings;
    drySettings.allowWaterLanding = false;
    ArcDashController dryController;
    CHECK(dryController.start(dual, drySettings) == ArcDashStatus::Ready);
    CHECK(dryController.update(input, waterWorld).preview.status
        == ArcDashTargetStatus::UnsupportedSurface);

    ArcDashSettings lowRiseSettings;
    lowRiseSettings.maximumLandingRiseMetres = 0.5F;
    ArcDashController lowRiseController;
    CHECK(lowRiseController.start(dual, lowRiseSettings)
        == ArcDashStatus::Ready);
    FlatWorld raisedGroundWorld;
    raisedGroundWorld.groundZ = 1.0F;
    CHECK(lowRiseController.update(input, raisedGroundWorld).preview.status
        == ArcDashTargetStatus::LandingHeightRejected);
    FlatWorld invalidWorld;
    invalidWorld.invalidAimResult = true;
    output = invalidTargets.update(input, invalidWorld);
    CHECK(output.status == ArcDashStatus::InvalidWorldResult);
    CHECK(output.preview.status == ArcDashTargetStatus::WorldQueryInvalid);
    FlatWorld invalidSweepWorld;
    invalidSweepWorld.invalidSweepResult = true;
    output = invalidTargets.update(input, invalidSweepWorld);
    CHECK(output.status == ArcDashStatus::InvalidWorldResult);
    CHECK(output.preview.status == ArcDashTargetStatus::WorldQueryInvalid);
    FlatWorld rangeWorld;
    rangeWorld.noGround = true;
    output = invalidTargets.update(input, rangeWorld);
    CHECK(output.preview.status == ArcDashTargetStatus::AimRangeExceeded);

    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    output = invalidTargets.update(input, rangeWorld);
    CHECK(output.event == ArcDashEvent::CommitRejected);
    CHECK(output.phase == ArcDashPhase::Idle);

    ArcDashController interruptions;
    FlatWorld interruptionWorld;
    CHECK(interruptions.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    CHECK(interruptions.update(input, interruptionWorld).preview.status
        == ArcDashTargetStatus::Valid);
    input.devicesReady = false;
    output = interruptions.update(input, interruptionWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason == ArcDashCancelReason::DeviceLost);
    CHECK(!output.queueOrdinaryMovement && safePolicy(output));

    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    interruptions.update(input, interruptionWorld);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    CHECK(interruptions.update(input, interruptionWorld).event
        == ArcDashEvent::TraversalStarted);
    input.intent.arcDashCommit = false;
    input.menuOpen = true;
    output = interruptions.update(input, interruptionWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason == ArcDashCancelReason::MenuOpened);

    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    interruptions.update(input, interruptionWorld);
    input.cellChanged = true;
    output = interruptions.update(input, interruptionWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason == ArcDashCancelReason::CellChanged);

    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    interruptions.update(input, interruptionWorld);
    input.movementAllowed = false;
    output = interruptions.update(input, interruptionWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason
        == ArcDashCancelReason::MovementDisallowed);

    ArcDashController startDrift;
    FlatWorld driftWorld;
    CHECK(startDrift.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    CHECK(startDrift.update(input, driftWorld).preview.status
        == ArcDashTargetStatus::Valid);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    input.playerCapsuleCentreMetres.x = 1.0F;
    output = startDrift.update(input, driftWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason == ArcDashCancelReason::StartDrifted);

    ArcDashController pathDeviation;
    FlatWorld deviationWorld;
    CHECK(pathDeviation.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    CHECK(pathDeviation.update(input, deviationWorld).preview.status
        == ArcDashTargetStatus::Valid);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    CHECK(pathDeviation.update(input, deviationWorld).event
        == ArcDashEvent::TraversalStarted);
    input.intent.arcDashCommit = false;
    input.playerCapsuleCentreMetres.y = 1.0F;
    output = pathDeviation.update(input, deviationWorld);
    CHECK(output.event == ArcDashEvent::Cancelled);
    CHECK(output.cancelReason == ArcDashCancelReason::PathDeviation);

    ArcDashController trackingUnavailable;
    CHECK(trackingUnavailable.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    input.aimRay.available = false;
    output = trackingUnavailable.update(input, world);
    CHECK(output.preview.status
        == ArcDashTargetStatus::TrackingUnavailable);
    CHECK(!output.queueOrdinaryMovement);

    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.locomotionAxes.x = 0.5F;
    output = trackingUnavailable.update(input, world);
    CHECK(output.status == ArcDashStatus::InvalidFrame);
    CHECK(!output.queueOrdinaryMovement);

    ArcDashController deterministicA;
    ArcDashController deterministicB;
    FlatWorld deterministicWorldA;
    FlatWorld deterministicWorldB;
    CHECK(deterministicA.start(dual) == ArcDashStatus::Ready);
    CHECK(deterministicB.start(dual) == ArcDashStatus::Ready);
    input = frame({ 0.0F, 0.0F, 0.93F });
    input.intent.arcDashAim = true;
    const ArcDashOutput aimA
        = deterministicA.update(input, deterministicWorldA);
    const ArcDashOutput aimB
        = deterministicB.update(input, deterministicWorldB);
    CHECK(aimA.preview.status == aimB.preview.status);
    CHECK(aimA.preview.aimPointCount == aimB.preview.aimPointCount);
    CHECK(distance(aimA.preview.landingCapsuleCentreMetres,
              aimB.preview.landingCapsuleCentreMetres)
        < 0.000001F);
    input.intent.arcDashAim = false;
    input.intent.arcDashCommit = true;
    CHECK(deterministicA.update(input, deterministicWorldA).event
        == ArcDashEvent::TraversalStarted);
    CHECK(deterministicB.update(input, deterministicWorldB).event
        == ArcDashEvent::TraversalStarted);
    input.intent.arcDashCommit = false;
    const ArcDashOutput stepA
        = deterministicA.update(input, deterministicWorldA);
    const ArcDashOutput stepB
        = deterministicB.update(input, deterministicWorldB);
    CHECK(stepA.queueOrdinaryMovement == stepB.queueOrdinaryMovement);
    CHECK(distance(stepA.requestedWorldVelocityMetresPerSecond,
              stepB.requestedWorldVelocityMetresPerSecond)
        < 0.000001F);
    return 0;
}
