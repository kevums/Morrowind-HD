#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_GAMEPLAY_CONFIGURATION_BINDING_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_GAMEPLAY_CONFIGURATION_BINDING_HPP

#include "TrackingSpace.hpp"
#include "../renderer/DisplayProfilePolicy.hpp"
#include "../renderer/PresentationFilterPolicy.hpp"

#include <cstdint>

namespace OpenMWPS3::Input
{
    struct GameplayPresentationConfiguration
    {
        Renderer::PresentationFilterMode filter
            = Renderer::PresentationFilterMode::Off;
        Renderer::DisplayProfile displayProfile
            = Renderer::DisplayProfile::Hd720p60;
        std::uint8_t stereoDepthStep
            = Renderer::StereoDepthDefaultStep;
    };

    inline constexpr bool isValid(
        const GameplayPresentationConfiguration& configuration)
    {
        return Renderer::isValid(configuration.filter)
            && Renderer::isValid(configuration.displayProfile)
            && Renderer::isValidStereoDepthStep(
                configuration.stereoDepthStep);
    }

    struct GameplayConfigurationBinding
    {
        InputConfiguration configuration {};
        PlayerSpaceCalibration playerSpaceCalibration {};
        GameplayPresentationConfiguration presentation {};
        std::uint32_t generation = 0;
        bool ready = false;
    };

    inline GameplayConfigurationBinding& gameplayConfigurationStorage()
    {
        static GameplayConfigurationBinding binding;
        return binding;
    }

    inline GameplayConfigurationBinding gameplayConfigurationBinding()
    {
        return gameplayConfigurationStorage();
    }

    // A successful pre-game transaction publishes exactly once for the active
    // OpenMW process. Gameplay consumers receive value snapshots and cannot
    // mutate the selected profile behind one another.
    inline bool publishGameplayConfiguration(
        const InputConfiguration& configuration,
        const PlayerSpaceCalibration& playerSpaceCalibration = {},
        const GameplayPresentationConfiguration& presentation = {})
    {
        GameplayConfigurationBinding& binding
            = gameplayConfigurationStorage();
        const bool calibrationReady
            = configuration.profile == InputProfile::DualShock3
            || isValid(playerSpaceCalibration);
        if (binding.ready || !isValid(configuration) || !calibrationReady
            || !isValid(presentation))
            return false;
        binding.configuration = configuration;
        binding.playerSpaceCalibration = playerSpaceCalibration;
        binding.presentation = presentation;
        binding.ready = true;
        if (++binding.generation == 0)
            ++binding.generation;
        return true;
    }

    inline void clearGameplayConfiguration()
    {
        GameplayConfigurationBinding& binding
            = gameplayConfigurationStorage();
        if (!binding.ready)
            return;
        binding.configuration = {};
        binding.playerSpaceCalibration = {};
        binding.presentation = {};
        binding.ready = false;
        if (++binding.generation == 0)
            ++binding.generation;
    }
}

#endif
