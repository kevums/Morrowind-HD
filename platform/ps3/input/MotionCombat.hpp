#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_MOTION_COMBAT_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_MOTION_COMBAT_HPP

#include "InputRouter.hpp"

#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class AttackType : std::uint8_t
    {
        None = 0,
        Chop,
        Slash,
        Thrust,
    };

    enum class MotionCombatPhase : std::uint8_t
    {
        Idle = 0,
        Candidate,
        Active,
        Cooldown,
    };

    enum class MotionCombatStatus : std::uint8_t
    {
        Ready = 0,
        NotStarted,
        InvalidConfiguration,
        InvalidSample,
        TimestampRegressed,
    };

    struct MotionCombatSettings
    {
        float activationSpeedMetresPerSecond = 1.25F;
        float releaseSpeedMetresPerSecond = 0.45F;
        float minimumStrokeDistanceMetres = 0.12F;
        std::uint64_t minimumStrokeDurationUs = 60000;
        std::uint64_t maximumStrokeDurationUs = 700000;
        std::uint64_t refractoryPeriodUs = 180000;
        float directionDominanceRatio = 1.25F;
        float maximumChargeSpeedMetresPerSecond = 4.5F;
    };

    bool isValid(const MotionCombatSettings& settings);

    struct MotionCombatOutput
    {
        MotionCombatStatus status = MotionCombatStatus::NotStarted;
        MotionCombatPhase phase = MotionCombatPhase::Idle;
        AttackType attackType = AttackType::None;
        float charge01 = 0.0F;
        bool gestureHeld = false;
        bool attackStarted = false;
        bool attackReleased = false;
        bool gestureSuppressed = false;
    };

    class MotionCombatClassifier
    {
    public:
        MotionCombatStatus start(const MotionCombatSettings& settings,
            float minimumTrackingConfidence);
        void stop();
        MotionCombatOutput update(const HandPose& playerSpacePose,
            std::uint64_t timestampUs, bool enabled = true);

        bool started() const noexcept { return mStarted; }
        MotionCombatPhase phase() const noexcept { return mPhase; }

    private:
        MotionCombatSettings mSettings {};
        Vec3 mStrokeOrigin {};
        float mMinimumTrackingConfidence = 0.70F;
        float mPeakSpeed = 0.0F;
        std::uint64_t mStrokeStartUs = 0;
        std::uint64_t mCooldownUntilUs = 0;
        std::uint64_t mLastTimestampUs = 0;
        AttackType mAttackType = AttackType::None;
        MotionCombatPhase mPhase = MotionCombatPhase::Idle;
        bool mHaveTimestamp = false;
        bool mStarted = false;

        void beginCandidate(const HandPose& pose, std::uint64_t timestampUs,
            float speed);
        void enterCooldown(std::uint64_t timestampUs);
        float charge() const;
    };

    struct CombatAttackMetadata
    {
        AttackType attackType = AttackType::None;
        float charge01 = 0.0F;
        bool motionDriven = false;
    };

    struct MotionRoutedInput
    {
        RoutedInput routed {};
        MotionCombatOutput motion {};
        CombatAttackMetadata combat {};
    };

    class MotionInputRouter
    {
    public:
        RouteStatus start(const InputConfiguration& configuration,
            const MotionCombatSettings& settings = {});
        void stop();
        MotionRoutedInput route(const RawInputFrame& playerSpaceFrame);

        bool started() const noexcept { return mStarted; }

    private:
        InputConfiguration mConfiguration {};
        InputRouter mRouter;
        MotionCombatClassifier mClassifier;
        CombatAttackMetadata mActiveCombat {};
        bool mAttackCycleActive = false;
        bool mStarted = false;
    };
}

#endif
