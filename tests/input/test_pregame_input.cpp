#include "PreGameInput.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>

namespace
{
    int gFailures = 0;

#define CHECK(condition)                                                        \
    do                                                                          \
    {                                                                           \
        if (!(condition))                                                       \
        {                                                                       \
            std::cerr << __FILE__ << ':' << __LINE__                            \
                      << ": check failed: " #condition << '\n';                 \
            ++gFailures;                                                        \
        }                                                                       \
    } while (false)

    using namespace OpenMWPS3::Input;

    RawInputFrame padFrame()
    {
        RawInputFrame frame;
        frame.timestampUs = 1;
        frame.dualShock3Connected = true;
        return frame;
    }

    RawInputFrame moveNavigationFrame()
    {
        RawInputFrame frame;
        frame.timestampUs = 1;
        frame.playStationEyeConnected = true;
        frame.moves[0].connected = true;
        frame.moves[0].calibrated = true;
        frame.navigationConnected = true;
        frame.navigationTransport = NavTransport::PadPeripheral;
        return frame;
    }

    RawInputFrame dualMoveFrame()
    {
        RawInputFrame frame;
        frame.timestampUs = 1;
        frame.playStationEyeConnected = true;
        frame.moves[0].connected = true;
        frame.moves[0].calibrated = true;
        frame.moves[1].connected = true;
        frame.moves[1].calibrated = true;
        return frame;
    }

    std::uint32_t crc32(const PreGameSelectionRecord& record,
        std::size_t count)
    {
        std::uint32_t crc = 0xffffffffU;
        for (std::size_t index = 0; index < count; ++index)
        {
            crc ^= record[index];
            for (unsigned int bit = 0; bit < 8; ++bit)
            {
                const std::uint32_t mask
                    = 0U - static_cast<std::uint32_t>(crc & 1U);
                crc = (crc >> 1U) ^ (0xedb88320U & mask);
            }
        }
        return ~crc;
    }

    void rewriteCrc(PreGameSelectionRecord& record)
    {
        const std::uint32_t crc = crc32(record, 12);
        for (std::size_t byte = 0; byte < 4; ++byte)
        {
            record[12 + byte] = static_cast<std::uint8_t>(
                (crc >> static_cast<unsigned int>(byte * 8)) & 0xffU);
        }
    }

    void testGamepadFirstDefaultAndCommitLock()
    {
        PreGameInputMenu menu;
        RawInputFrame frame;
        PreGameMenuView view = menu.inspect(frame);
        CHECK(view.selection.profile == InputProfile::DualShock3);
        CHECK(view.selection.presentationFilter
            == OpenMWPS3::Renderer::PresentationFilterMode::Off);
        CHECK(view.selection.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::Hd720p60);
        CHECK(view.selection.stereoDepthStep
            == OpenMWPS3::Renderer::StereoDepthDefaultStep);
        CHECK(view.selection.sessionMode == SessionMode::SinglePlayer);
        CHECK(view.selection.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Balanced);
        CHECK(!view.requiresTes3mpSession);
        CHECK(view.contract.requiresDualShock3);
        CHECK(view.contract.fixedUiPanes);
        CHECK(!view.contract.headTracking);
        CHECK(!view.showTrackedHand);
        CHECK(!view.showDominantHand);
        CHECK(!view.showLookMode);
        CHECK(!view.showStereoDepth);
        CHECK(!view.requiresMoveTrackingPump);
        CHECK(view.readiness == RouteStatus::DualShock3Required);
        CHECK(!view.canStart);

        PreGameCommandResult result
            = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.status == PreGameCommandStatus::StartBlocked);
        CHECK(!result.launchGameplay);
        CHECK(menu.phase() == PreGamePhase::Editing);

        frame = padFrame();
        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.status == PreGameCommandStatus::Committed);
        CHECK(result.launchGameplay);
        CHECK(result.launchConfiguration.profile
            == InputProfile::DualShock3);
        CHECK(result.launchConfiguration.bindings.digitalCount != 0);
        CHECK(menu.phase() == PreGamePhase::Committed);
        CHECK(!result.view.canStart);

        result = menu.apply(PreGameCommand::NextProfile, frame);
        CHECK(result.status == PreGameCommandStatus::Locked);
        CHECK(menu.selection().profile == InputProfile::DualShock3);
        menu.reset();
        CHECK(menu.phase() == PreGamePhase::Editing);
        CHECK(menu.selection().profile == InputProfile::DualShock3);
    }

    void testSessionModeOrderAndCommit()
    {
        PreGameInputMenu menu;
        const RawInputFrame frame = padFrame();
        CHECK(menu.selection().sessionMode == SessionMode::SinglePlayer);
        CHECK(!menu.inspect(frame).requiresTes3mpSession);

        PreGameCommandResult result
            = menu.apply(PreGameCommand::PreviousSessionMode, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(!result.restartTrackingPipeline);
        CHECK(menu.selection().sessionMode == SessionMode::Tes3mp);
        CHECK(result.view.requiresTes3mpSession);

        result = menu.apply(PreGameCommand::NextSessionMode, frame);
        CHECK(menu.selection().sessionMode == SessionMode::SinglePlayer);
        result = menu.apply(PreGameCommand::NextSessionMode, frame);
        CHECK(menu.selection().sessionMode == SessionMode::Tes3mp);
        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.launchGameplay);
        CHECK(result.view.selection.sessionMode == SessionMode::Tes3mp);

        result = menu.apply(PreGameCommand::NextSessionMode, frame);
        CHECK(result.status == PreGameCommandStatus::Locked);
        CHECK(menu.selection().sessionMode == SessionMode::Tes3mp);
    }

    void testProfileOrderAndHiddenFields()
    {
        PreGameInputMenu menu;
        RawInputFrame frame;
        PreGameCommandResult result
            = menu.apply(PreGameCommand::ToggleTrackedHand, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);
        CHECK(!result.restartTrackingPipeline);
        result = menu.apply(PreGameCommand::ToggleDominantHand, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);
        result = menu.apply(PreGameCommand::NextLookMode, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);

        result = menu.apply(PreGameCommand::NextProfile, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(result.restartTrackingPipeline);
        CHECK(menu.selection().profile == InputProfile::MoveNavigation);
        result = menu.apply(PreGameCommand::NextProfile, frame);
        CHECK(menu.selection().profile == InputProfile::DualMove);
        result = menu.apply(PreGameCommand::NextProfile, frame);
        CHECK(menu.selection().profile == InputProfile::DualShock3);
        result = menu.apply(PreGameCommand::PreviousProfile, frame);
        CHECK(menu.selection().profile == InputProfile::DualMove);
    }

    void testMoveNavigationReadinessAndOptions()
    {
        PreGameInputMenu menu;
        RawInputFrame frame;
        static_cast<void>(menu.apply(PreGameCommand::NextProfile, frame));
        PreGameMenuView view = menu.inspect(frame);
        CHECK(view.selection.profile == InputProfile::MoveNavigation);
        CHECK(view.showTrackedHand);
        CHECK(!view.showDominantHand);
        CHECK(view.showLookMode);
        CHECK(view.requiresMoveTrackingPump);
        CHECK(view.contract.trackedHandCount == 1);
        CHECK(view.contract.requiresNavigationController);
        CHECK(view.contract.requiresPlayStationEye);
        CHECK(view.readiness == RouteStatus::PlayStationEyeRequired);

        frame.playStationEyeConnected = true;
        CHECK(menu.inspect(frame).readiness == RouteStatus::PrimaryMoveRequired);
        frame.moves[0].connected = true;
        view = menu.inspect(frame);
        CHECK(view.readiness == RouteStatus::PrimaryMoveCalibrationRequired);
        CHECK(view.calibrationRequired[0]);
        CHECK(!view.calibrationRequired[1]);
        frame.moves[0].calibrated = true;
        CHECK(menu.inspect(frame).readiness
            == RouteStatus::NavigationControllerRequired);
        frame.navigationConnected = true;
        frame.navigationTransport = NavTransport::PadPeripheral;
        CHECK(menu.inspect(frame).canStart);

        PreGameCommandResult result
            = menu.apply(PreGameCommand::ToggleTrackedHand, frame);
        CHECK(result.restartTrackingPipeline);
        CHECK(menu.selection().singleTrackedHand == Hand::Left);
        result = menu.apply(PreGameCommand::ToggleDominantHand, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);
        CHECK(menu.selection().dominantHand == Hand::Right);
        result = menu.apply(PreGameCommand::NextLookMode, frame);
        CHECK(menu.selection().lookMode == LookMode::Snap);
        CHECK(!result.restartTrackingPipeline);
        result = menu.apply(PreGameCommand::PreviousLookMode, frame);
        CHECK(menu.selection().lookMode == LookMode::Clutch);

        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.launchGameplay);
        CHECK(result.launchConfiguration.profile
            == InputProfile::MoveNavigation);
        CHECK(result.launchConfiguration.singleTrackedHand == Hand::Left);
        CHECK(result.launchConfiguration.bindings.axisCount == 4);
    }

    void testDualMoveReadinessAndDominantHand()
    {
        PreGameInputMenu menu;
        RawInputFrame frame;
        static_cast<void>(menu.apply(PreGameCommand::PreviousProfile, frame));
        PreGameMenuView view = menu.inspect(frame);
        CHECK(view.selection.profile == InputProfile::DualMove);
        CHECK(!view.showTrackedHand);
        CHECK(view.showDominantHand);
        CHECK(view.contract.trackedHandCount == 2);
        CHECK(view.contract.locomotion
            == LocomotionMode::ContinuousArcDashOnly);
        CHECK(!view.contract.permitsInstantTeleport);
        CHECK(!view.contract.permitsTeleportBlackout);

        frame.playStationEyeConnected = true;
        CHECK(menu.inspect(frame).readiness == RouteStatus::PrimaryMoveRequired);
        frame.moves[0].connected = true;
        CHECK(menu.inspect(frame).readiness == RouteStatus::SecondaryMoveRequired);
        frame.moves[1].connected = true;
        view = menu.inspect(frame);
        CHECK(view.readiness == RouteStatus::PrimaryMoveCalibrationRequired);
        CHECK(view.calibrationRequired[0]);
        CHECK(view.calibrationRequired[1]);
        frame.moves[0].calibrated = true;
        CHECK(menu.inspect(frame).readiness
            == RouteStatus::SecondaryMoveCalibrationRequired);
        frame.moves[1].calibrated = true;
        CHECK(menu.inspect(frame).canStart);

        PreGameCommandResult result
            = menu.apply(PreGameCommand::ToggleDominantHand, frame);
        CHECK(result.restartTrackingPipeline);
        CHECK(menu.selection().dominantHand == Hand::Left);
        result = menu.apply(PreGameCommand::ToggleTrackedHand, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);
        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.launchGameplay);
        CHECK(result.launchConfiguration.dominantHand == Hand::Left);
        CHECK(result.launchConfiguration.bindings.axisCount == 2);
        for (std::size_t index = 0;
             index < result.launchConfiguration.bindings.axisCount; ++index)
        {
            CHECK(result.launchConfiguration.bindings.axes[index].target
                != AxisTarget::LocomotionX);
            CHECK(result.launchConfiguration.bindings.axes[index].target
                != AxisTarget::LocomotionY);
        }
    }

    void testInvalidFramesFailClosed()
    {
        PreGameInputMenu menu;
        RawInputFrame frame = padFrame();
        frame.navigationConnected = true;
        frame.navigationTransport = NavTransport::None;
        CHECK(menu.inspect(frame).readiness == RouteStatus::InvalidFrame);
        const PreGameCommandResult result
            = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.status == PreGameCommandStatus::StartBlocked);
        CHECK(!result.launchGameplay);

        PreGameSelection invalid;
        invalid.profile = static_cast<InputProfile>(0xffU);
        CHECK(!isValid(invalid));
        CHECK(!isValid(configurationForSelection(invalid)));
        const PreGameSelectionRecord invalidRecord
            = encodePreGameSelection(invalid);
        PreGameSelection decoded;
        CHECK(decodePreGameSelection(invalidRecord, decoded)
            == PreGameRecordStatus::BadMagic);

        invalid = {};
        invalid.presentationFilter
            = static_cast<OpenMWPS3::Renderer::PresentationFilterMode>(0xffU);
        CHECK(!isValid(invalid));
        invalid = {};
        invalid.displayProfile
            = static_cast<OpenMWPS3::Renderer::DisplayProfile>(0xffU);
        CHECK(!isValid(invalid));
        invalid = {};
        invalid.stereoDepthStep = 21;
        CHECK(!isValid(invalid));
        invalid = {};
        invalid.sessionMode = static_cast<SessionMode>(0xffU);
        CHECK(!isValid(invalid));
        invalid = {};
        invalid.graphicsQuality
            = static_cast<OpenMWPS3::Renderer::GraphicsQualityPreset>(0xffU);
        CHECK(!isValid(invalid));
    }

    void testGraphicsQualityOrderAndCommit()
    {
        using OpenMWPS3::Renderer::GraphicsQualityPreset;
        PreGameInputMenu menu;
        const RawInputFrame frame = padFrame();
        CHECK(menu.selection().graphicsQuality
            == GraphicsQualityPreset::Balanced);
        PreGameCommandResult result = menu.apply(
            PreGameCommand::NextGraphicsQuality, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(!result.restartTrackingPipeline);
        CHECK(menu.selection().graphicsQuality
            == GraphicsQualityPreset::Quality);
        static_cast<void>(menu.apply(
            PreGameCommand::NextGraphicsQuality, frame));
        CHECK(menu.selection().graphicsQuality
            == GraphicsQualityPreset::Performance);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousGraphicsQuality, frame));
        CHECK(menu.selection().graphicsQuality
            == GraphicsQualityPreset::Quality);
        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.launchGameplay);
        CHECK(result.view.selection.graphicsQuality
            == GraphicsQualityPreset::Quality);
    }

    void testPresentationFilterOrderAndCommit()
    {
        using OpenMWPS3::Renderer::PresentationFilterMode;
        PreGameInputMenu menu;
        const RawInputFrame frame = padFrame();
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Off);
        PreGameCommandResult result = menu.apply(
            PreGameCommand::NextPresentationFilter, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(!result.restartTrackingPipeline);
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Scanlines);
        static_cast<void>(menu.apply(
            PreGameCommand::NextPresentationFilter, frame));
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Crt);
        static_cast<void>(menu.apply(
            PreGameCommand::NextPresentationFilter, frame));
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Off);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousPresentationFilter, frame));
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Crt);
        result = menu.apply(PreGameCommand::Confirm, frame);
        CHECK(result.launchGameplay);
        CHECK(menu.selection().presentationFilter
            == PresentationFilterMode::Crt);
    }

    void testDisplayProfileAndStereoDepthOrder()
    {
        using OpenMWPS3::Renderer::DisplayProfile;
        PreGameInputMenu menu;
        const RawInputFrame frame = padFrame();
        CHECK(menu.selection().displayProfile == DisplayProfile::Hd720p60);
        CHECK(!menu.inspect(frame).showStereoDepth);
        PreGameCommandResult result
            = menu.apply(PreGameCommand::DecreaseStereoDepth, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);

        result = menu.apply(PreGameCommand::NextDisplayProfile, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(!result.restartTrackingPipeline);
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FullHd1080p30);
        CHECK(!result.view.showStereoDepth);
        result = menu.apply(PreGameCommand::NextDisplayProfile, frame);
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FramePacked720p30);
        CHECK(result.view.showStereoDepth);

        result = menu.apply(PreGameCommand::NextDisplayProfile, frame);
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FrameSequential720p30);
        CHECK(result.view.showStereoDepth);

        result = menu.apply(PreGameCommand::NextDisplayProfile, frame);
        CHECK(menu.selection().displayProfile
            == DisplayProfile::SideBySide1080p30);
        CHECK(result.view.showStereoDepth);

        result = menu.apply(PreGameCommand::IncreaseStereoDepth, frame);
        CHECK(result.status == PreGameCommandStatus::Applied);
        CHECK(menu.selection().stereoDepthStep == 11);
        for (unsigned int index = 0; index < 9; ++index)
            static_cast<void>(menu.apply(
                PreGameCommand::IncreaseStereoDepth, frame));
        CHECK(menu.selection().stereoDepthStep
            == OpenMWPS3::Renderer::StereoDepthMaximumStep);
        result = menu.apply(PreGameCommand::IncreaseStereoDepth, frame);
        CHECK(result.status == PreGameCommandStatus::Ignored);

        static_cast<void>(menu.apply(
            PreGameCommand::PreviousDisplayProfile, frame));
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FrameSequential720p30);
        CHECK(menu.inspect(frame).showStereoDepth);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousDisplayProfile, frame));
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FramePacked720p30);
        CHECK(menu.inspect(frame).showStereoDepth);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousDisplayProfile, frame));
        CHECK(menu.selection().displayProfile
            == DisplayProfile::FullHd1080p30);
        CHECK(!menu.inspect(frame).showStereoDepth);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousDisplayProfile, frame));
        CHECK(menu.selection().displayProfile == DisplayProfile::Hd720p60);
        static_cast<void>(menu.apply(
            PreGameCommand::PreviousDisplayProfile, frame));
        CHECK(menu.selection().displayProfile
            == DisplayProfile::SideBySide1080p30);
        CHECK(menu.selection().stereoDepthStep
            == OpenMWPS3::Renderer::StereoDepthMaximumStep);
    }

    void testPersistentRecordAndSafeFallback()
    {
        const std::array<InputProfile, 3> profiles {
            InputProfile::DualShock3,
            InputProfile::MoveNavigation,
            InputProfile::DualMove,
        };
        for (const InputProfile profile : profiles)
        {
            const PreGameSelection source {
                profile, Hand::Left, Hand::Left, LookMode::Smooth,
                OpenMWPS3::Renderer::PresentationFilterMode::Crt,
                OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30,
                15,
                SessionMode::Tes3mp
            };
            const PreGameSelectionRecord record
                = encodePreGameSelection(source);
            CHECK(record[0] == 'O' && record[1] == 'M'
                && record[2] == 'P' && record[3] == 'I');
            CHECK(record[4] == 5 && record[5] == 0);
            CHECK(record[6] == PreGameSelectionRecordSize && record[7] == 0);
            CHECK(record[8] == (static_cast<std::uint8_t>(profile) | 0x08U));
            CHECK(record[9] == 0x1eU);
            CHECK(record[10] == 0x02U);
            CHECK(record[11] == 0x62U);
            PreGameSelection decoded;
            CHECK(decodePreGameSelection(record, decoded)
                == PreGameRecordStatus::Ready);
            CHECK(decoded.profile == source.profile);
            CHECK(decoded.dominantHand == source.dominantHand);
            CHECK(decoded.singleTrackedHand == source.singleTrackedHand);
            CHECK(decoded.lookMode == source.lookMode);
            CHECK(decoded.presentationFilter == source.presentationFilter);
            CHECK(decoded.displayProfile == source.displayProfile);
            CHECK(decoded.stereoDepthStep == source.stereoDepthStep);
            CHECK(decoded.sessionMode == source.sessionMode);
            CHECK(decoded.graphicsQuality == source.graphicsQuality);

            PreGameInputMenu menu;
            CHECK(menu.load(record) == PreGameRecordStatus::Ready);
            CHECK(menu.selection().profile == source.profile);
            CHECK(menu.selection().sessionMode == SessionMode::Tes3mp);
            CHECK(menu.phase() == PreGamePhase::Editing);
        }

        const PreGameSelection source {
            InputProfile::DualMove, Hand::Left, Hand::Right, LookMode::Snap
        };
        const PreGameSelectionRecord good = encodePreGameSelection(source);
        PreGameSelection decoded;

        PreGameSelectionRecord badMagic = good;
        badMagic[0] = 0;
        CHECK(decodePreGameSelection(badMagic, decoded)
            == PreGameRecordStatus::BadMagic);
        PreGameSelectionRecord badVersion = good;
        badVersion[4] = 6;
        CHECK(decodePreGameSelection(badVersion, decoded)
            == PreGameRecordStatus::UnsupportedVersion);
        PreGameSelectionRecord badSize = good;
        badSize[6] = 15;
        CHECK(decodePreGameSelection(badSize, decoded)
            == PreGameRecordStatus::WrongSize);
        PreGameSelectionRecord corrupt = good;
        corrupt[9] ^= 1U;
        CHECK(decodePreGameSelection(corrupt, decoded)
            == PreGameRecordStatus::Corrupt);
        PreGameSelectionRecord invalidSelection = good;
        invalidSelection[8] = 0xffU;
        rewriteCrc(invalidSelection);
        CHECK(decodePreGameSelection(invalidSelection, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord invalidFilter = good;
        invalidFilter[11] = 0x31U;
        rewriteCrc(invalidFilter);
        CHECK(decodePreGameSelection(invalidFilter, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord invalidGraphicsQuality = good;
        invalidGraphicsQuality[11] = static_cast<std::uint8_t>(
            (invalidGraphicsQuality[11] & ~0xc0U) | 0xc0U);
        rewriteCrc(invalidGraphicsQuality);
        CHECK(decodePreGameSelection(invalidGraphicsQuality, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord invalidDisplay = good;
        invalidDisplay[8] = static_cast<std::uint8_t>(
            (invalidDisplay[8] & ~0x1cU) | 0x14U);
        rewriteCrc(invalidDisplay);
        CHECK(decodePreGameSelection(invalidDisplay, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord invalidDepth = good;
        invalidDepth[9] = static_cast<std::uint8_t>(
            (invalidDepth[9] & 0x01U) | 0x3eU);
        rewriteCrc(invalidDepth);
        CHECK(decodePreGameSelection(invalidDepth, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord reservedDepthBits = good;
        reservedDepthBits[9] |= 0x80U;
        rewriteCrc(reservedDepthBits);
        CHECK(decodePreGameSelection(reservedDepthBits, decoded)
            == PreGameRecordStatus::InvalidSelection);
        PreGameSelectionRecord reservedSessionBits = good;
        reservedSessionBits[10] |= 0x04U;
        rewriteCrc(reservedSessionBits);
        CHECK(decodePreGameSelection(reservedSessionBits, decoded)
            == PreGameRecordStatus::InvalidSelection);

        // WP-635's v2 record remains readable and defaults to single-player.
        PreGameSelectionRecord displayLegacy = good;
        displayLegacy[4] = 2;
        displayLegacy[10] &= 0x01U;
        displayLegacy[11] &= 0x3fU;
        rewriteCrc(displayLegacy);
        CHECK(decodePreGameSelection(displayLegacy, decoded)
            == PreGameRecordStatus::Ready);
        CHECK(decoded.sessionMode == SessionMode::SinglePlayer);
        CHECK(decoded.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Balanced);

        // WP-690's v3 record remains readable with its TES3MP selection.
        const PreGameSelection sessionLegacySelection {
            InputProfile::DualMove,
            Hand::Left,
            Hand::Right,
            LookMode::Smooth,
            OpenMWPS3::Renderer::PresentationFilterMode::Off,
            OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30,
            OpenMWPS3::Renderer::StereoDepthDefaultStep,
            SessionMode::Tes3mp,
        };
        PreGameSelectionRecord sessionLegacy
            = encodePreGameSelection(sessionLegacySelection);
        sessionLegacy[4] = 3;
        sessionLegacy[11] &= 0x3fU;
        rewriteCrc(sessionLegacy);
        CHECK(decodePreGameSelection(sessionLegacy, decoded)
            == PreGameRecordStatus::Ready);
        CHECK(decoded.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30);
        CHECK(decoded.sessionMode == SessionMode::Tes3mp);
        CHECK(decoded.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Balanced);

        // WP-893's v4 record remains readable and migrates graphics quality
        // to the balanced gamepad-first default.
        PreGameSelectionRecord stereoLayoutsLegacy
            = encodePreGameSelection(sessionLegacySelection);
        stereoLayoutsLegacy[4] = 4;
        stereoLayoutsLegacy[11] &= 0x3fU;
        rewriteCrc(stereoLayoutsLegacy);
        CHECK(decodePreGameSelection(stereoLayoutsLegacy, decoded)
            == PreGameRecordStatus::Ready);
        CHECK(decoded.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30);
        CHECK(decoded.sessionMode == SessionMode::Tes3mp);
        CHECK(decoded.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Balanced);

        // WP-615's v1 record remains readable and migrates display/depth to
        // their gamepad-first production defaults.
        PreGameSelectionRecord legacy = good;
        legacy[4] = 1;
        legacy[8] = static_cast<std::uint8_t>(InputProfile::DualMove);
        legacy[9] = static_cast<std::uint8_t>(Hand::Left);
        legacy[10] = static_cast<std::uint8_t>(Hand::Right);
        legacy[11] = static_cast<std::uint8_t>(LookMode::Smooth);
        rewriteCrc(legacy);
        CHECK(decodePreGameSelection(legacy, decoded)
            == PreGameRecordStatus::Ready);
        CHECK(decoded.lookMode == LookMode::Smooth);
        CHECK(decoded.presentationFilter
            == OpenMWPS3::Renderer::PresentationFilterMode::Off);
        CHECK(decoded.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::Hd720p60);
        CHECK(decoded.stereoDepthStep
            == OpenMWPS3::Renderer::StereoDepthDefaultStep);
        CHECK(decoded.sessionMode == SessionMode::SinglePlayer);
        CHECK(decoded.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Balanced);

        PreGameInputMenu menu;
        CHECK(menu.load(corrupt) == PreGameRecordStatus::Corrupt);
        CHECK(menu.selection().profile == InputProfile::DualShock3);
        CHECK(menu.selection().dominantHand == Hand::Right);
    }

    void testFreeReadinessMatchesProfiles()
    {
        InputConfiguration configuration
            = defaultConfiguration(InputProfile::DualShock3);
        CHECK(profileReadiness(configuration, padFrame()) == RouteStatus::Ready);
        configuration = defaultConfiguration(InputProfile::MoveNavigation);
        CHECK(profileReadiness(configuration, moveNavigationFrame())
            == RouteStatus::Ready);
        configuration = defaultConfiguration(InputProfile::DualMove);
        CHECK(profileReadiness(configuration, dualMoveFrame())
            == RouteStatus::Ready);
    }
}

int main()
{
    testGamepadFirstDefaultAndCommitLock();
    testSessionModeOrderAndCommit();
    testProfileOrderAndHiddenFields();
    testMoveNavigationReadinessAndOptions();
    testDualMoveReadinessAndDominantHand();
    testInvalidFramesFailClosed();
    testPresentationFilterOrderAndCommit();
    testGraphicsQualityOrderAndCommit();
    testDisplayProfileAndStereoDepthOrder();
    testPersistentRecordAndSafeFallback();
    testFreeReadinessMatchesProfiles();
    if (gFailures != 0)
        return 1;
    std::cout << "pre-game input menu tests passed\n";
    return 0;
}
