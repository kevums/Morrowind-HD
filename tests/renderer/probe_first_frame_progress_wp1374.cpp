#define main wp1372_wait_regression_main
#include "probe_rsx_wait_diagnostics_wp1372.cpp"
#undef main

static void resetProgress()
{
    reset();
    resetFirstFrameProgress();
    gLabelCommands.clear();
    gCommandProgress = 0xaaaaaaaa;
    gBackendProgress = 0xbbbbbbbb;
    gMissingLabel = gMissingControl = false;
    std::filesystem::remove_all(FirstFrameProgressPath);
}

static std::string progressTrace()
{
    std::ifstream input(FirstFrameProgressPath);
    return std::string(std::istreambuf_iterator<char>(input), {});
}

int main()
{
    assert(wp1372_wait_regression_main() == 0);
    for (unsigned profile : {0U, 2U, 3U, 4U})
    {
        resetProgress();
        auto d = device(profile);
        d.mStereoMode = profile == 0 ? 0 : profile == 2 ? 1 : profile == 3 ? 2 : 3;
        d.mFlipPending = false;
        armFirstFrameProgress(nullptr);
        markFirstFrameProgress(d.mContext, 10);
        assert(!firstFrameProgressAttempted && gLabelCommands.empty());
        armFirstFrameProgress(d.mContext);
        assert(firstFrameProgressActive && gCommandProgress == 0 && gBackendProgress == 0);
        assert(gEvents.empty() && gResets == 0);
        markFirstFrameProgress(d.mContext, 10);
        markFirstFrameProgress(d.mContext, 20);
        assert(gLabelCommands.size() == 4 && gEvents == "CLCL");
        assert(gLabelCommands[0].label == 248 && !gLabelCommands[0].backend);
        assert(gLabelCommands[1].label == 249 && gLabelCommands[1].backend);
        assert(gLabelCommands[0].value == 266 && gLabelCommands[1].value == 266);
        assert(gLabelCommands[2].value == 532 && gLabelCommands[3].value == 532);
        // Host models command consumption ahead of backend completion. Neither
        // queueing nor reading a checkpoint is permitted to manufacture progress.
        gCommandProgress = 532;
        gBackendProgress = 266;
        armFirstFrameProgress(d.mContext);
        assert(gCommandProgress == 532 && gBackendProgress == 266);
        assert(d.present());
        assert(gEvents == "CLCLPCLGFW" && d.mFlipPending && d.mRenderIndex == 1);
        assert(gCommandProgress == 532 && gBackendProgress == 266);
        gCompleteAt = 10000;
        gInterruptAt = 5000;
        bool stopped = false;
        try { d.waitForFlip(); } catch (const ObservationStop&) { stopped = true; }
        assert(stopped && d.mFlipPending && gResets == 0 && firstFrameProgressActive);
        const auto pending = progressTrace();
        assert(pending.find("event=stalled") != std::string::npos);
        assert(pending.find("command_observed=532 backend_observed=266") != std::string::npos);
        assert(pending.find("put=0x00001234 get=0x00005678 ref=0x00009abc snapshot_atomic=0") != std::string::npos);
        assert(pending.find("flip_complete") == std::string::npos);
        assert(gLabelCommands.size() == 6 && gCommandProgress == 532 && gBackendProgress == 266);
        // Only the original flip-status condition can release the wait.
        gInterruptAt = 0;
        gCompleteAt = 5000;
        d.waitForFlip();
        assert(!d.mFlipPending && gResets == 1 && !firstFrameProgressActive);
        assert(progressTrace().find("event=flip_complete") != std::string::npos);
        const auto complete = progressTrace();
        markFirstFrameProgress(d.mContext, 44);
        armFirstFrameProgress(d.mContext);
        completeFirstFrameProgress();
        assert(gLabelCommands.size() == 6 && progressTrace() == complete);
        assert(gCommandProgress == 532 && gBackendProgress == 266);

        resetProgress(); d = device(profile);
        gMissingLabel = true;
        armFirstFrameProgress(d.mContext);
        markFirstFrameProgress(d.mContext, 10);
        assert(!firstFrameProgressActive && gLabelCommands.empty());
        assert(gCommandProgress == 0xaaaaaaaa && gBackendProgress == 0xbbbbbbbb);
        assert(progressTrace().find("labels_available=0") != std::string::npos);

        resetProgress(); d = device(profile);
        gMissingControl = true;
        armFirstFrameProgress(d.mContext);
        markFirstFrameProgress(d.mContext, 10);
        assert(firstFrameProgressActive && gLabelCommands.size() == 2);
        assert(progressTrace().find("control_available=0") != std::string::npos);

        resetProgress(); d = device(profile);
        std::filesystem::create_directory(FirstFrameProgressPath);
        armFirstFrameProgress(d.mContext);
        for (unsigned i = 0; i < 100; ++i) markFirstFrameProgress(d.mContext, 10);
        assert(firstFrameProgressQueued == 32 && firstFrameProgressRecords == 32);
        assert(gLabelCommands.size() == 64 && gEvents.find('F') == std::string::npos);
        assert(gStatusReads == 0 && gSleeps == 0 && gResets == 0);
        assert(gCommandProgress == 0 && gBackendProgress == 0);
        assert(std::filesystem::is_directory(FirstFrameProgressPath));
        resetProgress();
    }
    std::cout << "WP1374_FIRST_FRAME_HOST_PASS modes=4 actual_helpers_wait_present=1 bounded=1 no_fake_completion=1\n";
}
