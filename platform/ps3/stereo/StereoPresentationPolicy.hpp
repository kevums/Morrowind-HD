#ifndef OPENMW_PS3_PLATFORM_PS3_STEREO_PRESENTATION_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_STEREO_PRESENTATION_POLICY_HPP

#include <array>
#include <cstdint>

namespace OpenMWPS3::Stereo
{
    enum class Eye : std::uint8_t
    {
        Left = 0,
        Right = 1,
    };

    struct EyeRegion
    {
        Eye eye = Eye::Left;
        std::uint16_t x = 0;
        std::uint16_t y = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
    };

    struct FramePackedLayout
    {
        std::uint16_t surfaceWidth = 0;
        std::uint16_t surfaceHeight = 0;
        std::uint16_t blankingY = 0;
        std::uint16_t blankingHeight = 0;
        std::array<EyeRegion, 2> eyes {};
    };

    // HDMI 1.4 720p frame packing is a 1280x1470 scanout: two 1280x720
    // active pictures separated by 30 non-picture rows.
    constexpr FramePackedLayout framePacked720Layout()
    {
        return FramePackedLayout {
            1280,
            1470,
            720,
            30,
            { EyeRegion { Eye::Left, 0, 0, 1280, 720 },
                EyeRegion { Eye::Right, 0, 750, 1280, 720 } },
        };
    }

    constexpr bool isValid(const FramePackedLayout& layout)
    {
        return layout.surfaceWidth != 0 && layout.surfaceHeight != 0
            && layout.blankingHeight != 0
            && layout.blankingY + layout.blankingHeight <= layout.surfaceHeight
            && layout.eyes[0].eye == Eye::Left && layout.eyes[1].eye == Eye::Right
            && layout.eyes[0].x == 0 && layout.eyes[1].x == 0
            && layout.eyes[0].width == layout.surfaceWidth
            && layout.eyes[1].width == layout.surfaceWidth
            && layout.eyes[0].y == 0
            && layout.eyes[0].height == layout.blankingY
            && layout.eyes[1].y == layout.blankingY + layout.blankingHeight
            && layout.eyes[1].height + layout.eyes[1].y == layout.surfaceHeight;
    }

    struct ComfortLimits
    {
        float minimumDepthScale = 0.0F;
        float defaultDepthScale = 0.0F;
        float maximumDepthScale = 0.0F;
        float maximumParallaxNdc = 0.0F;
    };

    struct StereoViewParameters
    {
        float eyeSeparationMetres = 0.0F;
        float convergenceMetres = 0.0F;
        float nearPlaneMetres = 0.0F;
    };

    struct EyeProjection
    {
        Eye eye = Eye::Left;
        float cameraOffsetMetres = 0.0F;
        float viewTranslationMetres = 0.0F;
        float frustumShiftAtNearMetres = 0.0F;
        float parallaxAtConvergenceNdc = 0.0F;
    };

    struct StereoPairProjection
    {
        float requestedDepthScale = 0.0F;
        float appliedDepthScale = 0.0F;
        bool depthScaleClamped = false;
        bool parallaxClamped = false;
        std::array<EyeProjection, 2> eyes {};
    };

    bool isValid(const ComfortLimits& limits);
    bool isValid(const StereoViewParameters& parameters);

    // Computes an off-axis stereo pair without changing simulation or camera
    // orientation. Pass identity is always left then right, including at zero
    // depth where the two projections deliberately become identical.
    bool makeStereoPairProjection(const StereoViewParameters& parameters,
        const ComfortLimits& limits, float requestedDepthScale,
        StereoPairProjection& result);
}

#endif
