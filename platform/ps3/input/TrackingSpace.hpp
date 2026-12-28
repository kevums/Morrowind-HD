#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_TRACKING_SPACE_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_TRACKING_SPACE_HPP

#include "InputContracts.hpp"

namespace OpenMWPS3::Input
{
    struct PlayerSpaceCalibration
    {
        bool calibrated = false;
        Vec3 cameraOriginMetres {};
        Quaternion cameraToPlayerRotation {};
    };

    enum class TrackingTransformStatus : std::uint8_t
    {
        Ready = 0,
        CalibrationRequired,
        InvalidCalibration,
        InvalidInput,
    };

    bool isValid(const PlayerSpaceCalibration& calibration);

    // At pre-game confirmation the player holds the primary Move at the
    // configured shoulder anchor and points it straight ahead. This captures
    // the camera-to-player transform without head tracking or a second source
    // of profile state.
    bool calibrationFromReferencePose(const HandPose& cameraPose,
        const Vec3& playerSpaceReferenceMetres,
        PlayerSpaceCalibration& calibration);

    TrackingTransformStatus transformPoseToPlayerSpace(const HandPose& input,
        const PlayerSpaceCalibration& calibration, HandPose& output);

    TrackingTransformStatus transformFrameToPlayerSpace(
        const RawInputFrame& input, const InputConfiguration& configuration,
        const PlayerSpaceCalibration& calibration, RawInputFrame& output);

    // Converts the transformed controller pointing direction into the bounded
    // look axes consumed by InputRouter. The reference pose maps to zero.
    bool populateMoveAimAxes(RawInputFrame& playerSpaceFrame,
        const InputConfiguration& configuration,
        float halfRangeRadians = 0.7853981633974483F);
}

#endif
