#if !defined(__PSL1GHT__)
#error "The native pre-game runtime is only for PSL1GHT Cell builds"
#endif

#include "Ps3PreGameRuntime.hpp"

#include "Ps3CpuDisplay.hpp"
#include "Ps3MenuPad.hpp"

#include "../input/PreGamePage.hpp"
#include "../input/PreGamePageRenderer.hpp"

#include <cstdio>
#include <cstring>

#include <sys/systime.h>
#include <sysutil/sysutil.h>
#include <unistd.h>

namespace OpenMWPS3::Frontend
{
    namespace
    {
        constexpr std::uint64_t TrackingRetryUs = 2000000ULL;
        constexpr const char* FramePackedHardwareRequestSentinel
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
              "wp1204-frame-packed-hardware-request.enabled";
        constexpr const char* SideBySide1080pRequestSentinel
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
              "wp1205-1080p-side-by-side-request.enabled";
#if defined(OPENMW_PS3_PREGAME_AUTOMATION)
        constexpr const char* SinglePlayerAutomationSentinel
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp894-single-player.enabled";
        constexpr const char* SessionAutomationSelector
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/session-mode.txt";
        constexpr std::uint32_t AutomationFocusSessionFrame = 5;
        constexpr std::uint32_t AutomationSelectTes3mpFrame = 10;
        constexpr std::uint32_t AutomationFocusDisplayFrame = 20;
        constexpr std::uint32_t AutomationFocusGraphicsQualityFrame = 30;
        constexpr std::uint32_t AutomationFocusFilterFrame = 40;
        constexpr std::uint32_t AutomationFocusStartFrame = 60;
        constexpr std::uint32_t AutomationConfirmFrame = 90;
        constexpr std::uint32_t AutomationTimeoutFrame = 240;

        bool readAutomationSessionSelector(bool& singlePlayer)
        {
            std::FILE* const file
                = std::fopen(SessionAutomationSelector, "rb");
            if (file == nullptr)
                return false;
            char value[32] {};
            const bool read = std::fgets(value, sizeof(value), file) != nullptr;
            const bool closed = std::fclose(file) == 0;
            if (!read || !closed)
                return false;
            const std::size_t length = std::strlen(value);
            if (length != 0 && value[length - 1] == '\n')
                value[length - 1] = '\0';
            if (std::strcmp(value, "single-player") == 0)
            {
                singlePlayer = true;
                return true;
            }
            if (std::strcmp(value, "tes3mp") == 0)
            {
                singlePlayer = false;
                return true;
            }
            return false;
        }
#endif

        volatile bool sExitRequested = false;
        Input::PreGameSelection sNativeBootSelection {};
        bool sNativeBootSelectionReady = false;

        void handleSysutilEvent(std::uint64_t status, std::uint64_t, void*)
        {
            if (status == SYSUTIL_EXIT_GAME)
                sExitRequested = true;
        }

        std::uint64_t nowUs()
        {
            return static_cast<std::uint64_t>(sysGetSystemTime());
        }

        bool framePackedHardwareRequested()
        {
            std::FILE* const file
                = std::fopen(FramePackedHardwareRequestSentinel, "rb");
            if (file == nullptr)
                return false;
            return std::fclose(file) == 0;
        }

        bool sideBySide1080pRequested()
        {
            std::FILE* const file
                = std::fopen(SideBySide1080pRequestSentinel, "rb");
            if (file == nullptr)
                return false;
            return std::fclose(file) == 0;
        }
    }

    Ps3NativeDisplaySettings nativeDisplaySettings()
    {
        return {
            sNativeBootSelection.displayProfile,
            sNativeBootSelection.stereoDepthStep,
            sNativeBootSelectionReady,
        };
    }

    Ps3SavedataResult saveNativeDisplaySettings(
        Renderer::DisplayProfile displayProfile,
        std::uint8_t stereoDepthStep)
    {
        Ps3SavedataResult result;
        if (!sNativeBootSelectionReady
            || !Renderer::isValid(displayProfile)
            || !Renderer::isValidStereoDepthStep(stereoDepthStep))
        {
            result.status = Ps3SavedataStatus::NativeFailure;
            result.nativeResult = -1;
            return result;
        }

        Input::PreGameSelection updated = sNativeBootSelection;
        updated.displayProfile = displayProfile;
        updated.stereoDepthStep = stereoDepthStep;
        Ps3PreGameSavedata savedata;
        result = savedata.save(Input::encodePreGameSelection(updated));
        if (result.status == Ps3SavedataStatus::Ready)
            sNativeBootSelection = updated;
        std::printf(
            "OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE schema=1 "
            "display_profile=%u stereo_depth=%u status=%u "
            "native_result=%d bytes=%u restart_required=1\n",
            static_cast<unsigned int>(displayProfile),
            static_cast<unsigned int>(stereoDepthStep),
            static_cast<unsigned int>(result.status),
            static_cast<int>(result.nativeResult),
            static_cast<unsigned int>(result.transferredBytes));
        std::fflush(stdout);
        return result;
    }

    Ps3PreGameRuntimeResult initializeNativeBootProfile()
    {
        using namespace Input;

        Ps3PreGameRuntimeResult result;
        result.save.status = Ps3SavedataStatus::NotFound;

        Ps3CpuDisplay display;
        if (!display.initialize())
        {
            result.status = Ps3PreGameRuntimeStatus::DisplayFailure;
            result.displayNativeResult = display.lastNativeResult();
            result.displayStage = display.lastStage();
            result.videoConfirmationResult
                = display.videoConfirmationResult();
            result.videoConfirmationObservedState
                = display.videoConfirmationObservedState();
            result.videoConfirmationObservedResolution
                = display.videoConfirmationObservedResolution();
            result.videoConfirmationStateAccepted
                = display.videoConfirmationStateAccepted();
            result.videoConfirmationResolutionMatched
                = display.videoConfirmationResolutionMatched();
            result.videoConfirmationAccepted
                = display.videoConfirmationAccepted();
            return result;
        }

        // Claim scanout with the already-cleared back buffer. This mirrors
        // SDOJ's physical-PS3 boot profile while keeping the selector absent;
        // OpenMW's own loading and title frames replace this black handoff.
        static_cast<void>(display.acquireFrame());
        if (!display.present())
        {
            result.status = Ps3PreGameRuntimeStatus::RenderFailure;
            result.displayNativeResult = display.lastNativeResult();
            result.displayStage = display.lastStage();
            result.videoConfirmationResult
                = display.videoConfirmationResult();
            result.videoConfirmationObservedState
                = display.videoConfirmationObservedState();
            result.videoConfirmationObservedResolution
                = display.videoConfirmationObservedResolution();
            result.videoConfirmationStateAccepted
                = display.videoConfirmationStateAccepted();
            result.videoConfirmationResolutionMatched
                = display.videoConfirmationResolutionMatched();
            result.videoConfirmationAccepted
                = display.videoConfirmationAccepted();
            return result;
        }
        result.displayPresented = true;
        result.framesPresented = 1;

        Ps3PreGameSavedata savedata;
        result.load = savedata.load();

        PreGameSelection savedSelection;
        PreGameRecordStatus recordStatus = PreGameRecordStatus::BadMagic;
        if (result.load.status == Ps3SavedataStatus::Ready)
        {
            recordStatus = decodePreGameSelection(
                result.load.record, savedSelection);
        }
        result.loadedValidRecord
            = recordStatus == PreGameRecordStatus::Ready;
        if (!result.loadedValidRecord)
            savedSelection = {};

        // Session choice now belongs to OpenMW's main menu. A stale v3-v5
        // saved selector record must never start networking before that menu.
        savedSelection.sessionMode = SessionMode::SinglePlayer;
        const bool framePackedRequested = framePackedHardwareRequested();
        if (framePackedRequested && !result.loadedValidRecord)
        {
            savedSelection.displayProfile
                = Renderer::DisplayProfile::FramePacked720p30;
            savedSelection.stereoDepthStep
                = Renderer::StereoDepthDefaultStep;
            std::printf(
                "OPENMW_PS3_WP1204_FRAME_PACKED_REQUEST schema=1 "
                "sentinel=1 display_profile=2 stereo_depth=10 "
                "safe_unavailable_fallback=720p_mono\n");
            std::fflush(stdout);
        }
        // Newer rolling test requests take precedence over retained sentinels
        // from an earlier update PKG, which cannot delete installed files.
        if (sideBySide1080pRequested() && !result.loadedValidRecord)
        {
            savedSelection.displayProfile
                = Renderer::DisplayProfile::SideBySide1080p30;
            savedSelection.stereoDepthStep
                = Renderer::StereoDepthDefaultStep;
            std::printf(
                "OPENMW_PS3_WP1205_1080P_SBS_REQUEST schema=1 "
                "sentinel=1 display_profile=4 stereo_depth=10 "
                "surface=1920x1080 eye=960x1080 "
                "supersedes_wp1204=1\n");
            std::fflush(stdout);
        }
        result.selection = savedSelection;
        sNativeBootSelection = savedSelection;
        sNativeBootSelectionReady = true;

        PreGameSelection effectiveSelection = savedSelection;
        const InputProfile savedProfile = effectiveSelection.profile;
        effectiveSelection.profile = InputProfile::DualShock3;
        result.configuration = configurationForSelection(effectiveSelection);
        result.playerSpaceCalibrated = true;

        result.displayNativeResult = display.lastNativeResult();
        result.displayStage = display.lastStage();
        result.videoConfirmationResult = display.videoConfirmationResult();
        result.videoConfirmationObservedState
            = display.videoConfirmationObservedState();
        result.videoConfirmationObservedResolution
            = display.videoConfirmationObservedResolution();
        result.videoConfirmationStateAccepted
            = display.videoConfirmationStateAccepted();
        result.videoConfirmationResolutionMatched
            = display.videoConfirmationResolutionMatched();
        result.videoConfirmationAccepted
            = display.videoConfirmationAccepted();
        result.rsxContext = display.releaseRsxContext();
        if (!result.rsxContext.ready() || !isValid(result.configuration))
        {
            result.status = Ps3PreGameRuntimeStatus::DisplayFailure;
            return result;
        }

        result.status = Ps3PreGameRuntimeStatus::Ready;
        std::printf(
            "OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 "
            "selector_presented=0 initial_black_presented=1 "
            "load_status=%u record_status=%u "
            "record_ready=%u saved_profile=%u effective_profile=%u "
            "session_mode=%u display_profile=%u stereo_depth=%u "
            "presentation_filter=%u graphics_quality=%u\n",
            static_cast<unsigned int>(result.load.status),
            static_cast<unsigned int>(recordStatus),
            result.loadedValidRecord ? 1U : 0U,
            static_cast<unsigned int>(savedProfile),
            static_cast<unsigned int>(result.configuration.profile),
            static_cast<unsigned int>(result.selection.sessionMode),
            static_cast<unsigned int>(result.selection.displayProfile),
            static_cast<unsigned int>(result.selection.stereoDepthStep),
            static_cast<unsigned int>(result.selection.presentationFilter),
            static_cast<unsigned int>(result.selection.graphicsQuality));
        std::fflush(stdout);
        return result;
    }

    Ps3PreGameRuntimeResult runNativePreGame()
    {
        using namespace Input;

        Ps3PreGameRuntimeResult result;
        result.save.status = Ps3SavedataStatus::NotFound;
        sExitRequested = false;

        Ps3CpuDisplay display;
        if (!display.initialize())
        {
            result.status = Ps3PreGameRuntimeStatus::DisplayFailure;
            result.displayNativeResult = display.lastNativeResult();
            result.displayStage = display.lastStage();
            return result;
        }

        Ps3MenuPad pad;
        if (!pad.initialize())
        {
            result.status = Ps3PreGameRuntimeStatus::PadFailure;
            result.padNativeResult = pad.lastNativeResult();
            result.displayNativeResult = display.lastNativeResult();
            result.displayStage = display.lastStage();
            return result;
        }

        result.callbackResult = sysUtilRegisterCallback(
            SYSUTIL_EVENT_SLOT0, handleSysutilEvent, nullptr);
        if (result.callbackResult != 0)
        {
            result.status = Ps3PreGameRuntimeStatus::CallbackFailure;
            result.padNativeResult = pad.lastNativeResult();
            result.displayNativeResult = display.lastNativeResult();
            result.displayStage = display.lastStage();
            return result;
        }
        bool callbackRegistered = true;

        Ps3PreGameSavedata savedata;
        result.load = savedata.load();

        PreGamePage page;
        if (result.load.status == Ps3SavedataStatus::Ready
            || result.load.status == Ps3SavedataStatus::NotFound
            || result.load.status == Ps3SavedataStatus::Corrupt)
        {
            static_cast<void>(page.load(result.load.record));
        }
        else
        {
            page.reset();
            page.setNotice(PreGamePageNotice::SettingNotSaved);
        }
#if defined(OPENMW_PS3_PREGAME_AUTOMATION)
        bool automateSinglePlayer = true;
        const bool explicitSessionSelector
            = readAutomationSessionSelector(automateSinglePlayer);
        const bool legacySinglePlayerSentinel
            = access(SinglePlayerAutomationSentinel, F_OK) == 0;
        if (!explicitSessionSelector)
            automateSinglePlayer = legacySinglePlayerSentinel;
        page.reset();
        std::printf(
            "OPENMW_PS3_PREGAME_AUTOMATION schema=3 target_session=%s "
            "explicit_selector=%u legacy_single_player_sentinel=%u\n",
            automateSinglePlayer ? "single_player" : "tes3mp",
            explicitSessionSelector ? 1U : 0U,
            legacySinglePlayerSentinel ? 1U : 0U);
#endif

        Ps3MoveHardware moveHardware;
        MoveTrackingPipeline tracking(moveHardware);
        RawInputFrame lastTrackingFrame;
        std::uint64_t nextTrackingAttemptUs = 0;
        InputConfiguration trackingConfiguration {};
        bool haveTrackingConfiguration = false;

        const auto restartTracking = [&](const InputConfiguration& configuration,
                                         std::uint64_t timestamp)
        {
            tracking.stop();
            lastTrackingFrame = {};
            trackingConfiguration = configuration;
            haveTrackingConfiguration
                = configuration.profile != InputProfile::DualShock3;
            if (!haveTrackingConfiguration)
            {
                result.trackingStatus = TrackingPipelineStatus::NotStarted;
                return;
            }
            result.trackingStatus = tracking.start(trackingConfiguration);
            nextTrackingAttemptUs = timestamp + TrackingRetryUs;
        };

        restartTracking(configurationForSelection(
            page.menu().selection()), nowUs());

        bool handoffReady = false;
        while (!sExitRequested && !handoffReady)
        {
            static_cast<void>(sysUtilCheckCallback());
            const std::uint64_t timestamp = nowUs();
            Ps3MenuPadFrame padFrame = pad.poll();
#if defined(OPENMW_PS3_PREGAME_AUTOMATION)
            padFrame.dualShock3Connected = true;
            padFrame.input.up = false;
            padFrame.input.down
                = result.framesPresented == AutomationFocusSessionFrame
                || result.framesPresented == AutomationFocusDisplayFrame
                || result.framesPresented
                    == AutomationFocusGraphicsQualityFrame
                || result.framesPresented == AutomationFocusFilterFrame
                || result.framesPresented == AutomationFocusStartFrame;
            // Automated engine/world diagnostics need an unobscured baseline.
            // Presentation filters have their own bounded probe, so retain OFF
            // here. WP-894's startup-only sentinel leaves the reset selection
            // at single-player; its absence preserves the TES3MP default used
            // by WP-891 and earlier diagnostics.
            padFrame.input.right
                = !automateSinglePlayer
                && result.framesPresented == AutomationSelectTes3mpFrame;
            padFrame.input.confirm
                = result.framesPresented == AutomationConfirmFrame;
            if (result.framesPresented >= AutomationTimeoutFrame)
                sExitRequested = true;
#endif
            if (padFrame.exitRequested)
                sExitRequested = true;
            if (sExitRequested)
                break;

            if (haveTrackingConfiguration)
            {
                if (!tracking.started() && timestamp >= nextTrackingAttemptUs)
                {
                    result.trackingStatus
                        = tracking.start(trackingConfiguration);
                    nextTrackingAttemptUs = timestamp + TrackingRetryUs;
                }
                if (tracking.started())
                {
                    RawInputFrame candidate;
                    result.trackingStatus = tracking.pump(candidate);
                    if (result.trackingStatus == TrackingPipelineStatus::Ready)
                        lastTrackingFrame = candidate;
                    else if (result.trackingStatus
                        != TrackingPipelineStatus::NoFrame)
                    {
                        tracking.stop();
                        lastTrackingFrame = {};
                        nextTrackingAttemptUs = timestamp + TrackingRetryUs;
                    }
                }
            }

            RawInputFrame frame = lastTrackingFrame;
            frame.timestampUs = frame.timestampUs == 0
                ? timestamp : frame.timestampUs;
            frame.dualShock3Connected = padFrame.dualShock3Connected;
            const PreGamePageUpdate update
                = page.update(padFrame.input, frame);
            if (update.menuResult.restartTrackingPipeline)
            {
                restartTracking(configurationForSelection(
                    update.state.menu.selection), timestamp);
            }

            if (update.menuResult.launchGameplay)
            {
                const InputConfiguration launchConfiguration
                    = update.menuResult.launchConfiguration;
                PlayerSpaceCalibration calibration;
                bool referenceReady
                    = launchConfiguration.profile == InputProfile::DualShock3;
                if (!referenceReady)
                {
                    const Hand referenceHand
                        = launchConfiguration.profile
                            == InputProfile::MoveNavigation
                        ? launchConfiguration.singleTrackedHand
                        : launchConfiguration.dominantHand;
                    referenceReady = calibrationFromReferencePose(
                        lastTrackingFrame.moves[0].pose,
                        TrackingPolicy {}.shoulderAnchors[
                            handIndex(referenceHand)], calibration);
                }
                result.playerSpaceCalibration = calibration;
                result.playerSpaceCalibrated = referenceReady;
                if (referenceReady)
                    result.save = savedata.save(page.selectionRecord());
                handoffReady = referenceReady
                    && result.save.status == Ps3SavedataStatus::Ready
                    && result.save.transferredBytes
                        == PreGameSelectionRecordSize
                    && isValid(launchConfiguration);
                result.savedExactRecord = handoffReady;
                if (handoffReady)
                    result.configuration = launchConfiguration;
                else
                    static_cast<void>(page.abortUnpublishedCommit());
                page.setNotice(handoffReady
                        ? PreGamePageNotice::GameplayHandoffReady
                        : referenceReady
                        ? PreGamePageNotice::SettingNotSaved
                        : PreGamePageNotice::PlayerReferenceRequired);
                std::printf(
                    "OPENMW_PS3_PREGAME handoff profile=%u session=%u saved=%u "
                    "reference=%u native=%d bytes=%u\n",
                    static_cast<unsigned int>(
                        launchConfiguration.profile),
                    static_cast<unsigned int>(
                        page.menu().selection().sessionMode),
                    handoffReady ? 1U : 0U,
                    referenceReady ? 1U : 0U,
                    static_cast<int>(result.save.nativeResult),
                    static_cast<unsigned int>(
                        result.save.transferredBytes));
            }

            const PreGamePixelSurface surface = display.acquireFrame();
            const PreGameRenderResult render
                = renderPreGamePage(page.inspect(frame), surface);
            if (!render.rendered || !display.present())
            {
                result.status = Ps3PreGameRuntimeStatus::RenderFailure;
                break;
            }
            result.lastRenderHash = render.fnv1a64;
            result.displayPresented = true;
            result.legacySelectorPresented = true;
            ++result.framesPresented;
            if (result.framesPresented == 1
                || result.framesPresented % 600 == 0)
            {
                std::printf(
                    "OPENMW_PS3_PREGAME_FRAME frame=%u profile=%u "
                    "readiness=%u hash=%016llx\n",
                    static_cast<unsigned int>(result.framesPresented),
                    static_cast<unsigned int>(
                        page.menu().selection().profile),
                    static_cast<unsigned int>(
                        page.inspect(frame).menu.readiness),
                    static_cast<unsigned long long>(
                        result.lastRenderHash));
            }
            static_cast<void>(sysUsleep(1000));
        }

        result.selection = page.menu().selection();
        result.moveDiagnostics = moveHardware.diagnostics();
        result.displayNativeResult = display.lastNativeResult();
        result.displayStage = display.lastStage();
        result.padNativeResult = pad.lastNativeResult();
        if (handoffReady && result.displayPresented)
            result.status = Ps3PreGameRuntimeStatus::Ready;
        else if (result.status != Ps3PreGameRuntimeStatus::RenderFailure)
            result.status = Ps3PreGameRuntimeStatus::Cancelled;

        tracking.stop();
        if (callbackRegistered)
            static_cast<void>(sysUtilUnregisterCallback(SYSUTIL_EVENT_SLOT0));
        pad.shutdown();
        if (result.status == Ps3PreGameRuntimeStatus::Ready)
        {
            result.rsxContext = display.releaseRsxContext();
            if (!result.rsxContext.ready())
                result.status = Ps3PreGameRuntimeStatus::DisplayFailure;
        }
        else
            display.shutdown();
        return result;
    }
}
