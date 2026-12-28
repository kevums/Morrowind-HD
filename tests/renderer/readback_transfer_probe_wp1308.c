/* Compare the production tiled image-copy path with raw-copy / completion controls.
 * This asset-free probe never changes the game's renderer or installed content. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <unistd.h>
#include <rsx/rsx.h>
#include <sys/memory.h>
#include <sys/process.h>
#include <sys/systime.h>

SYS_PROCESS_PARAM(1001, 1024 * 1024);

enum { Width = 1280, Height = 720, SourcePitch = 7680, DestinationPitch = 7808,
    PageBytes = 1024 * 1024, RowsPerBand = PageBytes / DestinationPitch,
    CommandBytes = PageBytes, HostBytes = 2 * PageBytes,
    Rounds = 8, Modes = 5 };
static gcmContextData *context;
static u32 completion = 1;
static FILE *report;

static u32 pattern(u32 x, u32 y)
{
    return 0xff000000U | (((x * 13U + y * 7U) & 255U) << 16)
        | (((x * 3U + y * 11U) & 255U) << 8) | ((x * 5U + y * 17U) & 255U);
}

static void flush_page(void *memory)
{
    for (u32 offset = 0; offset < PageBytes; offset += 128)
        __asm__ volatile("dcbf 0,%0" : : "r"((char *)memory + offset) : "memory");
    __asm__ volatile("sync" : : : "memory");
}

static void wait_backend(void)
{
    const u32 value = completion++;
    rsxSetWriteBackendLabel(context, 250, value);
    rsxFlushBuffer(context);
    volatile u32 *label = (volatile u32 *)gcmGetLabelAddress(250);
    const u64 started = sysGetSystemTime();
    while (*label != value)
    {
        if ((u64)sysGetSystemTime() - started > 10000000U)
        {
            fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_FAIL stage=backend-wait expected=%u actual=%u\n", value, *label);
            fflush(report);
            sysProcessExit(3);
        }
        usleep(30);
    }
}

int main(void)
{
    report = fopen("/dev_hdd0/tmp/openmw_ps3_wp1308_transfer_probe.txt", "wb");
    if (!report)
        return 2;
    fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_BEGIN schema=1 width=%u height=%u src_pitch=%u dst_pitch=%u rows_per_band=%u rounds=%u modes=%u\n",
        Width, Height, SourcePitch, DestinationPitch, RowsPerBand, Rounds, Modes);
    fflush(report);
    sys_mem_addr_t host_address = 0, address = 0;
    u32 source_offset = 0, destination_offset = 0;
    if (sysMemoryAllocate(HostBytes, SYS_MEMORY_PAGE_SIZE_1M, &host_address) != 0)
    {
        fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_FAIL stage=command-memory\n");
        fclose(report);
        return 2;
    }
    /* The port's heap uses 64 KiB pages; GCM needs actual 1 MiB backing,
     * not merely a 1 MiB-aligned malloc address. Match RsxContext.hpp. */
    void *host = (void *)(unsigned long)host_address;
    memset(host, 0, HostBytes);
    if (rsxInit(&context, CommandBytes, HostBytes, host) != 0
        || sysMemoryAllocate(PageBytes, SYS_MEMORY_PAGE_SIZE_1M, &address) != 0)
    {
        fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_FAIL stage=initialize\n");
        fclose(report);
        return 2;
    }
    u32 *destination = (u32 *)(unsigned long)address;
    u32 *source = (u32 *)rsxMemalign(128, SourcePitch * Height);
    if (!source || rsxAddressToOffset(source, &source_offset) != 0
        || gcmMapMainMemory(destination, PageBytes, &destination_offset) != 0)
    {
        fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_FAIL stage=map\n");
        fclose(report);
        return 2;
    }
    for (u32 y = 0; y < Height; ++y)
        for (u32 x = 0; x < SourcePitch / 4; ++x)
            source[y * (SourcePitch / 4) + x] = pattern(x, y);
    memset(destination, 0xa5, PageBytes);
    flush_page(destination);
    rsxFinish(context, completion++);

    const char *names[Modes] = { "image_backend", "image_finish", "raw_backend", "raw_finish", "image_backend_preflush" };
    u32 failed_modes = 0;
    for (u32 mode = 0; mode < Modes; ++mode)
    {
        const u64 mode_started = sysGetSystemTime();
        fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_MODE_BEGIN mode=%s\n", names[mode]);
        fflush(report);
        u64 mismatches = 0, checked = 0;
        u32 failed_bands = 0, first_x = 0, first_y = 0, first_round = 0;
        u32 first_expected = 0, first_actual = 0;
        for (u32 round = 0; round < Rounds; ++round)
        {
            for (u32 source_y = 0; source_y < Height; source_y += RowsPerBand)
            {
                const u32 rows = Height - source_y < RowsPerBand ? Height - source_y : RowsPerBand;
                if (mode == 4)
                    flush_page(destination);
                if (mode == 2 || mode == 3)
                {
                    /* The pinned SDK's SetTransferData has unsigned pitch and
                     * row-count comparisons that never terminate. Emit its
                     * bounded M2MF operation through the public setup APIs.
                     * This fixture stays within the pitch / 2047-row limits. */
                    rsxSetTransferDataMode(context, GCM_TRANSFER_LOCAL_TO_MAIN);
                    rsxSetTransferDataFormat(context, SourcePitch, DestinationPitch, Width * 4, rows, 1, 1);
                    rsxSetTransferDataOffset(context, destination_offset, source_offset + source_y * SourcePitch);
                }
                else
                    rsxSetTransferImage(context, GCM_TRANSFER_LOCAL_TO_MAIN, destination_offset, DestinationPitch,
                        0, 0, source_offset, SourcePitch, 0, source_y, Width, rows, 4);
                if (mode == 1 || mode == 3)
                    rsxFinish(context, completion++);
                else
                    wait_backend();
                flush_page(destination);
                u32 band_bad = 0;
                for (u32 y = 0; y < rows; ++y)
                {
                    for (u32 x = 0; x < Width; ++x)
                    {
                        const u32 actual = destination[y * (DestinationPitch / 4) + x];
                        const u32 expected = pattern(x, source_y + y);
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
            }
        }
        failed_modes += mismatches != 0;
        fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_MODE schema=1 mode=%s checked=%llu mismatches=%llu failed_bands=%u first_x=%u first_y=%u first_round=%u expected=0x%08x actual=0x%08x passed=%u elapsed_us=%llu\n",
            names[mode], (unsigned long long)checked, (unsigned long long)mismatches, failed_bands,
            first_x, first_y, first_round, first_expected, first_actual, mismatches == 0,
            (unsigned long long)((u64)sysGetSystemTime() - mode_started));
        fflush(report);
    }
    rsxFinish(context, completion++);
    fprintf(report, "OPENMW_PS3_WP1308_TRANSFER_DONE schema=1 modes=%u failed_modes=%u complete=1\n", Modes, failed_modes);
    fclose(report);
    gcmUnmapEaIoAddress(destination);
    sysMemoryFree(address);
    rsxFree(source);
    /* The command context remains owned by librsx until process exit. */
    return 0;
}
