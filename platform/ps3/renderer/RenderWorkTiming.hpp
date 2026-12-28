#pragma once

#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>

namespace OpenMWPS3::Renderer
{
    enum class RenderWorkKind : unsigned
    {
        WorldCallback, ShaderDispatch, ResourceEmit, GeometryEnsure, TextureEnsure,
        UiSubmit, FrameBegin, FramePresent, FlipWait, IdleWait, Cadence, HandTargets, Count
    };

    struct RenderWorkCounter
    {
        std::atomic<std::uint64_t> usecs { 0 };
        std::atomic<unsigned> calls { 0 };
    };

    // Inclusive CPU wall times. Nested categories must not be added together.
    // Atomic counters permit observers on a viewer draw thread; a scope still
    // active when rendering returns invalidates that frame rather than being
    // silently credited to the next frame. No synchronization wait is added.
    struct RenderWorkTiming
    {
        inline static std::array<RenderWorkCounter, static_cast<unsigned>(RenderWorkKind::Count)> counters {};
        inline static std::atomic<bool> enabled { false };
        inline static std::atomic<bool> invalid { false };
        inline static std::atomic<unsigned> epoch { 0 };
        inline static std::atomic<unsigned> activeScopes { 0 };

        static std::int64_t now()
        {
            return std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now().time_since_epoch()).count();
        }

        static void begin()
        {
            enabled = false;
            invalid = activeScopes.load() != 0;
            ++epoch;
            for (auto& counter : counters)
            {
                counter.usecs = 0;
                counter.calls = 0;
            }
            enabled = true;
        }

        static void end()
        {
            enabled = false;
            if (activeScopes.load() != 0)
                invalid = true;
        }

        static void report(unsigned sample, unsigned frame)
        {
            constexpr std::array<const char*, static_cast<unsigned>(RenderWorkKind::Count)> Names {
                "world_callback", "shader_dispatch", "resource_emit", "geometry_ensure", "texture_ensure",
                "ui_submit", "frame_begin", "frame_present", "flip_wait", "idle_wait", "cadence", "hand_targets"
            };
            std::printf("OPENMW_PS3_WP1336_RENDER_WORK schema=1 sample=%u frame=%u valid=%u active_scopes=%u",
                sample, frame, !invalid.load() && activeScopes.load() == 0 ? 1U : 0U, activeScopes.load());
            for (unsigned i = 0; i < counters.size(); ++i)
                std::printf(" %s_us=%llu %s_calls=%u", Names[i],
                    static_cast<unsigned long long>(counters[i].usecs.load()), Names[i], counters[i].calls.load());
            std::printf("\n");
        }
    };

    class RenderWorkScope
    {
    public:
        explicit RenderWorkScope(RenderWorkKind kind) : mKind(kind)
        {
            if (!RenderWorkTiming::enabled.load())
                return;
            mEpoch = RenderWorkTiming::epoch.load();
            ++RenderWorkTiming::activeScopes;
            if (!RenderWorkTiming::enabled.load() || mEpoch != RenderWorkTiming::epoch.load())
            {
                RenderWorkTiming::invalid = true;
                --RenderWorkTiming::activeScopes;
                return;
            }
            mStarted = RenderWorkTiming::now();
            mActive = true;
        }

        ~RenderWorkScope()
        {
            if (!mActive)
                return;
            const auto completed = RenderWorkTiming::now();
            if (mEpoch != RenderWorkTiming::epoch.load() || completed < mStarted)
                RenderWorkTiming::invalid = true;
            else
            {
                auto& counter = RenderWorkTiming::counters[static_cast<unsigned>(mKind)];
                counter.usecs.fetch_add(static_cast<std::uint64_t>(completed - mStarted));
                ++counter.calls;
            }
            --RenderWorkTiming::activeScopes;
        }

        RenderWorkScope(const RenderWorkScope&) = delete;
        RenderWorkScope& operator=(const RenderWorkScope&) = delete;

    private:
        RenderWorkKind mKind;
        bool mActive = false;
        unsigned mEpoch = 0;
        std::int64_t mStarted = 0;
    };
}
