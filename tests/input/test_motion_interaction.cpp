#include "HandPresentation.hpp"
#include "InputTrace.hpp"
#include "MotionCombat.hpp"
#include "TrackingSpace.hpp"

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    using namespace OpenMWPS3::Input;

    bool close(float left, float right, float epsilon = 0.00001F)
    {
        return std::fabs(left - right) < epsilon;
    }

    HandPose trackedPose(std::uint64_t timestampUs, const Vec3& position,
        const Vec3& velocity, float confidence = 1.0F)
    {
        HandPose result;
        result.positionMetres = position;
        result.orientation.w = 1.0F;
        result.linearVelocityMetresPerSecond = velocity;
        result.confidence = confidence;
        result.trackingStatus = TrackingStatus::OpticalTracked;
        result.sampleTimestampUs = timestampUs;
        return result;
    }

    RawInputFrame moveFrame(std::uint64_t timestampUs,
        const HandPose& primary)
    {
        RawInputFrame result;
        result.timestampUs = timestampUs;
        result.navigationConnected = true;
        result.navigationTransport = NavTransport::PadPeripheral;
        result.playStationEyeConnected = true;
        result.moves[0].connected = true;
        result.moves[0].calibrated = true;
        result.moves[0].pose = primary;
        return result;
    }

    int verifyClassifier(AttackType expected, const Vec3& displacement,
        const Vec3& velocity)
    {
        MotionCombatClassifier classifier;
        CHECK(classifier.start({}, 0.70F) == MotionCombatStatus::Ready);
        MotionCombatOutput output = classifier.update(
            trackedPose(1000, {}, velocity), 1000);
        CHECK(output.phase == MotionCombatPhase::Candidate);
        CHECK(!output.attackStarted && !output.gestureHeld);
        output = classifier.update(
            trackedPose(61000, displacement, velocity), 61000);
        CHECK(output.status == MotionCombatStatus::Ready);
        CHECK(output.phase == MotionCombatPhase::Active);
        CHECK(output.attackStarted && output.gestureHeld);
        CHECK(output.attackType == expected);
        CHECK(output.charge01 > 0.0F && output.charge01 < 1.0F);
        output = classifier.update(
            trackedPose(77000, displacement, {}), 77000);
        CHECK(output.phase == MotionCombatPhase::Cooldown);
        CHECK(output.attackReleased && !output.gestureHeld);
        CHECK(output.attackType == expected);
        return 0;
    }
}

int main()
{
    using namespace OpenMWPS3::Input;

    MotionCombatSettings settings;
    CHECK(isValid(settings));
    settings.releaseSpeedMetresPerSecond
        = settings.activationSpeedMetresPerSecond;
    CHECK(!isValid(settings));
    settings = {};

    CHECK(verifyClassifier(AttackType::Slash, { 0.14F, 0.0F, 0.0F },
              { 2.0F, 0.0F, 0.0F })
        == 0);
    CHECK(verifyClassifier(AttackType::Chop, { 0.0F, -0.14F, 0.0F },
              { 0.0F, -2.0F, 0.0F })
        == 0);
    CHECK(verifyClassifier(AttackType::Thrust, { 0.0F, 0.0F, 0.14F },
              { 0.0F, 0.0F, 2.0F })
        == 0);

    MotionCombatClassifier backwardThrust;
    CHECK(backwardThrust.start({}, 0.70F) == MotionCombatStatus::Ready);
    backwardThrust.update(
        trackedPose(0, {}, { 0.0F, 0.0F, -2.0F }), 0);
    MotionCombatOutput output = backwardThrust.update(
        trackedPose(60000, { 0.0F, 0.0F, -0.20F },
            { 0.0F, 0.0F, -2.0F }),
        60000);
    CHECK(!output.attackStarted && output.attackType == AttackType::None);

    MotionCombatClassifier antiWaggle;
    CHECK(antiWaggle.start({}, 0.70F) == MotionCombatStatus::Ready);
    antiWaggle.update(trackedPose(0, {}, { 2.0F, 0.0F, 0.0F }), 0);
    output = antiWaggle.update(trackedPose(60000, { 0.02F, 0.0F, 0.0F },
                                   { 2.0F, 0.0F, 0.0F }),
        60000);
    CHECK(!output.attackStarted);
    output = antiWaggle.update(trackedPose(120000,
                                   { -0.02F, 0.0F, 0.0F },
                                   { -2.0F, 0.0F, 0.0F }),
        120000);
    CHECK(!output.attackStarted);
    output = antiWaggle.update(
        trackedPose(180000, {}, {}), 180000);
    CHECK(output.phase == MotionCombatPhase::Idle);
    CHECK(!output.attackStarted && !output.attackReleased);

    MotionCombatClassifier confidenceGate;
    CHECK(confidenceGate.start({}, 0.70F) == MotionCombatStatus::Ready);
    output = confidenceGate.update(
        trackedPose(0, {}, { 2.0F, 0.0F, 0.0F }, 0.4F), 0);
    CHECK(output.gestureSuppressed && !output.gestureHeld);

    MotionCombatClassifier cooldown;
    CHECK(cooldown.start({}, 0.70F) == MotionCombatStatus::Ready);
    cooldown.update(trackedPose(0, {}, { 2.0F, 0.0F, 0.0F }), 0);
    cooldown.update(trackedPose(60000, { 0.14F, 0.0F, 0.0F },
                        { 2.0F, 0.0F, 0.0F }),
        60000);
    output = cooldown.update(
        trackedPose(80000, { 0.16F, 0.0F, 0.0F }, {}), 80000);
    CHECK(output.attackReleased);
    output = cooldown.update(trackedPose(200000,
                                  { 0.20F, 0.0F, 0.0F },
                                  { 2.0F, 0.0F, 0.0F }),
        200000);
    CHECK(output.phase == MotionCombatPhase::Cooldown);
    output = cooldown.update(trackedPose(270000,
                                  { 0.20F, 0.0F, 0.0F },
                                  { 2.0F, 0.0F, 0.0F }),
        270000);
    CHECK(output.phase == MotionCombatPhase::Candidate);

    InputConfiguration single
        = defaultConfiguration(InputProfile::MoveNavigation);
    single.singleTrackedHand = Hand::Left;
    MotionInputRouter motionRouter;
    CHECK(motionRouter.start(single) == RouteStatus::Ready);
    MotionRoutedInput motionRouted = motionRouter.route(moveFrame(0,
        trackedPose(0, {}, { 2.0F, 0.0F, 0.0F })));
    CHECK(motionRouted.routed.status == RouteStatus::Ready);
    CHECK(!motionRouted.routed.intent.attackStart);
    motionRouted = motionRouter.route(moveFrame(60000,
        trackedPose(60000, { 0.14F, 0.0F, 0.0F },
            { 2.0F, 0.0F, 0.0F })));
    CHECK(motionRouted.routed.intent.attackStart);
    CHECK(motionRouted.combat.motionDriven);
    CHECK(motionRouted.combat.attackType == AttackType::Slash);
    motionRouted = motionRouter.route(moveFrame(80000,
        trackedPose(80000, { 0.16F, 0.0F, 0.0F }, {})));
    CHECK(motionRouted.routed.intent.attackRelease);
    CHECK(motionRouted.combat.motionDriven);
    CHECK(motionRouted.combat.attackType == AttackType::Slash);

    MotionInputRouter confidenceReleaseRouter;
    CHECK(confidenceReleaseRouter.start(single) == RouteStatus::Ready);
    confidenceReleaseRouter.route(moveFrame(0,
        trackedPose(0, {}, { 2.0F, 0.0F, 0.0F })));
    motionRouted = confidenceReleaseRouter.route(moveFrame(60000,
        trackedPose(60000, { 0.14F, 0.0F, 0.0F },
            { 2.0F, 0.0F, 0.0F })));
    CHECK(motionRouted.routed.intent.attackStart);
    RawInputFrame confidenceLoss = moveFrame(80000,
        trackedPose(80000, { 0.16F, 0.0F, 0.0F },
            { 2.0F, 0.0F, 0.0F }, 0.4F));
    confidenceLoss.controls
        = controlBit(PhysicalControl::MovePrimaryTrigger);
    motionRouted = confidenceReleaseRouter.route(confidenceLoss);
    CHECK(motionRouted.motion.attackReleased);
    CHECK(motionRouted.routed.gestureAttackSuppressed);
    CHECK(!motionRouted.routed.intent.attackRelease);
    CHECK(motionRouted.combat.motionDriven);
    confidenceLoss.timestampUs = 100000;
    confidenceLoss.moves[0].pose.sampleTimestampUs = 100000;
    confidenceLoss.moves[0].pose.linearVelocityMetresPerSecond = {};
    confidenceLoss.controls = 0;
    motionRouted = confidenceReleaseRouter.route(confidenceLoss);
    CHECK(motionRouted.routed.intent.attackRelease);
    CHECK(motionRouted.combat.motionDriven);
    CHECK(motionRouted.combat.attackType == AttackType::Slash);

    MotionInputRouter fallbackRouter;
    CHECK(fallbackRouter.start(single) == RouteStatus::Ready);
    RawInputFrame fallback = moveFrame(0,
        trackedPose(0, {}, { 2.0F, 0.0F, 0.0F }, 0.4F));
    fallback.controls = controlBit(PhysicalControl::MovePrimaryTrigger);
    motionRouted = fallbackRouter.route(fallback);
    CHECK(motionRouted.routed.intent.attackStart);
    CHECK(motionRouted.routed.gestureAttackSuppressed);
    CHECK(!motionRouted.combat.motionDriven);
    fallback.timestampUs = 1000;
    fallback.moves[0].pose.sampleTimestampUs = 1000;
    fallback.controls = 0;
    motionRouted = fallbackRouter.route(fallback);
    CHECK(motionRouted.routed.intent.attackRelease);

    MotionInputRouter deterministicA;
    MotionInputRouter deterministicB;
    CHECK(deterministicA.start(single) == RouteStatus::Ready);
    CHECK(deterministicB.start(single) == RouteStatus::Ready);
    const std::array<RawInputFrame, 3> replay {
        moveFrame(0, trackedPose(0, {}, { 2.0F, 0.0F, 0.0F })),
        moveFrame(60000, trackedPose(60000, { 0.14F, 0.0F, 0.0F },
                             { 2.0F, 0.0F, 0.0F })),
        moveFrame(80000,
            trackedPose(80000, { 0.16F, 0.0F, 0.0F }, {})),
    };
    std::vector<std::byte> traceBytes(encodedInputTraceSize(replay.size()));
    CHECK(encodeInputTrace(replay, traceBytes).status == TraceStatus::Ok);
    std::array<RawInputFrame, 3> decodedReplay {};
    CHECK(decodeInputTrace(traceBytes, decodedReplay).status
        == TraceStatus::Ok);
    for (std::size_t index = 0; index < replay.size(); ++index)
    {
        const MotionRoutedInput left = deterministicA.route(replay[index]);
        const MotionRoutedInput right
            = deterministicB.route(decodedReplay[index]);
        CHECK(left.routed.status == right.routed.status);
        CHECK(left.routed.intent.attackStart
            == right.routed.intent.attackStart);
        CHECK(left.routed.intent.attackRelease
            == right.routed.intent.attackRelease);
        CHECK(left.motion.phase == right.motion.phase);
        CHECK(left.motion.attackType == right.motion.attackType);
        CHECK(close(left.motion.charge01, right.motion.charge01));
    }

    PlayerSpaceCalibration calibration;
    RawInputFrame cameraFrame = moveFrame(1000,
        trackedPose(1000, { 2.0F, 2.0F, 3.0F },
            { 1.0F, 0.0F, 0.0F }));
    RawInputFrame playerFrame;
    CHECK(transformFrameToPlayerSpace(cameraFrame, single, calibration,
              playerFrame)
        == TrackingTransformStatus::CalibrationRequired);
    CHECK(!playerFrame.moves[0].connected);
    calibration.calibrated = true;
    calibration.cameraOriginMetres = { 1.0F, 2.0F, 3.0F };
    CHECK(transformFrameToPlayerSpace(cameraFrame, single, calibration,
              playerFrame)
        == TrackingTransformStatus::Ready);
    CHECK(close(playerFrame.moves[0].pose.positionMetres.x, 1.0F));
    CHECK(close(playerFrame.moves[0].pose.positionMetres.y, 0.0F));
    CHECK(close(playerFrame.moves[0].pose.positionMetres.z, 0.0F));
    CHECK(close(playerFrame.moves[0].pose.linearVelocityMetresPerSecond.x,
        1.0F));

    PlayerSpaceCalibration rotatedCalibration;
    rotatedCalibration.calibrated = true;
    const float calibrationHalfRoot = std::sqrt(0.5F);
    rotatedCalibration.cameraToPlayerRotation
        = { 0.0F, calibrationHalfRoot, 0.0F, calibrationHalfRoot };
    cameraFrame.moves[0].pose.positionMetres = { 0.0F, 0.0F, -1.0F };
    cameraFrame.moves[0].pose.linearVelocityMetresPerSecond
        = { 0.0F, 0.0F, -1.0F };
    cameraFrame.moves[0].pose.angularVelocityRadiansPerSecond
        = { 0.0F, 0.0F, -2.0F };
    CHECK(transformFrameToPlayerSpace(cameraFrame, single,
              rotatedCalibration, playerFrame)
        == TrackingTransformStatus::Ready);
    CHECK(close(playerFrame.moves[0].pose.positionMetres.x, -1.0F));
    CHECK(close(playerFrame.moves[0].pose.positionMetres.z, 0.0F));
    CHECK(close(
        playerFrame.moves[0].pose.linearVelocityMetresPerSecond.x, -1.0F));
    CHECK(close(
        playerFrame.moves[0].pose.angularVelocityRadiansPerSecond.x, -2.0F));

    PlayerSpaceCalibration referenceCalibration;
    HandPose referencePose = trackedPose(2000,
        { 0.4F, 1.2F, 2.0F }, {});
    const float quarterTurn = std::sqrt(0.5F);
    referencePose.orientation
        = { 0.0F, quarterTurn, 0.0F, quarterTurn };
    CHECK(calibrationFromReferencePose(referencePose,
        { 0.25F, -0.20F, 0.30F }, referenceCalibration));
    HandPose calibratedReference;
    CHECK(transformPoseToPlayerSpace(referencePose, referenceCalibration,
              calibratedReference)
        == TrackingTransformStatus::Ready);
    CHECK(close(calibratedReference.positionMetres.x, 0.25F));
    CHECK(close(calibratedReference.positionMetres.y, -0.20F));
    CHECK(close(calibratedReference.positionMetres.z, 0.30F));
    CHECK(close(calibratedReference.orientation.x, 0.0F));
    CHECK(close(calibratedReference.orientation.y, 0.0F));
    CHECK(close(calibratedReference.orientation.z, 0.0F));
    CHECK(close(calibratedReference.orientation.w, 1.0F));
    referencePose.trackingStatus = TrackingStatus::InertialOnly;
    CHECK(!calibrationFromReferencePose(referencePose,
        { 0.25F, -0.20F, 0.30F }, referenceCalibration));

    RawInputFrame aimFrame = moveFrame(3000,
        trackedPose(3000, {}, {}));
    aimFrame.navigationConnected = true;
    aimFrame.navigationTransport = NavTransport::PadPeripheral;
    aimFrame.moves[0].pose.orientation
        = { 0.0F, quarterTurn, 0.0F, quarterTurn };
    CHECK(populateMoveAimAxes(aimFrame, single));
    CHECK(close(aimFrame.axes[static_cast<std::size_t>(
        AxisSource::MovePrimaryAimX)], 1.0F));
    aimFrame.moves[0].pose.orientation = { 0.0F, 0.0F, 0.0F, 1.0F };
    CHECK(populateMoveAimAxes(aimFrame, single));
    CHECK(close(aimFrame.axes[static_cast<std::size_t>(
        AxisSource::MovePrimaryAimX)], 0.0F));

    std::array<HandPose, 2> fixedHands {};
    fixedHands[0].positionMetres.x = -0.25F;
    fixedHands[1].positionMetres.x = 0.25F;
    RoutedInput padRouted;
    padRouted.status = RouteStatus::Ready;
    InputConfiguration pad = defaultConfiguration(InputProfile::DualShock3);
    HandPresentation presentation
        = composeHandPresentation(pad, padRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::Ready);
    CHECK(presentation.hands[0].source == HandPoseSource::FixedViewmodel);
    CHECK(presentation.hands[1].source == HandPoseSource::FixedViewmodel);
    CHECK(!presentation.interactionRays[0].available);
    CHECK(presentation.fixedUiPanes && !presentation.headTracking);

    RoutedInput singleRouted;
    singleRouted.status = RouteStatus::Ready;
    singleRouted.freeMotionHands[handIndex(Hand::Left)] = true;
    HandPose freeLeft = trackedPose(1000, { -0.4F, 1.0F, 0.5F }, {});
    const float halfRoot = std::sqrt(0.5F);
    freeLeft.orientation = { 0.0F, halfRoot, 0.0F, halfRoot };
    singleRouted.hands[handIndex(Hand::Left)] = freeLeft;
    presentation = composeHandPresentation(single, singleRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::Ready);
    CHECK(presentation.hands[0].source
        == HandPoseSource::TrackedPlayerSpace);
    CHECK(presentation.hands[1].source == HandPoseSource::FixedViewmodel);
    CHECK(presentation.interactionRays[0].available);
    CHECK(close(presentation.interactionRays[0].direction.x, -1.0F));
    CHECK(close(presentation.interactionRays[0].direction.z, 0.0F));
    CHECK(presentation.interactionRays[0].routesToWorldActivate);
    CHECK(presentation.interactionRays[0].routesToSpellAim);
    CHECK(presentation.interactionRays[0].routesToFixedUi);
    CHECK(!presentation.interactionRays[0].authoritativePhysics);
    CHECK(!presentation.hands[0].authoritativeCollider);

    // A tracked hand remains a full 6-DoF pose: depth is not projected onto a
    // cursor plane, and a controller rolled 180 degrees stays inverted.
    singleRouted.hands[0].positionMetres.z = 1.4F;
    singleRouted.hands[0].orientation = { 0.0F, 0.0F, 1.0F, 0.0F };
    presentation = composeHandPresentation(single, singleRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::Ready);
    CHECK(close(presentation.hands[0].pose.positionMetres.z, 1.4F));
    CHECK(close(presentation.hands[0].pose.orientation.z, 1.0F));
    CHECK(close(presentation.hands[0].pose.orientation.w, 0.0F));
    CHECK(close(presentation.interactionRays[0].originMetres.z, 1.4F));

    singleRouted.hands[0].confidence = 0.4F;
    presentation = composeHandPresentation(single, singleRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::Ready);
    CHECK(!presentation.interactionRays[0].available);
    singleRouted.hands[0].confidence = 1.0F;

    InputConfiguration dual = defaultConfiguration(InputProfile::DualMove);
    RoutedInput dualRouted;
    dualRouted.status = RouteStatus::Ready;
    dualRouted.freeMotionHands = { true, true };
    dualRouted.hands[0] = trackedPose(1000, { -0.3F, 1.0F, 0.5F }, {});
    dualRouted.hands[1] = trackedPose(1000, { 0.3F, 1.0F, 0.5F }, {});
    presentation = composeHandPresentation(dual, dualRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::Ready);
    CHECK(presentation.hands[0].source
        == HandPoseSource::TrackedPlayerSpace);
    CHECK(presentation.hands[1].source
        == HandPoseSource::TrackedPlayerSpace);
    CHECK(presentation.interactionRays[0].available);
    CHECK(presentation.interactionRays[1].available);

    dualRouted.freeMotionHands[1] = false;
    presentation = composeHandPresentation(dual, dualRouted, fixedHands);
    CHECK(presentation.status == HandPresentationStatus::ContractMismatch);

    MotionInputRouter invalidFrameRouter;
    CHECK(invalidFrameRouter.start(single) == RouteStatus::Ready);
    RawInputFrame invalidFrame = moveFrame(0,
        trackedPose(0, {}, { 2.0F, 0.0F, 0.0F }));
    invalidFrame.moves[0].pose.orientation
        = { 0.0F, 0.0F, 0.0F, 0.0F };
    motionRouted = invalidFrameRouter.route(invalidFrame);
    CHECK(motionRouted.routed.status == RouteStatus::InvalidFrame);
    CHECK(motionRouted.motion.status == MotionCombatStatus::InvalidSample);
    invalidFrame.moves[0].pose.orientation.w = 1.0F;
    motionRouted = invalidFrameRouter.route(invalidFrame);
    CHECK(motionRouted.routed.status == RouteStatus::Ready);
    CHECK(motionRouted.motion.phase == MotionCombatPhase::Candidate);
    return 0;
}
