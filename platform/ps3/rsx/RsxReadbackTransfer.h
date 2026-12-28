#ifndef OPENMW_PS3_RSX_READBACK_TRANSFER_H
#define OPENMW_PS3_RSX_READBACK_TRANSFER_H

#include <rsx/rsx.h>

/* Copy raw 32-bit surface storage. Completion and CPU cache ownership remain
 * with the caller. Do not use the pinned SDK's unbounded SetTransferData helper.
 * SetTransferImage produced stale bands for GPU-written sources in WP1309. */
static inline void openmw_ps3_copy_readback_surface(gcmContextData *context,
    u32 destinationOffset, u32 destinationPitch, u32 sourceOffset,
    u32 sourcePitch, u32 width, u32 height, u32 sourceY)
{
    if (width == 0 || height == 0)
        return;
    const u32 maximumRows = 2047;
    const int supportedPitch = sourcePitch <= 32767 && destinationPitch <= 32767;
    rsxSetTransferDataMode(context, GCM_TRANSFER_LOCAL_TO_MAIN);
    for (u32 row = 0; row < height;)
    {
        const u32 remaining = height - row;
        const u32 rows = supportedPitch ? (remaining < maximumRows ? remaining : maximumRows) : 1;
        rsxSetTransferDataFormat(context, supportedPitch ? sourcePitch : 0,
            supportedPitch ? destinationPitch : 0, width * sizeof(u32), rows, 1, 1);
        rsxSetTransferDataOffset(context, destinationOffset + row * destinationPitch,
            sourceOffset + (sourceY + row) * sourcePitch);
        row += rows;
    }
}

#endif
