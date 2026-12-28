#include "StereoPresentationPolicy.hpp"

#include <cmath>
#include <limits>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    bool close(float left, float right)
    {
        return std::fabs(left - right) < 0.000001F;
    }
}

int main()
{
    using namespace OpenMWPS3::Stereo;

    constexpr FramePackedLayout layout = framePacked720Layout();
    static_assert(isValid(layout));
    static_assert(layout.surfaceWidth == 1280);
    static_assert(layout.surfaceHeight == 1470);
    static_assert(layout.blankingY == 720);
    static_assert(layout.blankingHeight == 30);
    static_assert(layout.eyes[0].eye == Eye::Left);
    static_assert(layout.eyes[0].y == 0 && layout.eyes[0].height == 720);
    static_assert(layout.eyes[1].eye == Eye::Right);
    static_assert(layout.eyes[1].y == 750 && layout.eyes[1].height == 720);

    // These are deliberately probe-local engineering limits. ADR-0004 keeps
    // release comfort bounds pending a physical display validation.
    const ComfortLimits limits { 0.0F, 1.0F, 2.0F, 0.03F };
    const StereoViewParameters view { 0.064F, 3.0F, 0.05F };
    CHECK(isValid(limits));
    CHECK(isValid(view));

    StereoPairProjection zero;
    CHECK(makeStereoPairProjection(view, limits, 0.0F, zero));
    CHECK(zero.eyes[0].eye == Eye::Left && zero.eyes[1].eye == Eye::Right);
    CHECK(close(zero.eyes[0].cameraOffsetMetres, 0.0F));
    CHECK(close(zero.eyes[1].cameraOffsetMetres, 0.0F));
    CHECK(close(zero.eyes[0].frustumShiftAtNearMetres,
        zero.eyes[1].frustumShiftAtNearMetres));

    StereoPairProjection normal;
    CHECK(makeStereoPairProjection(view, limits, limits.defaultDepthScale, normal));
    CHECK(close(normal.eyes[0].cameraOffsetMetres, -0.032F));
    CHECK(close(normal.eyes[1].cameraOffsetMetres, 0.032F));
    CHECK(close(normal.eyes[0].viewTranslationMetres,
        -normal.eyes[0].cameraOffsetMetres));
    CHECK(close(normal.eyes[0].frustumShiftAtNearMetres,
        -normal.eyes[1].frustumShiftAtNearMetres));
    CHECK(!normal.depthScaleClamped && !normal.parallaxClamped);

    StereoPairProjection rangeClamped;
    CHECK(makeStereoPairProjection(view, limits, 9.0F, rangeClamped));
    CHECK(close(rangeClamped.appliedDepthScale, limits.maximumDepthScale));
    CHECK(rangeClamped.depthScaleClamped);

    const ComfortLimits tightParallax { 0.0F, 1.0F, 2.0F, 0.005F };
    StereoPairProjection parallaxClamped;
    CHECK(makeStereoPairProjection(view, tightParallax, 1.0F, parallaxClamped));
    CHECK(parallaxClamped.parallaxClamped);
    CHECK(close(parallaxClamped.eyes[1].parallaxAtConvergenceNdc, 0.0025F));

    StereoPairProjection invalid;
    CHECK(!makeStereoPairProjection(view, limits,
        std::numeric_limits<float>::quiet_NaN(), invalid));
    CHECK(!isValid(ComfortLimits { 1.0F, 0.5F, 2.0F, 0.03F }));
    CHECK(!isValid(StereoViewParameters { 0.064F, 0.01F, 0.05F }));

    return 0;
}
