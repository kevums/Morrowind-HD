#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_TRACE_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_TRACE_HPP

#include "InputContracts.hpp"

#include <cstddef>
#include <span>

namespace OpenMWPS3::Input
{
    inline constexpr std::size_t InputTraceHeaderSize = 16;
    inline constexpr std::size_t InputTraceFrameSize = 200;
    inline constexpr std::uint16_t InputTraceSchemaVersion = 1;
    inline constexpr std::size_t MaximumInputTraceFrames = 36000;

    enum class TraceStatus : std::uint8_t
    {
        Ok = 0,
        DestinationTooSmall,
        Truncated,
        BadMagic,
        UnsupportedSchema,
        WrongFrameSize,
        TooManyFrames,
        SizeMismatch,
        InvalidFrame,
        TimestampRegressed,
    };

    struct TraceResult
    {
        TraceStatus status = TraceStatus::Ok;
        std::size_t frameCount = 0;
        std::size_t bytes = 0;
    };

    std::size_t encodedInputTraceSize(std::size_t frameCount);
    TraceResult encodeInputTrace(std::span<const RawInputFrame> frames,
        std::span<std::byte> destination);
    TraceResult decodeInputTrace(std::span<const std::byte> source,
        std::span<RawInputFrame> destination);
}

#endif
