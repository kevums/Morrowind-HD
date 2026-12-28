#if !defined(__PSL1GHT__)
#error "The OpenMW gameplay input runtime is only for PSL1GHT Cell builds"
#endif

#include "Ps3OpenMwInputRuntime.hpp"

#include "TrackingSpace.hpp"
#include "../renderer/CombinedLoadPerformanceTelemetry.hpp"

#include <sys/systime.h>

namespace OpenMWPS3::Input
{
    namespace
    {
        std::uint8_t trackedHandCount(
            const Ps3OpenMwInputRuntimeFrame& frame)
        {
            if (frame.actions.handPresentation.status
                != HandPresentationStatus::Ready)
                return 0;
            std::uint8_t count = 0;
            for (const DisplayedHand& hand
                : frame.actions.handPresentation.hands)
            {
                if (hand.source == HandPoseSource::TrackedPlayerSpace
                    && hand.visible
                    && hand.pose.trackingStatus != TrackingStatus::Lost)
                    ++count;
            }
            return count;
        }
    }

    Ps3OpenMwInputRuntime::Ps3OpenMwInputRuntime()
        : mTracking(mHardware)
    {
    }

    Ps3OpenMwInputRuntime::~Ps3OpenMwInputRuntime()
    {
        stop();
    }

    Ps3OpenMwInputRuntimeStatus Ps3OpenMwInputRuntime::start(
        const GameplayConfigurationBinding& binding)
    {
        stop();
        if (!binding.ready || binding.generation == 0
            || !isValid(binding.configuration))
            return Ps3OpenMwInputRuntimeStatus::InvalidBinding;
        mMoveProfile
            = binding.configuration.profile != InputProfile::DualShock3;
        if (mMoveProfile && !isValid(binding.playerSpaceCalibration))
            return Ps3OpenMwInputRuntimeStatus::CalibrationRequired;
        if (mAdapter.start(binding.configuration) != RouteStatus::Ready
            || mRouter.start(binding.configuration) != RouteStatus::Ready)
        {
            stop();
            return Ps3OpenMwInputRuntimeStatus::InvalidBinding;
        }
        if (mMoveProfile
            && mTracking.start(binding.configuration)
                != TrackingPipelineStatus::Ready)
        {
            stop();
            return Ps3OpenMwInputRuntimeStatus::TrackingFailure;
        }
        mBinding = binding;
        mStarted = true;
        return Ps3OpenMwInputRuntimeStatus::Ready;
    }

    Ps3OpenMwInputRuntimeFrame Ps3OpenMwInputRuntime::releaseFrame(
        Ps3OpenMwInputRuntimeStatus status,
        TrackingPipelineStatus trackingStatus,
        TrackingTransformStatus transformStatus)
    {
        MotionRoutedInput unavailable;
        unavailable.routed.status = RouteStatus::NotStarted;
        Ps3OpenMwInputRuntimeFrame result;
        result.status = status;
        result.actions = mAdapter.update(unavailable);
        result.trackingStatus = trackingStatus;
        result.transformStatus = transformStatus;
        result.bindingGeneration = mBinding.generation;
        result.sampleReady = true;
        return result;
    }

    Ps3OpenMwInputRuntimeFrame Ps3OpenMwInputRuntime::update()
    {
        if (!mStarted)
            return {};
        const std::int64_t startedUsecs = sysGetSystemTime();
        const auto complete = [this, startedUsecs](
            Ps3OpenMwInputRuntimeFrame result)
        {
            const std::int64_t completedUsecs = sysGetSystemTime();
            if (startedUsecs >= 0 && completedUsecs >= startedUsecs)
            {
                const bool ready
                    = result.status == Ps3OpenMwInputRuntimeStatus::Ready
                    && (!mMoveProfile || result.sampleReady);
                static_cast<void>(
                    Renderer::recordCombinedLoadInputSample(
                        static_cast<std::uint64_t>(startedUsecs),
                        static_cast<std::uint64_t>(completedUsecs),
                        trackedHandCount(result), ready));
            }
            return result;
        };
        if (!mMoveProfile)
        {
            MotionRoutedInput routed;
            routed.routed.status = RouteStatus::Ready;
            Ps3OpenMwInputRuntimeFrame result;
            result.status = Ps3OpenMwInputRuntimeStatus::Ready;
            result.actions = mAdapter.update(routed);
            result.trackingStatus = TrackingPipelineStatus::NotStarted;
            result.transformStatus = TrackingTransformStatus::Ready;
            result.bindingGeneration = mBinding.generation;
            return complete(result);
        }

        RawInputFrame cameraFrame;
        const TrackingPipelineStatus trackingStatus
            = mTracking.pump(cameraFrame);
        if (trackingStatus == TrackingPipelineStatus::NoFrame)
        {
            Ps3OpenMwInputRuntimeFrame result;
            result.status = Ps3OpenMwInputRuntimeStatus::NoFrame;
            result.trackingStatus = trackingStatus;
            result.bindingGeneration = mBinding.generation;
            return complete(result);
        }
        if (trackingStatus != TrackingPipelineStatus::Ready)
        {
            return complete(releaseFrame(
                Ps3OpenMwInputRuntimeStatus::TrackingFailure,
                trackingStatus, TrackingTransformStatus::InvalidInput));
        }

        RawInputFrame playerFrame;
        const TrackingTransformStatus transformStatus
            = transformFrameToPlayerSpace(cameraFrame,
                mBinding.configuration, mBinding.playerSpaceCalibration,
                playerFrame);
        if (transformStatus != TrackingTransformStatus::Ready
            || !populateMoveAimAxes(playerFrame, mBinding.configuration))
        {
            return complete(releaseFrame(
                Ps3OpenMwInputRuntimeStatus::TransformFailure,
                trackingStatus, transformStatus));
        }

        const MotionRoutedInput routed = mRouter.route(playerFrame);
        if (routed.routed.status != RouteStatus::Ready)
        {
            Ps3OpenMwInputRuntimeFrame result = releaseFrame(
                Ps3OpenMwInputRuntimeStatus::RouteFailure, trackingStatus,
                transformStatus);
            result.actions.status = routed.routed.status;
            return complete(result);
        }

        Ps3OpenMwInputRuntimeFrame result;
        result.status = Ps3OpenMwInputRuntimeStatus::Ready;
        result.actions = mAdapter.update(routed);
        result.trackingStatus = trackingStatus;
        result.transformStatus = transformStatus;
        result.bindingGeneration = mBinding.generation;
        result.sampleReady = true;
        return complete(result);
    }

    void Ps3OpenMwInputRuntime::stop()
    {
        mTracking.stop();
        mRouter.stop();
        mAdapter.stop();
        mBinding = {};
        mMoveProfile = false;
        mStarted = false;
    }
}
