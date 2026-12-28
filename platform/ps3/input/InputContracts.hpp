#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_CONTRACTS_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_CONTRACTS_HPP

#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>

namespace OpenMWPS3::Input
{
    struct Vec2
    {
        float x = 0.0F;
        float y = 0.0F;
    };

    struct Vec3
    {
        float x = 0.0F;
        float y = 0.0F;
        float z = 0.0F;
    };

    struct Quaternion
    {
        float x = 0.0F;
        float y = 0.0F;
        float z = 0.0F;
        float w = 1.0F;
    };

    enum class InputProfile : std::uint8_t
    {
        DualShock3 = 0,
        MoveNavigation = 1,
        DualMove = 2,
    };

    enum class Hand : std::uint8_t
    {
        Left = 0,
        Right = 1,
    };

    enum class TrackingStatus : std::uint8_t
    {
        Unavailable = 0,
        InertialOnly = 1,
        OpticalPredicted = 2,
        OpticalTracked = 3,
        Lost = 4,
    };

    enum class LookMode : std::uint8_t
    {
        Clutch = 0,
        Snap = 1,
        Smooth = 2,
    };

    enum class LocomotionMode : std::uint8_t
    {
        Sticks = 0,
        NavigationStick = 1,
        ContinuousArcDashOnly = 2,
    };

    enum class NavTransport : std::uint8_t
    {
        None = 0,
        PadPeripheral = 1,
        GemExternalPortAccessoryFallback = 2,
    };

    struct HandPose
    {
        Vec3 positionMetres {};
        Quaternion orientation {};
        Vec3 linearVelocityMetresPerSecond {};
        Vec3 angularVelocityRadiansPerSecond {};
        float confidence = 0.0F;
        TrackingStatus trackingStatus = TrackingStatus::Unavailable;
        std::uint64_t sampleTimestampUs = 0;
        std::uint16_t buttons = 0;
    };

    struct GameplayIntent
    {
        Vec2 locomotionAxes {};
        Vec2 lookDelta {};
        bool activate = false;
        bool attackHeld = false;
        bool attackStart = false;
        bool attackRelease = false;
        bool block = false;
        bool jumpHeld = false;
        bool jump = false;
        bool crouchHeld = false;
        bool crouch = false;
        bool menuHeld = false;
        bool menu = false;
        bool arcDashAim = false;
        bool arcDashCommit = false;
    };

    struct ProfileContract
    {
        InputProfile profile = InputProfile::DualShock3;
        LocomotionMode locomotion = LocomotionMode::Sticks;
        std::uint8_t trackedHandCount = 0;
        bool fixedUiPanes = true;
        bool headTracking = false;
        bool requiresDualShock3 = false;
        bool requiresNavigationController = false;
        bool requiresPlayStationEye = false;
        bool permitsInstantTeleport = false;
        bool permitsTeleportBlackout = false;
    };

    constexpr ProfileContract contractForProfile(InputProfile profile)
    {
        switch (profile)
        {
            case InputProfile::DualShock3:
                return { profile, LocomotionMode::Sticks, 0, true, false,
                    true, false, false, false, false };
            case InputProfile::MoveNavigation:
                return { profile, LocomotionMode::NavigationStick, 1, true,
                    false, false, true, true, false, false };
            case InputProfile::DualMove:
                return { profile, LocomotionMode::ContinuousArcDashOnly, 2,
                    true, false, false, false, true, false, false };
        }
        return {};
    }

    constexpr std::size_t handIndex(Hand hand)
    {
        return static_cast<std::size_t>(hand);
    }

    constexpr Hand oppositeHand(Hand hand)
    {
        return hand == Hand::Left ? Hand::Right : Hand::Left;
    }

    enum class PhysicalControl : std::uint8_t
    {
        PadCross,
        PadCircle,
        PadSquare,
        PadTriangle,
        PadL1,
        PadR1,
        PadL2,
        PadR2,
        PadL3,
        PadR3,
        PadStart,
        PadSelect,
        PadDpadLeft,
        PadDpadRight,
        NavCross,
        NavCircle,
        NavL1,
        NavL2,
        NavL3,
        NavStart,
        NavSelect,
        NavDpadLeft,
        NavDpadRight,
        MovePrimaryTrigger,
        MovePrimaryMove,
        MovePrimaryCross,
        MovePrimaryCircle,
        MovePrimarySquare,
        MovePrimaryTriangle,
        MovePrimaryStart,
        MovePrimarySelect,
        MoveSecondaryTrigger,
        MoveSecondaryMove,
        MoveSecondaryCross,
        MoveSecondaryCircle,
        MoveSecondarySquare,
        MoveSecondaryTriangle,
        MoveSecondaryStart,
        MoveSecondarySelect,
        Count,
    };

    static_assert(static_cast<std::size_t>(PhysicalControl::Count) < 64);

    constexpr std::uint64_t controlBit(PhysicalControl control)
    {
        return std::uint64_t { 1 } << static_cast<std::uint8_t>(control);
    }

    enum class AxisSource : std::uint8_t
    {
        PadLeftX,
        PadLeftY,
        PadRightX,
        PadRightY,
        NavigationX,
        NavigationY,
        MovePrimaryAimX,
        MovePrimaryAimY,
        MoveSecondaryAimX,
        MoveSecondaryAimY,
        Count,
    };

    inline constexpr std::size_t AxisSourceCount
        = static_cast<std::size_t>(AxisSource::Count);

    enum class IntentAction : std::uint8_t
    {
        Activate,
        Attack,
        Block,
        Jump,
        Crouch,
        Menu,
        ArcDashAim,
        LookClutch,
        SnapTurnLeft,
        SnapTurnRight,
        Count,
    };

    enum class AxisTarget : std::uint8_t
    {
        LocomotionX,
        LocomotionY,
        LookX,
        LookY,
    };

    struct DigitalBinding
    {
        PhysicalControl control = PhysicalControl::PadCross;
        IntentAction action = IntentAction::Activate;
    };

    struct AxisBinding
    {
        AxisSource source = AxisSource::PadLeftX;
        AxisTarget target = AxisTarget::LocomotionX;
        float scale = 1.0F;
    };

    struct BindingTable
    {
        static constexpr std::size_t MaximumDigitalBindings = 24;
        static constexpr std::size_t MaximumAxisBindings = 8;

        std::array<DigitalBinding, MaximumDigitalBindings> digital {};
        std::size_t digitalCount = 0;
        std::array<AxisBinding, MaximumAxisBindings> axes {};
        std::size_t axisCount = 0;
    };

    struct InputConfiguration
    {
        InputProfile profile = InputProfile::DualShock3;
        Hand dominantHand = Hand::Right;
        Hand singleTrackedHand = Hand::Right;
        LookMode lookMode = LookMode::Clutch;
        float axisDeadzone = 0.15F;
        float gestureAttackMinimumConfidence = 0.70F;
        float snapTurnDegrees = 45.0F;
        BindingTable bindings {};
    };

    struct MoveSample
    {
        bool connected = false;
        bool calibrated = false;
        HandPose pose {};
        bool gestureAttack = false;
    };

    struct RawInputFrame
    {
        std::uint64_t timestampUs = 0;
        bool dualShock3Connected = false;
        bool navigationConnected = false;
        bool playStationEyeConnected = false;
        NavTransport navigationTransport = NavTransport::None;
        std::uint64_t controls = 0;
        std::array<float, AxisSourceCount> axes {};
        std::array<MoveSample, 2> moves {};
    };

    enum class RouteStatus : std::uint8_t
    {
        Ready = 0,
        NotStarted,
        InvalidConfiguration,
        InvalidFrame,
        TimestampRegressed,
        DualShock3Required,
        NavigationControllerRequired,
        PlayStationEyeRequired,
        PrimaryMoveRequired,
        SecondaryMoveRequired,
        PrimaryMoveCalibrationRequired,
        SecondaryMoveCalibrationRequired,
    };

    struct RoutedInput
    {
        RouteStatus status = RouteStatus::NotStarted;
        GameplayIntent intent {};
        std::array<HandPose, 2> hands {};
        std::array<bool, 2> freeMotionHands {};
        bool gestureAttackSuppressed = false;
    };

    BindingTable defaultBindings(InputProfile profile);
    InputConfiguration defaultConfiguration(InputProfile profile);
    bool isValid(const InputConfiguration& configuration);
    bool isValid(const RawInputFrame& frame);
    RouteStatus profileReadiness(const InputConfiguration& configuration,
        const RawInputFrame& frame);
}

#endif
