#include "OpenMwHandPresentationTransform.hpp"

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

        Quaternion normalized(const Quaternion& value)
        {
            const float norm = std::sqrt(value.x * value.x
                + value.y * value.y + value.z * value.z
                + value.w * value.w);
            return { value.x / norm, value.y / norm, value.z / norm,
                value.w / norm };
        }

        Quaternion multiply(const Quaternion& left, const Quaternion& right)
        {
            return {
                left.w * right.x + left.x * right.w
                    + left.y * right.z - left.z * right.y,
                left.w * right.y - left.x * right.z
                    + left.y * right.w + left.z * right.x,
                left.w * right.z + left.x * right.y
                    - left.y * right.x + left.z * right.w,
                left.w * right.w - left.x * right.x
                    - left.y * right.y - left.z * right.z,
            };
        }
    }

    bool openMwHandTarget(const DisplayedHand& displayed, Hand hand,
        OpenMwHandTarget& output, float unitsPerMetre)
    {
        output = {};
        const HandPose& pose = displayed.pose;
        const float orientationNorm = pose.orientation.x * pose.orientation.x
            + pose.orientation.y * pose.orientation.y
            + pose.orientation.z * pose.orientation.z
            + pose.orientation.w * pose.orientation.w;
        if (displayed.source != HandPoseSource::TrackedPlayerSpace
            || !displayed.visible || hand > Hand::Right
            || !finite(unitsPerMetre) || unitsPerMetre <= 0.0F
            || !finite(pose.positionMetres) || !finite(pose.orientation)
            || orientationNorm <= 0.000001F
            || !finite(pose.confidence) || pose.confidence <= 0.0F
            || (pose.trackingStatus != TrackingStatus::OpticalTracked
                && pose.trackingStatus
                    != TrackingStatus::OpticalPredicted))
            return false;

        output.positionUnits = {
            pose.positionMetres.x * unitsPerMetre,
            -pose.positionMetres.z * unitsPerMetre,
            pose.positionMetres.y * unitsPerMetre,
        };
        const Quaternion playerToOpenMw = normalized({
            pose.orientation.x,
            -pose.orientation.z,
            pose.orientation.y,
            pose.orientation.w,
        });
        constexpr float SqrtHalf = 0.7071067811865475F;
        const Quaternion meshAlignment
            = hand == Hand::Left
            ? multiply({ 1.0F, 0.0F, 0.0F, 0.0F },
                { 0.0F, 0.0F, SqrtHalf, SqrtHalf })
            : Quaternion { 0.0F, 0.0F, SqrtHalf, SqrtHalf };
        output.orientation
            = normalized(multiply(meshAlignment, playerToOpenMw));
        output.modelAnchorOffsetUnits.x
            = hand == Hand::Left ? -15.0F : 15.0F;
        output.tracked = finite(output.positionUnits)
            && finite(output.orientation);
        return output.tracked;
    }
}
