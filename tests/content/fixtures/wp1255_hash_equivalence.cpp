#include <components/files/hash.hpp>

#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>

int main()
{
    constexpr std::array<std::size_t, 11> sizes{
        0, 1, 4095, 4096, 4097, 8191, 8192, 8193, 7366, 204380, 262144
    };

    for (const std::size_t size : sizes)
    {
        std::string bytes(size, '\0');
        std::uint32_t state = 0x6d2b79f5u;
        for (char& value : bytes)
        {
            state = state * 1664525u + 1013904223u;
            value = static_cast<char>(state >> 24);
        }

        std::istringstream stream(bytes, std::ios_base::in | std::ios_base::binary);
        const auto streamHash = Files::getHash("wp1255-equivalence", stream);
        const auto directHash = Files::getHashBytes(bytes);
        if (streamHash != directHash || stream.tellg() != std::streampos(0))
        {
            std::cerr << "WP1255_HASH_EQUIVALENCE_FAIL size=" << size << '\n';
            return 1;
        }
    }

    std::cout << "WP1255_HASH_EQUIVALENCE_PASS cases=" << sizes.size()
              << " max_bytes=" << sizes.back() << '\n';
    return 0;
}
