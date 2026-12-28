#include "ArcDash.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr float Epsilon = 0.000001F;

        bool finite(float value)
        {
            return std::isfinite(value);
        }

        bool finite(const Vec2& value)
        {
            return finite(value.x) && finite(value.y);
        }

        bool finite(const Vec3& value)
        {
            return finite(value.x) && finite(value.y) && finite(value.z);
        }

        Vec3 add(const Vec3& left, const Vec3& right)
        {
            return { left.x + right.x, left.y + right.y,
                left.z + right.z };
        }

        Vec3 subtract(const Vec3& left, const Vec3& right)
        {
            return { left.x - right.x, left.y - right.y,
                left.z - right.z };
        }

        Vec3 multiply(const Vec3& value, float scale)
        {
            return { value.x * scale, value.y * scale, value.z * scale };
        }

        float dot(const Vec3& left, const Vec3& right)
        {
            return left.x * right.x + left.y * right.y + left.z * right.z;
        }

        float magnitude(const Vec3& value)
        {
            return std::sqrt(dot(value, value));
        }

        Vec3 normalized(const Vec3& value)
        {
            return multiply(value, 1.0F / magnitude(value));
        }

        float distance(const Vec3& left, const Vec3& right)
        {
            return magnitude(subtract(left, right));
        }

        float distanceToSegment(
            const Vec3& point, const Vec3& start, const Vec3& end)
        {
            const Vec3 segment = subtract(end, start);
            const float lengthSquared = dot(segment, segment);
            if (lengthSquared <= Epsilon)
                return distance(point, start);
            const float amount = std::clamp(
                dot(subtract(point, start), segment) / lengthSquared,
                0.0F, 1.0F);
            return distance(point, add(start, multiply(segment, amount)));
        }

        bool validSurface(ArcDashSurface surface)
        {
            return surface >= ArcDashSurface::WalkableWorld
                && surface <= ArcDashSurface::Unsupported;
        }

        bool validHit(const ArcDashHit& hit)
        {
            if (!finite(hit.fraction) || hit.fraction < 0.0F
                || hit.fraction > 1.0F || !validSurface(hit.surface))
                return false;
            if (!hit.hit)
                return true;
            return finite(hit.positionMetres) && finite(hit.normal)
                && magnitude(hit.normal) > Epsilon;
        }

        bool validFrame(const ArcDashFrameInput& input)
        {
            return finite(input.playerCapsuleCentreMetres)
                && finite(input.deltaSeconds) && input.deltaSeconds > 0.0F
                && input.deltaSeconds <= 1.0F
                && finite(input.intent.locomotionAxes)
                && finite(input.intent.lookDelta)
                && std::fabs(input.intent.locomotionAxes.x) <= Epsilon
                && std::fabs(input.intent.locomotionAxes.y) <= Epsilon
                && !(input.intent.arcDashAim
                    && input.intent.arcDashCommit);
        }

        float pathLength(const ArcDashPath& path)
        {
            float result = 0.0F;
            for (std::size_t index = 1; index < path.pointCount; ++index)
                result += distance(path.points[index - 1], path.points[index]);
            return result;
        }

        ArcDashTargetStatus navigationTargetStatus(
            ArcDashNavigationStatus status)
        {
            switch (status)
            {
                case ArcDashNavigationStatus::Success:
                    return ArcDashTargetStatus::Valid;
                case ArcDashNavigationStatus::Unavailable:
                    return ArcDashTargetStatus::NavigationUnavailable;
                case ArcDashNavigationStatus::NoPath:
                case ArcDashNavigationStatus::PartialPath:
                    return ArcDashTargetStatus::NavigationRejected;
                case ArcDashNavigationStatus::InvalidPath:
                    return ArcDashTargetStatus::NavigationPathInvalid;
            }
            return ArcDashTargetStatus::NavigationPathInvalid;
        }
    }

    bool isValid(const ArcDashSettings& settings)
    {
        if (!finite(settings.aimLaunchSpeedMetresPerSecond)
            || settings.aimLaunchSpeedMetresPerSecond <= 0.0F
            || !finite(settings.aimGravityMetresPerSecondSquared)
            || settings.aimGravityMetresPerSecondSquared <= 0.0F
            || !finite(settings.aimStepSeconds)
            || settings.aimStepSeconds <= 0.0F
            || !finite(settings.maximumAimSeconds)
            || settings.maximumAimSeconds <= settings.aimStepSeconds
            || settings.maximumAimSeconds / settings.aimStepSeconds
                > static_cast<float>(MaximumArcDashAimPoints - 1)
            || !finite(settings.maximumAimRangeMetres)
            || settings.maximumAimRangeMetres <= 0.0F
            || !finite(settings.maximumLandingRiseMetres)
            || settings.maximumLandingRiseMetres < 0.0F
            || !finite(settings.maximumLandingDropMetres)
            || settings.maximumLandingDropMetres < 0.0F
            || !finite(settings.minimumLandingNormalZ)
            || settings.minimumLandingNormalZ <= 0.0F
            || settings.minimumLandingNormalZ > 1.0F
            || !finite(settings.capsuleRadiusMetres)
            || settings.capsuleRadiusMetres <= 0.0F
            || !finite(settings.capsuleHalfHeightMetres)
            || settings.capsuleHalfHeightMetres
                < settings.capsuleRadiusMetres
            || !finite(settings.landingClearanceMetres)
            || settings.landingClearanceMetres < 0.0F
            || !finite(settings.maximumNavigationPathMetres)
            || settings.maximumNavigationPathMetres
                < settings.maximumAimRangeMetres
            || !finite(settings.maximumStartDriftMetres)
            || settings.maximumStartDriftMetres <= 0.0F
            || !finite(settings.maximumPathDeviationMetres)
            || settings.maximumPathDeviationMetres
                < settings.maximumStartDriftMetres
            || !finite(settings.traversalSpeedMetresPerSecond)
            || settings.traversalSpeedMetresPerSecond <= 0.0F
            || !finite(settings.maximumTraversalSeconds)
            || settings.maximumTraversalSeconds <= 0.0F
            || settings.maximumTraversalSeconds
                    * settings.traversalSpeedMetresPerSecond
                < settings.maximumNavigationPathMetres
            || !finite(settings.maximumDeltaSeconds)
            || settings.maximumDeltaSeconds <= 0.0F
            || settings.maximumDeltaSeconds > 0.25F
            || !finite(settings.arrivalToleranceMetres)
            || settings.arrivalToleranceMetres <= 0.0F
            || settings.arrivalToleranceMetres
                > settings.maximumStartDriftMetres
            || !finite(settings.collisionSkinMetres)
            || settings.collisionSkinMetres < 0.0F
            || settings.collisionSkinMetres
                >= settings.capsuleRadiusMetres
            || !finite(settings.minimumObservedProgressMetres)
            || settings.minimumObservedProgressMetres < 0.0F
            || !finite(settings.blockedCancelSeconds)
            || settings.blockedCancelSeconds <= 0.0F
            || settings.maximumSlideIterations == 0
            || settings.maximumSlideIterations > 8)
            return false;
        return true;
    }

    Hand arcDashAimHand(const InputConfiguration& configuration)
    {
        return oppositeHand(configuration.dominantHand);
    }

    TrackedInteractionRay selectArcDashAimRay(
        const InputConfiguration& configuration,
        const HandPresentation& presentation)
    {
        if (!isValid(configuration)
            || configuration.profile != InputProfile::DualMove
            || presentation.status != HandPresentationStatus::Ready)
            return {};
        return presentation.interactionRays[handIndex(
            arcDashAimHand(configuration))];
    }

    ArcDashStatus ArcDashController::start(
        const InputConfiguration& configuration,
        const ArcDashSettings& settings)
    {
        stop();
        if (!isValid(configuration) || !isValid(settings)
            || configuration.profile != InputProfile::DualMove
            || contractForProfile(configuration.profile).locomotion
                != LocomotionMode::ContinuousArcDashOnly)
            return ArcDashStatus::InvalidConfiguration;
        mSettings = settings;
        mAimHand = arcDashAimHand(configuration);
        mStarted = true;
        return ArcDashStatus::Ready;
    }

    void ArcDashController::resetMotionState()
    {
        mPreview = {};
        mLastObservedCentre = {};
        mPathPoint = 0;
        mBlockedSeconds = 0.0F;
        mTraversalSeconds = 0.0F;
        mPhase = ArcDashPhase::Idle;
        mHaveObservation = false;
        mPreviousMovementIssued = false;
    }

    void ArcDashController::stop()
    {
        resetMotionState();
        mSettings = {};
        mAimHand = Hand::Left;
        mStarted = false;
    }

    ArcDashPreview ArcDashController::buildPreview(
        const ArcDashFrameInput& input, IArcDashWorld& world,
        ArcDashStatus& status) const
    {
        ArcDashPreview preview;
        status = ArcDashStatus::Ready;
        if (!input.aimRay.available || !finite(input.aimRay.originMetres)
            || !finite(input.aimRay.direction)
            || magnitude(input.aimRay.direction) <= Epsilon)
        {
            preview.status = ArcDashTargetStatus::TrackingUnavailable;
            return preview;
        }

        const Vec3 origin = input.aimRay.originMetres;
        const Vec3 velocity = multiply(normalized(input.aimRay.direction),
            mSettings.aimLaunchSpeedMetresPerSecond);
        preview.aimPoints[0] = origin;
        preview.aimPointCount = 1;
        Vec3 previous = origin;
        float travelled = 0.0F;
        bool rangeLimited = false;
        ArcDashHit landingHit;

        for (std::size_t index = 1; index < MaximumArcDashAimPoints; ++index)
        {
            if (travelled
                >= mSettings.maximumAimRangeMetres - Epsilon)
            {
                preview.status = ArcDashTargetStatus::AimRangeExceeded;
                return preview;
            }
            const float time = static_cast<float>(index)
                * mSettings.aimStepSeconds;
            if (time > mSettings.maximumAimSeconds + Epsilon)
                break;
            Vec3 candidate = add(origin, multiply(velocity, time));
            candidate.z -= 0.5F
                * mSettings.aimGravityMetresPerSecondSquared * time * time;
            const Vec3 segment = subtract(candidate, previous);
            const float segmentLength = magnitude(segment);
            if (travelled + segmentLength > mSettings.maximumAimRangeMetres)
            {
                const float remaining
                    = mSettings.maximumAimRangeMetres - travelled;
                if (segmentLength > Epsilon)
                    candidate = add(previous,
                        multiply(segment, remaining / segmentLength));
                rangeLimited = true;
            }

            landingHit = world.castAimSegment(previous, candidate);
            if (!validHit(landingHit))
            {
                preview.status = ArcDashTargetStatus::WorldQueryInvalid;
                status = ArcDashStatus::InvalidWorldResult;
                return preview;
            }
            if (landingHit.hit
                && distance(previous, landingHit.positionMetres)
                    > distance(previous, candidate)
                        + mSettings.collisionSkinMetres)
            {
                preview.status = ArcDashTargetStatus::WorldQueryInvalid;
                status = ArcDashStatus::InvalidWorldResult;
                return preview;
            }
            preview.aimPoints[preview.aimPointCount++]
                = landingHit.hit ? landingHit.positionMetres : candidate;
            travelled += distance(previous, candidate);
            previous = candidate;
            if (landingHit.hit)
                break;
            if (rangeLimited)
            {
                preview.status = ArcDashTargetStatus::AimRangeExceeded;
                return preview;
            }
        }

        if (!landingHit.hit)
        {
            preview.status = ArcDashTargetStatus::NoLandingSurface;
            return preview;
        }
        if (landingHit.surface != ArcDashSurface::WalkableWorld
            && !(landingHit.surface == ArcDashSurface::Water
                && mSettings.allowWaterLanding))
        {
            preview.status = ArcDashTargetStatus::UnsupportedSurface;
            return preview;
        }

        const Vec3 landingNormal = normalized(landingHit.normal);
        if (landingHit.surface != ArcDashSurface::Water
            && landingNormal.z < mSettings.minimumLandingNormalZ)
        {
            preview.status = ArcDashTargetStatus::SurfaceTooSteep;
            return preview;
        }
        const Vec3 landingCentre { landingHit.positionMetres.x,
            landingHit.positionMetres.y,
            landingHit.positionMetres.z
                + mSettings.capsuleHalfHeightMetres
                + mSettings.landingClearanceMetres };
        const float heightDelta
            = landingCentre.z - input.playerCapsuleCentreMetres.z;
        if (heightDelta > mSettings.maximumLandingRiseMetres
            || heightDelta < -mSettings.maximumLandingDropMetres)
        {
            preview.status = ArcDashTargetStatus::LandingHeightRejected;
            return preview;
        }
        if (distance(input.playerCapsuleCentreMetres, landingCentre)
            > mSettings.maximumAimRangeMetres)
        {
            preview.status = ArcDashTargetStatus::AimRangeExceeded;
            return preview;
        }
        if (!world.capsuleClear(landingCentre,
                mSettings.capsuleRadiusMetres,
                mSettings.capsuleHalfHeightMetres))
        {
            preview.status = ArcDashTargetStatus::LandingClearanceBlocked;
            return preview;
        }

        ArcDashPath path;
        const ArcDashNavigationStatus navigation = world.findNavigationPath(
            input.playerCapsuleCentreMetres, landingCentre,
            mSettings.capsuleRadiusMetres,
            mSettings.capsuleHalfHeightMetres, path);
        if (navigation != ArcDashNavigationStatus::Success)
        {
            preview.status = navigationTargetStatus(navigation);
            return preview;
        }
        if (path.pointCount < 2
            || path.pointCount > MaximumArcDashPathPoints)
        {
            preview.status = ArcDashTargetStatus::NavigationPathInvalid;
            return preview;
        }
        for (std::size_t index = 0; index < path.pointCount; ++index)
        {
            if (!finite(path.points[index]))
            {
                preview.status = ArcDashTargetStatus::NavigationPathInvalid;
                return preview;
            }
        }
        if (distance(path.points[0], input.playerCapsuleCentreMetres)
                > mSettings.maximumStartDriftMetres
            || distance(path.points[path.pointCount - 1], landingCentre)
                > mSettings.arrivalToleranceMetres)
        {
            preview.status = ArcDashTargetStatus::NavigationPathInvalid;
            return preview;
        }
        if (pathLength(path) > mSettings.maximumNavigationPathMetres)
        {
            preview.status = ArcDashTargetStatus::NavigationPathTooLong;
            return preview;
        }

        for (std::size_t index = 0; index < path.pointCount; ++index)
        {
            if (!world.capsuleClear(path.points[index],
                    mSettings.capsuleRadiusMetres,
                    mSettings.capsuleHalfHeightMetres))
            {
                preview.status
                    = ArcDashTargetStatus::NavigationPathBlocked;
                return preview;
            }
            if (index == 0)
                continue;
            const ArcDashHit sweep = world.sweepCapsule(
                path.points[index - 1], path.points[index],
                mSettings.capsuleRadiusMetres,
                mSettings.capsuleHalfHeightMetres);
            if (!validHit(sweep))
            {
                preview.status = ArcDashTargetStatus::WorldQueryInvalid;
                status = ArcDashStatus::InvalidWorldResult;
                return preview;
            }
            if (sweep.hit && sweep.fraction < 0.999F)
            {
                preview.status
                    = ArcDashTargetStatus::NavigationPathBlocked;
                return preview;
            }
        }

        preview.status = ArcDashTargetStatus::Valid;
        preview.navigationPath = path;
        preview.landingSurfacePointMetres = landingHit.positionMetres;
        preview.landingCapsuleCentreMetres = landingCentre;
        preview.landingNormal = landingNormal;
        return preview;
    }

    ArcDashOutput ArcDashController::cancel(ArcDashCancelReason reason)
    {
        ArcDashOutput result;
        result.status = ArcDashStatus::Ready;
        result.phase = ArcDashPhase::Idle;
        result.event = ArcDashEvent::Cancelled;
        result.cancelReason = reason;
        result.preview = mPreview;
        resetMotionState();
        return result;
    }

    ArcDashOutput ArcDashController::updateTraversal(
        const ArcDashFrameInput& input, IArcDashWorld& world)
    {
        ArcDashOutput result;
        result.status = ArcDashStatus::Ready;
        result.phase = ArcDashPhase::Traversing;
        result.preview = mPreview;
        result.renderPreview = true;
        const float frameSeconds
            = std::min(input.deltaSeconds, mSettings.maximumDeltaSeconds);
        mTraversalSeconds += frameSeconds;
        if (mTraversalSeconds > mSettings.maximumTraversalSeconds)
            return cancel(ArcDashCancelReason::TraversalTimedOut);

        if (mPreviousMovementIssued && mHaveObservation)
        {
            if (distance(input.playerCapsuleCentreMetres,
                    mLastObservedCentre)
                < mSettings.minimumObservedProgressMetres)
                mBlockedSeconds += frameSeconds;
            else
                mBlockedSeconds = 0.0F;
        }
        mLastObservedCentre = input.playerCapsuleCentreMetres;
        mHaveObservation = true;
        mPreviousMovementIssued = false;
        if (mBlockedSeconds >= mSettings.blockedCancelSeconds)
            return cancel(ArcDashCancelReason::DynamicObstacle);

        while (mPathPoint < mPreview.navigationPath.pointCount
            && distance(input.playerCapsuleCentreMetres,
                   mPreview.navigationPath.points[mPathPoint])
                <= mSettings.arrivalToleranceMetres)
            ++mPathPoint;
        if (mPathPoint >= mPreview.navigationPath.pointCount)
        {
            result.phase = ArcDashPhase::Idle;
            result.event = ArcDashEvent::TraversalCompleted;
            resetMotionState();
            return result;
        }

        if (distanceToSegment(input.playerCapsuleCentreMetres,
                mPreview.navigationPath.points[mPathPoint - 1],
                mPreview.navigationPath.points[mPathPoint])
            > mSettings.maximumPathDeviationMetres)
            return cancel(ArcDashCancelReason::PathDeviation);

        const Vec3 target = mPreview.navigationPath.points[mPathPoint];
        const Vec3 toTarget
            = subtract(target, input.playerCapsuleCentreMetres);
        const float targetDistance = magnitude(toTarget);
        const float requestedDistance = std::min(targetDistance,
            mSettings.traversalSpeedMetresPerSecond * frameSeconds);
        Vec3 resolved = input.playerCapsuleCentreMetres;
        Vec3 remaining
            = multiply(toTarget, requestedDistance / targetDistance);

        for (std::uint8_t iteration = 0;
             iteration < mSettings.maximumSlideIterations; ++iteration)
        {
            const float remainingLength = magnitude(remaining);
            if (remainingLength <= Epsilon)
                break;
            const ArcDashHit sweep = world.sweepCapsule(resolved,
                add(resolved, remaining), mSettings.capsuleRadiusMetres,
                mSettings.capsuleHalfHeightMetres);
            if (!validHit(sweep))
            {
                ArcDashOutput cancelled
                    = cancel(ArcDashCancelReason::WorldQueryInvalid);
                cancelled.status = ArcDashStatus::InvalidWorldResult;
                return cancelled;
            }
            if (!sweep.hit)
            {
                resolved = add(resolved, remaining);
                remaining = {};
                break;
            }

            const float skinFraction = std::min(1.0F,
                mSettings.collisionSkinMetres / remainingLength);
            const float advanceFraction
                = std::max(0.0F, sweep.fraction - skinFraction);
            resolved = add(resolved,
                multiply(remaining, advanceFraction));
            Vec3 unconsumed
                = multiply(remaining, 1.0F - sweep.fraction);
            const Vec3 normal = normalized(sweep.normal);
            const float intoSurface = dot(unconsumed, normal);
            if (intoSurface < 0.0F)
                unconsumed = subtract(unconsumed,
                    multiply(normal, intoSurface));
            remaining = unconsumed;
        }

        const Vec3 displacement
            = subtract(resolved, input.playerCapsuleCentreMetres);
        const float resolvedDistance = magnitude(displacement);
        if (resolvedDistance < mSettings.minimumObservedProgressMetres)
        {
            mBlockedSeconds += frameSeconds;
            if (mBlockedSeconds >= mSettings.blockedCancelSeconds)
                return cancel(ArcDashCancelReason::DynamicObstacle);
            return result;
        }

        result.requestedWorldVelocityMetresPerSecond
            = multiply(displacement, 1.0F / input.deltaSeconds);
        result.queueOrdinaryMovement = true;
        mPreviousMovementIssued = true;
        return result;
    }

    ArcDashOutput ArcDashController::update(
        const ArcDashFrameInput& input, IArcDashWorld& world)
    {
        ArcDashOutput result;
        if (!mStarted)
            return result;
        if (!validFrame(input))
        {
            result = mPhase == ArcDashPhase::Idle
                ? ArcDashOutput {}
                : cancel(ArcDashCancelReason::InvalidFrame);
            result.status = ArcDashStatus::InvalidFrame;
            return result;
        }
        if (input.intent.arcDashAim && input.aimRay.hand != mAimHand)
        {
            result = mPhase == ArcDashPhase::Idle
                ? ArcDashOutput {}
                : cancel(ArcDashCancelReason::InvalidFrame);
            result.status = ArcDashStatus::InvalidFrame;
            return result;
        }
        if (input.cellChanged)
            return mPhase == ArcDashPhase::Idle
                ? ArcDashOutput { .status = ArcDashStatus::Ready }
                : cancel(ArcDashCancelReason::CellChanged);
        if (input.menuOpen)
            return mPhase == ArcDashPhase::Idle
                ? ArcDashOutput { .status = ArcDashStatus::Ready }
                : cancel(ArcDashCancelReason::MenuOpened);
        if (!input.movementAllowed)
            return mPhase == ArcDashPhase::Idle
                ? ArcDashOutput { .status = ArcDashStatus::Ready }
                : cancel(ArcDashCancelReason::MovementDisallowed);
        if (!input.devicesReady)
        {
            if (mPhase != ArcDashPhase::Idle)
                return cancel(ArcDashCancelReason::DeviceLost);
            result.status = ArcDashStatus::Ready;
            if (input.intent.arcDashAim)
            {
                result.event = ArcDashEvent::AimUpdated;
                result.preview.status
                    = ArcDashTargetStatus::TrackingUnavailable;
            }
            return result;
        }

        if (mPhase == ArcDashPhase::Traversing)
            return updateTraversal(input, world);

        result.status = ArcDashStatus::Ready;
        if (input.intent.arcDashAim)
        {
            mPhase = ArcDashPhase::Aiming;
            ArcDashStatus previewStatus = ArcDashStatus::Ready;
            mPreview = buildPreview(input, world, previewStatus);
            result.status = previewStatus;
            result.phase = mPhase;
            result.event = ArcDashEvent::AimUpdated;
            result.preview = mPreview;
            result.renderPreview = mPreview.aimPointCount > 1;
            return result;
        }

        if (input.intent.arcDashCommit)
        {
            result.preview = mPreview;
            if (mPhase != ArcDashPhase::Aiming
                || mPreview.status != ArcDashTargetStatus::Valid)
            {
                result.event = ArcDashEvent::CommitRejected;
                resetMotionState();
                return result;
            }
            if (distance(input.playerCapsuleCentreMetres,
                    mPreview.navigationPath.points[0])
                > mSettings.maximumStartDriftMetres)
                return cancel(ArcDashCancelReason::StartDrifted);
            mPhase = ArcDashPhase::Traversing;
            mPathPoint = 1;
            mBlockedSeconds = 0.0F;
            mTraversalSeconds = 0.0F;
            mLastObservedCentre = input.playerCapsuleCentreMetres;
            mHaveObservation = true;
            mPreviousMovementIssued = false;
            result.phase = mPhase;
            result.event = ArcDashEvent::TraversalStarted;
            result.renderPreview = true;
            return result;
        }

        if (mPhase == ArcDashPhase::Aiming)
            resetMotionState();
        result.phase = mPhase;
        return result;
    }
}
