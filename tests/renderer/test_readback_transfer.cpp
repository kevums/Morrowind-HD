#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>
#include "platform/ps3/rsx/RsxReadbackTransfer.h"

namespace
{
    std::vector<unsigned char> source, destination;
    std::uint32_t inputPitch, outputPitch, rowBytes, rowCount, transfers;
}
void rsxSetTransferDataMode(gcmContextData*, unsigned char mode)
{
    assert(mode == GCM_TRANSFER_LOCAL_TO_MAIN);
}
void rsxSetTransferDataFormat(gcmContextData*, std::int32_t inPitch, std::int32_t outPitch,
    u32 bytes, u32 rows, unsigned char inBytes, unsigned char outBytes)
{
    assert(inPitch >= 0 && inPitch <= 32767 && outPitch >= 0 && outPitch <= 32767);
    assert(bytes > 0 && bytes <= 0x3fffff && rows > 0 && rows <= 2047);
    assert(inBytes == 1 && outBytes == 1);
    inputPitch = inPitch; outputPitch = outPitch; rowBytes = bytes; rowCount = rows;
}
void rsxSetTransferDataOffset(gcmContextData*, u32 dst, u32 src)
{
    ++transfers;
    for (u32 row = 0; row < rowCount; ++row)
    {
        assert(src + row * inputPitch + rowBytes <= source.size());
        assert(dst + row * outputPitch + rowBytes <= destination.size());
        std::memcpy(destination.data() + dst + row * outputPitch,
            source.data() + src + row * inputPitch, rowBytes);
    }
}
static void verify(u32 width, u32 height, u32 sourcePitch, u32 destinationPitch, u32 sourceY)
{
    constexpr u32 sourceOffset = 16, destinationOffset = 32;
    source.resize(sourceOffset + (sourceY + height) * sourcePitch + 32);
    destination.assign(destinationOffset + height * destinationPitch + 32, 0xa5);
    for (std::size_t i = 0; i < source.size(); ++i)
        source[i] = static_cast<unsigned char>((i * 17 + i / 256) % 251);
    auto expected = destination;
    for (u32 row = 0; row < height; ++row)
        std::copy_n(source.data() + sourceOffset + (sourceY + row) * sourcePitch,
            width * 4, expected.data() + destinationOffset + row * destinationPitch);
    transfers = 0;
    gcmContextData context {};
    openmw_ps3_copy_readback_surface(&context, destinationOffset, destinationPitch,
        sourceOffset, sourcePitch, width, height, sourceY);
    assert(destination == expected); // Includes untouched padding and guard bytes.
    assert(transfers == 0 || (width > 0 && height > 0));
}
int main()
{
    verify(1280, 134, 7680, 7808, 402); // The actual corrupted capture band.
    verify(5, 2050, 32, 48, 3); // Cross the DMA row-count boundary.
    verify(5, 3, 40000, 40032, 2); // Pitches require separate one-row transfers.
    verify(0, 4, 32, 48, 1);
    verify(5, 0, 32, 48, 1);
    std::cout << "WP1309_READBACK_TRANSFER_HOST_PASS cases=5\n";
}
