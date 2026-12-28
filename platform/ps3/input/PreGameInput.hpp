#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_INPUT_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_INPUT_HPP

#include "InputContracts.hpp"
#include "../renderer/DisplayProfilePolicy.hpp"
#include "../renderer/GraphicsQualityPolicy.hpp"
#include "../renderer/PresentationFilterPolicy.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class SessionMode : std::uint8_t
    {
        SinglePlayer = 0,
        Tes3mp,
    };

    struct PreGameSelection
    {
        InputProfile profile = InputProfile::DualShock3;
        Hand dominantHand = Hand::Right;
        Hand singleTrackedHand = Hand::Right;
        LookMode lookMode = LookMode::Clutch;
        Renderer::PresentationFilterMode presentationFilter
            = Renderer::PresentationFilterMode::Off;
        Renderer::DisplayProfile displayProfile
            = Renderer::DisplayProfile::Hd720p60;
        std::uint8_t stereoDepthStep
            = Renderer::StereoDepthDefaultStep;
        SessionMode sessionMode = SessionMode::SinglePlayer;
        Renderer::GraphicsQualityPreset graphicsQuality
            = Renderer::GraphicsQualityPreset::Balanced;
    };

    bool isValid(const PreGameSelection& selection);
    InputConfiguration configurationForSelection(
        const PreGameSelection& selection);

    inline constexpr std::size_t PreGameSelectionRecordSize = 16;
    using PreGameSelectionRecord
        = std::array<std::uint8_t, PreGameSelectionRecordSize>;

    enum class PreGameRecordStatus : std::uint8_t
    {
        Ready = 0,
        BadMagic,
        UnsupportedVersion,
        WrongSize,
        Corrupt,
        InvalidSelection,
    };

    PreGameSelectionRecord encodePreGameSelection(
        const PreGameSelection& selection);
    PreGameRecordStatus decodePreGameSelection(
        const PreGameSelectionRecord& record, PreGameSelection& selection);

    enum class PreGamePhase : std::uint8_t
    {
        Editing = 0,
        Committed,
    };

    enum class PreGameCommand : std::uint8_t
    {
        None = 0,
        PreviousProfile,
        NextProfile,
        ToggleTrackedHand,
        ToggleDominantHand,
        PreviousLookMode,
        NextLookMode,
        PreviousPresentationFilter,
        NextPresentationFilter,
        PreviousDisplayProfile,
        NextDisplayProfile,
        DecreaseStereoDepth,
        IncreaseStereoDepth,
        PreviousSessionMode,
        NextSessionMode,
        PreviousGraphicsQuality,
        NextGraphicsQuality,
        Confirm,
    };

    enum class PreGameCommandStatus : std::uint8_t
    {
        Refreshed = 0,
        Applied,
        Ignored,
        StartBlocked,
        Committed,
        Locked,
    };

    struct PreGameMenuView
    {
        PreGamePhase phase = PreGamePhase::Editing;
        PreGameSelection selection {};
        ProfileContract contract {};
        RouteStatus readiness = RouteStatus::NotStarted;
        bool showTrackedHand = false;
        bool showDominantHand = false;
        bool showLookMode = false;
        bool showStereoDepth = false;
        bool requiresTes3mpSession = false;
        bool requiresMoveTrackingPump = false;
        std::array<bool, 2> calibrationRequired {};
        bool canStart = false;
    };

    struct PreGameCommandResult
    {
        PreGameCommandStatus status = PreGameCommandStatus::Refreshed;
        PreGameMenuView view {};
        bool restartTrackingPipeline = false;
        bool launchGameplay = false;
        InputConfiguration launchConfiguration {};
    };

    class PreGameInputMenu
    {
    public:
        PreGameInputMenu() = default;

        void reset();
        PreGameRecordStatus load(const PreGameSelectionRecord& record);
        PreGameMenuView inspect(const RawInputFrame& frame) const;
        PreGameCommandResult apply(PreGameCommand command,
            const RawInputFrame& frame);
        bool abortUnpublishedCommit();

        const PreGameSelection& selection() const noexcept
        {
            return mSelection;
        }
        PreGamePhase phase() const noexcept { return mPhase; }

    private:
        PreGameSelection mSelection {};
        PreGamePhase mPhase = PreGamePhase::Editing;
    };
}

#endif
