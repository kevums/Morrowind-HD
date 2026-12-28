#include "MotionCombat.hpp"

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

        float magnitude(const Vec3& value)
        {
            return std::sqrt(value.x * value.x + value.y * value.y
                + value.z * value.z);
        }

        bool validPose(const HandPose& pose)
        {
            const float orientationNorm = pose.orientation.x * pose.orientation.x
                + pose.orientation.y * pose.orientation.y
                + pose.orientation.z * pose.orientation.z
                + pose.orientation.w * pose.orientation.w;
            return finite(pose.positionMetres)
                && finite(pose.orientation) && orientationNorm > 0.000001F
                && finite(pose.linearVelocityMetresPerSecond)
                && finite(pose.angularVelocityRadiansPerSecond)
                && finite(pose.confidence) && pose.confidence >= 0.0F
                && pose.confidence <= 1.0F
                && pose.trackingStatus >= TrackingStatus::Unavailable
                && pose.trackingStatus <= TrackingStatus::Lost;
        }

        bool opticalEnough(const HandPose& pose, float threshold)
        {
            return pose.confidence >= threshold
                && (pose.trackingStatus == TrackingStatus::OpticalTracked
                    || pose.trackingStatus
                        == TrackingStatus::OpticalPredicted);
        }

        AttackType classify(const Vec3& displacement, float dominanceRatio)
        {
            const float x = std::fabs(displacement.x);
            const float y = std::fabs(displacement.y);
            const float z = std::fabs(displacement.z);
            if (displacement.z > 0.0F && z >= x * dominanceRatio
                && z >= y * dominanceRatio)
                return AttackType::Thrust;
            if (x >= y * dominanceRatio && x >= z * dominanceRatio)
                return AttackType::Slash;
            if (y >= x * dominanceRatio && y >= z * dominanceRatio)
                return AttackType::Chop;
            return AttackType::None;
        }

        std::uint64_t saturatingAdd(std::uint64_t left, std::uint64_t right)
        {
            const std::uint64_t maximum
                = std::numeric_limits<std::uint64_t>::max();
            return right > maximum - left ? maximum : left + right;
        }

        bool motionDevicesReady(const InputConfiguration& configuration,
            const RawInputFrame& frame)
        {
            if (!frame.playStationEyeConnected || !frame.moves[0].connected
                || !frame.moves[0].calibrated)
                return false;
            if (configuration.profile == InputProfile::MoveNavigation)
                return frame.navigationConnected;
            return frame.moves[1].connected && frame.moves[1].calibrated;
        }
    }

    bool isValid(const MotionCombatSettings& settings)
    {
        return finite(settings.activationSpeedMetresPerSecond)
            && settings.activationSpeedMetresPerSecond > 0.0F
            && finite(settings.releaseSpeedMetresPerSecond)
            && settings.releaseSpeedMetresPerSecond >= 0.0F
            && settings.releaseSpeedMetresPerSecond
                < settings.activationSpeedMetresPerSecond
            && finite(settings.minimumStrokeDistanceMetres)
            && settings.minimumStrokeDistanceMetres > 0.0F
            && settings.minimumStrokeDurationUs > 0
            && settings.maximumStrokeDurationUs
                >= settings.minimumStrokeDurationUs
            && settings.refractoryPeriodUs > 0
            && finite(settings.directionDominanceRatio)
            && settings.directionDominanceRatio > 1.0F
            && finite(settings.maximumChargeSpeedMetresPerSecond)
            && settings.maximumChargeSpeedMetresPerSecond
                > settings.activationSpeedMetresPerSecond;
    }

    MotionCombatStatus MotionCombatClassifier::start(
        const MotionCombatSettings& settings, float minimumTrackingConfidence)
    {
        stop();
        if (!isValid(settings) || !finite(minimumTrackingConfidence)
            || minimumTrackingConfidence < 0.0F
            || minimumTrackingConfidence > 1.0F)
            return MotionCombatStatus::InvalidConfiguration;
        mSettings = settings;
        mMinimumTrackingConfidence = minimumTrackingConfidence;
        mStarted = true;
        return MotionCombatStatus::Ready;
    }

    void MotionCombatClassifier::stop()
    {
        mSettings = {};
        mStrokeOrigin = {};
        mMinimumTrackingConfidence = 0.70F;
        mPeakSpeed = 0.0F;
        mStrokeStartUs = 0;
        mCooldownUntilUs = 0;
        mLastTimestampUs = 0;
        mAttackType = AttackType::None;
        mPhase = MotionCombatPhase::Idle;
        mHaveTimestamp = false;
        mStarted = false;
    }

    void MotionCombatClassifier::beginCandidate(const HandPose& pose,
        std::uint64_t timestampUs, float speed)
    {
        mStrokeOrigin = pose.positionMetres;
        mStrokeStartUs = timestampUs;
        mPeakSpeed = speed;
        mAttackType = AttackType::None;
        mPhase = MotionCombatPhase::Candidate;
    }

    void MotionCombatClassifier::enterCooldown(std::uint64_t timestampUs)
    {
        mCooldownUntilUs
            = saturatingAdd(timestampUs, mSettings.refractoryPeriodUs);
        mPhase = MotionCombatPhase::Cooldown;
    }

    float MotionCombatClassifier::charge() const
    {
        const float range = mSettings.maximumChargeSpeedMetresPerSecond
            - mSettings.activationSpeedMetresPerSecond;
        return std::clamp((mPeakSpeed
                              - mSettings.activationSpeedMetresPerSecond)
                / range,
            0.0F, 1.0F);
    }

    MotionCombatOutput MotionCombatClassifier::update(
        const HandPose& playerSpacePose, std::uint64_t timestampUs, bool enabled)
    {
        MotionCombatOutput result;
        result.phase = mPhase;
        if (!mStarted)
            return result;
        if (!validPose(playerSpacePose))
        {
            result.status = MotionCombatStatus::InvalidSample;
            return result;
        }
        if (mHaveTimestamp && timestampUs < mLastTimestampUs)
        {
            result.status = MotionCombatStatus::TimestampRegressed;
            return result;
        }
        mHaveTimestamp = true;
        mLastTimestampUs = timestampUs;
        result.status = MotionCombatStatus::Ready;

        const float speed
            = magnitude(playerSpacePose.linearVelocityMetresPerSecond);
        const bool confidenceReady = enabled
            && opticalEnough(playerSpacePose, mMinimumTrackingConfidence);
        if (!confidenceReady)
        {
            result.gestureSuppressed
                = speed >= mSettings.activationSpeedMetresPerSecond
                || mPhase == MotionCombatPhase::Candidate
                || mPhase == MotionCombatPhase::Active;
            if (mPhase == MotionCombatPhase::Active)
            {
                result.attackReleased = true;
                result.attackType = mAttackType;
                result.charge01 = charge();
                enterCooldown(timestampUs);
            }
            else if (mPhase == MotionCombatPhase::Candidate)
                mPhase = MotionCombatPhase::Idle;
            result.phase = mPhase;
            return result;
        }

        if (mPhase == MotionCombatPhase::Cooldown)
        {
            if (timestampUs < mCooldownUntilUs)
            {
                result.phase = mPhase;
                return result;
            }
            mPhase = MotionCombatPhase::Idle;
        }

        if (mPhase == MotionCombatPhase::Idle)
        {
            if (speed >= mSettings.activationSpeedMetresPerSecond)
                beginCandidate(playerSpacePose, timestampUs, speed);
            result.phase = mPhase;
            return result;
        }

        mPeakSpeed = std::max(mPeakSpeed, speed);
        const std::uint64_t durationUs = timestampUs - mStrokeStartUs;
        const Vec3 displacement {
            playerSpacePose.positionMetres.x - mStrokeOrigin.x,
            playerSpacePose.positionMetres.y - mStrokeOrigin.y,
            playerSpacePose.positionMetres.z - mStrokeOrigin.z,
        };

        if (mPhase == MotionCombatPhase::Candidate)
        {
            const AttackType candidate
                = classify(displacement, mSettings.directionDominanceRatio);
            if (durationUs >= mSettings.minimumStrokeDurationUs
                && magnitude(displacement)
                    >= mSettings.minimumStrokeDistanceMetres
                && candidate != AttackType::None)
            {
                mAttackType = candidate;
                mPhase = MotionCombatPhase::Active;
                result.attackStarted = true;
                result.gestureHeld = true;
                result.attackType = mAttackType;
                result.charge01 = charge();
                result.phase = mPhase;
                return result;
            }
            if (speed <= mSettings.releaseSpeedMetresPerSecond
                || durationUs >= mSettings.maximumStrokeDurationUs)
                mPhase = MotionCombatPhase::Idle;
            result.phase = mPhase;
            return result;
        }

        result.attackType = mAttackType;
        result.charge01 = charge();
        if (speed <= mSettings.releaseSpeedMetresPerSecond
            || durationUs >= mSettings.maximumStrokeDurationUs)
        {
            result.attackReleased = true;
            enterCooldown(timestampUs);
        }
        else
            result.gestureHeld = true;
        result.phase = mPhase;
        return result;
    }

    RouteStatus MotionInputRouter::start(const InputConfiguration& configuration,
        const MotionCombatSettings& settings)
    {
        stop();
        if (!isValid(settings))
            return RouteStatus::InvalidConfiguration;
        const RouteStatus routerStatus = mRouter.start(configuration);
        if (routerStatus != RouteStatus::Ready)
            return routerStatus;
        if (configuration.profile != InputProfile::DualShock3
            && mClassifier.start(settings,
                   configuration.gestureAttackMinimumConfidence)
                != MotionCombatStatus::Ready)
        {
            mRouter.stop();
            return RouteStatus::InvalidConfiguration;
        }
        mConfiguration = configuration;
        mStarted = true;
        return RouteStatus::Ready;
    }

    void MotionInputRouter::stop()
    {
        mRouter.stop();
        mClassifier.stop();
        mConfiguration = {};
        mActiveCombat = {};
        mAttackCycleActive = false;
        mStarted = false;
    }

    MotionRoutedInput MotionInputRouter::route(
        const RawInputFrame& playerSpaceFrame)
    {
        MotionRoutedInput result;
        if (!mStarted)
            return result;
        if (!isValid(playerSpaceFrame))
        {
            result.motion.status = MotionCombatStatus::InvalidSample;
            result.routed.status = RouteStatus::InvalidFrame;
            return result;
        }

        RawInputFrame routedFrame = playerSpaceFrame;
        result.motion.status = MotionCombatStatus::Ready;
        if (mConfiguration.profile != InputProfile::DualShock3)
        {
            const MoveSample& primary = playerSpaceFrame.moves[0];
            result.motion = mClassifier.update(primary.pose,
                playerSpaceFrame.timestampUs,
                motionDevicesReady(mConfiguration, playerSpaceFrame));
            if (result.motion.status != MotionCombatStatus::Ready)
            {
                result.routed.status
                    = result.motion.status
                            == MotionCombatStatus::TimestampRegressed
                    ? RouteStatus::TimestampRegressed
                    : RouteStatus::InvalidFrame;
                return result;
            }
            routedFrame.moves[0].gestureAttack = result.motion.gestureHeld;
        }

        result.routed = mRouter.route(routedFrame);
        result.routed.gestureAttackSuppressed
            = result.routed.gestureAttackSuppressed
            || result.motion.gestureSuppressed;
        if (result.routed.status != RouteStatus::Ready)
            return result;

        if (result.routed.intent.attackStart)
        {
            mAttackCycleActive = true;
            mActiveCombat = {};
            if (result.motion.gestureHeld || result.motion.attackStarted)
            {
                mActiveCombat.motionDriven = true;
                mActiveCombat.attackType = result.motion.attackType;
                mActiveCombat.charge01 = result.motion.charge01;
            }
        }
        if (mAttackCycleActive && mActiveCombat.motionDriven
            && result.motion.attackType != AttackType::None)
        {
            mActiveCombat.attackType = result.motion.attackType;
            mActiveCombat.charge01
                = std::max(mActiveCombat.charge01, result.motion.charge01);
        }
        result.combat = mActiveCombat;
        if (result.routed.intent.attackRelease)
        {
            mAttackCycleActive = false;
            mActiveCombat = {};
        }
        return result;
    }
}
