#include "RsxRenderDevice.hpp"

#include <cstdint>
#include <cstdio>

#include <sys/systime.h>

namespace
{
    constexpr std::uint32_t FrameCount = 4;
    constexpr std::uint64_t MinimumElapsedUsecs = 90'000;

    bool fileExists(const char* path)
    {
        std::FILE* const file = std::fopen(path, "rb");
        if (file == nullptr)
            return false;
        static_cast<void>(std::fclose(file));
        return true;
    }

    bool verifyProtectedShadowConsumer(
        OpenMWPS3::Rsx::RsxRenderDevice& device)
    {
        using namespace OpenMWPS3;
        const Renderer::CombinedLoadConfiguration maximumLoad {
            Renderer::CombinedLoadInputProfile::DualMove, 30, 2,
            Renderer::StereoPresentationMode::FramePacked
        };
        if (!Renderer::configureCombinedLoadPerformance(maximumLoad))
            return false;
        for (std::uint64_t frame = 0; frame < 4; ++frame)
        {
            const std::uint64_t base = 1'000U + frame * 40'000U;
            if (!Renderer::recordCombinedLoadInputSample(
                    base, base, 2, true)
                || !Renderer::recordCombinedLoadFrameBegin(base + 10U))
                return false;
            static_cast<void>(Renderer::recordCombinedLoadFramePresent(
                base + 500U, base + 1'000U, 0));
        }
        const Renderer::CombinedLoadPerformanceStats performance
            = Renderer::combinedLoadPerformanceStats();
        const auto request = [](std::uint8_t cascade)
        {
            return Renderer::NativeShadowCascadeRequest {
                {
                    Renderer::NativeFrameTextureRole::ShadowCascade,
                    0x1000U + cascade,
                    static_cast<std::uint32_t>(29U + cascade),
                    cascade,
                },
                1024,
                1024,
            };
        };
        const bool admitted = device.shouldRenderShadowCascade(request(0))
            && device.shouldRenderShadowCascade(request(1));
        const bool suppressed = !device.shouldRenderShadowCascade(request(2));
        const Rsx::NativeFrameLifecycleStats frameStats
            = device.frameLifecycleStats();
        return performance.currentQualityTier
                == Renderer::CombinedLoadQualityTier::ProtectGameplay
            && admitted && suppressed
            && frameStats.shadowAdmissionRequests == 3
            && frameStats.shadowPassesSuppressed == 1;
    }

    bool verifyStereoComposition(
        OpenMWPS3::Renderer::DisplayProfile profile,
        OpenMWPS3::Renderer::StereoPresentationMode mode,
        const char* modeName, std::uint8_t expectedPresentationsPerSecond,
        std::uint32_t expectedPresentations)
    {
        using namespace OpenMWPS3;
        const Renderer::CombinedLoadConfiguration configuration {
            Renderer::CombinedLoadInputProfile::DualMove, 30, 2, mode
        };
        Renderer::clearCombinedLoadPerformance();
        Rsx::RsxRenderDevice device;
        if (!Renderer::configureCombinedLoadPerformance(configuration)
            || !device.setDisplayProfile(
                profile, Renderer::StereoDepthDefaultStep)
            || !device.initialize())
        {
            std::printf(
                "OPENMW_PS3_STEREO_PROBE_RESULT mode=%s passed=0 "
                "stage=initialize\n",
                modeName);
            device.shutdown();
            Renderer::clearCombinedLoadPerformance();
            return false;
        }

        const std::int64_t started = sysGetSystemTime();
        std::uint32_t pairsPresented = 0;
        bool rendered = started >= 0;
        for (std::uint32_t pair = 0;
             rendered && pair < FrameCount; ++pair)
        {
            const std::int64_t inputUsecs = sysGetSystemTime();
            rendered = inputUsecs >= 0
                && Renderer::recordCombinedLoadInputSample(
                    static_cast<std::uint64_t>(inputUsecs),
                    static_cast<std::uint64_t>(inputUsecs), 2, true)
                && device.beginFrame() && device.presentFrame();
            if (rendered)
                ++pairsPresented;
        }
        const std::int64_t finished = sysGetSystemTime();
        const Renderer::CombinedLoadPerformanceStats performance
            = device.combinedLoadPerformanceStats();
        const Rsx::PresentationCadenceStats cadence
            = device.presentationCadenceStats();
        const Rsx::PresentationFilterStats filter
            = device.presentationFilterStats();
        const Rsx::NativeFrameLifecycleStats lifecycle
            = device.frameLifecycleStats();
        const Renderer::NativeFrameSurface surface = device.frameSurface();
        const std::uint64_t elapsedUsecs
            = started >= 0 && finished >= started
            ? static_cast<std::uint64_t>(finished - started) : 0;
        const bool passed = rendered && surface.width == 1280
            && surface.height == 720 && pairsPresented == FrameCount
            && performance.configured && performance.requiredMaximumLoad
            && performance.inputSamples == FrameCount
            && performance.frameBegins == FrameCount
            && performance.framesPresented == FrameCount
            && performance.completeMeasurements == FrameCount - 1U
            && performance.requiredMeasurements == FrameCount - 1U
            && performance.rejectedFrameSamples == 0
            && lifecycle.framesBegun == FrameCount
            && lifecycle.framesPresented == FrameCount
            && lifecycle.rejectedRequests == 0
            && cadence.targetPresentationsPerSecond
                == expectedPresentationsPerSecond
            && cadence.planRequests == expectedPresentations
            && cadence.rejectedRequests == 0
            && filter.frameRequests == expectedPresentations
            && filter.disabledFrames == expectedPresentations
            && filter.filteredFrames == 0 && filter.rejectedFrames == 0
            && elapsedUsecs >= MinimumElapsedUsecs;

        std::printf(
            "OPENMW_PS3_STEREO_PROBE_RESULT mode=%s passed=%u "
            "rendered=%u surface=%ux%u pairs=%u presentations=%u "
            "filter_requests=%u required=%u measured=%llu "
            "target_fps=%u cadence_rejected=%u lifecycle_rejected=%u "
            "elapsed_us=%llu minimum_elapsed_us=%llu\n",
            modeName, passed ? 1U : 0U, rendered ? 1U : 0U,
            static_cast<unsigned int>(surface.width),
            static_cast<unsigned int>(surface.height),
            static_cast<unsigned int>(pairsPresented),
            static_cast<unsigned int>(cadence.planRequests),
            static_cast<unsigned int>(filter.frameRequests),
            performance.requiredMaximumLoad ? 1U : 0U,
            static_cast<unsigned long long>(
                performance.requiredMeasurements),
            static_cast<unsigned int>(
                cadence.targetPresentationsPerSecond),
            static_cast<unsigned int>(cadence.rejectedRequests),
            static_cast<unsigned int>(lifecycle.rejectedRequests),
            static_cast<unsigned long long>(elapsedUsecs),
            static_cast<unsigned long long>(MinimumElapsedUsecs));
        device.shutdown();
        Renderer::clearCombinedLoadPerformance();
        return passed;
    }
}

int main()
{
    using namespace OpenMWPS3;

    const bool runSideBySide = fileExists(
        "/dev_hdd0/game/OMWP00010/USRDIR/wp893-side-by-side.enabled");
    const bool runFrameSequential = fileExists(
        "/dev_hdd0/game/OMWP00010/USRDIR/wp893-frame-sequential.enabled");
    if (runSideBySide || runFrameSequential)
    {
        const bool passed = runSideBySide
            ? verifyStereoComposition(
                Renderer::DisplayProfile::SideBySide1080p30,
                Renderer::StereoPresentationMode::SideBySide,
                "side_by_side", 30, FrameCount)
            : verifyStereoComposition(
                Renderer::DisplayProfile::FrameSequential720p30,
                Renderer::StereoPresentationMode::FrameSequential,
                "frame_sequential", 60, FrameCount * 2U);
        std::printf(
            "OPENMW_PS3_COMBINED_PROBE_RESULT passed=%u mono=0 "
            "side_by_side=%u frame_sequential=%u\n",
            passed ? 1U : 0U,
            runSideBySide && passed ? 1U : 0U,
            runFrameSequential && passed ? 1U : 0U);
        if (!passed)
        {
            std::printf(
                "OPENMW_PS3_COMBINED_PROBE_FAIL stage=stereo\n");
            return 4;
        }
        std::printf("OPENMW_PS3_COMBINED_PROBE_END failures=0\n");
        return 0;
    }

    const Renderer::CombinedLoadConfiguration configuration {
        Renderer::CombinedLoadInputProfile::Gamepad, 30, 0,
        Renderer::StereoPresentationMode::Mono
    };

    std::printf(
        "OPENMW_PS3_COMBINED_PROBE_BEGIN schema=1 profile=gamepad "
        "display=1080p30 frames=%u\n",
        static_cast<unsigned int>(FrameCount));
    Rsx::RsxRenderDevice device;
    const bool qualityConsumer = verifyProtectedShadowConsumer(device);
    Renderer::clearCombinedLoadPerformance();
    if (!qualityConsumer
        || !Renderer::configureCombinedLoadPerformance(configuration))
    {
        std::printf("OPENMW_PS3_COMBINED_PROBE_FAIL stage=configure\n");
        return 1;
    }

    if (!device.setDisplayProfile(Renderer::DisplayProfile::FullHd1080p30,
            Renderer::StereoDepthDefaultStep)
        || !device.initialize())
    {
        std::printf("OPENMW_PS3_COMBINED_PROBE_FAIL stage=initialize\n");
        device.shutdown();
        Renderer::clearCombinedLoadPerformance();
        return 2;
    }

    const std::int64_t started = sysGetSystemTime();
    std::uint32_t framesPresented = 0;
    bool rendered = started >= 0;
    for (std::uint32_t frame = 0; rendered && frame < FrameCount; ++frame)
    {
        const std::int64_t inputUsecs = sysGetSystemTime();
        rendered = inputUsecs >= 0
            && Renderer::recordCombinedLoadInputSample(
                static_cast<std::uint64_t>(inputUsecs),
                static_cast<std::uint64_t>(inputUsecs), 0, true)
            && device.beginFrame() && device.presentFrame();
        if (rendered)
            ++framesPresented;
    }
    const std::int64_t finished = sysGetSystemTime();
    const Renderer::CombinedLoadPerformanceStats performance
        = device.combinedLoadPerformanceStats();
    const Rsx::PresentationCadenceStats cadence
        = device.presentationCadenceStats();
    const Renderer::NativeFrameSurface surface = device.frameSurface();
    const std::uint64_t elapsedUsecs
        = started >= 0 && finished >= started
        ? static_cast<std::uint64_t>(finished - started) : 0;
    const bool passed = rendered && surface.width == 1920
        && surface.height == 1080 && framesPresented == FrameCount
        && performance.configured && !performance.requiredMaximumLoad
        && performance.inputSamples == FrameCount
        && performance.frameBegins == FrameCount
        && performance.framesPresented == FrameCount
        && performance.completeMeasurements == FrameCount - 1U
        && performance.requiredMeasurements == 0
        && performance.rejectedFrameSamples == 0
        && performance.currentQualityTier
            == Renderer::CombinedLoadQualityTier::Full
        && cadence.targetPresentationsPerSecond == 30
        && cadence.rejectedRequests == 0
        && elapsedUsecs >= MinimumElapsedUsecs;

    std::printf(
        "OPENMW_PS3_COMBINED_MONO_RESULT passed=%u rendered=%u "
        "quality_consumer=%u "
        "surface=%ux%u frames=%u input_samples=%llu frame_begins=%llu "
        "complete=%llu required=%u measured=%llu rejected=%llu tier=%u "
        "target_fps=%u cadence_rejected=%u elapsed_us=%llu "
        "minimum_elapsed_us=%llu\n",
        passed ? 1U : 0U,
        rendered ? 1U : 0U,
        qualityConsumer ? 1U : 0U,
        static_cast<unsigned int>(surface.width),
        static_cast<unsigned int>(surface.height),
        static_cast<unsigned int>(framesPresented),
        static_cast<unsigned long long>(performance.inputSamples),
        static_cast<unsigned long long>(performance.frameBegins),
        static_cast<unsigned long long>(performance.completeMeasurements),
        performance.requiredMaximumLoad ? 1U : 0U,
        static_cast<unsigned long long>(performance.requiredMeasurements),
        static_cast<unsigned long long>(performance.rejectedFrameSamples),
        static_cast<unsigned int>(performance.currentQualityTier),
        static_cast<unsigned int>(cadence.targetPresentationsPerSecond),
        static_cast<unsigned int>(cadence.rejectedRequests),
        static_cast<unsigned long long>(elapsedUsecs),
        static_cast<unsigned long long>(MinimumElapsedUsecs));
    device.shutdown();
    Renderer::clearCombinedLoadPerformance();
    if (!passed)
    {
        std::printf("OPENMW_PS3_COMBINED_PROBE_FAIL stage=contract\n");
        return 3;
    }

    std::printf(
        "OPENMW_PS3_COMBINED_PROBE_RESULT passed=1 mono=1 "
        "side_by_side=0 frame_sequential=0\n");
    std::printf("OPENMW_PS3_COMBINED_PROBE_END failures=0\n");
    return 0;
}
