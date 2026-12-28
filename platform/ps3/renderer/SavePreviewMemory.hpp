#pragma once

#include <cstdint>
#include <cstdio>

#if defined(__PSL1GHT__)
#include <ppu-lv2.h>
#endif

namespace OpenMWPS3::Renderer
{
    constexpr std::uint32_t SavePreviewReserve = 8 * 1024 * 1024;

    inline bool admitSavePreviewMemory(int queryResult, std::uint32_t available,
        std::uint32_t additionalBytes)
    {
        return queryResult == 0 && available >= SavePreviewReserve
            && available - SavePreviewReserve >= additionalBytes;
    }

#if defined(__PSL1GHT__)
    struct SavePreviewMemory { std::uint32_t total, available; };

    inline s32 querySavePreviewMemory(SavePreviewMemory* memory)
    {
        lv2syscall1(352, reinterpret_cast<std::uint64_t>(memory));
        return_to_user_prog(s32);
    }

    inline bool canAllocateSavePreview(const char* phase, std::uint32_t additionalBytes)
    {
        SavePreviewMemory memory {};
        const int query = querySavePreviewMemory(&memory);
        const bool admitted = admitSavePreviewMemory(query, memory.available, additionalBytes);
        std::printf("OPENMW_PS3_SAVE_PREVIEW_MEMORY schema=1 phase=%s query=%d "
            "kernel_free=%u reserve=%u additional=%u admitted=%u\n", phase, query,
            memory.available, SavePreviewReserve, additionalBytes, admitted ? 1U : 0U);
        return admitted;
    }
#endif
}
