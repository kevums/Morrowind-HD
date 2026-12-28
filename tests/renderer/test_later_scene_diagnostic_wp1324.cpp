#include "platform/ps3/renderer/NearbyRenderDiagnostic.hpp"
#include "platform/ps3/renderer/LaterSceneDiagnostic.hpp"
#include <cstdio>
#include <cstdlib>

static void require(bool value, const char* message)
{
    if (!value) { std::fprintf(stderr, "%s\n", message); std::exit(1); }
}

int main()
{
    using namespace OpenMWPS3::Renderer;
    NearbyRenderDiagnostic early;
    LaterSceneDiagnostic late;
    early.reset(true);
    late.reset(true);
    for (unsigned frame = 1; frame <= 16; ++frame)
    {
        early.beginFrame(frame);
        require(early.beginObservation(), "original window closed early");
        require(late.beginPass(frame, true, true, early.mainTerrainFrames, early.lastMainTerrainFrame) == 0,
            "late observation overlaps the original window");
        early.observeTerrain(true, true, 10);
        require(early.takeCaptureRequest() == (frame == 8), "original eighth-frame image changed");
    }
    require(!early.beginObservation(), "original window exceeded sixteen");
    unsigned captures = 0;
    for (unsigned frame = 17; frame <= 300; ++frame)
    {
        early.beginFrame(frame);
        require(late.beginPass(frame, false, true, 16, 16) == 0, "inactive frame counted");
        require(late.beginPass(frame, true, false, 16, 16) == 0, "map/UI/reflection counted");
        require(late.beginPass(frame, true, true, 15, 16) == 0, "incomplete original window counted");
        const auto ordinal = late.beginPass(frame, true, true, 16, 16);
        require(late.beginPass(frame, true, true, 16, 16) == 0, "second eye counted twice");
        require(early.mainTerrainFrames == 16 && early.lastMainTerrainFrame == 16,
            "later observation changed original state");
        if (ordinal != 0)
        {
            require(frame - 16 == LaterSceneDiagnostic::SamplePasses[ordinal - 1], "wrong later frame");
            late.finishPass(frame, ordinal, false);
            require(late.takeCaptureRequest(frame) == 0, "failed/unsubmitted terrain captured");
            late.finishPass(frame, ordinal + 1, true);
            require(late.takeCaptureRequest(frame) == 0, "wrong ordinal armed");
            late.finishPass(frame, ordinal, true);
            require(late.takeCaptureRequest(frame) == ordinal, "completed frame missing");
            require(late.takeCaptureRequest(frame) == 0, "duplicate capture");
            ++captures;
        }
    }
    require(captures == 3 && late.postWindowMainPasses == 192, "later budget not bounded");
    late.reset(true);
    for (unsigned frame = 17; frame <= 48; ++frame)
        late.finishPass(frame, late.beginPass(frame, true, true, 16, 16), true);
    require(late.takeCaptureRequest(49) == 0 && late.takeCaptureRequest(48) == 0, "stale image request retained");
    late.reset(false);
    require(late.postWindowMainPasses == 0 && late.beginPass(100, true, true, 16, 16) == 0,
        "disabled/reset diagnostic retained work");
    std::puts("WP1324_LATER_SCENE_POLICY_PASS original_window=16 original_capture=8 later_passes=32,96,192");
}
