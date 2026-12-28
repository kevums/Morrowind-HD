#include "platform/ps3/renderer/NearbyRenderDiagnostic.hpp"
#include <cstdio>
#include <cstdlib>

void require(bool condition, const char* message)
{
    if (!condition) { std::fprintf(stderr, "%s\n", message); std::exit(1); }
}

int main()
{
    using Policy = OpenMWPS3::Renderer::NearbyRenderDiagnostic;
    require(Policy::isMainSceneCamera(true, true, "SceneCam"), "primary intermediate scene excluded");
    require(!Policy::isMainSceneCamera(false, true, "SceneCam"), "orthographic scene accepted");
    require(!Policy::isMainSceneCamera(true, false, "SceneCam"), "nonprimary camera accepted");
    require(!Policy::isMainSceneCamera(true, true, "Reflection"), "unrelated camera accepted");
    OpenMWPS3::Renderer::NearbyRenderDiagnostic diagnostic;
    diagnostic.reset(false);
    diagnostic.beginFrame(1);
    require(!diagnostic.observeTerrain(true, true, 1), "disabled diagnostic armed");
    diagnostic.reset(true);
    require(!diagnostic.observeTerrain(true, true, 1), "inactive frame armed");
    for (unsigned frame = 1; frame <= 8; ++frame)
    {
        diagnostic.beginFrame(frame);
        require(!diagnostic.observeTerrain(false, true, 100), "orthographic map armed");
        require(!diagnostic.observeTerrain(true, false, 100), "nonprimary camera armed");
        require(!diagnostic.observeTerrain(true, true, 0), "unsubmitted terrain armed");
        require(diagnostic.observeTerrain(true, true, 1), "main terrain not counted");
        require(!diagnostic.observeTerrain(true, true, 1), "second eye counted as another frame");
        require(diagnostic.mainTerrainFrames == frame, "frame count differs");
        if (frame < 8) require(!diagnostic.takeCaptureRequest(), "capture too early");
    }
    diagnostic.beginFrame(9);
    require(!diagnostic.takeCaptureRequest(), "capture on a frame with no terrain");
    diagnostic.observeTerrain(true, true, 1);
    diagnostic.active = false;
    require(diagnostic.takeCaptureRequest(), "completed frame cannot capture");
    require(!diagnostic.takeCaptureRequest(), "capture repeated");
    diagnostic.reset(true);
    require(diagnostic.mainTerrainFrames == 0 && !diagnostic.captureAttempted, "reset retained prior capture");
    for (unsigned i = 0; i < 1024; ++i)
        require(diagnostic.beginObservation(), "observation cap reached early");
    require(!diagnostic.beginObservation(), "unready scene exceeds observation cap");
    diagnostic.reset(true);
    for (unsigned i = 1; i <= 96; ++i)
        require(Policy::reserve(diagnostic.passSamples, 96) == i, "sample sequence differs");
    require(Policy::reserve(diagnostic.passSamples, 96) == 0, "sample limit exceeded");
    require(!diagnostic.beginObservation(), "census continues after log cap");
    diagnostic.reset(true);
    diagnostic.mainTerrainFrames = 16;
    require(!diagnostic.beginObservation(), "census continues after main frame cap");
    diagnostic.reset(false);
    require(!diagnostic.beginObservation(), "disabled observation allowed");
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 6, 1), "disabled skip report allowed");
    diagnostic.reset(true);
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 6, 1), "inactive skip report allowed");
    diagnostic.beginFrame(267);
    require(!diagnostic.takeFirstTerrainSkipRequest(false, 36, 1), "map consumed first skip report");
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 0, 1), "cabin consumed first skip report");
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 6, 0), "successful pass consumed skip report");
    require(diagnostic.takeFirstTerrainSkipRequest(true, 6, 1), "first terrain failure not reported");
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 6, 1), "repeated failed finish exceeded report limit");
    diagnostic.reset(true);
    diagnostic.beginFrame(1);
    require(diagnostic.takeFirstTerrainSkipRequest(true, 6, 1), "reset retained previous skip report");
    diagnostic.reset(true);
    diagnostic.beginFrame(1);
    diagnostic.observeTerrain(true, true, 10);
    require(!diagnostic.takeFirstTerrainSkipRequest(true, 10, 1), "later failure misreported as initial pass");
    diagnostic.reset(true);
    int drawable = 0, secondDrawable = 0, callbackType = 0;
    const Policy::RejectionIdentity identity{6, &drawable, &callbackType, 10};
    require(diagnostic.reserveRejectionDetail(identity) == 1, "first rejection detail missing");
    for (unsigned i = 0; i < 100; ++i)
        require(diagnostic.reserveRejectionDetail(identity) == 0, "duplicate rejection consumed detail budget");
    require(diagnostic.reserveRejectionDetail({6, &secondDrawable, &callbackType, 10}) == 2,
        "a second drawable with the same rejection reason disappeared");
    require(diagnostic.reserveRejectionDetail({13, &drawable, &callbackType, 10}) == 3,
        "a changed failure on the same drawable disappeared");
    for (unsigned i = 4; i <= 32; ++i)
        require(diagnostic.reserveRejectionDetail({i + 100, nullptr, nullptr, 0}) == i, "unique detail sequence differs");
    require(diagnostic.reserveRejectionDetail({999, nullptr, nullptr, 0}) == 0, "unique detail budget exceeded");
    diagnostic.reset(true);
    require(diagnostic.reserveRejectionDetail(identity) == 1, "reset retained prior rejection identities");
    std::puts("WP1299_NEARBY_CAPTURE_POLICY passed=1 primary_scene_required=1 eyes_count_as_one_frame=1 observation_bounded=1");
}
