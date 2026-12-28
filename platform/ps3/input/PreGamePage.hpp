#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_PAGE_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_PRE_GAME_PAGE_HPP

#include "PreGameInput.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class PreGamePageRow : std::uint8_t
    {
        Profile = 0,
        SessionMode,
        Hand,
        LookMode,
        DisplayProfile,
        StereoDepth,
        GraphicsQuality,
        PresentationFilter,
        Start,
    };

    enum class PreGamePageNotice : std::uint8_t
    {
        None = 0,
        DefaultsRestored,
        SettingSaved,
        SettingNotSaved,
        PlayerReferenceRequired,
        GameplayHandoffReady,
    };

    struct PreGameUiInput
    {
        bool up = false;
        bool down = false;
        bool left = false;
        bool right = false;
        bool confirm = false;
    };

    struct PreGamePageState
    {
        PreGameMenuView menu {};
        std::array<PreGamePageRow, 9> visibleRows {};
        std::size_t visibleRowCount = 0;
        std::size_t focusedRowIndex = 0;
        PreGamePageNotice notice = PreGamePageNotice::None;

        PreGamePageRow focusedRow() const noexcept
        {
            return focusedRowIndex < visibleRowCount
                ? visibleRows[focusedRowIndex]
                : PreGamePageRow::Profile;
        }
    };

    struct PreGamePageUpdate
    {
        PreGamePageState state {};
        PreGameCommandResult menuResult {};
        bool menuCommandIssued = false;
    };

    class PreGamePage
    {
    public:
        void reset();
        PreGameRecordStatus load(const PreGameSelectionRecord& record);
        PreGamePageState inspect(const RawInputFrame& frame) const;
        PreGamePageUpdate update(const PreGameUiInput& input,
            const RawInputFrame& frame);
        bool abortUnpublishedCommit();

        void setNotice(PreGamePageNotice notice) noexcept { mNotice = notice; }
        PreGameSelectionRecord selectionRecord() const;
        const PreGameInputMenu& menu() const noexcept { return mMenu; }

    private:
        PreGameInputMenu mMenu;
        PreGameUiInput mPreviousInput {};
        std::size_t mFocusedRowIndex = 0;
        PreGamePageNotice mNotice = PreGamePageNotice::None;

        PreGamePageState makeState(const RawInputFrame& frame) const;
    };
}

#endif
