/* GPU-written, changing double-buffer source for the WP1308 copy comparison.
 * Uses scissored RSX clears, not a CPU-filled source or game assets. */
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <rsx/rsx.h>
#include <sys/memory.h>
#include <sys/process.h>
#include <sys/systime.h>
#include "../../platform/ps3/rsx/RsxReadbackTransfer.h"

SYS_PROCESS_PARAM(1001, 1024 * 1024);

enum { Width = 1280, Height = 720, SourcePitch = 7680, DestinationPitch = 7808,
    PageBytes = 1024 * 1024, RowsPerBand = PageBytes / DestinationPitch,
    CommandBytes = PageBytes, HostBytes = 2 * PageBytes,
    Rounds = 8, Modes = 7, CellWidth = 128, CellHeight = 32 };
static gcmContextData *context;
static u32 completion = 1;
static FILE *report;

static u32 pattern(u32 x, u32 y, u32 seed)
{
    const u32 column = x / CellWidth, row = y / CellHeight;
    return (((column * 23U + row * 7U + seed * 31U) & 255U) << 16)
        | (((column * 11U + row * 19U + seed * 13U) & 255U) << 8)
        | ((column * 37U + row * 3U + seed * 17U) & 255U);
}

static void flush_page(void *memory)
{
    for (u32 offset = 0; offset < PageBytes; offset += 128)
        __asm__ volatile("dcbf 0,%0" : : "r"((char *)memory + offset) : "memory");
    __asm__ volatile("sync" : : : "memory");
}

static void wait_completion(int finish)
{
    const u32 value = completion++;
    volatile u32 *observed;
    if (finish)
    {
        /* Same reference-command boundary as rsxFinish, with a timeout. */
        rsxSetReferenceCommand(context, value);
        observed = &gcmGetControlRegister()->ref;
    }
    else
    {
        rsxSetWriteBackendLabel(context, 250, value);
        observed = (volatile u32 *)gcmGetLabelAddress(250);
    }
    rsxFlushBuffer(context);
    const u64 started = sysGetSystemTime();
    while (*observed != value)
    {
        if ((u64)sysGetSystemTime() - started > 10000000U)
        {
            fprintf(report, "OPENMW_PS3_WP1309_TRANSFER_FAIL stage=wait finish=%u expected=%u actual=%u\n", finish, value, *observed);
            fflush(report);
            sysProcessExit(3);
        }
        usleep(30);
    }
}

static void render_pattern(u32 color_offset, u32 depth_offset, u32 seed)
{
    gcmSurface surface;
    memset(&surface, 0, sizeof(surface));
    surface.colorFormat = GCM_SURFACE_X8R8G8B8;
    surface.colorTarget = GCM_SURFACE_TARGET_0;
    surface.colorLocation[0] = GCM_LOCATION_RSX;
    surface.colorOffset[0] = color_offset;
    surface.colorPitch[0] = SourcePitch;
    for (u32 index = 1; index < 4; ++index)
    {
        surface.colorLocation[index] = GCM_LOCATION_RSX;
        surface.colorPitch[index] = 64;
    }
    surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
    surface.depthLocation = GCM_LOCATION_RSX;
    surface.depthOffset = depth_offset;
    surface.depthPitch = SourcePitch;
    surface.type = GCM_SURFACE_TYPE_LINEAR;
    surface.antiAlias = GCM_SURFACE_CENTER_1;
    surface.width = Width;
    surface.height = Height;
    rsxSetSurface(context, &surface);
    rsxSetColorMask(context, GCM_COLOR_MASK_R | GCM_COLOR_MASK_G | GCM_COLOR_MASK_B | GCM_COLOR_MASK_A);
    const f32 scale[4] = { Width / 2.0f, Height / -2.0f, 0.5f, 0.0f };
    const f32 offset[4] = { Width / 2.0f, Height / 2.0f, 0.5f, 0.0f };
    rsxSetViewport(context, 0, 0, Width, Height, 0.0f, 1.0f, scale, offset);
    for (u32 index = 0; index < 8; ++index)
        rsxSetViewportClip(context, index, Width, Height);
    for (u32 y = 0; y < Height; y += CellHeight)
    {
        const u32 height = Height - y < CellHeight ? Height - y : CellHeight;
        for (u32 x = 0; x < Width; x += CellWidth)
        {
            rsxSetScissor(context, x, y, CellWidth, height);
            rsxSetClearColor(context, 0xff000000U | pattern(x, y, seed));
            rsxClearSurface(context, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A);
        }
    }
    rsxSetScissor(context, 0, 0, Width, Height);
}

int main(void)
{
    report = fopen("/dev_hdd0/tmp/openmw_ps3_wp1309_transfer_probe.txt", "wb");
    if (!report) return 2;
    fprintf(report, "OPENMW_PS3_WP1309_TRANSFER_BEGIN schema=1 width=%u height=%u src_pitch=%u dst_pitch=%u rows_per_band=%u rounds=%u modes=%u source=gpu_scissored_clear format=x8r8g8b8 buffers=2 changing_seed=1 rgb_only=1\n",
        Width, Height, SourcePitch, DestinationPitch, RowsPerBand, Rounds, Modes);
    fflush(report);
    sys_mem_addr_t host_address = 0, address = 0;
    if (sysMemoryAllocate(HostBytes, SYS_MEMORY_PAGE_SIZE_1M, &host_address) != 0)
        return 2;
    void *host = (void *)(unsigned long)host_address;
    memset(host, 0, HostBytes);
    if (rsxInit(&context, CommandBytes, HostBytes, host) != 0
        || sysMemoryAllocate(PageBytes, SYS_MEMORY_PAGE_SIZE_1M, &address) != 0)
        return 2;
    u32 *destination = (u32 *)(unsigned long)address;
    void *source[2] = { rsxMemalign(128, SourcePitch * Height), rsxMemalign(128, SourcePitch * Height) };
    void *depth = rsxMemalign(128, SourcePitch * Height);
    u32 source_offset[2], depth_offset, destination_offset;
    if (!source[0] || !source[1] || !depth
        || rsxAddressToOffset(source[0], &source_offset[0]) != 0
        || rsxAddressToOffset(source[1], &source_offset[1]) != 0
        || rsxAddressToOffset(depth, &depth_offset) != 0
        || gcmMapMainMemory(destination, PageBytes, &destination_offset) != 0)
        return 2;
    memset(destination, 0xa5, PageBytes);
    flush_page(destination);
    wait_completion(1);
    const char *names[Modes] = { "gpu_image_backend", "gpu_image_finish", "gpu_image_prefinish",
        "gpu_raw_backend", "gpu_raw_finish", "gpu_image_preflush", "gpu_image_raw_pair" };
    u32 failed_modes = 0;
    for (u32 mode = 0; mode < Modes; ++mode)
    {
        const u64 mode_started = sysGetSystemTime();
        fprintf(report, "OPENMW_PS3_WP1309_TRANSFER_MODE_BEGIN mode=%s\n", names[mode]);
        fflush(report);
        u64 mismatches = 0, checked = 0;
        u64 recheck_checked = 0, recheck_mismatches = 0;
        u32 failed_bands = 0, first_x = 0, first_y = 0, first_round = 0;
        u32 first_expected = 0, first_actual = 0;
        for (u32 round = 0; round < Rounds; ++round)
        {
            const u32 buffer = round & 1U, seed = 1 + mode * Rounds + round;
            render_pattern(source_offset[buffer], depth_offset, seed);
            if (mode == 2) wait_completion(1);
            for (u32 source_y = 0; source_y < Height; source_y += RowsPerBand)
            {
                const u32 rows = Height - source_y < RowsPerBand ? Height - source_y : RowsPerBand;
                if (mode == 5) flush_page(destination);
                if (mode == 3 || mode == 4)
                {
                    openmw_ps3_copy_readback_surface(context, destination_offset, DestinationPitch,
                        source_offset[buffer], SourcePitch, Width, rows, source_y);
                }
                else
                    rsxSetTransferImage(context, GCM_TRANSFER_LOCAL_TO_MAIN, destination_offset, DestinationPitch,
                        0, 0, source_offset[buffer], SourcePitch, 0, source_y, Width, rows, 4);
                wait_completion(mode == 1 || mode == 4);
                flush_page(destination);
                u32 band_bad = 0;
                for (u32 y = 0; y < rows; ++y)
                {
                    for (u32 x = 0; x < Width; ++x)
                    {
                        const u32 actual = destination[y * (DestinationPitch / 4) + x] & 0x00ffffffU;
                        const u32 expected = pattern(x, source_y + y, seed);
                        ++checked;
                        if (actual != expected)
                        {
                            if (mismatches == 0)
                            {
                                first_x = x; first_y = source_y + y; first_round = round;
                                first_expected = expected; first_actual = actual;
                            }
                            ++mismatches;
                            ++band_bad;
                        }
                    }
                }
                failed_bands += band_bad != 0;
                if (mode == 6)
                {
                    /* Recopy this exact source, before any further GPU write,
                     * to separate copy-path failure from rendering failure. */
                    openmw_ps3_copy_readback_surface(context, destination_offset, DestinationPitch,
                        source_offset[buffer], SourcePitch, Width, rows, source_y);
                    wait_completion(0);
                    flush_page(destination);
                    for (u32 y = 0; y < rows; ++y)
                        for (u32 x = 0; x < Width; ++x)
                        {
                            ++recheck_checked;
                            recheck_mismatches += (destination[y * (DestinationPitch / 4) + x] & 0x00ffffffU)
                                != pattern(x, source_y + y, seed);
                        }
                }
            }
        }
        failed_modes += mismatches != 0;
        fprintf(report, "OPENMW_PS3_WP1309_TRANSFER_MODE schema=1 mode=%s checked=%llu mismatches=%llu failed_bands=%u first_x=%u first_y=%u first_round=%u expected=0x%08x actual=0x%08x passed=%u elapsed_us=%llu raw_recheck_checked=%llu raw_recheck_mismatches=%llu\n",
            names[mode], (unsigned long long)checked, (unsigned long long)mismatches, failed_bands,
            first_x, first_y, first_round, first_expected, first_actual, mismatches == 0,
            (unsigned long long)((u64)sysGetSystemTime() - mode_started),
            (unsigned long long)recheck_checked, (unsigned long long)recheck_mismatches);
        fflush(report);
    }
    wait_completion(1);
    fprintf(report, "OPENMW_PS3_WP1309_TRANSFER_DONE schema=1 modes=%u failed_modes=%u complete=1\n", Modes, failed_modes);
    fclose(report);
    gcmUnmapEaIoAddress(destination);
    sysMemoryFree(address);
    rsxFree(source[0]); rsxFree(source[1]); rsxFree(depth);
    return 0;
}
