#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_STEREO_LAYOUT_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_STEREO_LAYOUT_POLICY_HPP

#include "DisplayProfilePolicy.hpp"

#include <array>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class StereoEye : std::uint8_t
    {
        Left = 0,
        Right,
    };

    struct StereoEyePresentation
    {
        StereoEye eye = StereoEye::Left;
        std::uint16_t x = 0;
        std::uint16_t y = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        std::uint8_t presentationIndex = 0;
    };

    struct StereoLayoutPlan
    {
        DisplayProfile profile = DisplayProfile::Hd720p60;
        StereoPresentationMode mode = StereoPresentationMode::Mono;
        std::uint16_t surfaceWidth = 0;
        std::uint16_t surfaceHeight = 0;
        std::uint16_t logicalWidth = 0;
        std::uint16_t logicalHeight = 0;
        std::uint16_t blankingY = 0;
        std::uint16_t blankingHeight = 0;
        std::uint8_t presentationsPerPair = 0;
        std::array<StereoEyePresentation, 2> eyes {};
    };

    constexpr StereoLayoutPlan stereoLayoutPlan(DisplayProfile profile)
    {
        switch (profile)
        {
            case DisplayProfile::FramePacked720p30:
                return {
                    profile,
                    StereoPresentationMode::FramePacked,
                    1280,
                    1470,
                    1280,
                    720,
                    720,
                    30,
                    1,
                    { StereoEyePresentation {
                          StereoEye::Left, 0, 0, 1280, 720, 0 },
                        StereoEyePresentation {
                            StereoEye::Right, 0, 750, 1280, 720, 0 } },
                };
            case DisplayProfile::FrameSequential720p30:
                return {
                    profile,
                    StereoPresentationMode::FrameSequential,
                    1280,
                    720,
                    1280,
                    720,
                    0,
                    0,
                    2,
                    { StereoEyePresentation {
                          StereoEye::Left, 0, 0, 1280, 720, 0 },
                        StereoEyePresentation {
                            StereoEye::Right, 0, 0, 1280, 720, 1 } },
                };
            case DisplayProfile::SideBySide1080p30:
                return {
                    profile,
                    StereoPresentationMode::SideBySide,
                    1920,
                    1080,
                    1920,
                    1080,
                    0,
                    0,
                    1,
                    { StereoEyePresentation {
                          StereoEye::Left, 0, 0, 960, 1080, 0 },
                        StereoEyePresentation {
                            StereoEye::Right, 960, 0, 960, 1080, 0 } },
                };
            case DisplayProfile::Hd720p60:
            case DisplayProfile::FullHd1080p30:
                return {};
        }
        return {};
    }

    constexpr bool isValid(const StereoLayoutPlan& layout)
    {
        if (!isStereo(layout.profile)
            || layout.mode == StereoPresentationMode::Mono
            || layout.surfaceWidth == 0 || layout.surfaceHeight == 0
            || layout.logicalWidth == 0 || layout.logicalHeight == 0
            || layout.presentationsPerPair == 0
            || layout.eyes[0].eye != StereoEye::Left
            || layout.eyes[1].eye != StereoEye::Right)
            return false;
        const DisplayProfilePlan display = displayProfilePlan(layout.profile);
        if (!isValid(display) || display.stereoMode != layout.mode
            || display.surfaceWidth != layout.surfaceWidth
            || display.surfaceHeight != layout.surfaceHeight
            || layout.logicalWidth
                != (layout.mode == StereoPresentationMode::FramePacked
                        ? display.viewWidth : display.surfaceWidth)
            || layout.logicalHeight
                != (layout.mode == StereoPresentationMode::FramePacked
                        ? display.viewHeight : display.surfaceHeight))
            return false;
        for (const StereoEyePresentation& eye : layout.eyes)
        {
            if (eye.width == 0 || eye.height == 0
                || eye.x > layout.surfaceWidth || eye.y > layout.surfaceHeight
                || eye.width > layout.surfaceWidth - eye.x
                || eye.height > layout.surfaceHeight - eye.y
                || eye.presentationIndex >= layout.presentationsPerPair)
                return false;
        }
        switch (layout.mode)
        {
            case StereoPresentationMode::FramePacked:
                return layout.presentationsPerPair == 1
                    && layout.blankingY == 720
                    && layout.blankingHeight == 30
                    && layout.eyes[0].x == 0 && layout.eyes[0].y == 0
                    && layout.eyes[0].width == 1280
                    && layout.eyes[0].height == 720
                    && layout.eyes[1].x == 0 && layout.eyes[1].y == 750
                    && layout.eyes[1].width == 1280
                    && layout.eyes[1].height == 720;
            case StereoPresentationMode::FrameSequential:
                return layout.presentationsPerPair == 2
                    && layout.blankingHeight == 0
                    && layout.eyes[0].x == 0 && layout.eyes[0].y == 0
                    && layout.eyes[0].width == 1280
                    && layout.eyes[0].height == 720
                    && layout.eyes[0].presentationIndex == 0
                    && layout.eyes[1].x == 0 && layout.eyes[1].y == 0
                    && layout.eyes[1].width == 1280
                    && layout.eyes[1].height == 720
                    && layout.eyes[1].presentationIndex == 1;
            case StereoPresentationMode::SideBySide:
                return layout.presentationsPerPair == 1
                    && layout.blankingHeight == 0
                    && layout.eyes[0].x == 0 && layout.eyes[0].y == 0
                    && layout.eyes[0].width == 960
                    && layout.eyes[0].height == 1080
                    && layout.eyes[1].x == 960 && layout.eyes[1].y == 0
                    && layout.eyes[1].width == 960
                    && layout.eyes[1].height == 1080;
            case StereoPresentationMode::Mono:
                return false;
        }
        return false;
    }
}

#endif
