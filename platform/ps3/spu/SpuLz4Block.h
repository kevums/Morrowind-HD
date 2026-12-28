#ifndef OPENMW_PS3_PLATFORM_PS3_SPU_LZ4_BLOCK_H
#define OPENMW_PS3_PLATFORM_PS3_SPU_LZ4_BLOCK_H

#include "SpuLz4Shared.h"

#include <stdint.h>

static inline int openmwPs3ExtendLz4Length(const uint8_t** cursor,
    const uint8_t* end, uint32_t* length)
{
    uint8_t extension = 0;
    do
    {
        if (*cursor >= end)
            return 0;
        extension = *(*cursor)++;
        if (*length > UINT32_MAX - extension)
            return 0;
        *length += extension;
    } while (extension == 255U);
    return 1;
}

// Decodes one raw LZ4 block. The byte-at-a-time match loop is intentional:
// it implements overlapping LZ4 matches identically on PPU, SPU, and host.
static inline int32_t openmwPs3DecodeLz4Block(const uint8_t* source,
    uint32_t sourceBytes, uint8_t* output, uint32_t outputCapacity)
{
    if (source == 0 || output == 0 || sourceBytes == 0)
        return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;

    const uint8_t* cursor = source;
    const uint8_t* const sourceEnd = source + sourceBytes;
    uint8_t* destination = output;
    uint8_t* const outputEnd = output + outputCapacity;

    while (cursor < sourceEnd)
    {
        const uint8_t token = *cursor++;
        uint32_t literalBytes = (uint32_t)(token >> 4U);
        if (literalBytes == 15U
            && !openmwPs3ExtendLz4Length(
                &cursor, sourceEnd, &literalBytes))
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;
        if (literalBytes > (uint32_t)(sourceEnd - cursor)
            || literalBytes > (uint32_t)(outputEnd - destination))
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;
        for (uint32_t index = 0; index < literalBytes; ++index)
            *destination++ = *cursor++;

        if (cursor == sourceEnd)
            return (int32_t)(destination - output);
        if ((uint32_t)(sourceEnd - cursor) < 2U)
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;

        const uint32_t offset
            = (uint32_t)cursor[0] | ((uint32_t)cursor[1] << 8U);
        cursor += 2;
        if (offset == 0U || offset > (uint32_t)(destination - output))
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;

        uint32_t matchBytes = (uint32_t)(token & 0x0fU);
        if (matchBytes == 15U
            && !openmwPs3ExtendLz4Length(
                &cursor, sourceEnd, &matchBytes))
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;
        if (matchBytes > UINT32_MAX - 4U)
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;
        matchBytes += 4U;
        if (matchBytes > (uint32_t)(outputEnd - destination))
            return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;

        uint8_t* match = destination - offset;
        for (uint32_t index = 0; index < matchBytes; ++index)
            *destination++ = *match++;
    }
    return OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED;
}

#endif
