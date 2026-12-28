// Diagnostic link wrappers only; never part of the production library.
#include "platform/ps3/renderer/NearbyRenderDiagnostic.hpp"

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <limits>

namespace
{
    std::atomic<std::uint32_t> largeAllocationRecords { 0 };

    std::uint32_t allocationBegin(const char* kind, std::size_t bytes,
        std::size_t count, std::size_t alignment, const void* caller)
    {
        using namespace OpenMWPS3::Renderer;
        if (bytes < 1024U * 1024U || !nearbyRenderDiagnostic.enabled.load())
            return 0;
        const auto terrainFrames = nearbyRenderDiagnostic.mainTerrainFrames.load();
        if (terrainFrames == 0 || terrainFrames >= 16)
            return 0;
        const auto id = NearbyRenderDiagnostic::reserve(largeAllocationRecords, 64);
        if (id == 0)
            return 0;
        std::printf("OPENMW_PS3_WP1341_LARGE_ALLOC schema=1 event=begin id=%u "
            "kind=%s frame=%u terrain_frames=%u bytes=%llu count=%llu alignment=%llu caller=0x%llx\n",
            id, kind, nearbyRenderDiagnostic.frame.load(), terrainFrames,
            static_cast<unsigned long long>(bytes), static_cast<unsigned long long>(count),
            static_cast<unsigned long long>(alignment),
            static_cast<unsigned long long>(reinterpret_cast<std::uintptr_t>(caller)));
        return id;
    }

    void allocationEnd(std::uint32_t id, const void* result)
    {
        if (id != 0)
            std::printf("OPENMW_PS3_WP1341_LARGE_ALLOC schema=1 event=end id=%u result=0x%llx\n",
                id, static_cast<unsigned long long>(reinterpret_cast<std::uintptr_t>(result)));
    }
}

// Evaluate the return address in the wrapper, before calling any helper.
#define WP1341_CALLER __builtin_extract_return_addr(__builtin_return_address(0))
#define WP1341_SIZE_WRAPPER(symbol, kind) \
    extern "C" void* __real_##symbol(std::size_t); \
    extern "C" void* __wrap_##symbol(std::size_t); \
    extern "C" __attribute__((noinline)) void* __wrap_##symbol(std::size_t size) \
    { \
        const auto id = allocationBegin(kind, size, 1, 0, WP1341_CALLER); \
        void* result = __real_##symbol(size); \
        allocationEnd(id, result); \
        return result; \
    }

WP1341_SIZE_WRAPPER(malloc, "malloc")
WP1341_SIZE_WRAPPER(_Znwm, "new")
WP1341_SIZE_WRAPPER(_Znam, "new_array")

extern "C" void* __real_calloc(std::size_t, std::size_t);
extern "C" void* __wrap_calloc(std::size_t, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_calloc(std::size_t count, std::size_t size)
{
    const auto bytes = size != 0 && count > std::numeric_limits<std::size_t>::max() / size
        ? std::numeric_limits<std::size_t>::max() : count * size;
    const auto id = allocationBegin("calloc", bytes, count, 0, WP1341_CALLER);
    void* result = __real_calloc(count, size);
    allocationEnd(id, result);
    return result;
}

extern "C" void* __real_realloc(void*, std::size_t);
extern "C" void* __wrap_realloc(void*, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_realloc(void* original, std::size_t size)
{
    const auto id = allocationBegin("realloc", size, 1, 0, WP1341_CALLER);
    void* result = __real_realloc(original, size);
    allocationEnd(id, result);
    return result;
}

extern "C" void* __real_memalign(std::size_t, std::size_t);
extern "C" void* __wrap_memalign(std::size_t, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_memalign(std::size_t alignment, std::size_t size)
{
    const auto id = allocationBegin("memalign", size, 1, alignment, WP1341_CALLER);
    void* result = __real_memalign(alignment, size);
    allocationEnd(id, result);
    return result;
}

#undef WP1341_SIZE_WRAPPER
#undef WP1341_CALLER
