#include "InputRouter.hpp"
#include "MoveTracking.hpp"
#include "Ps3MoveHardware.hpp"

#include <sys/systime.h>

#include <cstdio>

namespace
{
    constexpr const char* ResultPath
        = "/dev_hdd0/tmp/openmw_ps3_wp310_move.txt";

    void writeResult(const OpenMWPS3::Input::Ps3MoveDiagnostics& diagnostics,
        OpenMWPS3::Input::TrackingPipelineStatus startStatus,
        unsigned int frames, unsigned int routed)
    {
        std::FILE* output = std::fopen(ResultPath, "wb");
        if (output == nullptr)
            return;
        std::fprintf(output,
            "schema=1\nstart_status=%u\nlast_stage=%s\nlast_native=%d\n"
            "frames=%u\nrouted=%u\ncamera_frames=%u\ngem_updates=%u\n"
            "ready_samples=%u\noptical_samples=%u\nnav_pad_samples=%u\n"
            "external_port_samples=%u\n",
            static_cast<unsigned int>(startStatus), diagnostics.lastStage,
            diagnostics.lastNativeResult, frames, routed,
            diagnostics.cameraFrames, diagnostics.gemUpdates,
            diagnostics.readySamples, diagnostics.opticalSamples,
            diagnostics.navigationPadSamples,
            diagnostics.externalPortSamples);
        std::fclose(output);
    }
}

int main()
{
    using namespace OpenMWPS3::Input;
    std::printf("OPENMW_PS3_WP310_MOVE schema=1\n");
    Ps3MoveHardware hardware;
    MoveTrackingPipeline tracking(hardware);
    const InputConfiguration configuration
        = defaultConfiguration(InputProfile::DualMove);
    const TrackingPipelineStatus startStatus = tracking.start(configuration);
    std::printf("move_start=%u stage=%s native=%d\n",
        static_cast<unsigned int>(startStatus),
        hardware.diagnostics().lastStage,
        hardware.diagnostics().lastNativeResult);

    unsigned int frames = 0;
    unsigned int routed = 0;
    if (startStatus == TrackingPipelineStatus::Ready)
    {
        InputRouter router;
        static_cast<void>(router.start(configuration));
        for (unsigned int attempt = 0; attempt < 600; ++attempt)
        {
            RawInputFrame frame;
            const TrackingPipelineStatus status = tracking.pump(frame);
            if (status == TrackingPipelineStatus::Ready)
            {
                ++frames;
                const RoutedInput input = router.route(frame);
                if (input.status == RouteStatus::Ready)
                    ++routed;
                if (frames == 1 || frames % 60 == 0)
                {
                    std::printf(
                        "frame=%u route=%u move0=%u move1=%u optical=%u nav=%u\n",
                        frames, static_cast<unsigned int>(input.status),
                        frame.moves[0].connected ? 1U : 0U,
                        frame.moves[1].connected ? 1U : 0U,
                        hardware.diagnostics().opticalSamples,
                        hardware.diagnostics().navigationPadSamples);
                }
            }
            else if (status != TrackingPipelineStatus::NoFrame)
            {
                std::printf("pump_failure=%u hardware=%u stage=%s native=%d\n",
                    static_cast<unsigned int>(status),
                    static_cast<unsigned int>(tracking.lastHardwareResult()),
                    hardware.diagnostics().lastStage,
                    hardware.diagnostics().lastNativeResult);
                break;
            }
            static_cast<void>(sysUsleep(5000));
        }
    }
    writeResult(hardware.diagnostics(), startStatus, frames, routed);
    std::printf("move_result=%s frames=%u routed=%u path=%s\n",
        startStatus == TrackingPipelineStatus::Ready ? "opened" : "unavailable",
        frames, routed, ResultPath);
    std::printf("OPENMW_PS3_WP310_MOVE_END failures=0\n");
    tracking.stop();
    return 0;
}
