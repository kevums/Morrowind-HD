#include "MoveTracking.hpp"

#include <array>
#include <cmath>
#include <cstdint>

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
        return std::fabs(left - right) < 0.00001F;
    }

    HandPose pose(std::uint64_t timestamp, TrackingStatus status,
        float confidence = 1.0F)
    {
        HandPose result;
        result.orientation.w = 1.0F;
        result.linearVelocityMetresPerSecond.x = 1.0F;
        result.angularVelocityRadiansPerSecond.z = 1.0F;
        result.confidence = confidence;
        result.trackingStatus = status;
        result.sampleTimestampUs = timestamp;
        return result;
    }

    class FakeHardware final : public IMoveHardware
    {
    public:
        HardwareResult open(std::uint8_t maximumMoves) override
        {
            ++openCalls;
            openedMoves = maximumMoves;
            return openResult;
        }

        HardwareResult readFrame(HardwareTrackingFrame& output) override
        {
            ++readCalls;
            output = frame;
            return readResult;
        }

        HardwareResult requestCalibration(std::uint8_t move) override
        {
            ++calibrationCalls[move];
            return calibrationResult;
        }

        HardwareResult requestTrackingHues() override
        {
            ++hueCalls;
            return hueResult;
        }

        void close() override { ++closeCalls; }

        HardwareTrackingFrame frame {};
        HardwareResult openResult = HardwareResult::Ok;
        HardwareResult readResult = HardwareResult::Ok;
        HardwareResult calibrationResult = HardwareResult::Ok;
        HardwareResult hueResult = HardwareResult::Ok;
        std::array<unsigned int, 2> calibrationCalls {};
        unsigned int openCalls = 0;
        unsigned int readCalls = 0;
        unsigned int hueCalls = 0;
        unsigned int closeCalls = 0;
        std::uint8_t openedMoves = 0;
    };
}

int main()
{
    using namespace OpenMWPS3::Input;

    const TrackingPolicy policy;
    CHECK(isValid(policy));
    TrackingStabilizer stabilizer(policy);
    const Vec3 shoulder { 1.0F, 0.0F, 0.0F };
    HandPose optical = pose(100, TrackingStatus::OpticalTracked);
    CHECK(stabilizer.update(optical, shoulder).trackingStatus
        == TrackingStatus::OpticalTracked);
    HandPose occluded = pose(50100, TrackingStatus::InertialOnly, 0.4F);
    HandPose predicted = stabilizer.update(occluded, shoulder);
    CHECK(predicted.trackingStatus == TrackingStatus::OpticalPredicted);
    CHECK(close(predicted.positionMetres.x, 0.05F));
    CHECK(close(predicted.confidence, 0.75F));
    occluded.sampleTimestampUs = 200100;
    HandPose blended = stabilizer.update(occluded, shoulder);
    CHECK(blended.trackingStatus == TrackingStatus::InertialOnly);
    CHECK(close(blended.positionMetres.x, 0.46F));
    CHECK(close(blended.confidence, 0.3F));
    occluded.sampleTimestampUs = 500100;
    HandPose lost = stabilizer.update(occluded, shoulder);
    CHECK(lost.trackingStatus == TrackingStatus::Lost);
    CHECK(close(lost.positionMetres.x, 1.0F));
    CHECK(lost.confidence == 0.0F);

    PoseRingBuffer ring;
    CHECK(!ring.latest(optical));
    CHECK(ring.push(pose(100, TrackingStatus::OpticalTracked)));
    CHECK(!ring.push(pose(99, TrackingStatus::OpticalTracked)));
    HandPose late;
    CHECK(ring.lateSample(110, 20, 50, late));
    CHECK(late.sampleTimestampUs == 130);
    CHECK(close(late.positionMetres.x, 0.00003F));
    CHECK(late.orientation.z > 0.0F);

    FakeHardware singleHardware;
    singleHardware.frame.timestampUs = 1000;
    singleHardware.frame.eyeConnected = true;
    HardwareMoveSample& singleMove = singleHardware.frame.moves[0];
    singleMove.status = HardwareMoveStatus::Ready;
    singleMove.pose = pose(1000, TrackingStatus::OpticalTracked, 0.9F);
    singleMove.moveButtons = static_cast<std::uint16_t>(MoveButton::Trigger)
        | static_cast<std::uint16_t>(MoveButton::Move);
    singleMove.navigation.connected = true;
    singleMove.navigation.transport = NavTransport::PadPeripheral;
    singleMove.navigation.analogX = 0.5F;
    singleMove.navigation.analogY = -0.25F;
    singleMove.navigation.buttons
        = static_cast<std::uint16_t>(NavigationButton::Cross)
        | static_cast<std::uint16_t>(NavigationButton::L1);

    MoveTrackingPipeline singlePipeline(singleHardware);
    InputConfiguration singleConfiguration
        = defaultConfiguration(InputProfile::MoveNavigation);
    singleConfiguration.singleTrackedHand = Hand::Left;
    CHECK(singlePipeline.start(singleConfiguration)
        == TrackingPipelineStatus::Ready);
    CHECK(singleHardware.openedMoves == 1);
    RawInputFrame singleFrame;
    CHECK(singlePipeline.pump(singleFrame) == TrackingPipelineStatus::Ready);
    CHECK(singleFrame.playStationEyeConnected);
    CHECK(singleFrame.moves[0].connected && singleFrame.moves[0].calibrated);
    CHECK(singleFrame.navigationConnected);
    CHECK(singleFrame.navigationTransport == NavTransport::PadPeripheral);
    CHECK(singleFrame.axes[static_cast<std::size_t>(AxisSource::NavigationX)]
        == 0.5F);
    CHECK((singleFrame.controls
        & controlBit(PhysicalControl::MovePrimaryTrigger)) != 0);
    CHECK((singleFrame.controls & controlBit(PhysicalControl::NavCross)) != 0);
    CHECK(singlePipeline.latePose(0, 1100, 20000, late));
    CHECK(late.sampleTimestampUs == 21100);
    singleMove.status = HardwareMoveStatus::Disconnected;
    CHECK(singlePipeline.pump(singleFrame) == TrackingPipelineStatus::Ready);
    CHECK(!singlePipeline.latePose(0, 1200, 0, late));
    singleMove.status = HardwareMoveStatus::Ready;
    singleMove.pose = pose(10, TrackingStatus::OpticalTracked);
    CHECK(singlePipeline.pump(singleFrame) == TrackingPipelineStatus::Ready);
    CHECK(singlePipeline.latePose(0, 10, 0, late));
    CHECK(late.sampleTimestampUs == 10);
    singlePipeline.stop();
    CHECK(singleHardware.closeCalls == 1);

    FakeHardware dualHardware;
    dualHardware.frame.timestampUs = 2000;
    dualHardware.frame.eyeConnected = true;
    dualHardware.frame.moves[0].status
        = HardwareMoveStatus::CalibrationRequired;
    dualHardware.frame.moves[1].status = HardwareMoveStatus::HueRequired;
    MoveTrackingPipeline dualPipeline(dualHardware);
    const InputConfiguration dualConfiguration
        = defaultConfiguration(InputProfile::DualMove);
    CHECK(dualPipeline.start(dualConfiguration) == TrackingPipelineStatus::Ready);
    CHECK(dualHardware.openedMoves == 2);
    RawInputFrame dualFrame;
    CHECK(dualPipeline.pump(dualFrame) == TrackingPipelineStatus::Ready);
    CHECK(dualHardware.calibrationCalls[0] == 1);
    CHECK(dualHardware.hueCalls == 1);
    CHECK(dualFrame.moves[0].connected && !dualFrame.moves[0].calibrated);
    CHECK(dualFrame.moves[1].connected && !dualFrame.moves[1].calibrated);

    for (auto& move : dualHardware.frame.moves)
    {
        move.status = HardwareMoveStatus::Ready;
        move.pose = pose(2000, TrackingStatus::OpticalTracked);
    }
    CHECK(dualPipeline.pump(dualFrame) == TrackingPipelineStatus::Ready);
    dualHardware.frame.moves[0].status = HardwareMoveStatus::Calibrating;
    dualHardware.frame.moves[1].pose = pose(3000, TrackingStatus::InertialOnly);
    CHECK(dualPipeline.pump(dualFrame) == TrackingPipelineStatus::Ready);
    CHECK(!dualPipeline.latePose(0, 3000, 0, late));
    CHECK(dualPipeline.latePose(1, 3000, 0, late));
    CHECK(late.trackingStatus == TrackingStatus::OpticalPredicted);
    dualHardware.frame.moves[0].status = HardwareMoveStatus::Ready;
    dualHardware.frame.moves[0].pose = pose(4000, TrackingStatus::InertialOnly);
    CHECK(dualPipeline.pump(dualFrame) == TrackingPipelineStatus::Ready);
    CHECK(dualFrame.moves[0].pose.trackingStatus == TrackingStatus::Lost);
    CHECK(close(dualFrame.moves[0].pose.positionMetres.x,
        policy.shoulderAnchors[handIndex(dualConfiguration.dominantHand)].x));

    dualHardware.readResult = HardwareResult::NoFrame;
    CHECK(dualPipeline.pump(dualFrame) == TrackingPipelineStatus::NoFrame);
    dualHardware.readResult = HardwareResult::CameraFailed;
    CHECK(dualPipeline.pump(dualFrame)
        == TrackingPipelineStatus::HardwareFailure);

    FakeHardware rejectedHardware;
    MoveTrackingPipeline rejected(rejectedHardware);
    CHECK(rejected.start(defaultConfiguration(InputProfile::DualShock3))
        == TrackingPipelineStatus::InvalidConfiguration);
    CHECK(rejectedHardware.openCalls == 0);
    return 0;
}
