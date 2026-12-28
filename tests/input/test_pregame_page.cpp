#include "PreGamePage.hpp"
#include "PreGamePageRenderer.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <vector>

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
        frame.dualShock3Connected = true;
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
        frame.dualShock3Connected = true;
        frame.playStationEyeConnected = true;
        frame.moves[0].connected = true;
        frame.moves[0].calibrated = true;
        frame.moves[1].connected = true;
        frame.moves[1].calibrated = true;
        return frame;
    }

    PreGamePageUpdate tap(PreGamePage& page, const PreGameUiInput& input,
        const RawInputFrame& frame)
    {
        const PreGamePageUpdate result = page.update(input, frame);
        static_cast<void>(page.update({}, frame));
        return result;
    }

    void testGamepadFirstPageNavigation()
    {
        PreGamePage page;
        const RawInputFrame frame = padFrame();
        PreGamePageState state = page.inspect(frame);
        CHECK(state.menu.selection.profile == InputProfile::DualShock3);
        CHECK(state.visibleRowCount == 6);
        CHECK(state.visibleRows[0] == PreGamePageRow::Profile);
        CHECK(state.visibleRows[1] == PreGamePageRow::SessionMode);
        CHECK(state.visibleRows[2] == PreGamePageRow::DisplayProfile);
        CHECK(state.visibleRows[3] == PreGamePageRow::GraphicsQuality);
        CHECK(state.visibleRows[4] == PreGamePageRow::PresentationFilter);
        CHECK(state.visibleRows[5] == PreGamePageRow::Start);
        CHECK(state.focusedRow() == PreGamePageRow::Profile);
        CHECK(state.menu.canStart);

        PreGamePageUpdate update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::SessionMode);
        CHECK(!update.menuCommandIssued);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::DisplayProfile);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::GraphicsQuality);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow()
            == PreGamePageRow::PresentationFilter);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Start);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Profile);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Start);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow()
            == PreGamePageRow::PresentationFilter);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::GraphicsQuality);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::DisplayProfile);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::SessionMode);
        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Profile);

        update = page.update({ .right = true }, frame);
        CHECK(update.menuCommandIssued);
        CHECK(update.menuResult.status == PreGameCommandStatus::Applied);
        CHECK(update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.profile
            == InputProfile::MoveNavigation);
        CHECK(update.state.visibleRowCount == 8);
        CHECK(update.state.menu.readiness == RouteStatus::PlayStationEyeRequired);
        CHECK(update.state.focusedRow() == PreGamePageRow::Profile);

        // Held buttons are edge-triggered and cannot skip a profile.
        update = page.update({ .right = true }, frame);
        CHECK(!update.menuCommandIssued);
        CHECK(update.state.menu.selection.profile
            == InputProfile::MoveNavigation);
        static_cast<void>(page.update({}, frame));
    }

    void testMoveFieldsAndCommit()
    {
        PreGamePage page;
        RawInputFrame frame = moveNavigationFrame();
        static_cast<void>(tap(page, { .right = true }, frame));
        PreGamePageUpdate update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::SessionMode);
        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Hand);
        update = tap(page, { .confirm = true }, frame);
        CHECK(update.menuCommandIssued);
        CHECK(update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.singleTrackedHand == Hand::Left);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::LookMode);
        update = tap(page, { .right = true }, frame);
        CHECK(!update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.lookMode == LookMode::Snap);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::DisplayProfile);
        update = tap(page, { .right = true }, frame);
        CHECK(update.state.menu.selection.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::FullHd1080p30);
        CHECK(!update.state.menu.showStereoDepth);
        update = tap(page, { .right = true }, frame);
        CHECK(update.state.menu.selection.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::FramePacked720p30);
        CHECK(update.state.menu.showStereoDepth);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::StereoDepth);
        update = tap(page, { .right = true }, frame);
        CHECK(update.state.menu.selection.stereoDepthStep == 11);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::GraphicsQuality);
        update = tap(page, { .right = true }, frame);
        CHECK(!update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Quality);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow()
            == PreGamePageRow::PresentationFilter);
        update = tap(page, { .right = true }, frame);
        CHECK(!update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.presentationFilter
            == OpenMWPS3::Renderer::PresentationFilterMode::Scanlines);

        update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::Start);
        update = tap(page, { .confirm = true }, frame);
        CHECK(update.menuResult.launchGameplay);
        CHECK(update.menuResult.launchConfiguration.profile
            == InputProfile::MoveNavigation);
        CHECK(update.menuResult.launchConfiguration.singleTrackedHand
            == Hand::Left);
        CHECK(update.state.menu.phase == PreGamePhase::Committed);
        CHECK(update.state.notice == PreGamePageNotice::GameplayHandoffReady);

        update = tap(page, { .up = true }, frame);
        CHECK(update.state.focusedRow()
            == PreGamePageRow::PresentationFilter);
        update = tap(page, { .right = true }, frame);
        CHECK(update.menuResult.status == PreGameCommandStatus::Locked);
        CHECK(update.state.menu.selection.presentationFilter
            == OpenMWPS3::Renderer::PresentationFilterMode::Scanlines);
    }

    void testSessionModeRow()
    {
        PreGamePage page;
        const RawInputFrame frame = padFrame();
        PreGamePageUpdate update = tap(page, { .down = true }, frame);
        CHECK(update.state.focusedRow() == PreGamePageRow::SessionMode);
        update = tap(page, { .right = true }, frame);
        CHECK(update.menuResult.status == PreGameCommandStatus::Applied);
        CHECK(!update.menuResult.restartTrackingPipeline);
        CHECK(update.state.menu.selection.sessionMode == SessionMode::Tes3mp);
        CHECK(update.state.menu.requiresTes3mpSession);
        update = tap(page, { .left = true }, frame);
        CHECK(update.state.menu.selection.sessionMode
            == SessionMode::SinglePlayer);
        CHECK(!update.state.menu.requiresTes3mpSession);
    }

    void testBlockedStartAndDualMove()
    {
        PreGamePage page;
        RawInputFrame unavailable;
        static_cast<void>(tap(page, { .left = true }, unavailable));
        PreGamePageState state = page.inspect(unavailable);
        CHECK(state.menu.selection.profile == InputProfile::DualMove);
        CHECK(state.visibleRowCount == 8);
        CHECK(state.menu.readiness == RouteStatus::PlayStationEyeRequired);
        static_cast<void>(tap(page, { .down = true }, unavailable));
        static_cast<void>(tap(page, { .down = true }, unavailable));
        CHECK(page.inspect(unavailable).focusedRow() == PreGamePageRow::Hand);
        PreGamePageUpdate update
            = tap(page, { .left = true }, unavailable);
        CHECK(update.state.menu.selection.dominantHand == Hand::Left);
        static_cast<void>(tap(page, { .down = true }, unavailable));
        static_cast<void>(tap(page, { .down = true }, unavailable));
        static_cast<void>(tap(page, { .down = true }, unavailable));
        static_cast<void>(tap(page, { .down = true }, unavailable));
        static_cast<void>(tap(page, { .down = true }, unavailable));
        CHECK(page.inspect(unavailable).focusedRow() == PreGamePageRow::Start);
        update = tap(page, { .confirm = true }, unavailable);
        CHECK(update.menuResult.status == PreGameCommandStatus::StartBlocked);
        CHECK(!update.menuResult.launchGameplay);

        const RawInputFrame ready = dualMoveFrame();
        update = tap(page, { .confirm = true }, ready);
        CHECK(update.menuResult.launchGameplay);
        CHECK(update.menuResult.launchConfiguration.profile
            == InputProfile::DualMove);
        CHECK(update.menuResult.launchConfiguration.dominantHand == Hand::Left);
    }

    void testSelectionPersistenceAndNotice()
    {
        PreGamePage source;
        const RawInputFrame frame = dualMoveFrame();
        static_cast<void>(tap(source, { .left = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .confirm = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .confirm = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .right = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .right = true }, frame));
        static_cast<void>(tap(source, { .down = true }, frame));
        static_cast<void>(tap(source, { .right = true }, frame));
        const PreGameSelectionRecord record = source.selectionRecord();

        PreGamePage loaded;
        CHECK(loaded.load(record) == PreGameRecordStatus::Ready);
        CHECK(loaded.inspect(frame).menu.selection.profile
            == InputProfile::DualMove);
        CHECK(loaded.inspect(frame).menu.selection.sessionMode
            == SessionMode::Tes3mp);
        CHECK(loaded.inspect(frame).menu.selection.dominantHand == Hand::Left);
        CHECK(loaded.inspect(frame).menu.selection.presentationFilter
            == OpenMWPS3::Renderer::PresentationFilterMode::Scanlines);
        CHECK(loaded.inspect(frame).menu.selection.displayProfile
            == OpenMWPS3::Renderer::DisplayProfile::FullHd1080p30);
        CHECK(loaded.inspect(frame).menu.selection.graphicsQuality
            == OpenMWPS3::Renderer::GraphicsQualityPreset::Quality);
        CHECK(loaded.inspect(frame).notice == PreGamePageNotice::None);

        PreGameSelectionRecord corrupt = record;
        corrupt[12] ^= 1U;
        CHECK(loaded.load(corrupt) == PreGameRecordStatus::Corrupt);
        CHECK(loaded.inspect(padFrame()).menu.selection.profile
            == InputProfile::DualShock3);
        CHECK(loaded.inspect(padFrame()).notice
            == PreGamePageNotice::DefaultsRestored);
        static_cast<void>(tap(loaded, { .down = true }, padFrame()));
        CHECK(loaded.inspect(padFrame()).notice == PreGamePageNotice::None);
        loaded.setNotice(PreGamePageNotice::SettingNotSaved);
        CHECK(loaded.inspect(padFrame()).notice
            == PreGamePageNotice::SettingNotSaved);
    }

    void testFailedPersistenceCanAbortUnpublishedCommit()
    {
        PreGamePage page;
        const RawInputFrame frame = padFrame();
        static_cast<void>(tap(page, { .down = true }, frame));
        static_cast<void>(tap(page, { .down = true }, frame));
        static_cast<void>(tap(page, { .down = true }, frame));
        static_cast<void>(tap(page, { .down = true }, frame));
        static_cast<void>(tap(page, { .down = true }, frame));
        const PreGamePageUpdate committed
            = tap(page, { .confirm = true }, frame);
        CHECK(committed.menuResult.launchGameplay);
        CHECK(page.menu().phase() == PreGamePhase::Committed);
        CHECK(page.abortUnpublishedCommit());
        page.setNotice(PreGamePageNotice::SettingNotSaved);
        CHECK(page.menu().phase() == PreGamePhase::Editing);
        CHECK(page.inspect(frame).focusedRow() == PreGamePageRow::Start);
        CHECK(page.inspect(frame).notice == PreGamePageNotice::SettingNotSaved);
        CHECK(!page.abortUnpublishedCommit());

        const PreGamePageUpdate retry
            = tap(page, { .confirm = true }, frame);
        CHECK(retry.menuResult.launchGameplay);
        CHECK(retry.menuResult.launchConfiguration.profile
            == InputProfile::DualShock3);
    }

    PreGameRenderResult render(const PreGamePageState& state,
        std::vector<std::uint32_t>& pixels, std::uint32_t width,
        std::uint32_t height, std::uint32_t pitch)
    {
        pixels.assign(static_cast<std::size_t>(pitch) * height, 0xdeadbeefU);
        return renderPreGamePage(state,
            { pixels.data(), width, height, pitch });
    }

    void testDeterministicRenderer()
    {
        PreGamePage page;
        const RawInputFrame frame = padFrame();
        const PreGamePageState initial = page.inspect(frame);
        std::vector<std::uint32_t> first;
        std::vector<std::uint32_t> second;
        const PreGameRenderResult a = render(initial, first, 1280, 720, 1296);
        const PreGameRenderResult b = render(initial, second, 1280, 720, 1296);
        CHECK(a.rendered);
        CHECK(a.fnv1a64 == b.fnv1a64);
        CHECK(a.foregroundPixels == b.foregroundPixels);
        CHECK(a.highlightPixels == b.highlightPixels);
        CHECK(first == second);
        CHECK(a.foregroundPixels > 1000);
        CHECK(a.highlightPixels > 10000);

        for (std::uint32_t y = 0; y < 720; ++y)
        {
            for (std::uint32_t x = 1280; x < 1296; ++x)
            {
                CHECK(first[static_cast<std::size_t>(y) * 1296 + x]
                    == 0xdeadbeefU);
            }
        }

        static_cast<void>(tap(page, { .down = true }, frame));
        std::vector<std::uint32_t> focusedStart;
        const PreGameRenderResult changed = render(page.inspect(frame),
            focusedStart, 1280, 720, 1280);
        CHECK(changed.rendered);
        CHECK(changed.fnv1a64 != a.fnv1a64);

        page.setNotice(PreGamePageNotice::SettingNotSaved);
        std::vector<std::uint32_t> notice;
        const PreGameRenderResult withNotice = render(page.inspect(frame),
            notice, 1920, 1080, 1920);
        CHECK(withNotice.rendered);
        CHECK(withNotice.fnv1a64 != changed.fnv1a64);

        PreGamePixelSurface invalid;
        CHECK(!renderPreGamePage(initial, invalid).rendered);
        std::vector<std::uint32_t> tooSmall(320U * 240U);
        CHECK(!renderPreGamePage(initial,
            { tooSmall.data(), 320, 240, 320 }).rendered);
    }
}

int main()
{
    testGamepadFirstPageNavigation();
    testSessionModeRow();
    testMoveFieldsAndCommit();
    testBlockedStartAndDualMove();
    testSelectionPersistenceAndNotice();
    testFailedPersistenceCanAbortUnpublishedCommit();
    testDeterministicRenderer();
    if (gFailures != 0)
        return 1;
    std::cout << "pre-game page tests passed\n";
    return 0;
}
