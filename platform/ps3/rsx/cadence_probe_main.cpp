#include "RsxRenderDevice.hpp"

#include <cstdint>
#include <cstdio>

#include <sys/systime.h>

int main()
{
    using namespace OpenMWPS3;

    constexpr std::uint32_t FrameCount = 4;
    constexpr std::uint64_t MinimumElapsedUsecs = 90'000;

    std::printf(
        "OPENMW_PS3_CADENCE_PROBE_BEGIN schema=1 profile=1080p30 frames=%u\n",
        static_cast<unsigned int>(FrameCount));

    Rsx::RsxRenderDevice device;
    if (!device.setDisplayProfile(Renderer::DisplayProfile::FullHd1080p30,
            Renderer::StereoDepthDefaultStep)
        || !device.initialize())
    {
        std::printf("OPENMW_PS3_CADENCE_PROBE_FAIL stage=initialize\n");
        device.shutdown();
        return 1;
    }

    const std::int64_t started = sysGetSystemTime();
    Rsx::ProbeResult render;
    const bool rendered = started >= 0
        && device.runClearTriangleProbe(FrameCount, render);
    const std::int64_t finished = sysGetSystemTime();
    const Rsx::PresentationCadenceStats cadence
        = device.presentationCadenceStats();
    const Renderer::NativeFrameSurface surface = device.frameSurface();
    const std::uint64_t elapsedUsecs
        = started >= 0 && finished >= started
        ? static_cast<std::uint64_t>(finished - started) : 0;
    const bool passed = rendered && surface.width == 1920
        && surface.height == 1080
        && render.framesPresented == FrameCount
        && cadence.targetPresentationsPerSecond == 30
        && cadence.planRequests == FrameCount
        && cadence.waitRequests != 0
        && cadence.sleptUsecs != 0
        && cadence.rejectedRequests == 0
        && elapsedUsecs >= MinimumElapsedUsecs;

    std::printf(
        "OPENMW_PS3_CADENCE_PROBE_RESULT passed=%u rendered=%u "
        "surface=%ux%u frames=%u target_fps=%u plans=%u waits=%u "
        "slept_us=%llu overruns=%u missed_slots=%llu clock_resets=%u "
        "rejected=%u elapsed_us=%llu minimum_elapsed_us=%llu\n",
        passed ? 1U : 0U,
        rendered ? 1U : 0U,
        static_cast<unsigned int>(surface.width),
        static_cast<unsigned int>(surface.height),
        static_cast<unsigned int>(render.framesPresented),
        static_cast<unsigned int>(cadence.targetPresentationsPerSecond),
        static_cast<unsigned int>(cadence.planRequests),
        static_cast<unsigned int>(cadence.waitRequests),
        static_cast<unsigned long long>(cadence.sleptUsecs),
        static_cast<unsigned int>(cadence.overrunEvents),
        static_cast<unsigned long long>(cadence.missedSlots),
        static_cast<unsigned int>(cadence.clockResets),
        static_cast<unsigned int>(cadence.rejectedRequests),
        static_cast<unsigned long long>(elapsedUsecs),
        static_cast<unsigned long long>(MinimumElapsedUsecs));
    device.shutdown();
    if (!passed)
    {
        std::printf("OPENMW_PS3_CADENCE_PROBE_FAIL stage=contract\n");
        return 2;
    }
    std::printf("OPENMW_PS3_CADENCE_PROBE_END failures=0\n");
    return 0;
}
