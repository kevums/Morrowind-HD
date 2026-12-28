#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_MOVE_TRACKING_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_MOVE_TRACKING_HPP

#include "InputContracts.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <mutex>

namespace OpenMWPS3::Input
{
    enum class HardwareMoveStatus : std::uint8_t
    {
        Disconnected = 0,
        CalibrationRequired,
        Calibrating,
        HueRequired,
        NoVideo,
        Ready,
    };

    enum class HardwareResult : std::uint8_t
    {
        Ok = 0,
        NoFrame,
        InvalidRequest,
        ModuleLoadFailed,
        MemoryFailed,
        CameraUnavailable,
        CameraFailed,
        GemFailed,
    };

    enum class NavigationButton : std::uint16_t
    {
        Cross = 1U << 0U,
        Circle = 1U << 1U,
        L1 = 1U << 2U,
        L2 = 1U << 3U,
        L3 = 1U << 4U,
        Start = 1U << 5U,
        Select = 1U << 6U,
        DpadLeft = 1U << 7U,
        DpadRight = 1U << 8U,
    };

    enum class MoveButton : std::uint16_t
    {
        Select = 1U,
        Trigger = 2U,
        Move = 4U,
        Start = 8U,
        Triangle = 16U,
        Circle = 32U,
        Cross = 64U,
        Square = 128U,
    };

    constexpr bool buttonSet(std::uint16_t buttons, MoveButton button)
    {
        return (buttons & static_cast<std::uint16_t>(button)) != 0;
    }

    constexpr bool buttonSet(std::uint16_t buttons, NavigationButton button)
    {
        return (buttons & static_cast<std::uint16_t>(button)) != 0;
    }

    struct HardwareNavigationSample
    {
        bool connected = false;
        NavTransport transport = NavTransport::None;
        float analogX = 0.0F;
        float analogY = 0.0F;
        std::uint16_t buttons = 0;
    };

    struct HardwareMoveSample
    {
        HardwareMoveStatus status = HardwareMoveStatus::Disconnected;
        HandPose pose {};
        std::uint16_t moveButtons = 0;
        HardwareNavigationSample navigation {};
    };

    struct HardwareTrackingFrame
    {
        std::uint64_t timestampUs = 0;
        bool eyeConnected = false;
        std::array<HardwareMoveSample, 2> moves {};
    };

    class IMoveHardware
    {
    public:
        virtual ~IMoveHardware() = default;
        virtual HardwareResult open(std::uint8_t maximumMoves) = 0;
        virtual HardwareResult readFrame(HardwareTrackingFrame& frame) = 0;
        virtual HardwareResult requestCalibration(std::uint8_t move) = 0;
        virtual HardwareResult requestTrackingHues() = 0;
        virtual void close() = 0;
    };

    struct TrackingPolicy
    {
        std::uint64_t opticalPredictionUs = 100000;
        std::uint64_t shoulderBlendUs = 250000;
        std::uint64_t latePoseMaximumPredictionUs = 50000;
        std::array<Vec3, 2> shoulderAnchors {
            Vec3 { -0.25F, -0.20F, 0.30F },
            Vec3 { 0.25F, -0.20F, 0.30F },
        };
    };

    bool isValid(const TrackingPolicy& policy);

    class TrackingStabilizer
    {
    public:
        explicit TrackingStabilizer(TrackingPolicy policy = {});
        void reset();
        HandPose update(const HandPose& observation, const Vec3& shoulderAnchor);

    private:
        TrackingPolicy mPolicy {};
        HandPose mLastOptical {};
        bool mHaveOptical = false;
    };

    class PoseRingBuffer
    {
    public:
        static constexpr std::size_t Capacity = 16;

        bool push(const HandPose& pose);
        bool latest(HandPose& pose) const;
        bool lateSample(std::uint64_t renderTimestampUs,
            std::uint64_t requestedPredictionUs,
            std::uint64_t maximumPredictionUs, HandPose& pose) const;
        void clear();
        std::size_t size() const;

    private:
        mutable std::mutex mMutex;
        std::array<HandPose, Capacity> mPoses {};
        std::size_t mNext = 0;
        std::size_t mCount = 0;
    };

    enum class TrackingPipelineStatus : std::uint8_t
    {
        Ready = 0,
        NoFrame,
        NotStarted,
        InvalidConfiguration,
        HardwareFailure,
        InvalidHardwareFrame,
    };

    class MoveTrackingPipeline
    {
    public:
        explicit MoveTrackingPipeline(IMoveHardware& hardware,
            TrackingPolicy policy = {});
        ~MoveTrackingPipeline();

        TrackingPipelineStatus start(const InputConfiguration& configuration);
        TrackingPipelineStatus pump(RawInputFrame& frame);
        bool latePose(std::uint8_t move, std::uint64_t renderTimestampUs,
            std::uint64_t requestedPredictionUs, HandPose& pose) const;
        void stop();

        bool started() const noexcept { return mStarted; }
        HardwareResult lastHardwareResult() const noexcept
        {
            return mLastHardwareResult;
        }

    private:
        IMoveHardware& mHardware;
        TrackingPolicy mPolicy {};
        InputConfiguration mConfiguration {};
        std::array<TrackingStabilizer, 2> mStabilizers;
        std::array<PoseRingBuffer, 2> mPoseRings;
        HardwareResult mLastHardwareResult = HardwareResult::Ok;
        bool mStarted = false;

        Hand handForMove(std::size_t move) const;
    };
}

#endif
