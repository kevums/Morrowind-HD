#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Tes3mp
{
    inline constexpr char Version[] = "0.8.1";
    inline constexpr std::uint32_t ProtocolVersion = 10;
    inline constexpr std::uint32_t CrabNetProtocolVersion = 7;
    inline constexpr char Commit[]
        = "68954091c54d0596037c4fb54d2812313b7582a1";
    inline constexpr char ConnectionPassword[]
        = "0.8.11068954091c54d0596037c4fb54d2812313b7582a1";
    inline constexpr char DefaultPlayerName[] = "OpenMW PS3";
    inline constexpr char DefaultServerPassword[] = "blankpassword";
    inline constexpr std::uint16_t DefaultServerPort = 25565;
    inline constexpr std::size_t MaximumHostBytes = 255;
    inline constexpr std::size_t MaximumNameBytes = 256;
    inline constexpr std::size_t MaximumPasswordBytes = 256;
    inline constexpr std::size_t MaximumDataFiles = 1000;
    inline constexpr std::size_t MaximumDataFileNameBytes = 256;
    inline constexpr std::size_t MaximumEndpointConfigBytes = 256U * 1024U;
}
