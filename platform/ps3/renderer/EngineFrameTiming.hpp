#pragma once

#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>

#include "NearbyRenderDiagnostic.hpp"
#include "RenderWorkTiming.hpp"

namespace OpenMWPS3::Renderer
{
    // Diagnostic CPU wall time, including waits on this thread. This neither
    // inserts GPU waits nor measures GPU execution time or displayed FPS.
    struct EngineFrameTiming
    {
        enum Phase : unsigned
        {
            Prelude, Input, Sound, LuaSync, State, Scripts, Mechanics,
            GameplayInput, Physics, World, Tes3mp, Gui, Resources, Events,
            Update, TrackedHands, Focus, LuaStart, Rendering, LuaFinish, Count
        };
        static constexpr unsigned SampleLimit = 256;
        inline static unsigned samples = 0;
        inline static unsigned lastReportedFrame = 0;
        inline static bool lastFrameReported = false;

        static std::int64_t now()
        {
            return std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now().time_since_epoch()).count();
        }

        EngineFrameTiming()
            : enabled(nearbyRenderDiagnostic.enabled.load() && samples < SampleLimit),
              started(enabled ? now() : 0), last(started)
        {
            lastFrameReported = false;
        }

        void mark(Phase next)
        {
            if (!enabled)
                return;
            const auto tick = now();
            if (tick < last)
                monotonic = false;
            elapsed[phase] += tick - last;
            last = tick;
            if (phase == Rendering && next != Rendering)
                RenderWorkTiming::end();
            if (phase != Rendering && next == Rendering)
                RenderWorkTiming::begin();
            phase = next;
        }

        void finish(unsigned frame, unsigned endFrame, float simulationSeconds)
        {
            if (!enabled)
                return;
            mark(phase);
            if (nearbyRenderDiagnostic.mainTerrainFrames.load() == 0)
                return;
            ++samples;
            lastReportedFrame = frame;
            lastFrameReported = true;
            std::printf("OPENMW_PS3_WP1335_ENGINE_PHASE schema=1 sample=%u frame=%u end_frame=%u "
                "simulation_seconds=%.6f monotonic=%u caught_exception=%u total_us=%lld "
                "prelude_us=%lld input_us=%lld sound_us=%lld lua_sync_us=%lld state_us=%lld "
                "scripts_us=%lld mechanics_us=%lld gameplay_input_us=%lld physics_us=%lld "
                "world_us=%lld tes3mp_us=%lld gui_us=%lld resources_us=%lld events_us=%lld "
                "update_us=%lld tracked_hands_us=%lld focus_us=%lld lua_start_us=%lld "
                "rendering_us=%lld lua_finish_us=%lld\n",
                samples, frame, endFrame, static_cast<double>(simulationSeconds),
                monotonic ? 1U : 0U, caughtException ? 1U : 0U,
                static_cast<long long>(last - started),
                elapsed[Prelude], elapsed[Input], elapsed[Sound], elapsed[LuaSync], elapsed[State],
                elapsed[Scripts], elapsed[Mechanics], elapsed[GameplayInput], elapsed[Physics],
                elapsed[World], elapsed[Tes3mp], elapsed[Gui], elapsed[Resources], elapsed[Events],
                elapsed[Update], elapsed[TrackedHands], elapsed[Focus], elapsed[LuaStart],
                elapsed[Rendering], elapsed[LuaFinish]);
            RenderWorkTiming::report(samples, frame);
        }

        bool enabled;
        bool monotonic = true;
        bool caughtException = false;
        std::int64_t started;
        std::int64_t last;
        Phase phase = Prelude;
        std::array<long long, Count> elapsed {};
    };

    struct EngineLoopTiming
    {
        EngineLoopTiming()
            : enabled(nearbyRenderDiagnostic.enabled.load()
                && EngineFrameTiming::samples < EngineFrameTiming::SampleLimit)
        {
            if (enabled)
                ticks[0] = EngineFrameTiming::now();
        }

        void mark(unsigned index)
        {
            if (enabled)
                ticks[index] = EngineFrameTiming::now();
        }

        void finish(unsigned frame, unsigned endFrame)
        {
            if (!enabled || !EngineFrameTiming::lastFrameReported
                || EngineFrameTiming::lastReportedFrame != frame)
                return;
            mark(4);
            bool monotonic = true;
            for (unsigned i = 1; i < ticks.size(); ++i)
                monotonic = monotonic && ticks[i] >= ticks[i - 1];
            std::printf("OPENMW_PS3_WP1335_LOOP_PHASE schema=1 sample=%u frame=%u end_frame=%u "
                "monotonic=%u total_us=%lld advance_us=%lld engine_us=%lld post_us=%lld limiter_us=%lld\n",
                EngineFrameTiming::samples, frame, endFrame, monotonic ? 1U : 0U,
                static_cast<long long>(ticks[4] - ticks[0]),
                static_cast<long long>(ticks[1] - ticks[0]),
                static_cast<long long>(ticks[2] - ticks[1]),
                static_cast<long long>(ticks[3] - ticks[2]),
                static_cast<long long>(ticks[4] - ticks[3]));
        }

        bool enabled;
        std::array<std::int64_t, 5> ticks {};
    };
}
