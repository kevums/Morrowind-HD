#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_PS3_OPENMW_INPUT_RUNTIME_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_PS3_OPENMW_INPUT_RUNTIME_HPP

#include "GameplayConfigurationBinding.hpp"
#include "MoveTracking.hpp"
#include "OpenMwInputAdapter.hpp"
#include "Ps3MoveHardware.hpp"

#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class Ps3OpenMwInputRuntimeStatus : std::uint8_t
    {
        Ready = 0,
        NoFrame,
        NotStarted,
        InvalidBinding,
        CalibrationRequired,
        TrackingFailure,
        TransformFailure,
        RouteFailure,
    };

    struct Ps3OpenMwInputRuntimeFrame
    {
        Ps3OpenMwInputRuntimeStatus status
            = Ps3OpenMwInputRuntimeStatus::NotStarted;
        OpenMwActionFrame actions {};
        TrackingPipelineStatus trackingStatus
            = TrackingPipelineStatus::NotStarted;
        TrackingTransformStatus transformStatus
            = TrackingTransformStatus::CalibrationRequired;
        std::uint32_t bindingGeneration = 0;
        bool sampleReady = false;
    };

    class Ps3OpenMwInputRuntime
    {
    public:
        Ps3OpenMwInputRuntime();
        ~Ps3OpenMwInputRuntime();

        Ps3OpenMwInputRuntime(const Ps3OpenMwInputRuntime&) = delete;
        Ps3OpenMwInputRuntime& operator=(
            const Ps3OpenMwInputRuntime&) = delete;

        Ps3OpenMwInputRuntimeStatus start(
            const GameplayConfigurationBinding& binding);
        Ps3OpenMwInputRuntimeFrame update();
        void stop();

        bool started() const noexcept { return mStarted; }
        InputProfile profile() const noexcept
        {
            return mBinding.configuration.profile;
        }
        std::uint32_t bindingGeneration() const noexcept
        {
            return mBinding.generation;
        }

    private:
        GameplayConfigurationBinding mBinding {};
        Ps3MoveHardware mHardware;
        MoveTrackingPipeline mTracking;
        MotionInputRouter mRouter;
        OpenMwInputAdapter mAdapter;
        bool mMoveProfile = false;
        bool mStarted = false;

        Ps3OpenMwInputRuntimeFrame releaseFrame(
            Ps3OpenMwInputRuntimeStatus status,
            TrackingPipelineStatus trackingStatus,
            TrackingTransformStatus transformStatus);
    };
}

#endif
