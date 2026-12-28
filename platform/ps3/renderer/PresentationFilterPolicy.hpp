#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_PRESENTATION_FILTER_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_PRESENTATION_FILTER_POLICY_HPP

#include "DisplayProfilePolicy.hpp"

#include <array>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class PresentationFilterMode : std::uint8_t
    {
        Off = 0,
        Scanlines,
        Crt,
    };

    constexpr bool isValid(PresentationFilterMode mode)
    {
        return mode <= PresentationFilterMode::Crt;
    }

    constexpr PresentationFilterMode adjacentPresentationFilter(
        PresentationFilterMode mode, bool next)
    {
        constexpr std::uint8_t Count = 3;
        if (!isValid(mode))
            return PresentationFilterMode::Off;
        const std::uint8_t current = static_cast<std::uint8_t>(mode);
        const std::uint8_t offset = next ? 1U : Count - 1U;
        return static_cast<PresentationFilterMode>((current + offset) % Count);
    }

    constexpr const char* presentationFilterName(PresentationFilterMode mode)
    {
        switch (mode)
        {
            case PresentationFilterMode::Off: return "OFF";
            case PresentationFilterMode::Scanlines: return "SCANLINES";
            case PresentationFilterMode::Crt: return "CRT";
        }
        return "INVALID";
    }

    struct PresentationFilterRegion
    {
        std::uint16_t x = 0;
        std::uint16_t y = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
    };

    struct PresentationFilterPlan
    {
        PresentationFilterMode mode = PresentationFilterMode::Off;
        std::array<PresentationFilterRegion, 2> regions {};
        std::uint8_t passCount = 0;
        std::uint8_t drawCount = 0;
        std::uint8_t intermediateCopyCount = 0;
        float maximumAttenuation = 0.0F;
        DisplayProfile displayProfile = DisplayProfile::Hd720p60;
        StereoPresentationMode stereoMode = StereoPresentationMode::Mono;
        bool framePacked = false;
        bool samplesPresentedImage = false;
        bool preservesFixedUi = true;
    };

    // Produces the final-surface overlay plan. Disabled mode is deliberately an
    // empty plan: it submits no draw and requires no intermediate scene copy.
    // Simultaneous stereo modes emit one scissored pass per eye. Sequential
    // mode emits one full-surface pass for the currently presented eye.
    bool makePresentationFilterPlan(PresentationFilterMode mode,
        std::uint16_t surfaceWidth, std::uint16_t surfaceHeight,
        DisplayProfile displayProfile, PresentationFilterPlan& result);
}

#endif
