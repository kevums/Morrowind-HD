#include "Sha256.hpp"
#include "Sha256Stream.hpp"

namespace OpenMWPS3::Hash
{
    Sha256Digest sha256(std::string_view bytes)
    {
        Sha256Stream stream;
        stream.update(bytes);
        return stream.digest();
    }

    Sha256Hex toLowerHex(const Sha256Digest& digest)
    {
        constexpr char Digits[] = "0123456789abcdef";
        Sha256Hex result {};
        for (std::size_t index = 0; index < digest.size(); ++index)
        {
            result[index * 2] = Digits[digest[index] >> 4U];
            result[index * 2 + 1] = Digits[digest[index] & 0x0fU];
        }
        result.back() = '\0';
        return result;
    }

    Sha256Hex sha256LowerHex(std::string_view bytes)
    {
        return toLowerHex(sha256(bytes));
    }
}
