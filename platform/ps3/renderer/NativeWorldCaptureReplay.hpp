#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

#include "NativeWorldBackend.hpp"

namespace OpenMWPS3::Renderer
{
    enum class NativeWorldReplayStatus : std::uint8_t
    {
        Success,
        InputTooSmall,
        InvalidMagic,
        UnsupportedSchema,
        InvalidHeader,
        LimitExceeded,
        InvalidFrameState,
        InvalidGeometry,
        InvalidTexture,
        InvalidPacket,
        AllocationFailed,
        BackendRejected,
        TrailingData,
    };

    struct NativeWorldCaptureInfo
    {
        std::uint32_t schemaVersion = 0;
        NativeWorldFrameState frameState {};
        std::uint32_t geometryCount = 0;
        std::uint32_t textureCount = 0;
        std::uint32_t packetCount = 0;
        std::uint32_t triangleCount = 0;
        std::uint64_t vertexBytes = 0;
        std::uint64_t indexBytes = 0;
        std::uint64_t textureBytes = 0;
        std::uint64_t fileBytes = 0;
    };

    struct NativeWorldReplayStats
    {
        NativeWorldReplayStatus status = NativeWorldReplayStatus::InputTooSmall;
        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t packetsSubmitted = 0;
        std::uint32_t trianglesSubmitted = 0;
        std::uint64_t bytesConsumed = 0;
    };

    struct NativeShadowReplayDelta
    {
        bool enabled = false;
        float projection10 = 0.f;
        float modelView11Add = 0.f;
    };

    [[nodiscard]] std::string_view nativeWorldReplayStatusName(NativeWorldReplayStatus status);
    [[nodiscard]] bool readNativeWorldCaptureInfo(std::span<const std::uint8_t> bytes,
        NativeWorldCaptureInfo& info, NativeWorldReplayStatus& status);
    [[nodiscard]] bool replayNativeWorldCapture(std::span<const std::uint8_t> bytes,
        NativeResourceBackend& backend,
        const std::array<NativeResourceHandle, 3>& shadowTextures,
        NativeWorldReplayStats& stats,
        const NativeShadowReplayDelta& shadowDelta = {});
}
