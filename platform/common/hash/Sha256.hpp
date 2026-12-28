#pragma once

#include <array>
#include <cstdint>
#include <string_view>

namespace OpenMWPS3::Hash
{
    using Sha256Digest = std::array<std::uint8_t, 32>;
    using Sha256Hex = std::array<char, 65>;

    [[nodiscard]] Sha256Digest sha256(std::string_view bytes);
    [[nodiscard]] Sha256Hex toLowerHex(const Sha256Digest& digest);
    [[nodiscard]] Sha256Hex sha256LowerHex(std::string_view bytes);
}
