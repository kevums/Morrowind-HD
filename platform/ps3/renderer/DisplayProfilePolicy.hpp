#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_DISPLAY_PROFILE_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_DISPLAY_PROFILE_POLICY_HPP

#include <array>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class DisplayProfile : std::uint8_t
    {
        Hd720p60 = 0,
        FullHd1080p30,
        FramePacked720p30,
        FrameSequential720p30,
        SideBySide1080p30,
    };

    enum class StereoPresentationMode : std::uint8_t
    {
        Mono = 0,
        FramePacked,
        FrameSequential,
        SideBySide,
    };

    struct DisplayProfilePlan
    {
        DisplayProfile profile = DisplayProfile::Hd720p60;
        std::uint16_t surfaceWidth = 0;
        std::uint16_t surfaceHeight = 0;
        std::uint16_t viewWidth = 0;
        std::uint16_t viewHeight = 0;
        std::uint8_t viewCount = 0;
        std::uint8_t targetFramesPerSecond = 0;
        bool framePacked = false;
        bool stereoDepthEnabled = false;
        StereoPresentationMode stereoMode = StereoPresentationMode::Mono;
        std::uint8_t targetPresentationsPerSecond = 0;
    };

    inline constexpr std::uint8_t StereoDepthMinimumStep = 0;
    inline constexpr std::uint8_t StereoDepthDefaultStep = 10;
    inline constexpr std::uint8_t StereoDepthMaximumStep = 20;
    inline constexpr float StereoDepthStepScale = 0.1F;

    constexpr bool isValid(DisplayProfile profile)
    {
        return profile <= DisplayProfile::SideBySide1080p30;
    }

    constexpr bool isStereo(DisplayProfile profile)
    {
        return isValid(profile)
            && profile >= DisplayProfile::FramePacked720p30;
    }

    constexpr bool isFramePacked(DisplayProfile profile)
    {
        return profile == DisplayProfile::FramePacked720p30;
    }

    constexpr bool isFrameSequential(DisplayProfile profile)
    {
        return profile == DisplayProfile::FrameSequential720p30;
    }

    constexpr bool isSideBySide(DisplayProfile profile)
    {
        return profile == DisplayProfile::SideBySide1080p30;
    }

    constexpr DisplayProfile adjacentDisplayProfile(
        DisplayProfile profile, bool next)
    {
        constexpr std::uint8_t Count = 5;
        if (!isValid(profile))
            return DisplayProfile::Hd720p60;
        const std::uint8_t current = static_cast<std::uint8_t>(profile);
        const std::uint8_t offset = next ? 1U : Count - 1U;
        return static_cast<DisplayProfile>((current + offset) % Count);
    }

    constexpr const char* displayProfileName(DisplayProfile profile)
    {
        switch (profile)
        {
            case DisplayProfile::Hd720p60: return "720P / 60";
            case DisplayProfile::FullHd1080p30: return "1080P / 30";
            case DisplayProfile::FramePacked720p30: return "720P 3D FP / 30";
            case DisplayProfile::FrameSequential720p30: return "720P 3D FS / 30";
            case DisplayProfile::SideBySide1080p30: return "1080P 3D SBS / 30";
        }
        return "INVALID";
    }

    constexpr DisplayProfilePlan displayProfilePlan(DisplayProfile profile)
    {
        switch (profile)
        {
            case DisplayProfile::Hd720p60:
                return { profile, 1280, 720, 1280, 720, 1, 60, false, false,
                    StereoPresentationMode::Mono, 60 };
            case DisplayProfile::FullHd1080p30:
                return { profile, 1920, 1080, 1920, 1080, 1, 30, false, false,
                    StereoPresentationMode::Mono, 30 };
            case DisplayProfile::FramePacked720p30:
                return { profile, 1280, 1470, 1280, 720, 2, 30, true, true,
                    StereoPresentationMode::FramePacked, 30 };
            case DisplayProfile::FrameSequential720p30:
                return { profile, 1280, 720, 1280, 720, 2, 30, false, true,
                    StereoPresentationMode::FrameSequential, 60 };
            case DisplayProfile::SideBySide1080p30:
                return { profile, 1920, 1080, 960, 1080, 2, 30, false, true,
                    StereoPresentationMode::SideBySide, 30 };
        }
        return {};
    }

    constexpr bool isValid(const DisplayProfilePlan& plan)
    {
        if (!isValid(plan.profile)
            || plan.surfaceWidth == 0 || plan.surfaceHeight == 0
            || plan.viewWidth == 0 || plan.viewHeight == 0)
            return false;
        const bool stereo = isStereo(plan.profile);
        if (plan.viewCount != (stereo ? 2U : 1U)
            || plan.targetFramesPerSecond == 0
            || plan.targetPresentationsPerSecond == 0
            || plan.stereoDepthEnabled != stereo
            || plan.framePacked != isFramePacked(plan.profile))
            return false;
        switch (plan.stereoMode)
        {
            case StereoPresentationMode::Mono:
                return !stereo && plan.viewWidth == plan.surfaceWidth
                    && plan.viewHeight == plan.surfaceHeight
                    && plan.targetPresentationsPerSecond
                        == plan.targetFramesPerSecond;
            case StereoPresentationMode::FramePacked:
                return isFramePacked(plan.profile)
                    && plan.surfaceWidth == 1280 && plan.surfaceHeight == 1470
                    && plan.viewWidth == 1280 && plan.viewHeight == 720
                    && plan.targetPresentationsPerSecond
                        == plan.targetFramesPerSecond;
            case StereoPresentationMode::FrameSequential:
                return isFrameSequential(plan.profile)
                    && plan.surfaceWidth == plan.viewWidth
                    && plan.surfaceHeight == plan.viewHeight
                    && plan.targetPresentationsPerSecond
                        == plan.targetFramesPerSecond * 2U;
            case StereoPresentationMode::SideBySide:
                return isSideBySide(plan.profile)
                    && plan.viewWidth * 2U == plan.surfaceWidth
                    && plan.viewHeight == plan.surfaceHeight
                    && plan.targetPresentationsPerSecond
                        == plan.targetFramesPerSecond;
        }
        return false;
    }

    constexpr bool isValidStereoDepthStep(std::uint8_t step)
    {
        return step >= StereoDepthMinimumStep
            && step <= StereoDepthMaximumStep;
    }

    constexpr std::uint8_t adjacentStereoDepthStep(
        std::uint8_t step, bool increase)
    {
        if (!isValidStereoDepthStep(step))
            return StereoDepthDefaultStep;
        if (increase)
            return step == StereoDepthMaximumStep ? step : step + 1U;
        return step == StereoDepthMinimumStep ? step : step - 1U;
    }

    constexpr float stereoDepthScale(std::uint8_t step)
    {
        return isValidStereoDepthStep(step)
            ? static_cast<float>(step) * StereoDepthStepScale : -1.0F;
    }

    inline constexpr std::array<const char*, 21> StereoDepthScaleNames {
        "0.0X", "0.1X", "0.2X", "0.3X", "0.4X", "0.5X", "0.6X",
        "0.7X", "0.8X", "0.9X", "1.0X", "1.1X", "1.2X", "1.3X",
        "1.4X", "1.5X", "1.6X", "1.7X", "1.8X", "1.9X", "2.0X",
    };

    constexpr const char* stereoDepthScaleName(std::uint8_t step)
    {
        return isValidStereoDepthStep(step)
            ? StereoDepthScaleNames[step] : "INVALID";
    }
}

#endif
