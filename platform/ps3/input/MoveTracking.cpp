#include "MoveTracking.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace OpenMWPS3::Input
{
    namespace
    {
        bool finite(float value)
        {
            return std::isfinite(value);
        }

        bool finite(const Vec3& value)
        {
            return finite(value.x) && finite(value.y) && finite(value.z);
        }

        bool finite(const Quaternion& value)
        {
            return finite(value.x) && finite(value.y) && finite(value.z)
                && finite(value.w);
        }

        float clamp01(float value)
        {
            return std::clamp(value, 0.0F, 1.0F);
        }

        Vec3 add(const Vec3& left, const Vec3& right)
        {
            return { left.x + right.x, left.y + right.y, left.z + right.z };
        }

        Vec3 multiply(const Vec3& value, float scalar)
        {
            return { value.x * scalar, value.y * scalar, value.z * scalar };
        }

        Vec3 lerp(const Vec3& from, const Vec3& to, float amount)
        {
            return add(multiply(from, 1.0F - amount), multiply(to, amount));
        }

        Quaternion normalized(const Quaternion& value)
        {
            const float squared = value.x * value.x + value.y * value.y
                + value.z * value.z + value.w * value.w;
            if (!finite(squared) || squared <= 0.000001F)
                return {};
            const float inverse = 1.0F / std::sqrt(squared);
            return { value.x * inverse, value.y * inverse,
                value.z * inverse, value.w * inverse };
        }

        Quaternion multiply(const Quaternion& left, const Quaternion& right)
        {
            return {
                left.w * right.x + left.x * right.w + left.y * right.z
                    - left.z * right.y,
                left.w * right.y - left.x * right.z + left.y * right.w
                    + left.z * right.x,
                left.w * right.z + left.x * right.y - left.y * right.x
                    + left.z * right.w,
                left.w * right.w - left.x * right.x - left.y * right.y
                    - left.z * right.z,
            };
        }

        Quaternion predictOrientation(const Quaternion& orientation,
            const Vec3& angularVelocity, float seconds)
        {
            const float speed = std::sqrt(angularVelocity.x * angularVelocity.x
                + angularVelocity.y * angularVelocity.y
                + angularVelocity.z * angularVelocity.z);
            if (!finite(speed) || speed <= 0.000001F || seconds <= 0.0F)
                return normalized(orientation);
            const float halfAngle = speed * seconds * 0.5F;
            const float scale = std::sin(halfAngle) / speed;
            const Quaternion delta { angularVelocity.x * scale,
                angularVelocity.y * scale, angularVelocity.z * scale,
                std::cos(halfAngle) };
            return normalized(multiply(orientation, delta));
        }

        bool usable(const HandPose& pose)
        {
            return finite(pose.positionMetres) && finite(pose.orientation)
                && finite(pose.linearVelocityMetresPerSecond)
                && finite(pose.angularVelocityRadiansPerSecond)
                && finite(pose.confidence) && pose.confidence >= 0.0F
                && pose.confidence <= 1.0F
                && pose.trackingStatus <= TrackingStatus::Lost;
        }

        void setControl(std::uint64_t& controls, PhysicalControl control,
            bool pressed)
        {
            if (pressed)
                controls |= controlBit(control);
        }

        void mapMoveButtons(std::uint64_t& controls, std::size_t move,
            std::uint16_t buttons)
        {
            const bool primary = move == 0;
            setControl(controls, primary ? PhysicalControl::MovePrimaryTrigger
                                         : PhysicalControl::MoveSecondaryTrigger,
                buttonSet(buttons, MoveButton::Trigger));
            setControl(controls, primary ? PhysicalControl::MovePrimaryMove
                                         : PhysicalControl::MoveSecondaryMove,
                buttonSet(buttons, MoveButton::Move));
            setControl(controls, primary ? PhysicalControl::MovePrimaryCross
                                         : PhysicalControl::MoveSecondaryCross,
                buttonSet(buttons, MoveButton::Cross));
            setControl(controls, primary ? PhysicalControl::MovePrimaryCircle
                                         : PhysicalControl::MoveSecondaryCircle,
                buttonSet(buttons, MoveButton::Circle));
            setControl(controls, primary ? PhysicalControl::MovePrimarySquare
                                         : PhysicalControl::MoveSecondarySquare,
                buttonSet(buttons, MoveButton::Square));
            setControl(controls, primary ? PhysicalControl::MovePrimaryTriangle
                                         : PhysicalControl::MoveSecondaryTriangle,
                buttonSet(buttons, MoveButton::Triangle));
            setControl(controls, primary ? PhysicalControl::MovePrimaryStart
                                         : PhysicalControl::MoveSecondaryStart,
                buttonSet(buttons, MoveButton::Start));
            setControl(controls, primary ? PhysicalControl::MovePrimarySelect
                                         : PhysicalControl::MoveSecondarySelect,
                buttonSet(buttons, MoveButton::Select));
        }

        void mapNavigationButtons(std::uint64_t& controls,
            std::uint16_t buttons)
        {
            setControl(controls, PhysicalControl::NavCross,
                buttonSet(buttons, NavigationButton::Cross));
            setControl(controls, PhysicalControl::NavCircle,
                buttonSet(buttons, NavigationButton::Circle));
            setControl(controls, PhysicalControl::NavL1,
                buttonSet(buttons, NavigationButton::L1));
            setControl(controls, PhysicalControl::NavL2,
                buttonSet(buttons, NavigationButton::L2));
            setControl(controls, PhysicalControl::NavL3,
                buttonSet(buttons, NavigationButton::L3));
            setControl(controls, PhysicalControl::NavStart,
                buttonSet(buttons, NavigationButton::Start));
            setControl(controls, PhysicalControl::NavSelect,
                buttonSet(buttons, NavigationButton::Select));
            setControl(controls, PhysicalControl::NavDpadLeft,
                buttonSet(buttons, NavigationButton::DpadLeft));
            setControl(controls, PhysicalControl::NavDpadRight,
                buttonSet(buttons, NavigationButton::DpadRight));
        }
    }

    bool isValid(const TrackingPolicy& policy)
    {
        return policy.opticalPredictionUs != 0 && policy.shoulderBlendUs != 0
            && policy.latePoseMaximumPredictionUs != 0
            && policy.latePoseMaximumPredictionUs <= 100000
            && finite(policy.shoulderAnchors[0])
            && finite(policy.shoulderAnchors[1]);
    }

    TrackingStabilizer::TrackingStabilizer(TrackingPolicy policy)
        : mPolicy(policy)
    {
    }

    void TrackingStabilizer::reset()
    {
        mLastOptical = {};
        mHaveOptical = false;
    }

    HandPose TrackingStabilizer::update(const HandPose& observation,
        const Vec3& shoulderAnchor)
    {
        if (!usable(observation))
        {
            HandPose invalid;
            invalid.trackingStatus = TrackingStatus::Lost;
            invalid.positionMetres = shoulderAnchor;
            invalid.sampleTimestampUs = observation.sampleTimestampUs;
            return invalid;
        }
        if (observation.trackingStatus == TrackingStatus::OpticalTracked)
        {
            mLastOptical = observation;
            mLastOptical.orientation = normalized(mLastOptical.orientation);
            mLastOptical.confidence = clamp01(mLastOptical.confidence);
            mHaveOptical = true;
            return mLastOptical;
        }
        if (!mHaveOptical
            || observation.sampleTimestampUs < mLastOptical.sampleTimestampUs)
        {
            HandPose result = observation;
            result.positionMetres = shoulderAnchor;
            result.orientation = normalized(result.orientation);
            result.confidence = 0.0F;
            result.trackingStatus = TrackingStatus::Lost;
            return result;
        }

        const std::uint64_t ageUs
            = observation.sampleTimestampUs - mLastOptical.sampleTimestampUs;
        const float predictionSeconds = static_cast<float>(
            std::min(ageUs, mPolicy.opticalPredictionUs)) / 1000000.0F;
        const Vec3 predicted = add(mLastOptical.positionMetres,
            multiply(mLastOptical.linearVelocityMetresPerSecond,
                predictionSeconds));

        HandPose result = observation;
        result.orientation = normalized(observation.orientation);
        if (ageUs <= mPolicy.opticalPredictionUs)
        {
            const float progress = static_cast<float>(ageUs)
                / static_cast<float>(mPolicy.opticalPredictionUs);
            result.positionMetres = predicted;
            result.confidence = clamp01(mLastOptical.confidence
                * (1.0F - progress * 0.5F));
            result.trackingStatus = TrackingStatus::OpticalPredicted;
            return result;
        }

        const std::uint64_t blendAge = ageUs - mPolicy.opticalPredictionUs;
        const float blend = clamp01(static_cast<float>(blendAge)
            / static_cast<float>(mPolicy.shoulderBlendUs));
        result.positionMetres = lerp(predicted, shoulderAnchor, blend);
        result.confidence = clamp01(mLastOptical.confidence * 0.5F
            * (1.0F - blend));
        result.trackingStatus = blend < 1.0F ? TrackingStatus::InertialOnly
                                             : TrackingStatus::Lost;
        return result;
    }

    bool PoseRingBuffer::push(const HandPose& pose)
    {
        if (!usable(pose))
            return false;
        std::lock_guard<std::mutex> lock(mMutex);
        if (mCount != 0)
        {
            const std::size_t last = (mNext + Capacity - 1) % Capacity;
            if (pose.sampleTimestampUs < mPoses[last].sampleTimestampUs)
                return false;
        }
        mPoses[mNext] = pose;
        mNext = (mNext + 1) % Capacity;
        mCount = std::min(mCount + 1, Capacity);
        return true;
    }

    bool PoseRingBuffer::latest(HandPose& pose) const
    {
        std::lock_guard<std::mutex> lock(mMutex);
        if (mCount == 0)
            return false;
        pose = mPoses[(mNext + Capacity - 1) % Capacity];
        return true;
    }

    bool PoseRingBuffer::lateSample(std::uint64_t renderTimestampUs,
        std::uint64_t requestedPredictionUs,
        std::uint64_t maximumPredictionUs, HandPose& pose) const
    {
        if (!latest(pose))
            return false;
        const std::uint64_t target = renderTimestampUs
            > std::numeric_limits<std::uint64_t>::max() - requestedPredictionUs
            ? std::numeric_limits<std::uint64_t>::max()
            : renderTimestampUs + requestedPredictionUs;
        if (target <= pose.sampleTimestampUs)
            return true;
        const std::uint64_t deltaUs
            = std::min(target - pose.sampleTimestampUs, maximumPredictionUs);
        const float seconds = static_cast<float>(deltaUs) / 1000000.0F;
        pose.positionMetres = add(pose.positionMetres,
            multiply(pose.linearVelocityMetresPerSecond, seconds));
        pose.orientation = predictOrientation(pose.orientation,
            pose.angularVelocityRadiansPerSecond, seconds);
        pose.sampleTimestampUs += deltaUs;
        return true;
    }

    void PoseRingBuffer::clear()
    {
        std::lock_guard<std::mutex> lock(mMutex);
        mNext = 0;
        mCount = 0;
    }

    std::size_t PoseRingBuffer::size() const
    {
        std::lock_guard<std::mutex> lock(mMutex);
        return mCount;
    }

    MoveTrackingPipeline::MoveTrackingPipeline(IMoveHardware& hardware,
        TrackingPolicy policy)
        : mHardware(hardware)
        , mPolicy(policy)
        , mStabilizers { TrackingStabilizer { policy },
            TrackingStabilizer { policy } }
    {
    }

    MoveTrackingPipeline::~MoveTrackingPipeline()
    {
        stop();
    }

    TrackingPipelineStatus MoveTrackingPipeline::start(
        const InputConfiguration& configuration)
    {
        stop();
        if (!isValid(configuration) || !isValid(mPolicy)
            || configuration.profile == InputProfile::DualShock3)
            return TrackingPipelineStatus::InvalidConfiguration;
        const std::uint8_t maximumMoves
            = configuration.profile == InputProfile::DualMove ? 2 : 1;
        mLastHardwareResult = mHardware.open(maximumMoves);
        if (mLastHardwareResult != HardwareResult::Ok)
        {
            mHardware.close();
            return TrackingPipelineStatus::HardwareFailure;
        }
        mConfiguration = configuration;
        mStarted = true;
        return TrackingPipelineStatus::Ready;
    }

    Hand MoveTrackingPipeline::handForMove(std::size_t move) const
    {
        if (mConfiguration.profile == InputProfile::MoveNavigation)
            return mConfiguration.singleTrackedHand;
        return move == 0 ? mConfiguration.dominantHand
                         : oppositeHand(mConfiguration.dominantHand);
    }

    TrackingPipelineStatus MoveTrackingPipeline::pump(RawInputFrame& frame)
    {
        frame = {};
        if (!mStarted)
            return TrackingPipelineStatus::NotStarted;
        HardwareTrackingFrame hardwareFrame;
        mLastHardwareResult = mHardware.readFrame(hardwareFrame);
        if (mLastHardwareResult == HardwareResult::NoFrame)
            return TrackingPipelineStatus::NoFrame;
        if (mLastHardwareResult != HardwareResult::Ok)
            return TrackingPipelineStatus::HardwareFailure;

        frame.timestampUs = hardwareFrame.timestampUs;
        frame.playStationEyeConnected = hardwareFrame.eyeConnected;
        const std::size_t moveCount
            = mConfiguration.profile == InputProfile::DualMove ? 2 : 1;
        for (std::size_t index = 0; index < moveCount; ++index)
        {
            const HardwareMoveSample& source = hardwareFrame.moves[index];
            MoveSample& destination = frame.moves[index];
            destination.connected
                = source.status != HardwareMoveStatus::Disconnected;
            destination.calibrated = source.status == HardwareMoveStatus::Ready;
            destination.pose = source.pose;
            destination.pose.buttons = source.moveButtons;
            mapMoveButtons(frame.controls, index, source.moveButtons);

            if (source.status == HardwareMoveStatus::Ready)
            {
                const Hand hand = handForMove(index);
                destination.pose = mStabilizers[index].update(source.pose,
                    mPolicy.shoulderAnchors[handIndex(hand)]);
                destination.pose.buttons = source.moveButtons;
                if (!mPoseRings[index].push(destination.pose))
                    return TrackingPipelineStatus::InvalidHardwareFrame;
            }
            else
            {
                // GEM may restart this wand's sample clock after reconnect or
                // calibration. Its previous poses also belong to the old reference.
                mStabilizers[index].reset();
                mPoseRings[index].clear();
                if (source.status == HardwareMoveStatus::CalibrationRequired)
                    mLastHardwareResult
                        = mHardware.requestCalibration(static_cast<std::uint8_t>(index));
                else if (source.status == HardwareMoveStatus::HueRequired)
                    mLastHardwareResult = mHardware.requestTrackingHues();
                if (mLastHardwareResult != HardwareResult::Ok)
                    return TrackingPipelineStatus::HardwareFailure;
            }

            if (index == 0
                && mConfiguration.profile == InputProfile::MoveNavigation
                && source.navigation.connected)
            {
                frame.navigationConnected = true;
                frame.navigationTransport = source.navigation.transport;
                frame.axes[static_cast<std::size_t>(AxisSource::NavigationX)]
                    = source.navigation.analogX;
                frame.axes[static_cast<std::size_t>(AxisSource::NavigationY)]
                    = source.navigation.analogY;
                mapNavigationButtons(frame.controls, source.navigation.buttons);
            }
        }
        if (!isValid(frame))
            return TrackingPipelineStatus::InvalidHardwareFrame;
        return TrackingPipelineStatus::Ready;
    }

    bool MoveTrackingPipeline::latePose(std::uint8_t move,
        std::uint64_t renderTimestampUs, std::uint64_t requestedPredictionUs,
        HandPose& pose) const
    {
        if (!mStarted || move >= mPoseRings.size())
            return false;
        return mPoseRings[move].lateSample(renderTimestampUs,
            requestedPredictionUs, mPolicy.latePoseMaximumPredictionUs, pose);
    }

    void MoveTrackingPipeline::stop()
    {
        if (mStarted)
            mHardware.close();
        for (TrackingStabilizer& stabilizer : mStabilizers)
            stabilizer.reset();
        for (PoseRingBuffer& ring : mPoseRings)
            ring.clear();
        mConfiguration = {};
        mLastHardwareResult = HardwareResult::Ok;
        mStarted = false;
    }
}
