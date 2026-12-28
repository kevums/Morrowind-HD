#if !defined(__PSL1GHT__)
#error "The OpenMW game-shell bootstrap is only for PSL1GHT Cell builds"
#endif
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF) \
    && (!defined(OPENMW_PS3_NATIVE_RSX_SINK) \
        || !defined(OPENMW_PS3_NATIVE_FRAME_LIFECYCLE))
#error "The native pre-game handoff requires the RSX sink and frame lifecycle"
#endif
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL) \
    && !defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
#error "The TES3MP game-shell session requires the native pre-game handoff"
#endif

#include "GameShellBootstrap.hpp"

#include "CombinedLoadPerformanceTelemetry.hpp"
#include "DisplayProfilePolicy.hpp"
#include "LegacyGlRsxBoundary.hpp"
#include "NativeFrameLifecycle.hpp"
#include "../spu/SpuLz4Runtime.hpp"
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
#include "../frontend/Ps3PreGameRuntime.hpp"
#include "../input/GameplayConfigurationBinding.hpp"
#endif
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
#include "../multiplayer/Tes3mpGameplayBridge.hpp"
#include "../multiplayer/Tes3mpSession.hpp"
#if defined(OPENMW_PS3_TES3MP_REMOTE_ACTORS)
#include "../multiplayer/OpenMwTes3mpRemotePlayers.hpp"
#endif
#endif
#if defined(OPENMW_PS3_NATIVE_RSX_SINK)
#include "../rsx/LegacyGlRsxCommandSink.hpp"
#include "../rsx/RsxRenderDevice.hpp"
#endif

#include <cstdio>
#include <cstring>

extern "C" int openmw_ps3_sdl_native_display_mode(
    unsigned int* width, unsigned int* height)
{
    if (width == nullptr || height == nullptr)
        return -1;
    const OpenMWPS3::Renderer::NativeFrameLifecycleBinding binding
        = OpenMWPS3::Renderer::nativeFrameLifecycleBinding();
    if (binding.lifecycle == nullptr || binding.generation == 0)
        return -1;
    const OpenMWPS3::Renderer::NativeFrameSurface surface
        = binding.lifecycle->frameSurface();
    if (surface.width == 0 || surface.height == 0)
        return -1;
    *width = surface.width;
    *height = surface.height;
    return 0;
}

namespace OpenMWPS3::GameShell
{
    namespace
    {
        bool sStarted = false;
        constexpr const char* EntryMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt";
        constexpr const char* EntryMarker
            = "OPENMW_PS3_GAME_SHELL_BEGIN schema=10 build=1163 "
              "boundary_reset=1 pregame_gate_snapshot=1";
        constexpr const char* StartupTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt";
        constexpr const char* HandoffTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt";
        constexpr const char* EngineConstructorTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt";
        constexpr const char* SdlInitializationTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp946_sdl_initialization_trace.txt";
        constexpr const char* DefaultsSettingsTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt";
        constexpr const char* InstalledRuntimeTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt";
        constexpr const char* InstalledRuntimeRoot
            = "/dev_hdd0/game/OMWP00010/USRDIR";
        constexpr const char* InstalledDefaultsPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin";
        constexpr const char* InstalledConfigPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/openmw.cfg";
        constexpr const char* InstalledResourcesVersionPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/resources/version";
        constexpr const char* InstalledMorrowindPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/"
              "owned-goty-v1/content/Morrowind.esm";

        bool writeEngineStageRecord(
            unsigned int sequence, unsigned int value) noexcept
        {
            std::FILE* const file
                = std::fopen(InstalledRuntimeTracePath, "ab");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_ENGINE_STAGE schema=9 build=1163 "
                "sequence=%u value=%u\n",
                sequence, value) > 0;
            const bool closed = std::fclose(file) == 0;
            return written && closed;
        }

        bool writeDurableStageRecord(const char* path, const char* category,
            unsigned int sequence, unsigned int value) noexcept
        {
            if (path == nullptr)
                return false;
            std::FILE* const file = std::fopen(path, "ab");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_DURABLE_STAGE schema=8 build=1163 "
                "category=%s sequence=%u value=%u\n",
                category != nullptr ? category : "unknown", sequence, value)
                > 0;
            const bool closed = std::fclose(file) == 0;
            return written && closed;
        }

        bool appendDurableStage(const char* category,
            unsigned int sequence, unsigned int value) noexcept
        {
            return writeDurableStageRecord(
                InstalledRuntimeTracePath, category, sequence, value);
        }

        bool writeDurableExceptionRecord(const char* path,
            const char* sanitized, unsigned int captured,
            unsigned int truncated) noexcept
        {
            if (path == nullptr || sanitized == nullptr)
                return false;
            std::FILE* const file = std::fopen(path, "ab");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_DURABLE_EXCEPTION schema=8 build=1163 "
                "variant=1163 captured=%u truncated=%u message=%s\n",
                captured, truncated, sanitized) > 0;
            const bool closed = std::fclose(file) == 0;
            return written && closed;
        }

        bool appendDurableException(const char* message) noexcept
        {
            const char* const safeMessage = message != nullptr ? message : "";
            char sanitized[513] {};
            std::size_t captured = 0;
            while (safeMessage[captured] != '\0'
                && captured + 1 < sizeof(sanitized))
            {
                const char value = safeMessage[captured];
                sanitized[captured]
                    = value == '\r' || value == '\n' ? ' ' : value;
                ++captured;
            }
            const unsigned int truncated
                = safeMessage[captured] != '\0' ? 1U : 0U;
            return writeDurableExceptionRecord(
                InstalledRuntimeTracePath, sanitized,
                static_cast<unsigned int>(captured), truncated);
        }
        [[maybe_unused]] constexpr const char* Wp951SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp951-parse-trace.enabled";
        [[maybe_unused]] constexpr const char* Wp952SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp952-explicit-runtime-paths.enabled";
        [[maybe_unused]] constexpr const char* Wp953SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp953-tolerant-runtime-directories.enabled";
        [[maybe_unused]] constexpr const char* Wp954SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp954-direct-defaults.enabled";
#if defined(OPENMW_PS3_NATIVE_RSX_SINK)
        constexpr const char* NativeRsxMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt";
        constexpr const char* NativeRsxMarker
            = "OPENMW_PS3_NATIVE_RSX_SINK_READY schema=1 installed=1 "
              "presentation=separate";
#if defined(OPENMW_PS3_NATIVE_FRAME_LIFECYCLE)
        constexpr const char* NativeFrameMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt";
        constexpr const char* NativeFrameMarker
            = "OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_READY schema=1 installed=1 "
              "owner=game_shell presentation=sdl_swap";
#endif
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        constexpr const char* NativePreGameMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt";
#endif
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
        constexpr const char* Tes3mpConfigPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/openmw.cfg";
        constexpr const char* Tes3mpSessionMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt";

        Tes3mp::Session& tes3mpSession()
        {
            static Tes3mp::Session session;
            return session;
        }
#endif

        struct NativeRsxRuntime
        {
            Rsx::RsxRenderDevice device;
            Rsx::LegacyGlRsxCommandSink sink { device };
        };

        NativeRsxRuntime& nativeRsxRuntime()
        {
            static NativeRsxRuntime runtime;
            return runtime;
        }
#endif

        bool writeMarker(const char* path, const char* marker)
        {
            std::FILE* const file = std::fopen(path, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file, "%s\n", marker) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool readableFile(const char* path, unsigned int* bytes = nullptr)
        {
            std::FILE* const file = std::fopen(path, "rb");
            if (file == nullptr)
                return false;
            if (bytes != nullptr)
            {
                *bytes = 0;
                if (std::fseek(file, 0, SEEK_END) == 0)
                {
                    const long end = std::ftell(file);
                    if (end >= 0)
                        *bytes = static_cast<unsigned int>(end);
                }
            }
            return std::fclose(file) == 0;
        }

        bool recordInstalledRuntimeRoot()
        {
            unsigned int defaultsBytes = 0;
            unsigned int configBytes = 0;
            unsigned int resourcesVersionBytes = 0;
            unsigned int morrowindBytes = 0;
            const bool defaultsReadable
                = readableFile(InstalledDefaultsPath, &defaultsBytes);
            const bool configReadable
                = readableFile(InstalledConfigPath, &configBytes);
            const bool resourcesVersionReadable
                = readableFile(InstalledResourcesVersionPath,
                    &resourcesVersionBytes);
            const bool morrowindReadable
                = readableFile(InstalledMorrowindPath, &morrowindBytes);
            std::FILE* const file
                = std::fopen(InstalledRuntimeTracePath, "wb");
            const bool written = file != nullptr
                && std::fprintf(file,
                    "OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=10 build=1163 "
                    "pregame_gate_snapshot=1 root=%s "
                    "defaults=%u defaults_bytes=%u config=%u "
                    "config_bytes=%u resources_version=%u "
                    "resources_version_bytes=%u morrowind=%u "
                    "morrowind_bytes=%u\n",
                    InstalledRuntimeRoot,
                    defaultsReadable ? 1U : 0U, defaultsBytes,
                    configReadable ? 1U : 0U, configBytes,
                    resourcesVersionReadable ? 1U : 0U,
                    resourcesVersionBytes,
                    morrowindReadable ? 1U : 0U, morrowindBytes) > 0;
            const bool closed = file != nullptr && std::fclose(file) == 0;
            std::printf(
                "OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=10 build=1163 "
                "pregame_gate_snapshot=1 root=%s "
                "defaults=%u defaults_bytes=%u config=%u "
                "config_bytes=%u resources_version=%u "
                "resources_version_bytes=%u morrowind=%u "
                "morrowind_bytes=%u durable=%u\n",
                InstalledRuntimeRoot,
                defaultsReadable ? 1U : 0U, defaultsBytes,
                configReadable ? 1U : 0U, configBytes,
                resourcesVersionReadable ? 1U : 0U,
                resourcesVersionBytes,
                morrowindReadable ? 1U : 0U, morrowindBytes,
                written && closed ? 1U : 0U);
            std::fflush(stdout);
            return written && closed;
        }

        const char* parseOptionsTracePath(unsigned int variant)
        {
            if (variant == 1147)
                return "/dev_hdd0/tmp/openmw_ps3_wp951_parse_options_trace.txt";
            if (variant == 1145)
                return "/dev_hdd0/tmp/openmw_ps3_wp1145_parse_options_trace.txt";
            if (variant == 954)
                return "/dev_hdd0/tmp/openmw_ps3_wp954_parse_options_trace.txt";
            if (variant == 953)
                return "/dev_hdd0/tmp/openmw_ps3_wp953_parse_options_trace.txt";
            if (variant == 952)
                return "/dev_hdd0/tmp/openmw_ps3_wp952_parse_options_trace.txt";
            return "/dev_hdd0/tmp/openmw_ps3_wp951_parse_options_trace.txt";
        }

        const char* fatalExceptionPath(unsigned int variant)
        {
            if (variant == 1147)
                return "/dev_hdd0/tmp/openmw_ps3_wp951_exception.txt";
            if (variant == 1145)
                return "/dev_hdd0/tmp/openmw_ps3_wp1145_exception.txt";
            if (variant == 954)
                return "/dev_hdd0/tmp/openmw_ps3_wp954_exception.txt";
            if (variant == 953)
                return "/dev_hdd0/tmp/openmw_ps3_wp953_exception.txt";
            if (variant == 952)
                return "/dev_hdd0/tmp/openmw_ps3_wp952_exception.txt";
            return "/dev_hdd0/tmp/openmw_ps3_wp951_exception.txt";
        }

#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        Renderer::CombinedLoadInputProfile combinedLoadInputProfile(
            Input::InputProfile profile)
        {
            switch (profile)
            {
                case Input::InputProfile::DualShock3:
                    return Renderer::CombinedLoadInputProfile::Gamepad;
                case Input::InputProfile::MoveNavigation:
                    return Renderer::CombinedLoadInputProfile::MoveNavigation;
                case Input::InputProfile::DualMove:
                    return Renderer::CombinedLoadInputProfile::DualMove;
            }
            return Renderer::CombinedLoadInputProfile::Gamepad;
        }

        bool configureCombinedLoadPerformance(
            const Input::GameplayConfigurationBinding& binding,
            const Frontend::Ps3PreGameRuntimeResult& result)
        {
            const Renderer::DisplayProfilePlan display
                = Renderer::displayProfilePlan(
                    result.selection.displayProfile);
            if (!binding.ready || !Renderer::isValid(display))
                return false;
            const Renderer::CombinedLoadInputProfile input
                = combinedLoadInputProfile(binding.configuration.profile);
            return Renderer::configureCombinedLoadPerformance({
                input,
                display.targetFramesPerSecond,
                Renderer::expectedTrackedHands(input),
                display.stereoMode,
                result.selection.graphicsQuality,
            });
        }

        bool writePreGameGateSnapshot(unsigned int phase,
            const Frontend::Ps3PreGameRuntimeResult& result,
            bool configurationValid, bool coreReady, bool published,
            const Input::GameplayConfigurationBinding& binding,
            bool displayPlanValid, bool performanceConfigured,
            bool markerWritten)
        {
            std::FILE* const file
                = std::fopen(InstalledRuntimeTracePath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_PREGAME_GATE schema=3 build=1163 phase=%u "
                "status=%u selector=%u display=%u rsx=%u config=%u "
                "core=%u published=%u binding_ready=%u generation=%u "
                "display_plan=%u performance=%u marker=%u "
                "load_status=%u record_ready=%u frames=%u "
                "display_stage=%s native_result=%d command_bytes=%u "
                "host_bytes=%u confirm_result=%d confirm_state=%u "
                "confirm_resolution=0x%02x confirm_state_ok=%u "
                "confirm_resolution_match=%u confirm_accepted=%u\n",
                phase, static_cast<unsigned int>(result.status),
                result.legacySelectorPresented ? 1U : 0U,
                result.displayPresented ? 1U : 0U,
                result.rsxContext.ready() ? 1U : 0U,
                configurationValid ? 1U : 0U, coreReady ? 1U : 0U,
                published ? 1U : 0U, binding.ready ? 1U : 0U,
                binding.generation, displayPlanValid ? 1U : 0U,
                performanceConfigured ? 1U : 0U,
                markerWritten ? 1U : 0U,
                static_cast<unsigned int>(result.load.status),
                result.loadedValidRecord ? 1U : 0U,
                static_cast<unsigned int>(result.framesPresented),
                result.displayStage != nullptr ? result.displayStage : "null",
                static_cast<int>(result.displayNativeResult),
                static_cast<unsigned int>(Rsx::ContextCommandBufferBytes),
                static_cast<unsigned int>(Rsx::ContextHostMemoryBytes),
                static_cast<int>(result.videoConfirmationResult),
                static_cast<unsigned int>(
                    result.videoConfirmationObservedState),
                static_cast<unsigned int>(
                    result.videoConfirmationObservedResolution),
                result.videoConfirmationStateAccepted ? 1U : 0U,
                result.videoConfirmationResolutionMatched ? 1U : 0U,
                result.videoConfirmationAccepted ? 1U : 0U) > 0;
            const bool closed = std::fclose(file) == 0;
            return written && closed;
        }

        bool writePreGameMarker(
            const Input::GameplayConfigurationBinding& binding,
            const Frontend::Ps3PreGameRuntimeResult& result)
        {
            std::FILE* const file
                = std::fopen(NativePreGameMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1 "
                "profile=%u dominant_hand=%u tracked_hand=%u look_mode=%u "
                "presentation_filter=%u display_profile=%u stereo_depth=%u "
                "graphics_quality=%u "
                "generation=%u saved_bytes=%u "
                "frames=%u session_mode=%u\n",
                static_cast<unsigned int>(binding.configuration.profile),
                static_cast<unsigned int>(
                    binding.configuration.dominantHand),
                static_cast<unsigned int>(
                    binding.configuration.singleTrackedHand),
                static_cast<unsigned int>(binding.configuration.lookMode),
                static_cast<unsigned int>(
                    result.selection.presentationFilter),
                static_cast<unsigned int>(
                    result.selection.displayProfile),
                static_cast<unsigned int>(
                    result.selection.stereoDepthStep),
                static_cast<unsigned int>(
                    result.selection.graphicsQuality),
                binding.generation,
                static_cast<unsigned int>(result.save.transferredBytes),
                static_cast<unsigned int>(result.framesPresented),
                static_cast<unsigned int>(result.selection.sessionMode)) > 0;
            return std::fclose(file) == 0 && written;
        }
#endif

#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
        bool writeTes3mpSessionMarker(const Tes3mp::Endpoint& endpoint,
            const Tes3mp::StartupResult& result)
        {
            std::FILE* const file
                = std::fopen(Tes3mpSessionMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_TES3MP_GAME_SHELL_READY schema=1 host=%s "
                "port=%u active=1 connected=%u preinit=%u request=%u "
                "response=%u ack=%u status=%s\n",
                endpoint.host.c_str(), static_cast<unsigned int>(endpoint.port),
                result.connectionAccepted ? 1U : 0U,
                result.preInitAccepted ? 1U : 0U,
                result.handshakeRequested ? 1U : 0U,
                result.handshakeSent ? 1U : 0U,
                result.acknowledgement ? 1U : 0U,
                Tes3mp::startupStatusName(result.status)) > 0;
            return std::fclose(file) == 0 && written;
        }
#endif
    }

    bool recordStartupStage(StartupStage stage)
    {
        std::FILE* const file = std::fopen(StartupTracePath, "ab");
        const bool written = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_STARTUP_STAGE schema=1 sequence=%u\n",
                static_cast<unsigned int>(stage)) > 0;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_STARTUP_STAGE schema=1 sequence=%u\n",
            static_cast<unsigned int>(stage));
        std::fflush(stdout);
        return written && closed;
    }

    bool recordHandoffStage(HandoffStage stage, unsigned int value)
    {
        const auto append = [stage, value](const char* path)
        {
            std::FILE* const file = std::fopen(path, "ab");
            const bool written = file != nullptr
                && std::fprintf(file,
                "OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=%u value=%u\n",
                static_cast<unsigned int>(stage), value) > 0;
            const bool closed = file != nullptr && std::fclose(file) == 0;
            return written && closed;
        };
        const bool dedicatedWritten = append(HandoffTracePath);
        // The physical WP-625 run updated this established trace but did not
        // create the dedicated handoff file. Mirror every durable checkpoint
        // into the known-good channel so one failed filename cannot erase the
        // exact crash boundary again.
        const bool startupMirrorWritten = append(StartupTracePath);
        std::printf(
            "OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=%u value=%u "
            "dedicated=%u startup_mirror=%u\n",
            static_cast<unsigned int>(stage), value,
            dedicatedWritten ? 1U : 0U,
            startupMirrorWritten ? 1U : 0U);
        std::fflush(stdout);
        return dedicatedWritten || startupMirrorWritten;
    }

    bool recordEngineStage(EngineStage stage, unsigned int value)
    {
        const unsigned int sequence = static_cast<unsigned int>(stage);
        const bool durable = writeEngineStageRecord(sequence, value);
        std::printf(
            "OPENMW_PS3_ENGINE_STAGE schema=9 build=1163 "
            "sequence=%u value=%u durable=%u\n",
            sequence, value, durable ? 1U : 0U);
        std::fflush(stdout);
        return durable;
    }

    bool recordEngineConstructorStage(
        EngineConstructorStage stage, unsigned int value)
    {
        std::FILE* const file = std::fopen(EngineConstructorTracePath,
            stage == EngineConstructorStage::AllocationBegin ? "wb" : "ab");
        const bool written = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=%u value=%u\n",
                static_cast<unsigned int>(stage), value) > 0;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=%u value=%u durable=%u\n",
            static_cast<unsigned int>(stage), value,
            written && closed ? 1U : 0U);
        std::fflush(stdout);
        return written && closed;
    }

    bool recordSdlInitializationStage(
        SdlInitializationStage stage, unsigned int value)
    {
        std::FILE* const file = std::fopen(SdlInitializationTracePath,
            stage == SdlInitializationStage::InitializationBegin ? "wb" : "ab");
        const bool written = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=%u value=%u\n",
                static_cast<unsigned int>(stage), value) > 0;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=%u value=%u durable=%u\n",
            static_cast<unsigned int>(stage), value,
            written && closed ? 1U : 0U);
        std::fflush(stdout);
        return written && closed;
    }

    unsigned int parseOptionsBatchVariant()
    {
        // Physical PS3 proved the installed title files are directly readable,
        // while sentinel selection incorrectly fell back to the legacy route.
        // The installed-title path is now the sole supported ordinary PS3 route.
        return 1163;
    }

    bool recordParseOptionsStage(ParseOptionsStage stage, unsigned int value)
    {
        const unsigned int variant = parseOptionsBatchVariant();
        const bool engineMirrored = appendDurableStage("parse_options",
            static_cast<unsigned int>(stage), value);
        if (variant >= 1149)
        {
            std::printf(
                "OPENMW_PS3_PARSE_OPTIONS schema=9 build=1163 "
                "variant=%u sequence=%u value=%u engine_mirror=%u\n",
                variant, static_cast<unsigned int>(stage), value,
                engineMirrored ? 1U : 0U);
            std::fflush(stdout);
            return engineMirrored;
        }
        std::FILE* const file = std::fopen(parseOptionsTracePath(variant),
            stage == ParseOptionsStage::Begin ? "wb" : "ab");
        const bool written = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_PARSE_OPTIONS schema=1 variant=%u sequence=%u value=%u\n",
                variant, static_cast<unsigned int>(stage), value) > 0;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_PARSE_OPTIONS schema=1 variant=%u sequence=%u value=%u durable=%u\n",
            variant, static_cast<unsigned int>(stage), value,
            written && closed ? 1U : 0U);
        std::fflush(stdout);
        return engineMirrored || (written && closed);
    }

    bool runtimeFileReadable(const char* path, unsigned int& bytes)
    {
        return readableFile(path, &bytes);
    }

    bool recordDefaultsSettingsStage(
        DefaultsSettingsStage stage, unsigned int value)
    {
        const unsigned int variant = parseOptionsBatchVariant();
        const bool engineMirrored = appendDurableStage("settings",
            static_cast<unsigned int>(stage), value);
        if (variant >= 1149)
        {
            std::printf(
                "OPENMW_PS3_DEFAULTS_SETTINGS schema=10 build=1163 "
                "variant=%u sequence=%u value=%u engine_mirror=%u\n",
                variant, static_cast<unsigned int>(stage), value,
                engineMirrored ? 1U : 0U);
            std::fflush(stdout);
            return engineMirrored;
        }
        std::FILE* const file = std::fopen(DefaultsSettingsTracePath,
            stage == DefaultsSettingsStage::Begin ? "wb" : "ab");
        const bool written = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 "
                "recycled_file=wp665 variant=%u sequence=%u value=%u\n",
                variant, static_cast<unsigned int>(stage), value) > 0;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 "
            "recycled_file=wp665 variant=%u sequence=%u value=%u durable=%u\n",
            variant, static_cast<unsigned int>(stage), value,
            written && closed ? 1U : 0U);
        std::fflush(stdout);
        return engineMirrored || (written && closed);
    }

    bool recordFatalException(const char* message)
    {
        const unsigned int variant = parseOptionsBatchVariant();
        const char* const safeMessage = message != nullptr ? message : "";
        const std::size_t length = std::strlen(safeMessage);
        const bool engineMirrored = appendDurableException(safeMessage);
        if (variant >= 1149)
        {
            std::printf(
                "OPENMW_PS3_EXCEPTION schema=9 build=1163 "
                "variant=%u bytes=%u engine_mirror=%u\n",
                variant, static_cast<unsigned int>(length),
                engineMirrored ? 1U : 0U);
            std::fflush(stdout);
            return engineMirrored;
        }
        std::FILE* const file = std::fopen(fatalExceptionPath(variant), "wb");
        const bool headerWritten = file != nullptr
            && std::fprintf(file,
                "OPENMW_PS3_EXCEPTION schema=1 variant=%u bytes=%u\n",
                variant, static_cast<unsigned int>(length)) > 0;
        const bool messageWritten = file != nullptr
            && std::fwrite(safeMessage, 1, length, file) == length
            && std::fputc('\n', file) != EOF;
        const bool closed = file != nullptr && std::fclose(file) == 0;
        std::printf(
            "OPENMW_PS3_EXCEPTION schema=1 variant=%u bytes=%u durable=%u\n",
            variant, static_cast<unsigned int>(length),
            headerWritten && messageWritten && closed ? 1U : 0U);
        std::fflush(stdout);
        return engineMirrored || (headerWritten && messageWritten && closed);
    }

    bool begin()
    {
        static_cast<void>(recordStartupStage(StartupStage::GameShellBegin));
        if (sStarted)
        {
            std::printf("OPENMW_PS3_GAME_SHELL_FAIL stage=duplicate_begin\n");
            std::fflush(stdout);
            return false;
        }
        static_cast<void>(recordInstalledRuntimeRoot());

#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
        Tes3mp::unbindGameplaySession();
        tes3mpSession().stop();
#endif

#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        Input::clearGameplayConfiguration();
        static_cast<void>(recordStartupStage(StartupStage::PreGameEnter));
        const Frontend::Ps3PreGameRuntimeResult preGame
            = Frontend::initializeNativeBootProfile();
        static_cast<void>(recordStartupStage(StartupStage::PreGameReturn));
        const bool configurationValid
            = Input::isValid(preGame.configuration);
        const bool coreReady
            = preGame.status == Frontend::Ps3PreGameRuntimeStatus::Ready
            && !preGame.legacySelectorPresented
            && preGame.displayPresented
            && preGame.rsxContext.ready()
            && configurationValid;
        const Input::GameplayConfigurationBinding emptyBinding {};
        static_cast<void>(writePreGameGateSnapshot(1, preGame,
            configurationValid, coreReady, false, emptyBinding, false,
            false, false));
        const bool published = coreReady
            && Input::publishGameplayConfiguration(preGame.configuration,
                preGame.playerSpaceCalibration,
                {
                    preGame.selection.presentationFilter,
                    preGame.selection.displayProfile,
                    preGame.selection.stereoDepthStep,
                });
        const bool preGameReady = coreReady && published;
        const Input::GameplayConfigurationBinding gameplayBinding
            = Input::gameplayConfigurationBinding();
        const Renderer::DisplayProfilePlan displayPlan
            = Renderer::displayProfilePlan(preGame.selection.displayProfile);
        const bool displayPlanValid = Renderer::isValid(displayPlan);
        static_cast<void>(writePreGameGateSnapshot(2, preGame,
            configurationValid, coreReady, published, gameplayBinding,
            displayPlanValid, false, false));
        const bool performanceConfigured = preGameReady
            && configureCombinedLoadPerformance(gameplayBinding, preGame);
        static_cast<void>(writePreGameGateSnapshot(3, preGame,
            configurationValid, coreReady, published, gameplayBinding,
            displayPlanValid, performanceConfigured, false));
        const bool preGameMarker = performanceConfigured
            && writePreGameMarker(gameplayBinding, preGame);
        static_cast<void>(writePreGameGateSnapshot(4, preGame,
            configurationValid, coreReady, published, gameplayBinding,
            displayPlanValid, performanceConfigured, preGameMarker));
        // Performance telemetry and a diagnostic marker must not prevent the
        // actual OpenMW renderer from starting after the core handoff passed.
        if (!preGameReady)
        {
            Input::clearGameplayConfiguration();
            Renderer::clearCombinedLoadPerformance();
            std::printf(
                "OPENMW_PS3_GAME_SHELL_FAIL stage=pregame status=%u "
                "record_ready=%u selector_presented=%u marker=%u "
                "performance=%u\n",
                static_cast<unsigned int>(preGame.status),
                preGame.loadedValidRecord ? 1U : 0U,
                preGame.legacySelectorPresented ? 1U : 0U,
                preGameMarker ? 1U : 0U,
                performanceConfigured ? 1U : 0U);
            std::fflush(stdout);
            return false;
        }
        static_cast<void>(recordStartupStage(StartupStage::PreGameReady));
        bool sessionGateReady = true;
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
        const bool tes3mpSelected
            = preGame.selection.sessionMode == Input::SessionMode::Tes3mp;
        Tes3mp::Endpoint endpoint;
        Tes3mp::EndpointStatus endpointStatus
            = Tes3mp::EndpointStatus::MissingHost;
        Tes3mp::StartupResult startupResult;
        bool tes3mpMarker = false;
        if (tes3mpSelected)
        {
            endpointStatus
                = Tes3mp::loadEndpointConfig(Tes3mpConfigPath, endpoint);
            std::printf(
                "OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1 path=%s "
                "status=%s\n",
                Tes3mpConfigPath, Tes3mp::endpointStatusName(endpointStatus));
            if (endpointStatus == Tes3mp::EndpointStatus::Ready)
            {
                startupResult = tes3mpSession().start(endpoint);
                for (std::size_t index = 0;
                     index < startupResult.packetCount; ++index)
                {
                    std::printf(
                        "OPENMW_PS3_TES3MP_GAME_SHELL_PACKET id=%u\n",
                        static_cast<unsigned int>(
                            startupResult.packetIds[index]));
                }
                tes3mpMarker = startupResult.passed()
                    && tes3mpSession().active()
                    && writeTes3mpSessionMarker(endpoint, startupResult);
            }
            sessionGateReady = endpointStatus == Tes3mp::EndpointStatus::Ready
                && startupResult.passed() && tes3mpSession().active()
                && tes3mpMarker;
        }
        if (tes3mpSelected && sessionGateReady)
            Tes3mp::bindGameplaySession(tes3mpSession());
        std::printf(
            "OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=%u ready=%u "
            "active=%u config=%s connected=%u preinit=%u request=%u "
            "response=%u ack=%u baseinfo=%u queued=%llu marker=%u status=%s\n",
            tes3mpSelected ? 1U : 0U,
            sessionGateReady ? 1U : 0U,
            tes3mpSession().active() ? 1U : 0U,
            tes3mpSelected ? Tes3mp::endpointStatusName(endpointStatus)
                           : "skipped",
            startupResult.connectionAccepted ? 1U : 0U,
            startupResult.preInitAccepted ? 1U : 0U,
            startupResult.handshakeRequested ? 1U : 0U,
            startupResult.handshakeSent ? 1U : 0U,
            startupResult.acknowledgement ? 1U : 0U,
            startupResult.baseInfoSent ? 1U : 0U,
            static_cast<unsigned long long>(
                startupResult.queuedPlayerEvents),
            tes3mpMarker ? 1U : 0U,
            tes3mpSelected
                    && endpointStatus == Tes3mp::EndpointStatus::Ready
                ? Tes3mp::startupStatusName(startupResult.status)
                : "skipped");
        std::fflush(stdout);
#endif
#endif

        static_cast<void>(recordStartupStage(StartupStage::RendererHandoff));
        static_cast<void>(recordHandoffStage(
            HandoffStage::LegacySinkClearBegin, 0));
        Renderer::installLegacyGlCommandSink(nullptr);
        static_cast<void>(recordHandoffStage(
            HandoffStage::LegacySinkClearComplete, 1));
        static_cast<void>(recordHandoffStage(
            HandoffStage::BoundaryResetBegin, 0));
        Renderer::resetLegacyGlBoundary();
        static_cast<void>(recordHandoffStage(
            HandoffStage::BoundaryResetComplete, 1));
        static_cast<void>(recordHandoffStage(
            HandoffStage::BoundaryStatsBegin, 0));
        const Renderer::LegacyGlBoundaryStats stats
            = Renderer::legacyGlBoundaryStats();
        const bool boundaryReset = stats.stateAssignments == 0
            && stats.queries == 0
            && stats.forwardedCommands == 0
            && stats.rejectedCommands == 0;
        static_cast<void>(recordHandoffStage(
            HandoffStage::BoundaryStatsComplete, boundaryReset ? 1U : 0U));
        bool fileMarker = false;
#if defined(OPENMW_PS3_NATIVE_RSX_SINK)
        static_cast<void>(recordHandoffStage(
            HandoffStage::NativeRuntimeBegin, 0));
        NativeRsxRuntime& runtime = nativeRsxRuntime();
        static_cast<void>(recordHandoffStage(
            HandoffStage::NativeRuntimeComplete, 1));
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        static_cast<void>(recordHandoffStage(
            HandoffStage::ContextAdoptBegin, boundaryReset ? 1U : 0U));
        const bool contextAdopted = boundaryReset
            && runtime.device.adoptRsxContext(preGame.rsxContext);
        static_cast<void>(recordHandoffStage(
            HandoffStage::ContextAdoptComplete, contextAdopted ? 1U : 0U));
        static_cast<void>(recordHandoffStage(
            HandoffStage::FilterConfigureBegin, contextAdopted ? 1U : 0U));
        const bool filterConfigured = contextAdopted && sessionGateReady
            && runtime.device.setPresentationFilterMode(
                preGame.selection.presentationFilter)
            && runtime.device.setDisplayProfile(
                preGame.selection.displayProfile,
                preGame.selection.stereoDepthStep);
        static_cast<void>(recordHandoffStage(
            HandoffStage::FilterConfigureComplete,
            filterConfigured ? 1U : 0U));
        static_cast<void>(recordHandoffStage(
            HandoffStage::DeviceInitializeBegin,
            filterConfigured ? 1U : 0U));
        const bool deviceInitialized
            = filterConfigured && runtime.device.initialize();
#else
        static_cast<void>(recordHandoffStage(
            HandoffStage::DeviceInitializeBegin, boundaryReset ? 1U : 0U));
        const bool deviceInitialized = boundaryReset && runtime.device.initialize();
#endif
        static_cast<void>(recordHandoffStage(
            HandoffStage::DeviceInitializeComplete,
            deviceInitialized ? 1U : 0U));
        static_cast<void>(recordHandoffStage(
            HandoffStage::SinkInstallBegin, deviceInitialized ? 1U : 0U));
        const bool sinkInstalled = deviceInitialized && runtime.sink.install();
        static_cast<void>(recordHandoffStage(
            HandoffStage::SinkInstallComplete, sinkInstalled ? 1U : 0U));
        static_cast<void>(recordHandoffStage(
            HandoffStage::NativeMarkerBegin, sinkInstalled ? 1U : 0U));
        const bool nativeMarker = sinkInstalled
            && writeMarker(NativeRsxMarkerPath, NativeRsxMarker);
        static_cast<void>(recordHandoffStage(
            HandoffStage::NativeMarkerComplete, nativeMarker ? 1U : 0U));
#if defined(OPENMW_PS3_NATIVE_FRAME_LIFECYCLE)
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameBindingBegin, sinkInstalled ? 1U : 0U));
        const Renderer::NativeFrameLifecycleBinding frameBinding
            = Renderer::nativeFrameLifecycleBinding();
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameBindingComplete,
            frameBinding.lifecycle != nullptr && frameBinding.generation != 0
                ? 1U : 0U));
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameSurfaceBegin, sinkInstalled ? 1U : 0U));
        const Renderer::NativeFrameSurface frameSurface
            = runtime.device.frameSurface();
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameSurfaceComplete,
            frameSurface.width != 0 && frameSurface.height != 0
                    && frameSurface.doubleBuffered
                ? 1U : 0U));
        const bool frameLifecycleInstalled
            = frameBinding.lifecycle == &runtime.device
            && frameBinding.generation != 0
            && frameSurface.width != 0 && frameSurface.height != 0
            && frameSurface.doubleBuffered;
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameMarkerBegin,
            frameLifecycleInstalled ? 1U : 0U));
        const bool frameMarker = frameLifecycleInstalled
            && writeMarker(NativeFrameMarkerPath, NativeFrameMarker);
        static_cast<void>(recordHandoffStage(
            HandoffStage::FrameMarkerComplete, frameMarker ? 1U : 0U));
        const bool shellRuntimeReady = boundaryReset && deviceInitialized
            && sinkInstalled && nativeMarker && frameLifecycleInstalled
            && frameMarker;
#else
        const bool shellRuntimeReady = boundaryReset && deviceInitialized
            && sinkInstalled && nativeMarker;
#endif
        static_cast<void>(recordHandoffStage(
            HandoffStage::EntryMarkerBegin, shellRuntimeReady ? 1U : 0U));
        fileMarker = shellRuntimeReady
            && writeMarker(EntryMarkerPath, EntryMarker);
        static_cast<void>(recordHandoffStage(
            HandoffStage::EntryMarkerComplete, fileMarker ? 1U : 0U));
        sStarted = shellRuntimeReady && fileMarker;
        static_cast<void>(recordHandoffStage(
            HandoffStage::StateResolved, sStarted ? 1U : 0U));

        if (!sStarted)
        {
            static_cast<void>(recordHandoffStage(
                HandoffStage::CleanupBegin, 0));
            runtime.sink.uninstall();
            static_cast<void>(recordHandoffStage(
                HandoffStage::SinkUninstallComplete, 1));
            runtime.device.shutdown();
            static_cast<void>(recordHandoffStage(
                HandoffStage::DeviceShutdownComplete, 1));
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
            Input::clearGameplayConfiguration();
            static_cast<void>(recordHandoffStage(
                HandoffStage::InputClearComplete, 1));
#endif
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
            Tes3mp::unbindGameplaySession();
            tes3mpSession().stop();
#endif
        }

#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        std::printf(
            "OPENMW_PS3_GAME_SHELL_BEGIN schema=5 boundary_reset=%u "
            "file_marker=%u rsx_context_handoff=%u native_rsx_device=%u "
            "native_rsx_sink=%u "
            "native_marker=%u frame_lifecycle=%u frame_marker=%u "
            "pregame=0 boot_profile=headless selector_presented=0 "
            "initial_black_presented=1 "
            "pregame_marker=%u profile=%u binding_generation=%u "
            "presentation_filter=%u reused_pregame_buffers=%u "
            "surface=%ux%u draw_policy=bounded_rsx presentation=sdl_swap"
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
            " session_mode=%u tes3mp_ready=%u"
#endif
            "\n",
            boundaryReset ? 1U : 0U,
            fileMarker ? 1U : 0U,
            contextAdopted ? 1U : 0U,
            deviceInitialized ? 1U : 0U,
            sinkInstalled ? 1U : 0U,
            nativeMarker ? 1U : 0U,
            frameLifecycleInstalled ? 1U : 0U,
            frameMarker ? 1U : 0U,
            preGameMarker ? 1U : 0U,
            static_cast<unsigned int>(gameplayBinding.configuration.profile),
            gameplayBinding.generation,
            static_cast<unsigned int>(
                runtime.device.presentationFilterMode()),
            runtime.device.reusedPreGameDisplayBuffers() ? 1U : 0U,
            static_cast<unsigned int>(frameSurface.width),
            static_cast<unsigned int>(frameSurface.height)
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
            , static_cast<unsigned int>(preGame.selection.sessionMode)
            , sessionGateReady ? 1U : 0U
#endif
            );
#elif defined(OPENMW_PS3_NATIVE_FRAME_LIFECYCLE)
        std::printf(
            "OPENMW_PS3_GAME_SHELL_BEGIN schema=3 boundary_reset=%u "
            "file_marker=%u native_rsx_device=%u native_rsx_sink=%u "
            "native_marker=%u frame_lifecycle=%u frame_marker=%u "
            "surface=%ux%u draw_policy=bounded_rsx presentation=sdl_swap\n",
            boundaryReset ? 1U : 0U,
            fileMarker ? 1U : 0U,
            deviceInitialized ? 1U : 0U,
            sinkInstalled ? 1U : 0U,
            nativeMarker ? 1U : 0U,
            frameLifecycleInstalled ? 1U : 0U,
            frameMarker ? 1U : 0U,
            static_cast<unsigned int>(frameSurface.width),
            static_cast<unsigned int>(frameSurface.height));
#else
        std::printf(
            "OPENMW_PS3_GAME_SHELL_BEGIN schema=2 boundary_reset=%u "
            "file_marker=%u native_rsx_device=%u native_rsx_sink=%u "
            "native_marker=%u draw_policy=bounded_rsx presentation=separate\n",
            boundaryReset ? 1U : 0U,
            fileMarker ? 1U : 0U,
            deviceInitialized ? 1U : 0U,
            sinkInstalled ? 1U : 0U,
            nativeMarker ? 1U : 0U);
#endif
        std::fflush(stdout);
        static_cast<void>(recordHandoffStage(
            HandoffStage::BeginReturn, sStarted ? 1U : 0U));
        return sStarted;
#else
        static_cast<void>(recordHandoffStage(
            HandoffStage::EntryMarkerBegin, boundaryReset ? 1U : 0U));
        fileMarker = boundaryReset
            && writeMarker(EntryMarkerPath, EntryMarker);
        static_cast<void>(recordHandoffStage(
            HandoffStage::EntryMarkerComplete, fileMarker ? 1U : 0U));
        sStarted = boundaryReset && fileMarker;
        static_cast<void>(recordHandoffStage(
            HandoffStage::StateResolved, sStarted ? 1U : 0U));
        std::printf(
            "OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=%u "
            "file_marker=%u native_rsx_sink=0 draw_policy=fail_closed\n",
            boundaryReset ? 1U : 0U,
            fileMarker ? 1U : 0U);
        std::fflush(stdout);
        static_cast<void>(recordHandoffStage(
            HandoffStage::BeginReturn, sStarted ? 1U : 0U));
        return sStarted;
#endif
    }

    void end(int result)
    {
        const Renderer::LegacyGlBoundaryStats stats
            = Renderer::legacyGlBoundaryStats();
        std::printf(
            "OPENMW_PS3_GAME_SHELL_END result=%d state=%u queries=%u "
            "forwarded=%u rejected=%u\n",
            result,
            stats.stateAssignments,
            stats.queries,
            stats.forwardedCommands,
            stats.rejectedCommands);
        std::fflush(stdout);
#if defined(OPENMW_PS3_NATIVE_RSX_SINK)
        NativeRsxRuntime& runtime = nativeRsxRuntime();
        const Rsx::RsxNativeWorldStats& worldStats
            = runtime.device.nativeWorldStats();
        std::printf(
            "OPENMW_PS3_NATIVE_WORLD_END geometry_uploads=%u geometry_releases=%u "
            "texture_uploads=%u texture_releases=%u draws=%u world_draws=%u "
            "shadow_draws=%u ui_draws=%u rejected=%u resident_geometry=%llu "
            "resident_texture=%llu allocated_geometry=%llu allocated_texture=%llu "
            "retirements=%u reclaims=%u stalls=%u\n",
            worldStats.geometryUploads,
            worldStats.geometryReleases,
            worldStats.textureUploads,
            worldStats.textureReleases,
            worldStats.drawsSubmitted,
            worldStats.worldDrawsSubmitted,
            worldStats.shadowDrawsSubmitted,
            worldStats.uiDrawsSubmitted,
            worldStats.drawsRejected,
            static_cast<unsigned long long>(worldStats.residentGeometryBytes),
            static_cast<unsigned long long>(worldStats.residentTextureBytes),
            static_cast<unsigned long long>(worldStats.allocatedGeometryBytes),
            static_cast<unsigned long long>(worldStats.allocatedTextureBytes),
            worldStats.resourceRetirements,
            worldStats.retirementReclaims,
            worldStats.retirementStalls);
#if defined(OPENMW_PS3_NATIVE_FRAME_LIFECYCLE)
        const Rsx::NativeFrameLifecycleStats frameStats
            = runtime.device.frameLifecycleStats();
        const Rsx::PresentationFilterStats filterStats
            = runtime.device.presentationFilterStats();
        std::printf(
            "OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_END begin_requests=%u "
            "frames_begun=%u duplicate_begins=%u present_requests=%u "
            "frames_presented=%u rejected=%u active=%u shadow_begin_requests=%u "
            "shadow_admissions=%u shadow_suppressed=%u "
            "shadow_passes_begun=%u shadow_end_requests=%u shadow_published=%u "
            "shadow_discarded=%u shadow_ensure_requests=%u shadow_neutral=%u "
            "shadow_rejected=%u\n",
            frameStats.beginRequests,
            frameStats.framesBegun,
            frameStats.duplicateBegins,
            frameStats.presentRequests,
            frameStats.framesPresented,
            frameStats.rejectedRequests,
            runtime.device.frameActive() ? 1U : 0U,
            frameStats.shadowBeginRequests,
            frameStats.shadowAdmissionRequests,
            frameStats.shadowPassesSuppressed,
            frameStats.shadowPassesBegun,
            frameStats.shadowEndRequests,
            frameStats.shadowPassesPublished,
            frameStats.shadowPassesDiscarded,
            frameStats.shadowEnsureRequests,
            frameStats.neutralCascadesPublished,
            frameStats.shadowRequestsRejected);
        std::printf(
            "OPENMW_PS3_PRESENTATION_FILTER_END mode=%u requests=%u "
            "disabled=%u performance_protected=%u filtered=%u draws=%u "
            "eye_passes=%u copies=%u rejected=%u\n",
            static_cast<unsigned int>(
                runtime.device.presentationFilterMode()),
            filterStats.frameRequests,
            filterStats.disabledFrames,
            filterStats.performanceProtectedFrames,
            filterStats.filteredFrames,
            filterStats.drawsSubmitted,
            filterStats.eyePasses,
            filterStats.intermediateCopies,
            filterStats.rejectedFrames);
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        static_cast<void>(runtime.device.writeCombinedLoadCheckpoint(
            "shutdown"));
        const Renderer::CombinedLoadPerformanceStats performanceStats
            = runtime.device.combinedLoadPerformanceStats();
        std::printf(
            "OPENMW_PS3_COMBINED_LOAD_END schema=1 required=%u "
            "input_samples=%llu frames=%llu measured=%llu floor_pass=%llu "
            "floor_miss=%llu incomplete=%llu cadence_missed=%llu "
            "tier=%u checkpoints=%llu checkpoint_writes=%llu\n",
            performanceStats.requiredMaximumLoad ? 1U : 0U,
            static_cast<unsigned long long>(performanceStats.inputSamples),
            static_cast<unsigned long long>(performanceStats.framesPresented),
            static_cast<unsigned long long>(
                performanceStats.requiredMeasurements),
            static_cast<unsigned long long>(
                performanceStats.requiredFloorPasses),
            static_cast<unsigned long long>(
                performanceStats.requiredFloorMisses),
            static_cast<unsigned long long>(
                performanceStats.requiredIncompleteMeasurements),
            static_cast<unsigned long long>(
                performanceStats.cadenceMissedSlots),
            static_cast<unsigned int>(
                performanceStats.currentQualityTier),
            static_cast<unsigned long long>(
                performanceStats.checkpointAttempts),
            static_cast<unsigned long long>(
                performanceStats.checkpointWrites));
#endif
        std::fflush(stdout);
#endif
        runtime.sink.uninstall();
        runtime.device.shutdown();
#endif
#if defined(OPENMW_PS3_NATIVE_PREGAME_HANDOFF)
        Input::clearGameplayConfiguration();
        Renderer::clearCombinedLoadPerformance();
#endif
#if defined(OPENMW_PS3_TES3MP_GAME_SHELL)
        const Tes3mp::GameplayBridgeStats tes3mpStats
            = Tes3mp::gameplayBridgeStats();
        std::printf(
            "OPENMW_PS3_TES3MP_GAMEPLAY_END schema=2 bound=%u "
            "local_baseinfo=%u loaded=%u local_stats=%u "
            "baseinfo_send_attempts=%llu "
            "baseinfo_sends=%llu baseinfo_send_failures=%llu "
            "loaded_send_attempts=%llu loaded_sends=%llu "
            "loaded_send_failures=%llu stats_send_attempts=%llu "
            "stats_sends=%llu stats_send_failures=%llu "
            "stats_receives=%llu requests=%llu responses=%llu "
            "response_failures=%llu frames=%llu send_attempts=%llu "
            "sends=%llu send_failures=%llu "
            "receives=%llu replacements=%llu cell_send_attempts=%llu "
            "cell_sends=%llu cell_send_failures=%llu cell_receives=%llu "
            "cell_replacements=%llu cell_state_send_attempts=%llu "
            "cell_state_sends=%llu cell_state_send_failures=%llu "
            "baseinfo_receives=%llu gui_messages=%llu "
            "account_gui_responses=%llu account_gui_failures=%llu "
            "account_gui_deferred=%llu remote_players=%u "
            "local_events_ignored=%llu remote_disconnects=%llu "
            "registry_drops=%llu malformed=%u lost=%u poll_exhaustions=%u\n",
            tes3mpStats.bound ? 1U : 0U,
            tes3mpStats.localBaseInfoPublished ? 1U : 0U,
            tes3mpStats.localPlayerLoaded ? 1U : 0U,
            tes3mpStats.localStatsDynamicPublished ? 1U : 0U,
            static_cast<unsigned long long>(
                tes3mpStats.baseInfoSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.baseInfoSends),
            static_cast<unsigned long long>(
                tes3mpStats.baseInfoSendFailures),
            static_cast<unsigned long long>(tes3mpStats.loadedSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.loadedSends),
            static_cast<unsigned long long>(tes3mpStats.loadedSendFailures),
            static_cast<unsigned long long>(
                tes3mpStats.statsDynamicSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.statsDynamicSends),
            static_cast<unsigned long long>(
                tes3mpStats.statsDynamicSendFailures),
            static_cast<unsigned long long>(tes3mpStats.statsDynamicReceives),
            static_cast<unsigned long long>(tes3mpStats.localDataRequests),
            static_cast<unsigned long long>(tes3mpStats.localDataResponses),
            static_cast<unsigned long long>(
                tes3mpStats.localDataResponseFailures),
            static_cast<unsigned long long>(tes3mpStats.frames),
            static_cast<unsigned long long>(
                tes3mpStats.positionSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.positionSends),
            static_cast<unsigned long long>(
                tes3mpStats.positionSendFailures),
            static_cast<unsigned long long>(tes3mpStats.positionReceives),
            static_cast<unsigned long long>(
                tes3mpStats.remotePositionReplacements),
            static_cast<unsigned long long>(
                tes3mpStats.cellChangeSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.cellChangeSends),
            static_cast<unsigned long long>(
                tes3mpStats.cellChangeSendFailures),
            static_cast<unsigned long long>(
                tes3mpStats.cellChangeReceives),
            static_cast<unsigned long long>(
                tes3mpStats.remoteCellChangeReplacements),
            static_cast<unsigned long long>(
                tes3mpStats.cellStateSendAttempts),
            static_cast<unsigned long long>(tes3mpStats.cellStateSends),
            static_cast<unsigned long long>(
                tes3mpStats.cellStateSendFailures),
            static_cast<unsigned long long>(tes3mpStats.baseInfoReceives),
            static_cast<unsigned long long>(tes3mpStats.guiMessages),
            static_cast<unsigned long long>(tes3mpStats.accountGuiResponses),
            static_cast<unsigned long long>(
                tes3mpStats.accountGuiResponseFailures),
            static_cast<unsigned long long>(tes3mpStats.accountGuiDeferred),
            tes3mpStats.remotePlayers,
            static_cast<unsigned long long>(
                tes3mpStats.localPlayerEventsIgnored),
            static_cast<unsigned long long>(tes3mpStats.remoteDisconnects),
            static_cast<unsigned long long>(tes3mpStats.remoteRegistryDrops),
            tes3mpStats.malformedPackets,
            tes3mpStats.connectionLosses,
            tes3mpStats.pollBudgetExhaustions);
#if defined(OPENMW_PS3_TES3MP_REMOTE_ACTORS)
        const Tes3mp::OpenMwRemotePlayerStats remoteActorStats
            = Tes3mp::openMwRemotePlayerStats();
        std::printf(
            "OPENMW_PS3_TES3MP_REMOTE_ACTORS_END schema=2 tracked=%u "
            "references=%u snapshots=%llu incomplete=%llu record_creates=%llu "
            "record_overrides=%llu actor_creates=%llu actor_deletes=%llu "
            "base_reloads=%llu cell_moves=%llu interpolated=%llu "
            "teleports=%llu directions=%llu stats_updates=%llu "
            "inactive_deferrals=%llu "
            "missing_deferrals=%llu invalid=%llu disconnects=%llu "
            "session_clears=%llu world_resets=%llu failures=%llu\n",
            remoteActorStats.trackedPlayers,
            remoteActorStats.engineReferences,
            static_cast<unsigned long long>(remoteActorStats.snapshots),
            static_cast<unsigned long long>(
                remoteActorStats.incompleteSnapshots),
            static_cast<unsigned long long>(remoteActorStats.recordCreates),
            static_cast<unsigned long long>(remoteActorStats.recordOverrides),
            static_cast<unsigned long long>(remoteActorStats.actorCreates),
            static_cast<unsigned long long>(remoteActorStats.actorDeletes),
            static_cast<unsigned long long>(remoteActorStats.baseInfoReloads),
            static_cast<unsigned long long>(remoteActorStats.cellMoves),
            static_cast<unsigned long long>(
                remoteActorStats.interpolatedFrames),
            static_cast<unsigned long long>(remoteActorStats.teleports),
            static_cast<unsigned long long>(remoteActorStats.directionUpdates),
            static_cast<unsigned long long>(
                remoteActorStats.statsDynamicUpdates),
            static_cast<unsigned long long>(
                remoteActorStats.inactiveCellDeferrals),
            static_cast<unsigned long long>(
                remoteActorStats.missingCellDeferrals),
            static_cast<unsigned long long>(remoteActorStats.invalidSnapshots),
            static_cast<unsigned long long>(remoteActorStats.disconnects),
            static_cast<unsigned long long>(remoteActorStats.sessionClears),
            static_cast<unsigned long long>(remoteActorStats.worldResets),
            static_cast<unsigned long long>(remoteActorStats.applyFailures));
#endif
        Tes3mp::unbindGameplaySession();
        tes3mpSession().stop();
#endif
        const Spu::SpuLz4Stats spuLz4BeforeShutdown = Spu::spuLz4Stats();
        Spu::shutdownSpuLz4Runtime();
        const Spu::SpuLz4Stats spuLz4AfterShutdown = Spu::spuLz4Stats();
        std::printf(
            "OPENMW_PS3_SPU_LZ4_END schema=1 initialized=%u healthy=%u "
            "requests=%llu completed=%llu fallbacks=%llu rejected=%u "
            "decode_failures=%u timeouts=%u protocol_failures=%u "
            "input_bytes=%llu output_bytes=%llu worker_us=%llu "
            "starts=%u stops=%u\n",
            spuLz4BeforeShutdown.initialized ? 1U : 0U,
            spuLz4BeforeShutdown.healthy ? 1U : 0U,
            static_cast<unsigned long long>(spuLz4AfterShutdown.requests),
            static_cast<unsigned long long>(spuLz4AfterShutdown.completed),
            static_cast<unsigned long long>(spuLz4AfterShutdown.ppuFallbacks),
            spuLz4AfterShutdown.rejected,
            spuLz4AfterShutdown.decodeFailures,
            spuLz4AfterShutdown.timeouts,
            spuLz4AfterShutdown.protocolFailures,
            static_cast<unsigned long long>(spuLz4AfterShutdown.inputBytes),
            static_cast<unsigned long long>(spuLz4AfterShutdown.outputBytes),
            static_cast<unsigned long long>(spuLz4AfterShutdown.workerUsecs),
            spuLz4AfterShutdown.workerStarts,
            spuLz4AfterShutdown.workerStops);
        std::fflush(stdout);
        sStarted = false;
    }
}
