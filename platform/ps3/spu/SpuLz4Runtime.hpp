#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Spu
{
    enum class SpuLz4Result : std::uint8_t
    {
        Decoded = 0,
        Unavailable,
        Rejected,
        DecodeFailed,
        TimedOut,
        ProtocolFailed,
    };

    struct SpuLz4Stats
    {
        std::uint64_t requests = 0;
        std::uint64_t completed = 0;
        std::uint64_t inputBytes = 0;
        std::uint64_t outputBytes = 0;
        std::uint64_t workerUsecs = 0;
        std::uint64_t ppuFallbacks = 0;
        std::uint32_t initializationAttempts = 0;
        std::uint32_t initializationFailures = 0;
        std::uint32_t rejected = 0;
        std::uint32_t decodeFailures = 0;
        std::uint32_t timeouts = 0;
        std::uint32_t protocolFailures = 0;
        std::uint32_t workerStarts = 0;
        std::uint32_t workerStops = 0;
        bool initialized = false;
        bool healthy = false;
    };

    inline constexpr std::size_t SpuLz4MaximumInputBytes = 48U * 1024U;
    inline constexpr std::size_t SpuLz4MaximumOutputBytes = 96U * 1024U;

    SpuLz4Result trySpuLz4Decompress(const void* source,
        std::size_t sourceBytes, void* output, std::size_t outputCapacity,
        std::size_t& decodedBytes);
    void recordSpuLz4PpuFallback(SpuLz4Result reason);
    SpuLz4Stats spuLz4Stats();
    void shutdownSpuLz4Runtime();
}
