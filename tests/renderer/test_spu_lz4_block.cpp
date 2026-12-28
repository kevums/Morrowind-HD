#include "../../platform/ps3/spu/SpuLz4Shared.h"
#include "../../platform/ps3/spu/SpuLz4Block.h"

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace
{
    int failures = 0;

#define CHECK(condition) \
    do \
    { \
        if (!(condition)) \
        { \
            std::fprintf(stderr, "CHECK failed at line %d: %s\n", \
                __LINE__, #condition); \
            ++failures; \
        } \
    } while (false)
}

int main()
{
    std::array<std::uint8_t, 64> output {};

    const std::array<std::uint8_t, 15> literal {
        0xe0U, 'O', 'p', 'e', 'n', 'M', 'W', '-', 'P', 'S', '3', '-', 'S',
        'P', 'U'
    };
    CHECK(openmwPs3DecodeLz4Block(literal.data(), literal.size(),
              output.data(), output.size())
        == 14);
    CHECK(output[0] == 'O' && output[13] == 'U');

    const std::array<std::uint8_t, 9> overlap {
        0x44U, 'A', 'B', 'C', 'D', 4U, 0U, 0x10U, 'A'
    };
    output.fill(0);
    CHECK(openmwPs3DecodeLz4Block(overlap.data(), overlap.size(),
              output.data(), output.size())
        == 13);
    for (std::size_t index = 0; index < 13; ++index)
        CHECK(output[index] == "ABCD"[index % 4]);

    const std::array<std::uint8_t, 3> zeroOffset {0U, 0U, 0U};
    CHECK(openmwPs3DecodeLz4Block(zeroOffset.data(), zeroOffset.size(),
              output.data(), output.size())
        == OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED);
    CHECK(openmwPs3DecodeLz4Block(overlap.data(), overlap.size(),
              output.data(), 12)
        == OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED);
    CHECK(openmwPs3DecodeLz4Block(literal.data(), literal.size() - 1U,
              output.data(), output.size())
        == OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED);

    return failures == 0 ? 0 : 1;
}
