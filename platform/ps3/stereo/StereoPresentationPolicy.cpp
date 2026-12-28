#include "StereoPresentationPolicy.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::Stereo
{
    namespace
    {
        bool finite(float value)
        {
            return std::isfinite(value);
        }
    }

    bool isValid(const ComfortLimits& limits)
    {
        return finite(limits.minimumDepthScale)
            && finite(limits.defaultDepthScale)
            && finite(limits.maximumDepthScale)
            && finite(limits.maximumParallaxNdc)
            && limits.minimumDepthScale >= 0.0F
            && limits.minimumDepthScale <= limits.defaultDepthScale
            && limits.defaultDepthScale <= limits.maximumDepthScale
            && limits.maximumParallaxNdc > 0.0F;
    }

    bool isValid(const StereoViewParameters& parameters)
    {
        return finite(parameters.eyeSeparationMetres)
            && finite(parameters.convergenceMetres)
            && finite(parameters.nearPlaneMetres)
            && parameters.eyeSeparationMetres >= 0.0F
            && parameters.convergenceMetres > parameters.nearPlaneMetres
            && parameters.nearPlaneMetres > 0.0F;
    }

    bool makeStereoPairProjection(const StereoViewParameters& parameters,
        const ComfortLimits& limits, float requestedDepthScale,
        StereoPairProjection& result)
    {
        result = {};
        if (!isValid(parameters) || !isValid(limits) || !finite(requestedDepthScale))
            return false;

        result.requestedDepthScale = requestedDepthScale;
        result.appliedDepthScale = std::clamp(requestedDepthScale,
            limits.minimumDepthScale, limits.maximumDepthScale);
        result.depthScaleClamped = result.appliedDepthScale != requestedDepthScale;

        float halfSeparation
            = parameters.eyeSeparationMetres * result.appliedDepthScale * 0.5F;
        const float requestedParallax = (2.0F * halfSeparation)
            / parameters.convergenceMetres;
        if (requestedParallax > limits.maximumParallaxNdc)
        {
            halfSeparation = limits.maximumParallaxNdc
                * parameters.convergenceMetres * 0.5F;
            result.parallaxClamped = true;
        }

        for (std::size_t index = 0; index < result.eyes.size(); ++index)
        {
            const Eye eye = index == 0 ? Eye::Left : Eye::Right;
            const float sign = eye == Eye::Left ? -1.0F : 1.0F;
            EyeProjection& projection = result.eyes[index];
            projection.eye = eye;
            projection.cameraOffsetMetres = sign * halfSeparation;
            projection.viewTranslationMetres = -projection.cameraOffsetMetres;
            projection.frustumShiftAtNearMetres
                = -projection.cameraOffsetMetres * parameters.nearPlaneMetres
                / parameters.convergenceMetres;
            projection.parallaxAtConvergenceNdc
                = sign * halfSeparation / parameters.convergenceMetres;
        }
        return true;
    }
}
