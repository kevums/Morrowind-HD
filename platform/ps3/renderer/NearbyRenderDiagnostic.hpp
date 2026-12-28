#pragma once

#include <array>
#include <atomic>
#include <cstdint>
#include <string_view>

namespace OpenMWPS3::Renderer
{
    // Opt-in diagnostic coordination only. A map/orthographic pass must not
    // trigger the main-view screenshot, nor may two stereo eyes count as frames.
    struct NearbyRenderDiagnostic
    {
        std::atomic<bool> enabled { false };
        std::atomic<bool> active { false };
        std::atomic<std::uint32_t> frame { 0 };
        std::atomic<std::uint32_t> lastMainTerrainFrame { 0 };
        std::atomic<std::uint32_t> mainTerrainFrames { 0 };
        std::atomic<bool> captureAttempted { false };
        std::atomic<bool> firstTerrainSkipReported { false };
        std::atomic<std::uint32_t> observations { 0 };
        std::atomic<std::uint32_t> passSamples { 0 };
        std::atomic<std::uint32_t> rejectionSamples { 0 };

        struct RejectionIdentity
        {
            std::uint32_t reason;
            const void* drawable;
            const void* callbackType;
            int bin;
            bool operator==(const RejectionIdentity&) const = default;
        };

        std::uint32_t reserveRejectionDetail(const RejectionIdentity& identity)
        {
            RejectionGuard lock(rejectionLock);
            const auto count = rejectionSamples.load();
            for (std::uint32_t i = 0; i < count; ++i)
                if (rejectionIdentities[i] == identity)
                    return 0;
            if (count >= rejectionIdentities.size())
                return 0;
            rejectionIdentities[count] = identity;
            rejectionSamples = count + 1;
            return count + 1;
        }

        static constexpr bool isMainSceneCamera(bool perspective, bool primaryCamera, std::string_view name)
        {
            // OpenMW's primary scene renders through an intermediate FBO.
            // Target type alone cannot distinguish it from a map/reflection.
            return perspective && primaryCamera && name == "SceneCam";
        }

        static std::uint32_t reserve(std::atomic<std::uint32_t>& counter, std::uint32_t limit)
        {
            auto value = counter.load();
            while (value < limit)
                if (counter.compare_exchange_weak(value, value + 1))
                    return value + 1;
            return 0;
        }

        bool beginObservation()
        {
            return enabled.load() && mainTerrainFrames.load() < 16 && passSamples.load() < 96
                && reserve(observations, 1024) != 0;
        }

        void reset(bool requested)
        {
            enabled = requested;
            active = false;
            frame = 0;
            lastMainTerrainFrame = 0;
            mainTerrainFrames = 0;
            captureAttempted = false;
            firstTerrainSkipReported = false;
            observations = 0;
            passSamples = 0;
            {
                RejectionGuard lock(rejectionLock);
                rejectionSamples = 0;
            }
        }

        void beginFrame(std::uint32_t number)
        {
            if (!enabled.load())
                return;
            frame = number;
            active = true;
        }

        bool observeTerrain(bool perspective, bool mainSceneCamera, std::uint32_t submissions)
        {
            if (!enabled.load() || !active.load() || !perspective || !mainSceneCamera || submissions == 0)
                return false;
            const auto current = frame.load();
            if (current == 0 || lastMainTerrainFrame.exchange(current) == current)
                return false;
            ++mainTerrainFrames;
            return true;
        }

        bool takeCaptureRequest()
        {
            return enabled.load() && mainTerrainFrames.load() >= 8
                && lastMainTerrainFrame.load() == frame.load()
                && !captureAttempted.exchange(true);
        }

        bool takeFirstTerrainSkipRequest(bool mainSceneCamera, std::uint32_t terrainSubmissions,
            std::uint32_t skippedSubmissions)
        {
            return enabled.load() && active.load() && frame.load() != 0 && mainSceneCamera
                && terrainSubmissions != 0 && skippedSubmissions != 0 && mainTerrainFrames.load() == 0
                && !firstTerrainSkipReported.exchange(true);
        }

    private:
        // Bound detail output by unique failures. Repeated debug/callback
        // failures must not consume every slot before a later model appears.
        // The standalone RSX SDK has no std::mutex. This tiny diagnostic-only
        // critical section needs no scheduler or engine threading dependency.
        struct RejectionGuard
        {
            explicit RejectionGuard(std::atomic_flag& value) : flag(value)
            {
                while (flag.test_and_set(std::memory_order_acquire)) {}
            }
            ~RejectionGuard() { flag.clear(std::memory_order_release); }
            std::atomic_flag& flag;
        };
        std::atomic_flag rejectionLock = ATOMIC_FLAG_INIT;
        std::array<RejectionIdentity, 32> rejectionIdentities {};
    };

    inline NearbyRenderDiagnostic nearbyRenderDiagnostic;
}
