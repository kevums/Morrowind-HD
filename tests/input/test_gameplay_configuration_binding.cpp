#include "GameplayConfigurationBinding.hpp"

#include <iostream>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

int main()
{
    using namespace OpenMWPS3::Input;

    GameplayConfigurationBinding binding = gameplayConfigurationBinding();
    CHECK(!binding.ready);
    CHECK(binding.generation == 0);

    InputConfiguration invalid;
    invalid.profile = static_cast<InputProfile>(0xffU);
    CHECK(!publishGameplayConfiguration(invalid));
    CHECK(gameplayConfigurationBinding().generation == 0);

    const InputConfiguration dualShock
        = defaultConfiguration(InputProfile::DualShock3);
    GameplayPresentationConfiguration presentation;
    presentation.filter = OpenMWPS3::Renderer::PresentationFilterMode::Crt;
    presentation.displayProfile
        = OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30;
    presentation.stereoDepthStep = 13;
    CHECK(publishGameplayConfiguration(dualShock, {}, presentation));
    binding = gameplayConfigurationBinding();
    CHECK(binding.ready);
    CHECK(binding.generation == 1);
    CHECK(binding.configuration.profile == InputProfile::DualShock3);
    CHECK(binding.configuration.bindings.digitalCount
        == dualShock.bindings.digitalCount);
    CHECK(binding.presentation.filter
        == OpenMWPS3::Renderer::PresentationFilterMode::Crt);
    CHECK(binding.presentation.displayProfile
        == OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30);
    CHECK(binding.presentation.stereoDepthStep == 13);
    CHECK(!publishGameplayConfiguration(dualShock));
    CHECK(gameplayConfigurationBinding().generation == 1);

    clearGameplayConfiguration();
    binding = gameplayConfigurationBinding();
    CHECK(!binding.ready);
    CHECK(binding.generation == 2);

    InputConfiguration move
        = defaultConfiguration(InputProfile::MoveNavigation);
    move.singleTrackedHand = Hand::Left;
    move.lookMode = LookMode::Smooth;
    CHECK(!publishGameplayConfiguration(move));
    CHECK(gameplayConfigurationBinding().generation == 2);
    PlayerSpaceCalibration calibration;
    calibration.calibrated = true;
    calibration.cameraOriginMetres = { 0.1F, 0.2F, 0.3F };
    GameplayPresentationConfiguration invalidPresentation;
    invalidPresentation.stereoDepthStep = 21;
    CHECK(!publishGameplayConfiguration(
        move, calibration, invalidPresentation));
    CHECK(gameplayConfigurationBinding().generation == 2);
    CHECK(publishGameplayConfiguration(move, calibration));
    binding = gameplayConfigurationBinding();
    CHECK(binding.ready);
    CHECK(binding.generation == 3);
    CHECK(binding.configuration.profile == InputProfile::MoveNavigation);
    CHECK(binding.configuration.singleTrackedHand == Hand::Left);
    CHECK(binding.configuration.lookMode == LookMode::Smooth);
    CHECK(binding.playerSpaceCalibration.calibrated);
    CHECK(binding.playerSpaceCalibration.cameraOriginMetres.y == 0.2F);

    clearGameplayConfiguration();
    CHECK(!gameplayConfigurationBinding().ready);
    std::cout << "gameplay configuration binding tests passed\n";
    return 0;
}
