#include "PreGamePage.hpp"

#include <algorithm>

namespace OpenMWPS3::Input
{
    namespace
    {
        bool pressed(bool current, bool previous)
        {
            return current && !previous;
        }

        PreGameCommand editCommand(PreGamePageRow row,
            const PreGameSelection& selection, bool forward)
        {
            switch (row)
            {
                case PreGamePageRow::Profile:
                    return forward ? PreGameCommand::NextProfile
                                   : PreGameCommand::PreviousProfile;
                case PreGamePageRow::SessionMode:
                    return forward ? PreGameCommand::NextSessionMode
                                   : PreGameCommand::PreviousSessionMode;
                case PreGamePageRow::Hand:
                    return selection.profile == InputProfile::MoveNavigation
                        ? PreGameCommand::ToggleTrackedHand
                        : PreGameCommand::ToggleDominantHand;
                case PreGamePageRow::LookMode:
                    return forward ? PreGameCommand::NextLookMode
                                   : PreGameCommand::PreviousLookMode;
                case PreGamePageRow::DisplayProfile:
                    return forward ? PreGameCommand::NextDisplayProfile
                                   : PreGameCommand::PreviousDisplayProfile;
                case PreGamePageRow::StereoDepth:
                    return forward ? PreGameCommand::IncreaseStereoDepth
                                   : PreGameCommand::DecreaseStereoDepth;
                case PreGamePageRow::GraphicsQuality:
                    return forward
                        ? PreGameCommand::NextGraphicsQuality
                        : PreGameCommand::PreviousGraphicsQuality;
                case PreGamePageRow::PresentationFilter:
                    return forward
                        ? PreGameCommand::NextPresentationFilter
                        : PreGameCommand::PreviousPresentationFilter;
                case PreGamePageRow::Start:
                    return PreGameCommand::Confirm;
            }
            return PreGameCommand::None;
        }
    }

    void PreGamePage::reset()
    {
        mMenu.reset();
        mPreviousInput = {};
        mFocusedRowIndex = 0;
        mNotice = PreGamePageNotice::None;
    }

    PreGameRecordStatus PreGamePage::load(
        const PreGameSelectionRecord& record)
    {
        mPreviousInput = {};
        mFocusedRowIndex = 0;
        const PreGameRecordStatus status = mMenu.load(record);
        mNotice = status == PreGameRecordStatus::Ready
            ? PreGamePageNotice::None
            : PreGamePageNotice::DefaultsRestored;
        return status;
    }

    PreGamePageState PreGamePage::makeState(
        const RawInputFrame& frame) const
    {
        PreGamePageState result;
        result.menu = mMenu.inspect(frame);
        result.notice = mNotice;
        result.visibleRows[result.visibleRowCount++]
            = PreGamePageRow::Profile;
        result.visibleRows[result.visibleRowCount++]
            = PreGamePageRow::SessionMode;
        if (result.menu.showTrackedHand || result.menu.showDominantHand)
            result.visibleRows[result.visibleRowCount++] = PreGamePageRow::Hand;
        if (result.menu.showLookMode)
            result.visibleRows[result.visibleRowCount++]
                = PreGamePageRow::LookMode;
        result.visibleRows[result.visibleRowCount++]
            = PreGamePageRow::DisplayProfile;
        if (result.menu.showStereoDepth)
            result.visibleRows[result.visibleRowCount++]
                = PreGamePageRow::StereoDepth;
        result.visibleRows[result.visibleRowCount++]
            = PreGamePageRow::GraphicsQuality;
        result.visibleRows[result.visibleRowCount++]
            = PreGamePageRow::PresentationFilter;
        result.visibleRows[result.visibleRowCount++] = PreGamePageRow::Start;
        result.focusedRowIndex = std::min(mFocusedRowIndex,
            result.visibleRowCount - 1);
        return result;
    }

    PreGamePageState PreGamePage::inspect(const RawInputFrame& frame) const
    {
        return makeState(frame);
    }

    PreGamePageUpdate PreGamePage::update(const PreGameUiInput& input,
        const RawInputFrame& frame)
    {
        PreGamePageUpdate result;
        PreGamePageState before = makeState(frame);
        if (pressed(input.up, mPreviousInput.up))
        {
            if (before.menu.phase == PreGamePhase::Editing)
                mNotice = PreGamePageNotice::None;
            mFocusedRowIndex = mFocusedRowIndex == 0
                ? before.visibleRowCount - 1
                : mFocusedRowIndex - 1;
        }
        else if (pressed(input.down, mPreviousInput.down))
        {
            if (before.menu.phase == PreGamePhase::Editing)
                mNotice = PreGamePageNotice::None;
            mFocusedRowIndex = (mFocusedRowIndex + 1) % before.visibleRowCount;
        }
        else
        {
            PreGameCommand command = PreGameCommand::None;
            if (pressed(input.left, mPreviousInput.left))
                command = editCommand(before.focusedRow(),
                    before.menu.selection, false);
            else if (pressed(input.right, mPreviousInput.right))
                command = editCommand(before.focusedRow(),
                    before.menu.selection, true);
            else if (pressed(input.confirm, mPreviousInput.confirm))
                command = editCommand(before.focusedRow(),
                    before.menu.selection, true);

            if (command != PreGameCommand::None)
            {
                if (before.menu.phase == PreGamePhase::Editing)
                    mNotice = PreGamePageNotice::None;
                result.menuCommandIssued = true;
                result.menuResult = mMenu.apply(command, frame);
                if (result.menuResult.launchGameplay)
                    mNotice = PreGamePageNotice::GameplayHandoffReady;
            }
        }
        mPreviousInput = input;
        result.state = makeState(frame);
        return result;
    }

    PreGameSelectionRecord PreGamePage::selectionRecord() const
    {
        return encodePreGameSelection(mMenu.selection());
    }

    bool PreGamePage::abortUnpublishedCommit()
    {
        return mMenu.abortUnpublishedCommit();
    }
}
