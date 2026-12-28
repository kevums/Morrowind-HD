#ifndef OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_PRE_GAME_RUNTIME_HPP
#define OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_PRE_GAME_RUNTIME_HPP

#include "Ps3PreGameSavedata.hpp"

#include "../input/MoveTracking.hpp"
#include "../input/PreGameInput.hpp"
#include "../input/Ps3MoveHardware.hpp"
#include "../input/TrackingSpace.hpp"
#include "../rsx/RsxContext.hpp"

#include <cstdint>

namespace OpenMWPS3::Frontend
{
    enum class Ps3PreGameRuntimeStatus : std::uint8_t
    {
        Ready = 0,
        Cancelled,
        DisplayFailure,
        PadFailure,
        CallbackFailure,
        RenderFailure,
    };

    struct Ps3PreGameRuntimeResult
    {
        Ps3PreGameRuntimeStatus status
            = Ps3PreGameRuntimeStatus::DisplayFailure;
        Input::PreGameSelection selection {};
        Input::InputConfiguration configuration {};
        Input::PlayerSpaceCalibration playerSpaceCalibration {};
        Ps3SavedataResult load {};
        Ps3SavedataResult save {};
        Input::TrackingPipelineStatus trackingStatus
            = Input::TrackingPipelineStatus::NotStarted;
        Input::Ps3MoveDiagnostics moveDiagnostics {};
        Rsx::RsxContextHandle rsxContext {};
        std::uint32_t framesPresented = 0;
        std::uint64_t lastRenderHash = 0;
        std::int32_t callbackResult = 0;
        std::int32_t displayNativeResult = 0;
        std::int32_t videoConfirmationResult = -1;
        std::int32_t padNativeResult = 0;
        const char* displayStage = "not_started";
        std::uint8_t videoConfirmationObservedState = 0;
        std::uint8_t videoConfirmationObservedResolution = 0;
        bool videoConfirmationStateAccepted = false;
        bool videoConfirmationResolutionMatched = false;
        bool videoConfirmationAccepted = false;
        bool displayPresented = false;
        bool savedExactRecord = false;
        bool playerSpaceCalibrated = false;
        bool loadedValidRecord = false;
        bool legacySelectorPresented = false;
    };

    struct Ps3NativeDisplaySettings
    {
        Renderer::DisplayProfile displayProfile
            = Renderer::DisplayProfile::Hd720p60;
        std::uint8_t stereoDepthStep
            = Renderer::StereoDepthDefaultStep;
        bool ready = false;
    };

    // Exposes the presentation selected during headless boot to OpenMW's
    // authoritative Options window. Changes are persisted for the next boot;
    // changing scanout or stereo render targets while a game is live is
    // deliberately unsupported.
    Ps3NativeDisplaySettings nativeDisplaySettings();
    Ps3SavedataResult saveNativeDisplaySettings(
        Renderer::DisplayProfile displayProfile,
        std::uint8_t stereoDepthStep);

    // Loads the persisted PS3 preferences and allocates the process-wide RSX
    // context without displaying the legacy blue selector. The OpenMW loading
    // and main-menu path becomes the first interactive UI. Until the in-game
    // Options page performs Move calibration, native-menu boot deliberately
    // publishes a safe DualShock 3 gameplay profile while retaining the saved
    // presentation and graphics preferences.
    Ps3PreGameRuntimeResult initializeNativeBootProfile();

    // Owns the pre-game display, pad, savedata and Move-preview resources.
    // A Ready result transfers its single process RSX context to the OpenMW
    // renderer; all other resources are released before return.
    Ps3PreGameRuntimeResult runNativePreGame();
}

#endif
