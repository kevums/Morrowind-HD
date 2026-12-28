#include "platform/ps3/renderer/NativeFirstPersonTargets.hpp"
#include <iostream>

int main()
{
    using OpenMWPS3::Renderer::firstPersonDepthLayout;
    const auto mono720 = firstPersonDepthLayout(1280, 720, false);
    const auto stereo720 = firstPersonDepthLayout(1280, 720, true);
    const auto mono1080 = firstPersonDepthLayout(1920, 1080, false);
    const auto stereo1080 = firstPersonDepthLayout(1920, 1080, true);
    if (!mono720.valid || mono720.pitch != 5120 || mono720.totalBytes != 7372800
        || !stereo720.valid || stereo720.totalBytes != 11059200 || stereo720.opaqueSurfaces != 2
        || !mono1080.valid || mono1080.totalBytes != 16588800
        || !stereo1080.valid || stereo1080.totalBytes != 24883200
        || firstPersonDepthLayout(0, 720, false).valid
        || firstPersonDepthLayout(4096, 4096, true).valid
        || firstPersonDepthLayout(4097, 720, false).valid)
        return 1;
    const auto aligned = firstPersonDepthLayout(1279, 719, true);
    if (!aligned.valid || aligned.pitch != 5120 || aligned.totalBytes != 11043840)
        return 2;
    std::cout << "WP1326_DEPTH_BUDGET_PASS mono720=7372800 stereo720=11059200 mono1080=16588800 stereo1080=24883200\n";
}
