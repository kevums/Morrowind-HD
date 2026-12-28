#include "PreGameInput.hpp"

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr std::array<std::uint8_t, 4> RecordMagic {
            'O', 'M', 'P', 'I'
        };
        constexpr std::uint16_t LegacyRecordVersion = 1;
        constexpr std::uint16_t DisplayRecordVersion = 2;
        constexpr std::uint16_t SessionRecordVersion = 3;
        constexpr std::uint16_t StereoLayoutsRecordVersion = 4;
        constexpr std::uint16_t RecordVersion = 5;
        constexpr std::uint8_t ProfileMask = 0x03U;
        constexpr unsigned int DisplayProfileShift = 2U;
        constexpr std::uint8_t LegacyDisplayProfileMask = 0x0cU;
        constexpr std::uint8_t DisplayProfileMask = 0x1cU;
        constexpr std::uint8_t DominantHandMask = 0x01U;
        constexpr unsigned int StereoDepthShift = 1U;
        constexpr std::uint8_t StereoDepthMask = 0x3eU;
        constexpr std::uint8_t TrackedHandMask = 0x01U;
        constexpr unsigned int SessionModeShift = 1U;
        constexpr std::uint8_t SessionModeMask = 0x02U;
        constexpr std::uint8_t LookModeMask = 0x0fU;
        constexpr unsigned int PresentationFilterShift = 4U;
        constexpr std::uint8_t PresentationFilterMask = 0x30U;
        constexpr unsigned int GraphicsQualityShift = 6U;
        constexpr std::uint8_t GraphicsQualityMask = 0xc0U;

        std::uint16_t readU16(const PreGameSelectionRecord& record,
            std::size_t offset)
        {
            return static_cast<std::uint16_t>(record[offset])
                | static_cast<std::uint16_t>(record[offset + 1]) << 8U;
        }

        void writeU16(PreGameSelectionRecord& record, std::size_t offset,
            std::uint16_t value)
        {
            record[offset] = static_cast<std::uint8_t>(value & 0xffU);
            record[offset + 1]
                = static_cast<std::uint8_t>((value >> 8U) & 0xffU);
        }

        std::uint32_t readU32(const PreGameSelectionRecord& record,
            std::size_t offset)
        {
            std::uint32_t result = 0;
            for (std::size_t byte = 0; byte < 4; ++byte)
                result |= static_cast<std::uint32_t>(record[offset + byte])
                    << static_cast<unsigned int>(byte * 8);
            return result;
        }

        void writeU32(PreGameSelectionRecord& record, std::size_t offset,
            std::uint32_t value)
        {
            for (std::size_t byte = 0; byte < 4; ++byte)
            {
                record[offset + byte] = static_cast<std::uint8_t>(
                    (value >> static_cast<unsigned int>(byte * 8)) & 0xffU);
            }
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

        InputProfile adjacentProfile(InputProfile profile, bool next)
        {
            constexpr std::uint8_t Count = 3;
            const std::uint8_t current = static_cast<std::uint8_t>(profile);
            const std::uint8_t offset = next ? 1U : Count - 1U;
            return static_cast<InputProfile>((current + offset) % Count);
        }

        LookMode adjacentLookMode(LookMode mode, bool next)
        {
            constexpr std::uint8_t Count = 3;
            const std::uint8_t current = static_cast<std::uint8_t>(mode);
            const std::uint8_t offset = next ? 1U : Count - 1U;
            return static_cast<LookMode>((current + offset) % Count);
        }

        Renderer::GraphicsQualityPreset adjacentGraphicsQuality(
            Renderer::GraphicsQualityPreset preset, bool next)
        {
            return Renderer::adjacentGraphicsQualityPreset(preset, next);
        }
    }

    bool isValid(const PreGameSelection& selection)
    {
        return selection.profile <= InputProfile::DualMove
            && selection.dominantHand <= Hand::Right
            && selection.singleTrackedHand <= Hand::Right
            && selection.lookMode <= LookMode::Smooth
            && Renderer::isValid(selection.presentationFilter)
            && Renderer::isValid(selection.displayProfile)
            && Renderer::isValidStereoDepthStep(
                selection.stereoDepthStep)
            && selection.sessionMode <= SessionMode::Tes3mp
            && Renderer::isValid(selection.graphicsQuality);
    }

    InputConfiguration configurationForSelection(
        const PreGameSelection& selection)
    {
        if (!isValid(selection))
        {
            InputConfiguration invalid;
            invalid.profile = static_cast<InputProfile>(0xffU);
            return invalid;
        }
        InputConfiguration configuration
            = defaultConfiguration(selection.profile);
        configuration.dominantHand = selection.dominantHand;
        configuration.singleTrackedHand = selection.singleTrackedHand;
        configuration.lookMode = selection.lookMode;
        return configuration;
    }

    PreGameSelectionRecord encodePreGameSelection(
        const PreGameSelection& selection)
    {
        PreGameSelectionRecord result {};
        if (!isValid(selection))
            return result;
        for (std::size_t index = 0; index < RecordMagic.size(); ++index)
            result[index] = RecordMagic[index];
        writeU16(result, 4, RecordVersion);
        writeU16(result, 6,
            static_cast<std::uint16_t>(PreGameSelectionRecordSize));
        result[8] = static_cast<std::uint8_t>(selection.profile)
            | static_cast<std::uint8_t>(selection.displayProfile)
                << DisplayProfileShift;
        result[9] = static_cast<std::uint8_t>(selection.dominantHand)
            | selection.stereoDepthStep << StereoDepthShift;
        result[10]
            = static_cast<std::uint8_t>(selection.singleTrackedHand)
            | static_cast<std::uint8_t>(selection.sessionMode)
                << SessionModeShift;
        result[11] = static_cast<std::uint8_t>(selection.lookMode)
            | static_cast<std::uint8_t>(selection.presentationFilter)
                << PresentationFilterShift
            | static_cast<std::uint8_t>(selection.graphicsQuality)
                << GraphicsQualityShift;
        writeU32(result, 12, crc32(result, 12));
        return result;
    }

    PreGameRecordStatus decodePreGameSelection(
        const PreGameSelectionRecord& record, PreGameSelection& selection)
    {
        for (std::size_t index = 0; index < RecordMagic.size(); ++index)
        {
            if (record[index] != RecordMagic[index])
                return PreGameRecordStatus::BadMagic;
        }
        const std::uint16_t version = readU16(record, 4);
        if (version != LegacyRecordVersion
            && version != DisplayRecordVersion
            && version != SessionRecordVersion
            && version != StereoLayoutsRecordVersion
            && version != RecordVersion)
            return PreGameRecordStatus::UnsupportedVersion;
        if (readU16(record, 6) != PreGameSelectionRecordSize)
            return PreGameRecordStatus::WrongSize;
        if (readU32(record, 12) != crc32(record, 12))
            return PreGameRecordStatus::Corrupt;

        const std::uint8_t record11Mask = version == RecordVersion
            ? static_cast<std::uint8_t>(LookModeMask
                | PresentationFilterMask | GraphicsQualityMask)
            : static_cast<std::uint8_t>(
                LookModeMask | PresentationFilterMask);
        if ((record[11] & static_cast<std::uint8_t>(~record11Mask)) != 0)
            return PreGameRecordStatus::InvalidSelection;

        PreGameSelection decoded;
        decoded.lookMode
            = static_cast<LookMode>(record[11] & LookModeMask);
        decoded.presentationFilter
            = static_cast<Renderer::PresentationFilterMode>(
                (record[11] & PresentationFilterMask)
                    >> PresentationFilterShift);
        if (version == RecordVersion)
        {
            decoded.graphicsQuality
                = static_cast<Renderer::GraphicsQualityPreset>(
                    (record[11] & GraphicsQualityMask)
                        >> GraphicsQualityShift);
        }
        if (version == LegacyRecordVersion)
        {
            decoded.profile = static_cast<InputProfile>(record[8]);
            decoded.dominantHand = static_cast<Hand>(record[9]);
            decoded.singleTrackedHand = static_cast<Hand>(record[10]);
        }
        else
        {
            const std::uint8_t trackedAndSessionMask
                = version == DisplayRecordVersion
                ? TrackedHandMask
                : static_cast<std::uint8_t>(
                    TrackedHandMask | SessionModeMask);
            const std::uint8_t displayProfileMask
                = (version == StereoLayoutsRecordVersion
                    || version == RecordVersion)
                ? DisplayProfileMask : LegacyDisplayProfileMask;
            if ((record[8] & static_cast<std::uint8_t>(
                    ~(ProfileMask | displayProfileMask))) != 0
                || (record[9] & static_cast<std::uint8_t>(
                    ~(DominantHandMask | StereoDepthMask))) != 0
                || (record[10] & static_cast<std::uint8_t>(
                    ~trackedAndSessionMask)) != 0)
                return PreGameRecordStatus::InvalidSelection;
            decoded.profile
                = static_cast<InputProfile>(record[8] & ProfileMask);
            decoded.displayProfile
                = static_cast<Renderer::DisplayProfile>(
                    (record[8] & displayProfileMask)
                        >> DisplayProfileShift);
            decoded.dominantHand
                = static_cast<Hand>(record[9] & DominantHandMask);
            decoded.stereoDepthStep = static_cast<std::uint8_t>(
                (record[9] & StereoDepthMask) >> StereoDepthShift);
            decoded.singleTrackedHand
                = static_cast<Hand>(record[10] & TrackedHandMask);
            if (version == SessionRecordVersion
                || version == StereoLayoutsRecordVersion
                || version == RecordVersion)
            {
                decoded.sessionMode = static_cast<SessionMode>(
                    (record[10] & SessionModeMask) >> SessionModeShift);
            }
        }
        if (!isValid(decoded))
            return PreGameRecordStatus::InvalidSelection;
        selection = decoded;
        return PreGameRecordStatus::Ready;
    }

    void PreGameInputMenu::reset()
    {
        mSelection = {};
        mPhase = PreGamePhase::Editing;
    }

    PreGameRecordStatus PreGameInputMenu::load(
        const PreGameSelectionRecord& record)
    {
        reset();
        PreGameSelection decoded;
        const PreGameRecordStatus status
            = decodePreGameSelection(record, decoded);
        if (status == PreGameRecordStatus::Ready)
            mSelection = decoded;
        return status;
    }

    PreGameMenuView PreGameInputMenu::inspect(
        const RawInputFrame& frame) const
    {
        PreGameMenuView result;
        result.phase = mPhase;
        result.selection = mSelection;
        if (!isValid(mSelection))
        {
            result.readiness = RouteStatus::InvalidConfiguration;
            return result;
        }

        const InputConfiguration configuration
            = configurationForSelection(mSelection);
        result.contract = contractForProfile(mSelection.profile);
        result.showTrackedHand
            = mSelection.profile == InputProfile::MoveNavigation;
        result.showDominantHand
            = mSelection.profile == InputProfile::DualMove;
        result.showLookMode
            = mSelection.profile != InputProfile::DualShock3;
        result.showStereoDepth
            = Renderer::isStereo(mSelection.displayProfile);
        result.requiresTes3mpSession
            = mSelection.sessionMode == SessionMode::Tes3mp;
        result.requiresMoveTrackingPump
            = mSelection.profile != InputProfile::DualShock3;
        result.readiness = profileReadiness(configuration, frame);
        const std::size_t moveCount
            = mSelection.profile == InputProfile::DualMove ? 2U
            : mSelection.profile == InputProfile::MoveNavigation ? 1U : 0U;
        for (std::size_t index = 0; index < moveCount; ++index)
        {
            result.calibrationRequired[index]
                = frame.moves[index].connected && !frame.moves[index].calibrated;
        }
        result.canStart = mPhase == PreGamePhase::Editing
            && result.readiness == RouteStatus::Ready;
        return result;
    }

    PreGameCommandResult PreGameInputMenu::apply(PreGameCommand command,
        const RawInputFrame& frame)
    {
        PreGameCommandResult result;
        if (mPhase == PreGamePhase::Committed)
        {
            result.status = PreGameCommandStatus::Locked;
            result.view = inspect(frame);
            return result;
        }

        bool changed = false;
        bool trackingMappingChanged = false;
        switch (command)
        {
            case PreGameCommand::None:
                break;
            case PreGameCommand::PreviousProfile:
                mSelection.profile = adjacentProfile(mSelection.profile, false);
                changed = true;
                trackingMappingChanged = true;
                break;
            case PreGameCommand::NextProfile:
                mSelection.profile = adjacentProfile(mSelection.profile, true);
                changed = true;
                trackingMappingChanged = true;
                break;
            case PreGameCommand::ToggleTrackedHand:
                if (mSelection.profile == InputProfile::MoveNavigation)
                {
                    mSelection.singleTrackedHand
                        = oppositeHand(mSelection.singleTrackedHand);
                    changed = true;
                    trackingMappingChanged = true;
                }
                break;
            case PreGameCommand::ToggleDominantHand:
                if (mSelection.profile == InputProfile::DualMove)
                {
                    mSelection.dominantHand
                        = oppositeHand(mSelection.dominantHand);
                    changed = true;
                    trackingMappingChanged = true;
                }
                break;
            case PreGameCommand::PreviousLookMode:
                if (mSelection.profile != InputProfile::DualShock3)
                {
                    mSelection.lookMode
                        = adjacentLookMode(mSelection.lookMode, false);
                    changed = true;
                }
                break;
            case PreGameCommand::NextLookMode:
                if (mSelection.profile != InputProfile::DualShock3)
                {
                    mSelection.lookMode
                        = adjacentLookMode(mSelection.lookMode, true);
                    changed = true;
                }
                break;
            case PreGameCommand::PreviousPresentationFilter:
                mSelection.presentationFilter
                    = Renderer::adjacentPresentationFilter(
                        mSelection.presentationFilter, false);
                changed = true;
                break;
            case PreGameCommand::NextPresentationFilter:
                mSelection.presentationFilter
                    = Renderer::adjacentPresentationFilter(
                        mSelection.presentationFilter, true);
                changed = true;
                break;
            case PreGameCommand::PreviousDisplayProfile:
                mSelection.displayProfile
                    = Renderer::adjacentDisplayProfile(
                        mSelection.displayProfile, false);
                changed = true;
                break;
            case PreGameCommand::NextDisplayProfile:
                mSelection.displayProfile
                    = Renderer::adjacentDisplayProfile(
                        mSelection.displayProfile, true);
                changed = true;
                break;
            case PreGameCommand::DecreaseStereoDepth:
                if (Renderer::isStereo(mSelection.displayProfile))
                {
                    const std::uint8_t next
                        = Renderer::adjacentStereoDepthStep(
                            mSelection.stereoDepthStep, false);
                    changed = next != mSelection.stereoDepthStep;
                    mSelection.stereoDepthStep = next;
                }
                break;
            case PreGameCommand::IncreaseStereoDepth:
                if (Renderer::isStereo(mSelection.displayProfile))
                {
                    const std::uint8_t next
                        = Renderer::adjacentStereoDepthStep(
                            mSelection.stereoDepthStep, true);
                    changed = next != mSelection.stereoDepthStep;
                    mSelection.stereoDepthStep = next;
                }
                break;
            case PreGameCommand::PreviousSessionMode:
            case PreGameCommand::NextSessionMode:
                mSelection.sessionMode
                    = mSelection.sessionMode == SessionMode::SinglePlayer
                    ? SessionMode::Tes3mp
                    : SessionMode::SinglePlayer;
                changed = true;
                break;
            case PreGameCommand::PreviousGraphicsQuality:
                mSelection.graphicsQuality = adjacentGraphicsQuality(
                    mSelection.graphicsQuality, false);
                changed = true;
                break;
            case PreGameCommand::NextGraphicsQuality:
                mSelection.graphicsQuality = adjacentGraphicsQuality(
                    mSelection.graphicsQuality, true);
                changed = true;
                break;
            case PreGameCommand::Confirm:
                break;
        }

        result.restartTrackingPipeline = trackingMappingChanged;
        result.view = inspect(frame);
        if (command == PreGameCommand::Confirm)
        {
            if (!result.view.canStart)
            {
                result.status = PreGameCommandStatus::StartBlocked;
                return result;
            }
            result.launchConfiguration
                = configurationForSelection(mSelection);
            if (!isValid(result.launchConfiguration))
            {
                result.status = PreGameCommandStatus::StartBlocked;
                return result;
            }
            mPhase = PreGamePhase::Committed;
            result.launchGameplay = true;
            result.status = PreGameCommandStatus::Committed;
            result.view = inspect(frame);
            return result;
        }
        result.status = changed ? PreGameCommandStatus::Applied
                                : command == PreGameCommand::None
                ? PreGameCommandStatus::Refreshed
                : PreGameCommandStatus::Ignored;
        return result;
    }

    bool PreGameInputMenu::abortUnpublishedCommit()
    {
        if (mPhase != PreGamePhase::Committed)
            return false;
        mPhase = PreGamePhase::Editing;
        return true;
    }
}
