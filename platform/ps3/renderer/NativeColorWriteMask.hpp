#pragma once

#include <cstdint>

namespace OpenMWPS3::Renderer
{
    inline constexpr std::uint8_t ColorWriteRed = 1;
    inline constexpr std::uint8_t ColorWriteGreen = 2;
    inline constexpr std::uint8_t ColorWriteBlue = 4;
    inline constexpr std::uint8_t ColorWriteAlpha = 8;
    inline constexpr std::uint8_t ColorWriteAll = 15;

    constexpr bool validColorWriteMask(std::uint8_t mask) { return mask <= ColorWriteAll; }

    constexpr std::uint8_t colorWriteMask(bool red, bool green, bool blue, bool alpha)
    {
        return (red ? ColorWriteRed : 0) | (green ? ColorWriteGreen : 0)
            | (blue ? ColorWriteBlue : 0) | (alpha ? ColorWriteAlpha : 0);
    }

    // Each backend supplies its actual API channel bits, including MRT bits.
    constexpr std::uint32_t colorWriteMaskWord(std::uint8_t mask, std::uint32_t red,
        std::uint32_t green, std::uint32_t blue, std::uint32_t alpha)
    {
        return ((mask & ColorWriteRed) ? red : 0) | ((mask & ColorWriteGreen) ? green : 0)
            | ((mask & ColorWriteBlue) ? blue : 0) | ((mask & ColorWriteAlpha) ? alpha : 0);
    }
}
