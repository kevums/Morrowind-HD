#include "RsxWaitFixture.hpp"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>

using namespace OpenMWPS3::Rsx;

static void reset()
{
    gSleeps = gClockCalls = gStatusReads = gResets = 0;
    gCompleteAt = 0;
    gInterruptAt = 0;
    gFlipResult = 0;
    gNow = 0;
    gClockError = gClockRollback = gFlushInterrupt = false;
    gLabel = 0x11223344;
    gExpectedLabel = 0;
    gEvents.clear();
    rsxWaitTraceSequence = 0;
    rsxFirstPresentationTraced = false;
    std::filesystem::remove(RsxWaitTracePath);
}

static std::string trace()
{
    std::ifstream file(RsxWaitTracePath);
    return std::string(std::istreambuf_iterator<char>(file), {});
}

static RsxRenderDevice device(unsigned profile)
{
    RsxRenderDevice result;
    result.mDisplayProfile = profile;
    result.mStereoMode = profile == 2 ? 1 : 0;
    result.mConfiguredVideoResolution = profile == 2 ? 0x81 : 2;
    return result;
}

int main()
{
    for (unsigned profile : {0U, 2U})
    {
        reset();
        auto d = device(profile);
        d.mFlipPending = false;
        d.waitForFlip();
        d.mContext = nullptr;
        d.waitForIdle();
        assert(gEvents.empty() && gStatusReads == 0 && gClockCalls == 0 && trace().empty());

        for (bool idle : {false, true})
        {
            reset(); d = device(profile); gCompleteAt = 20;
            if (idle) d.waitForIdle(); else d.waitForFlip();
            assert(gSleeps == 20 && gClockCalls == 0 && trace().empty());
            assert(gEvents == (idle ? "LF" : "R"));
            assert(gStatusReads == (idle ? 0U : 21U));
            assert(gResets == (idle ? 0U : 1U));
            assert(idle ? gLabel == 7 && d.mCompletionValue == 8 : !d.mFlipPending);

            reset(); d = device(profile); gCompleteAt = 5000;
            if (idle) d.waitForIdle(); else d.waitForFlip();
            assert(gSleeps == 5000 && rsxWaitTraceSequence == 2);
            auto text = trace();
            assert(text.find("phase=stalled") != std::string::npos);
            assert(text.find("phase=resumed") != std::string::npos);
            assert(text.find(idle ? "kind=idle" : "kind=flip") != std::string::npos);
            assert(text.find(profile == 2 ? "resolution=0x81" : "resolution=0x02") != std::string::npos);
            assert(text.find(idle ? "expected=7 observed=287454020" : "expected=0 observed=5") != std::string::npos);
            assert(text.find(idle ? "phase=resumed expected=7 observed=7" : "phase=resumed expected=0 observed=0") != std::string::npos);
            assert(gStatusReads == (idle ? 0U : 5001U));
            assert(gEvents == (idle ? "LF" : "R"));

            reset(); d = device(profile); gCompleteAt = 10000; gInterruptAt = 5000;
            bool interrupted = false;
            try { if (idle) d.waitForIdle(); else d.waitForFlip(); }
            catch (const ObservationStop&) { interrupted = true; }
            assert(interrupted && gSleeps == 5000 && gResets == 0);
            assert(d.mFlipPending && gLabel != gExpectedLabel);
            text = trace();
            assert(text.find("phase=stalled") != std::string::npos);
            assert(text.find("phase=resumed") == std::string::npos);
            assert(rsxWaitTraceSequence == 1); // Still waiting; no fake success.

            reset(); d = device(profile); gCompleteAt = 5000; gClockError = true;
            if (idle) d.waitForIdle(); else d.waitForFlip();
            assert(gSleeps == 5000 && trace().empty());

            reset(); d = device(profile); gCompleteAt = 7000; gClockRollback = true;
            if (idle) d.waitForIdle(); else d.waitForFlip();
            assert(gSleeps == 7000 && rsxWaitTraceSequence == 2);
            assert(trace().find("sampled_elapsed_us=-") == std::string::npos);

            // A failed file open must neither exit the wait nor retry on every poll.
            reset(); d = device(profile); gCompleteAt = 5000;
            std::filesystem::create_directory(RsxWaitTracePath);
            if (idle) d.waitForIdle(); else d.waitForFlip();
            assert(gSleeps == 5000 && rsxWaitTraceSequence == 2);
            assert(std::filesystem::is_directory(RsxWaitTracePath));
            std::filesystem::remove(RsxWaitTracePath);
        }

        reset(); d = device(profile); d.mFlipPending = false;
        assert(d.present() && d.mFlipPending && d.mRenderIndex == 1);
        assert(gEvents == "PGFW" && rsxWaitTraceSequence == 6);
        assert(trace().find("phase=wait_flip_command_queued") != std::string::npos);
        auto first = trace();
        assert(d.present() && d.mRenderIndex == 0 && gEvents == "PGFWPGFW");
        assert(trace() == first); // No per-frame file traffic.

        reset(); d = device(profile); d.mPace = false; d.mFlipPending = false;
        assert(!d.present() && !d.mFlipPending && gEvents == "P");
        assert(trace().find("phase=pace_failed") != std::string::npos);

        reset(); d = device(profile); gFlipResult = -1; d.mFlipPending = false;
        assert(!d.present() && !d.mFlipPending && gEvents == "PG");
        assert(trace().find("phase=flip_return expected=0 observed=4294967295") != std::string::npos);

        reset(); d = device(profile); gFlushInterrupt = true; d.mFlipPending = false;
        bool interrupted = false;
        try { d.present(); } catch (const ObservationStop&) { interrupted = true; }
        assert(interrupted && !d.mFlipPending && gEvents == "PGF");
        assert(trace().find("phase=flush_begin") != std::string::npos);
        assert(trace().find("phase=flush_complete") == std::string::npos);

        reset(); d = device(profile);
        for (unsigned n = 0; n < 40; ++n)
        {
            gSleeps = 0; gCompleteAt = 5000; d.mFlipPending = true;
            d.waitForFlip();
        }
        auto text = trace();
        assert(rsxWaitTraceSequence == 64 && text.find("sequence=65") == std::string::npos);
        assert(std::count(text.begin(), text.end(), '\n') == 64);
        const auto clockCalls = gClockCalls;
        gSleeps = 0; gCompleteAt = 5000; d.mFlipPending = true;
        d.waitForFlip();
        assert(gClockCalls == clockCalls && !d.mFlipPending);
    }
    std::cout << "WP1372_WAIT_HOST_PASS modes=2 actual_wait_methods=1 unsignaled_fences_retained=1 first_present_order=1 trace_bounded=1\n";
}
