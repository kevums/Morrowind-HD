#include "HandPresentation.hpp"

#include <cmath>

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
            return finite(pose.positionMetres) && finite(pose.orientation)
                && orientationNorm > 0.000001F
                && finite(pose.linearVelocityMetresPerSecond)
                && finite(pose.angularVelocityRadiansPerSecond)
                && finite(pose.confidence) && pose.confidence >= 0.0F
                && pose.confidence <= 1.0F
                && pose.trackingStatus >= TrackingStatus::Unavailable
                && pose.trackingStatus <= TrackingStatus::Lost;
        }

        Quaternion normalized(const Quaternion& value)
        {
            const float norm = std::sqrt(value.x * value.x + value.y * value.y
                + value.z * value.z + value.w * value.w);
            return { value.x / norm, value.y / norm, value.z / norm,
                value.w / norm };
        }

        Vec3 cross(const Vec3& left, const Vec3& right)
        {
            return { left.y * right.z - left.z * right.y,
                left.z * right.x - left.x * right.z,
                left.x * right.y - left.y * right.x };
        }

        Vec3 rotate(const Quaternion& inputRotation, const Vec3& value)
        {
            const Quaternion rotation = normalized(inputRotation);
            const Vec3 imaginary { rotation.x, rotation.y, rotation.z };
            const Vec3 first = cross(imaginary, value);
            const Vec3 twice { first.x * 2.0F, first.y * 2.0F,
                first.z * 2.0F };
            const Vec3 second = cross(imaginary, twice);
            return { value.x + rotation.w * twice.x + second.x,
                value.y + rotation.w * twice.y + second.y,
                value.z + rotation.w * twice.z + second.z };
        }

        bool rayTrackingReady(const HandPose& pose, float threshold)
        {
            return pose.confidence >= threshold
                && (pose.trackingStatus == TrackingStatus::OpticalTracked
                    || pose.trackingStatus
                        == TrackingStatus::OpticalPredicted);
        }
    }

    bool isValid(const HandPresentationSettings& settings)
    {
        return finite(settings.controllerLocalRayDirection)
            && magnitude(settings.controllerLocalRayDirection) > 0.000001F
            && finite(settings.minimumRayConfidence)
            && settings.minimumRayConfidence >= 0.0F
            && settings.minimumRayConfidence <= 1.0F;
    }

    HandPresentation composeHandPresentation(
        const InputConfiguration& configuration, const RoutedInput& routed,
        const std::array<HandPose, 2>& fixedViewmodelPoses,
        const HandPresentationSettings& settings)
    {
        HandPresentation result;
        if (!isValid(configuration) || !isValid(settings))
        {
            result.status = HandPresentationStatus::InvalidConfiguration;
            return result;
        }
        if (routed.status != RouteStatus::Ready)
            return result;
        for (const HandPose& pose : fixedViewmodelPoses)
        {
            if (!validPose(pose))
            {
                result.status = HandPresentationStatus::InvalidPose;
                return result;
            }
        }

        const ProfileContract contract
            = contractForProfile(configuration.profile);
        for (std::size_t index = 0; index < result.hands.size(); ++index)
        {
            bool shouldBeFree = false;
            if (contract.trackedHandCount == 1)
                shouldBeFree
                    = index == handIndex(configuration.singleTrackedHand);
            else if (contract.trackedHandCount == 2)
                shouldBeFree = true;
            if (routed.freeMotionHands[index] != shouldBeFree)
            {
                result.status = HandPresentationStatus::ContractMismatch;
                return result;
            }

            DisplayedHand& displayed = result.hands[index];
            displayed.source = shouldBeFree
                ? HandPoseSource::TrackedPlayerSpace
                : HandPoseSource::FixedViewmodel;
            displayed.pose
                = shouldBeFree ? routed.hands[index] : fixedViewmodelPoses[index];
            if (!validPose(displayed.pose))
            {
                result.status = HandPresentationStatus::InvalidPose;
                return result;
            }
            if (!shouldBeFree)
                continue;

            TrackedInteractionRay& ray = result.interactionRays[index];
            ray.hand = static_cast<Hand>(index);
            ray.originMetres = displayed.pose.positionMetres;
            ray.confidence = displayed.pose.confidence;
            if (!rayTrackingReady(displayed.pose,
                    settings.minimumRayConfidence))
                continue;
            const float forwardMagnitude
                = magnitude(settings.controllerLocalRayDirection);
            const Vec3 normalizedForward {
                settings.controllerLocalRayDirection.x / forwardMagnitude,
                settings.controllerLocalRayDirection.y / forwardMagnitude,
                settings.controllerLocalRayDirection.z / forwardMagnitude,
            };
            ray.direction = rotate(displayed.pose.orientation,
                normalizedForward);
            ray.available = true;
            ray.routesToWorldActivate = true;
            ray.routesToSpellAim = true;
            ray.routesToFixedUi = true;
        }
        result.fixedUiPanes = contract.fixedUiPanes;
        result.headTracking = contract.headTracking;
        result.status = HandPresentationStatus::Ready;
        return result;
    }
}
