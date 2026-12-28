#include "TrackingSpace.hpp"

#include <algorithm>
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

        float normSquared(const Quaternion& value)
        {
            return value.x * value.x + value.y * value.y + value.z * value.z
                + value.w * value.w;
        }

        Quaternion normalized(const Quaternion& value)
        {
            const float inverseNorm = 1.0F / std::sqrt(normSquared(value));
            return { value.x * inverseNorm, value.y * inverseNorm,
                value.z * inverseNorm, value.w * inverseNorm };
        }

        Quaternion inverseUnit(const Quaternion& value)
        {
            const Quaternion unit = normalized(value);
            return { -unit.x, -unit.y, -unit.z, unit.w };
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

        Vec3 cross(const Vec3& left, const Vec3& right)
        {
            return { left.y * right.z - left.z * right.y,
                left.z * right.x - left.x * right.z,
                left.x * right.y - left.y * right.x };
        }

        Vec3 rotate(const Quaternion& rotation, const Vec3& value)
        {
            const Vec3 imaginary { rotation.x, rotation.y, rotation.z };
            const Vec3 first = cross(imaginary, value);
            const Vec3 twice { first.x * 2.0F, first.y * 2.0F,
                first.z * 2.0F };
            const Vec3 second = cross(imaginary, twice);
            return { value.x + rotation.w * twice.x + second.x,
                value.y + rotation.w * twice.y + second.y,
                value.z + rotation.w * twice.z + second.z };
        }

        bool validPose(const HandPose& pose)
        {
            return finite(pose.positionMetres) && finite(pose.orientation)
                && normSquared(pose.orientation) > 0.000001F
                && finite(pose.linearVelocityMetresPerSecond)
                && finite(pose.angularVelocityRadiansPerSecond)
                && finite(pose.confidence) && pose.confidence >= 0.0F
                && pose.confidence <= 1.0F
                && pose.trackingStatus >= TrackingStatus::Unavailable
                && pose.trackingStatus <= TrackingStatus::Lost;
        }
    }

    bool isValid(const PlayerSpaceCalibration& calibration)
    {
        return calibration.calibrated && finite(calibration.cameraOriginMetres)
            && finite(calibration.cameraToPlayerRotation)
            && normSquared(calibration.cameraToPlayerRotation) > 0.000001F;
    }

    bool calibrationFromReferencePose(const HandPose& cameraPose,
        const Vec3& playerSpaceReferenceMetres,
        PlayerSpaceCalibration& calibration)
    {
        calibration = {};
        if (!validPose(cameraPose) || !finite(playerSpaceReferenceMetres)
            || cameraPose.confidence <= 0.0F
            || (cameraPose.trackingStatus != TrackingStatus::OpticalTracked
                && cameraPose.trackingStatus
                    != TrackingStatus::OpticalPredicted))
            return false;

        const Quaternion cameraToPlayer
            = inverseUnit(cameraPose.orientation);
        const Quaternion playerToCamera = inverseUnit(cameraToPlayer);
        const Vec3 referenceInCamera
            = rotate(playerToCamera, playerSpaceReferenceMetres);
        calibration.calibrated = true;
        calibration.cameraOriginMetres = {
            cameraPose.positionMetres.x - referenceInCamera.x,
            cameraPose.positionMetres.y - referenceInCamera.y,
            cameraPose.positionMetres.z - referenceInCamera.z,
        };
        calibration.cameraToPlayerRotation = cameraToPlayer;
        if (!isValid(calibration))
        {
            calibration = {};
            return false;
        }
        return true;
    }

    TrackingTransformStatus transformPoseToPlayerSpace(const HandPose& input,
        const PlayerSpaceCalibration& calibration, HandPose& output)
    {
        output = {};
        if (!calibration.calibrated)
            return TrackingTransformStatus::CalibrationRequired;
        if (!isValid(calibration))
            return TrackingTransformStatus::InvalidCalibration;
        if (!validPose(input))
            return TrackingTransformStatus::InvalidInput;

        const Quaternion rotation
            = normalized(calibration.cameraToPlayerRotation);
        const Vec3 relative {
            input.positionMetres.x - calibration.cameraOriginMetres.x,
            input.positionMetres.y - calibration.cameraOriginMetres.y,
            input.positionMetres.z - calibration.cameraOriginMetres.z,
        };
        output = input;
        output.positionMetres = rotate(rotation, relative);
        output.orientation
            = normalized(multiply(rotation, normalized(input.orientation)));
        output.linearVelocityMetresPerSecond
            = rotate(rotation, input.linearVelocityMetresPerSecond);
        output.angularVelocityRadiansPerSecond
            = rotate(rotation, input.angularVelocityRadiansPerSecond);
        return TrackingTransformStatus::Ready;
    }

    TrackingTransformStatus transformFrameToPlayerSpace(
        const RawInputFrame& input, const InputConfiguration& configuration,
        const PlayerSpaceCalibration& calibration, RawInputFrame& output)
    {
        output = {};
        if (!isValid(configuration) || !isValid(input))
            return TrackingTransformStatus::InvalidInput;
        if (configuration.profile == InputProfile::DualShock3)
        {
            output = input;
            return TrackingTransformStatus::Ready;
        }
        if (!calibration.calibrated)
            return TrackingTransformStatus::CalibrationRequired;
        if (!isValid(calibration))
            return TrackingTransformStatus::InvalidCalibration;

        output = input;
        const std::size_t count
            = configuration.profile == InputProfile::DualMove ? 2U : 1U;
        for (std::size_t index = 0; index < count; ++index)
        {
            if (!input.moves[index].connected)
                continue;
            const TrackingTransformStatus status = transformPoseToPlayerSpace(
                input.moves[index].pose, calibration, output.moves[index].pose);
            if (status != TrackingTransformStatus::Ready)
            {
                output = {};
                return status;
            }
        }
        return TrackingTransformStatus::Ready;
    }

    bool populateMoveAimAxes(RawInputFrame& playerSpaceFrame,
        const InputConfiguration& configuration, float halfRangeRadians)
    {
        if (!isValid(configuration) || !isValid(playerSpaceFrame)
            || !finite(halfRangeRadians) || halfRangeRadians <= 0.0F)
            return false;
        if (configuration.profile == InputProfile::DualShock3)
            return true;

        const std::size_t count
            = configuration.profile == InputProfile::DualMove ? 2U : 1U;
        constexpr std::array<AxisSource, 2> Horizontal {
            AxisSource::MovePrimaryAimX, AxisSource::MoveSecondaryAimX
        };
        constexpr std::array<AxisSource, 2> Vertical {
            AxisSource::MovePrimaryAimY, AxisSource::MoveSecondaryAimY
        };
        for (std::size_t index = 0; index < count; ++index)
        {
            const MoveSample& move = playerSpaceFrame.moves[index];
            if (!move.connected)
                continue;
            const Quaternion orientation = normalized(move.pose.orientation);
            const Vec3 direction
                = rotate(orientation, { 0.0F, 0.0F, -1.0F });
            const float yaw = std::atan2(-direction.x, -direction.z);
            const float pitch = std::asin(std::clamp(direction.y, -1.0F, 1.0F));
            playerSpaceFrame.axes[static_cast<std::size_t>(Horizontal[index])]
                = std::clamp(yaw / halfRangeRadians, -1.0F, 1.0F);
            playerSpaceFrame.axes[static_cast<std::size_t>(Vertical[index])]
                = std::clamp(pitch / halfRangeRadians, -1.0F, 1.0F);
        }
        return isValid(playerSpaceFrame);
    }
}
