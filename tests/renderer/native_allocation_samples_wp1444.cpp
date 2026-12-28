// Diagnostic-only link wrappers. No production allocator or engine changes.
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <limits>

namespace
{
    constexpr std::size_t Threshold = 64 * 1024;
    constexpr std::size_t Slots = 4096;
    std::uintptr_t pointers[Slots] {};
    std::atomic_flag mutex = ATOMIC_FLAG_INIT;
    thread_local unsigned depth = 0;
    unsigned records = 0;
    std::atomic<unsigned> samples { 0 };
    struct Guard { bool outer = depth++ == 0; ~Guard() { --depth; } };

    // Zero ends a probe; one is a tombstone. No diagnostic heap allocation.
    std::size_t locate(std::uintptr_t p, bool insert)
    {
        std::size_t vacant = Slots;
        for (std::size_t n = 0, i = ((p >> 4) ^ (p >> 16)) & (Slots - 1);
             n < Slots; ++n, i = (i + 1) & (Slots - 1))
        {
            if (pointers[i] == p) return i;
            if (pointers[i] == 1 && vacant == Slots) vacant = i;
            if (pointers[i] == 0) return insert ? (vacant < Slots ? vacant : i) : Slots;
        }
        return insert ? vacant : Slots;
    }

    void forget(std::uintptr_t p)
    {
        if (p <= 1) return;
        while (mutex.test_and_set(std::memory_order_acquire)) {}
        const auto i = locate(p, false);
        if (i < Slots) pointers[i] = 1;
        mutex.clear(std::memory_order_release);
        if (i < Slots)
            std::printf("OPENMW_PS3_WP1444_ALLOC event=free ptr=0x%llx\n",
                static_cast<unsigned long long>(p));
    }

    void record(void* pointer, std::size_t size, const void* caller)
    {
        if (!pointer) return;
        const unsigned weight = size < Threshold ? 256 : 1;
        if (weight > 1 && ((samples.fetch_add(1, std::memory_order_relaxed) * 2654435761U) >> 24) != 0) return;
        const auto p = reinterpret_cast<std::uintptr_t>(pointer);
        while (mutex.test_and_set(std::memory_order_acquire)) {}
        const auto i = records < 16384 ? locate(p, true) : Slots;
        if (i < Slots) { pointers[i] = p; ++records; }
        mutex.clear(std::memory_order_release);
        if (i < Slots)
            std::printf("OPENMW_PS3_WP1444_ALLOC event=alloc ptr=0x%llx bytes=%llu weight=%u caller=0x%llx\n",
                static_cast<unsigned long long>(p), static_cast<unsigned long long>(size), weight,
                static_cast<unsigned long long>(reinterpret_cast<std::uintptr_t>(caller)));
    }
}

#define CALLER __builtin_extract_return_addr(__builtin_return_address(0))
#define SIZE_WRAPPER(symbol) \
    extern "C" void* __real_##symbol(std::size_t); \
    extern "C" __attribute__((noinline)) void* __wrap_##symbol(std::size_t size) \
    { Guard guard; void* p = __real_##symbol(size); if (guard.outer) record(p, size, CALLER); return p; }
SIZE_WRAPPER(malloc)
SIZE_WRAPPER(_Znwm)
SIZE_WRAPPER(_Znam)

extern "C" void* __real_calloc(std::size_t, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_calloc(std::size_t count, std::size_t size)
{
    Guard guard;
    void* p = __real_calloc(count, size);
    if (guard.outer && (!size || count <= std::numeric_limits<std::size_t>::max() / size))
        record(p, count * size, CALLER);
    return p;
}
extern "C" void* __real_memalign(std::size_t, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_memalign(std::size_t alignment, std::size_t size)
{
    Guard guard; void* p = __real_memalign(alignment, size);
    if (guard.outer) record(p, size, CALLER);
    return p;
}
extern "C" void* __real_realloc(void*, std::size_t);
extern "C" __attribute__((noinline)) void* __wrap_realloc(void* old, std::size_t size)
{
    Guard guard;
    const auto address = reinterpret_cast<std::uintptr_t>(old);
    void* p = __real_realloc(old, size);
    if (guard.outer && (p || !size)) { forget(address); record(p, size, CALLER); }
    return p;
}
#define FREE_WRAPPER(symbol) \
    extern "C" void __real_##symbol(void*); \
    extern "C" void __wrap_##symbol(void* p) \
    { Guard guard; if (guard.outer) forget(reinterpret_cast<std::uintptr_t>(p)); __real_##symbol(p); }
FREE_WRAPPER(free)
FREE_WRAPPER(_ZdlPv)
FREE_WRAPPER(_ZdaPv)
#define SIZED_FREE_WRAPPER(symbol) \
    extern "C" void __real_##symbol(void*, std::size_t); \
    extern "C" void __wrap_##symbol(void* p, std::size_t size) \
    { Guard guard; if (guard.outer) forget(reinterpret_cast<std::uintptr_t>(p)); __real_##symbol(p, size); }
SIZED_FREE_WRAPPER(_ZdlPvm)
SIZED_FREE_WRAPPER(_ZdaPvm)
