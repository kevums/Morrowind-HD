#include "Ps3PreGameRuntime.hpp"

#include "../input/GameplayConfigurationBinding.hpp"

#if defined(OPENMW_PS3_PREGAME_TES3MP_STARTUP)
#include "../multiplayer/Tes3mpSession.hpp"
#endif

#include <cstdio>

#ifndef OPENMW_PS3_TES3MP_SERVER_HOST
#define OPENMW_PS3_TES3MP_SERVER_HOST "127.0.0.1"
#endif

#ifndef OPENMW_PS3_TES3MP_SERVER_PORT
#define OPENMW_PS3_TES3MP_SERVER_PORT 25565
#endif

namespace
{
    constexpr const char* ResultPath
        = "/dev_hdd0/tmp/openmw_ps3_wp350_pregame.txt";

    bool writeResult(
        const OpenMWPS3::Frontend::Ps3PreGameRuntimeResult& result,
        bool runtimeBound)
    {
        using namespace OpenMWPS3::Input;
        std::FILE* output = std::fopen(ResultPath, "wb");
        if (output == nullptr)
            return false;
        const int written = std::fprintf(output,
            "schema=2\nprofile=%u\ndominant_hand=%u\ntracked_hand=%u\n"
            "look_mode=%u\nphase=%u\nload_status=%u\nload_native=%d\n"
            "load_bytes=%u\nsave_status=%u\nsave_native=%d\n"
            "save_bytes=%u\ntracking_status=%u\nmove_stage=%s\n"
            "move_native=%d\nframes=%u\nrender_hash=%016llx\n"
            "handoff_ready=%u\nhandoff_configuration_valid=%u\n"
            "handoff_profile=%u\ndisplay_presented=%u\n"
            "player_space_calibrated=%u\nopenmw_runtime_bound=%u\n"
            "session_mode=%u\n",
            static_cast<unsigned int>(result.selection.profile),
            static_cast<unsigned int>(result.selection.dominantHand),
            static_cast<unsigned int>(result.selection.singleTrackedHand),
            static_cast<unsigned int>(result.selection.lookMode),
            result.status == OpenMWPS3::Frontend::Ps3PreGameRuntimeStatus::Ready
                ? static_cast<unsigned int>(PreGamePhase::Committed)
                : static_cast<unsigned int>(PreGamePhase::Editing),
            static_cast<unsigned int>(result.load.status),
            static_cast<int>(result.load.nativeResult),
            static_cast<unsigned int>(result.load.transferredBytes),
            static_cast<unsigned int>(result.save.status),
            static_cast<int>(result.save.nativeResult),
            static_cast<unsigned int>(result.save.transferredBytes),
            static_cast<unsigned int>(result.trackingStatus),
            result.moveDiagnostics.lastStage,
            static_cast<int>(result.moveDiagnostics.lastNativeResult),
            static_cast<unsigned int>(result.framesPresented),
            static_cast<unsigned long long>(result.lastRenderHash),
            result.savedExactRecord ? 1U : 0U,
            runtimeBound && isValid(result.configuration) ? 1U : 0U,
            static_cast<unsigned int>(result.configuration.profile),
            result.displayPresented ? 1U : 0U,
            result.playerSpaceCalibrated ? 1U : 0U,
            runtimeBound ? 1U : 0U,
            static_cast<unsigned int>(result.selection.sessionMode));
        return std::fclose(output) == 0 && written > 0;
    }
}

int main()
{
    using namespace OpenMWPS3::Frontend;
    using namespace OpenMWPS3::Input;

    std::printf("OPENMW_PS3_WP350_PREGAME schema=2 shared_runtime=1\n");
    const Ps3PreGameRuntimeResult result = runNativePreGame();
    const bool runtimeBound
        = result.status == Ps3PreGameRuntimeStatus::Ready
        && publishGameplayConfiguration(result.configuration,
            result.playerSpaceCalibration);
    const GameplayConfigurationBinding binding
        = gameplayConfigurationBinding();
    const bool preGamePassed = runtimeBound && binding.ready
        && binding.generation != 0
        && binding.configuration.profile == result.configuration.profile
        && result.displayPresented && result.savedExactRecord;
    bool tes3mpReady = true;
#if defined(OPENMW_PS3_PREGAME_TES3MP_STARTUP)
    tes3mpReady = result.selection.sessionMode != SessionMode::Tes3mp;
    OpenMWPS3::Tes3mp::Session tes3mpSession;
    OpenMWPS3::Tes3mp::StartupResult tes3mpResult;
    if (preGamePassed
        && result.selection.sessionMode == SessionMode::Tes3mp)
    {
        OpenMWPS3::Tes3mp::Endpoint endpoint;
        endpoint.host = OPENMW_PS3_TES3MP_SERVER_HOST;
        endpoint.port = OPENMW_PS3_TES3MP_SERVER_PORT;
        endpoint.dataFiles = {
            { "Morrowind.esm", 0x7B6AF5B9U },
            { "Tribunal.esm", 0xF481F334U },
            { "Bloodmoon.esm", 0x43DD2132U },
        };
        tes3mpResult = tes3mpSession.start(endpoint);
        for (std::size_t index = 0; index < tes3mpResult.packetCount; ++index)
            std::printf("OPENMW_PS3_TES3MP_PREGAME_PACKET id=%u\n",
                static_cast<unsigned int>(tes3mpResult.packetIds[index]));
        tes3mpReady = tes3mpResult.passed() && tes3mpSession.active();
    }
    std::printf(
        "OPENMW_PS3_TES3MP_PREGAME_RESULT selected=%u passed=%u active=%u "
        "connected=%u preinit=%u request=%u response=%u ack=%u status=%s\n",
        result.selection.sessionMode == SessionMode::Tes3mp ? 1U : 0U,
        tes3mpReady ? 1U : 0U,
        tes3mpSession.active() ? 1U : 0U,
        tes3mpResult.connectionAccepted ? 1U : 0U,
        tes3mpResult.preInitAccepted ? 1U : 0U,
        tes3mpResult.handshakeRequested ? 1U : 0U,
        tes3mpResult.handshakeSent ? 1U : 0U,
        tes3mpResult.acknowledgement ? 1U : 0U,
        preGamePassed
                && result.selection.sessionMode == SessionMode::Tes3mp
            ? OpenMWPS3::Tes3mp::startupStatusName(tes3mpResult.status)
            : "skipped");
#endif
    const bool passed = preGamePassed && tes3mpReady;
    const bool resultWritten = writeResult(result, passed);
    std::printf(
        "OPENMW_PS3_WP350_PREGAME_END frames=%u runtime_bound=%u "
        "binding_generation=%u result_written=%u tes3mp_ready=%u path=%s\n",
        static_cast<unsigned int>(result.framesPresented),
        passed ? 1U : 0U,
        binding.generation,
        resultWritten ? 1U : 0U,
        tes3mpReady ? 1U : 0U,
        ResultPath);
    clearGameplayConfiguration();
    return passed && resultWritten ? 0 : 1;
}
