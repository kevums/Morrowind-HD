#include "RsxRenderDevice.hpp"
#include <cstdio>

#ifndef OPENMW_PS3_FIRST_PERSON_PROBE_PROFILE
#define OPENMW_PS3_FIRST_PERSON_PROBE_PROFILE 0
#endif

int main()
{
    using namespace OpenMWPS3;
    constexpr auto profile = static_cast<Renderer::DisplayProfile>(OPENMW_PS3_FIRST_PERSON_PROBE_PROFILE);
    std::printf("OPENMW_PS3_WP1326_PROBE_BEGIN profile=%u\n", unsigned(profile));
    Rsx::RsxRenderDevice device;
    if (!device.setDisplayProfile(profile, Renderer::StereoDepthDefaultStep) || !device.initialize())
    {
        std::printf("OPENMW_PS3_WP1326_PROBE_END passed=0 stage=initialize\n");
        return 1;
    }
#if defined(OPENMW_PS3_COLOR_VISIBILITY_PROBE)
    const bool passed = device.runColorVisibilityProbe();
    constexpr const char* stage = "color_visibility";
#else
    const bool passed = device.runFirstPersonDepthProbe();
    constexpr const char* stage = "depth_targets";
#endif
    device.shutdown();
    std::printf("OPENMW_PS3_WP1326_PROBE_END passed=%u stage=%s\n", passed ? 1U : 0U, stage);
    return passed ? 0 : 2;
}
