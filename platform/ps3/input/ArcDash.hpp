#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_ARC_DASH_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_ARC_DASH_HPP

#include "HandPresentation.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    inline constexpr std::size_t MaximumArcDashAimPoints = 64;
    inline constexpr std::size_t MaximumArcDashPathPoints = 32;

    struct ArcDashPolicy
    {
        bool dualMoveOnly = true;
        bool continuousMotion = true;
        bool playerRemainsVisible = true;
        bool permitsInstantRelocation = false;
        bool permitsScreenBlackout = false;
    };

    constexpr ArcDashPolicy arcDashPolicy()
    {
        return {};
    }

    enum class ArcDashSurface : std::uint8_t
    {
        WalkableWorld = 0,
        Water,
        Door,
        Actor,
        Unsupported,
    };

    struct ArcDashHit
    {
        Vec3 positionMetres {};
        Vec3 normal {};
        float fraction = 1.0F;
        ArcDashSurface surface = ArcDashSurface::Unsupported;
        bool hit = false;
    };

    enum class ArcDashNavigationStatus : std::uint8_t
    {
        Success = 0,
        Unavailable,
        NoPath,
        PartialPath,
        InvalidPath,
    };

    struct ArcDashPath
    {
        std::array<Vec3, MaximumArcDashPathPoints> points {};
        std::size_t pointCount = 0;
    };

    class IArcDashWorld
    {
    public:
        virtual ~IArcDashWorld() = default;

        // All positions use metres in one current OpenMW cell/world space. The
        // player actor must be excluded from casts and clearance queries.
        virtual ArcDashHit castAimSegment(
            const Vec3& fromMetres, const Vec3& toMetres) = 0;
        virtual bool capsuleClear(const Vec3& centreMetres,
            float radiusMetres, float halfHeightMetres) = 0;
        virtual ArcDashNavigationStatus findNavigationPath(
            const Vec3& startCapsuleCentreMetres,
            const Vec3& destinationCapsuleCentreMetres, float radiusMetres,
            float halfHeightMetres, ArcDashPath& output) = 0;
        // A successful path is complete (never partial), bounded, and contains
        // capsule-centre positions rather than ground-contact positions.
        virtual ArcDashHit sweepCapsule(const Vec3& fromCentreMetres,
            const Vec3& toCentreMetres, float radiusMetres,
            float halfHeightMetres) = 0;
    };

    struct ArcDashSettings
    {
        float aimLaunchSpeedMetresPerSecond = 7.0F;
        float aimGravityMetresPerSecondSquared = 9.81F;
        float aimStepSeconds = 0.04F;
        float maximumAimSeconds = 2.0F;
        float maximumAimRangeMetres = 8.0F;
        float maximumLandingRiseMetres = 2.0F;
        float maximumLandingDropMetres = 4.0F;
        float minimumLandingNormalZ = 0.65F;
        float capsuleRadiusMetres = 0.35F;
        float capsuleHalfHeightMetres = 0.90F;
        float landingClearanceMetres = 0.03F;
        float maximumNavigationPathMetres = 12.0F;
        float maximumStartDriftMetres = 0.50F;
        float maximumPathDeviationMetres = 0.75F;
        float traversalSpeedMetresPerSecond = 5.0F;
        float maximumTraversalSeconds = 5.0F;
        float maximumDeltaSeconds = 0.05F;
        float arrivalToleranceMetres = 0.07F;
        float collisionSkinMetres = 0.02F;
        float minimumObservedProgressMetres = 0.005F;
        float blockedCancelSeconds = 0.20F;
        std::uint8_t maximumSlideIterations = 3;
        bool allowWaterLanding = true;
    };

    bool isValid(const ArcDashSettings& settings);

    Hand arcDashAimHand(const InputConfiguration& configuration);
    TrackedInteractionRay selectArcDashAimRay(
        const InputConfiguration& configuration,
        const HandPresentation& presentation);

    enum class ArcDashPhase : std::uint8_t
    {
        Idle = 0,
        Aiming,
        Traversing,
    };

    enum class ArcDashStatus : std::uint8_t
    {
        Ready = 0,
        NotStarted,
        InvalidConfiguration,
        InvalidFrame,
        InvalidWorldResult,
    };

    enum class ArcDashTargetStatus : std::uint8_t
    {
        Inactive = 0,
        Valid,
        TrackingUnavailable,
        NoLandingSurface,
        AimRangeExceeded,
        UnsupportedSurface,
        SurfaceTooSteep,
        LandingHeightRejected,
        LandingClearanceBlocked,
        NavigationUnavailable,
        NavigationRejected,
        NavigationPathInvalid,
        NavigationPathTooLong,
        NavigationPathBlocked,
        WorldQueryInvalid,
    };

    enum class ArcDashEvent : std::uint8_t
    {
        None = 0,
        AimUpdated,
        TraversalStarted,
        TraversalCompleted,
        Cancelled,
        CommitRejected,
    };

    enum class ArcDashCancelReason : std::uint8_t
    {
        None = 0,
        DeviceLost,
        MenuOpened,
        CellChanged,
        MovementDisallowed,
        InvalidFrame,
        StartDrifted,
        PathDeviation,
        DynamicObstacle,
        TraversalTimedOut,
        WorldQueryInvalid,
    };

    struct ArcDashPreview
    {
        ArcDashTargetStatus status = ArcDashTargetStatus::Inactive;
        std::array<Vec3, MaximumArcDashAimPoints> aimPoints {};
        std::size_t aimPointCount = 0;
        ArcDashPath navigationPath {};
        Vec3 landingSurfacePointMetres {};
        Vec3 landingCapsuleCentreMetres {};
        Vec3 landingNormal {};
    };

    struct ArcDashFrameInput
    {
        GameplayIntent intent {};
        TrackedInteractionRay aimRay {};
        Vec3 playerCapsuleCentreMetres {};
        float deltaSeconds = 0.0F;
        bool devicesReady = false;
        bool movementAllowed = true;
        bool menuOpen = false;
        bool cellChanged = false;
    };

    struct ArcDashOutput
    {
        ArcDashStatus status = ArcDashStatus::NotStarted;
        ArcDashPhase phase = ArcDashPhase::Idle;
        ArcDashEvent event = ArcDashEvent::None;
        ArcDashCancelReason cancelReason = ArcDashCancelReason::None;
        ArcDashPreview preview {};
        // The engine adapter converts this world-space velocity to OpenMW
        // units and actor-local space, then uses the ordinary movement queue.
        // No absolute-position command exists in this contract.
        Vec3 requestedWorldVelocityMetresPerSecond {};
        bool queueOrdinaryMovement = false;
        bool renderPreview = false;
        bool playerVisible = true;
        bool screenBlackout = false;
        bool instantRelocation = false;
    };

    class ArcDashController
    {
    public:
        ArcDashStatus start(const InputConfiguration& configuration,
            const ArcDashSettings& settings = {});
        void stop();
        ArcDashOutput update(
            const ArcDashFrameInput& input, IArcDashWorld& world);

        bool started() const noexcept { return mStarted; }
        ArcDashPhase phase() const noexcept { return mPhase; }
        Hand aimHand() const noexcept { return mAimHand; }

    private:
        ArcDashSettings mSettings {};
        ArcDashPreview mPreview {};
        Vec3 mLastObservedCentre {};
        std::size_t mPathPoint = 0;
        float mBlockedSeconds = 0.0F;
        float mTraversalSeconds = 0.0F;
        ArcDashPhase mPhase = ArcDashPhase::Idle;
        Hand mAimHand = Hand::Left;
        bool mHaveObservation = false;
        bool mPreviousMovementIssued = false;
        bool mStarted = false;

        ArcDashPreview buildPreview(const ArcDashFrameInput& input,
            IArcDashWorld& world, ArcDashStatus& status) const;
        ArcDashOutput updateTraversal(
            const ArcDashFrameInput& input, IArcDashWorld& world);
        ArcDashOutput cancel(ArcDashCancelReason reason);
        void resetMotionState();
    };
}

#endif
