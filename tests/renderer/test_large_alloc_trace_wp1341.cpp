#include "native_large_alloc_trace_wp1341.cpp"

#include <cassert>
#include <new>

namespace
{
    unsigned calls = 0;
    std::size_t forwardedSize = 0;
    std::size_t forwardedOther = 0;
    void* forwardedPointer = nullptr;
    unsigned char storage;
    void* nextResult = &storage;
    bool throwNew = false;
    void* record(std::size_t size)
    {
        ++calls;
        forwardedSize = size;
        return nextResult;
    }
}
extern "C" void* __real_malloc(std::size_t size) { return record(size); }
extern "C" void* __real__Znwm(std::size_t size)
{
    if (throwNew) throw std::bad_alloc();
    return record(size);
}
extern "C" void* __real__Znam(std::size_t size) { return record(size); }
extern "C" void* __real_calloc(std::size_t count, std::size_t size)
{
    forwardedOther = count;
    return record(size);
}
extern "C" void* __real_realloc(void* original, std::size_t size)
{
    forwardedPointer = original;
    return record(size);
}
extern "C" void* __real_memalign(std::size_t alignment, std::size_t size)
{
    forwardedOther = alignment;
    return record(size);
}

int main()
{
    using namespace OpenMWPS3::Renderer;
    constexpr auto large = 5U * 1024U * 1024U;
    assert(__wrap_malloc(large) == nextResult && calls == 1 && largeAllocationRecords == 0);
    nearbyRenderDiagnostic.enabled = true;
    assert(__wrap_malloc(large) == nextResult && largeAllocationRecords == 0);
    nearbyRenderDiagnostic.mainTerrainFrames = 1;
    assert(__wrap_malloc(large) == nextResult && forwardedSize == large && largeAllocationRecords == 1);
    assert(__wrap__Znwm(large) == nextResult && forwardedSize == large);
    assert(__wrap__Znam(large) == nextResult && forwardedSize == large);
    assert(__wrap_calloc(3, large) == nextResult && forwardedOther == 3 && forwardedSize == large);
    assert(__wrap_calloc(2, std::numeric_limits<std::size_t>::max()) == nextResult
        && forwardedOther == 2 && forwardedSize == std::numeric_limits<std::size_t>::max());
    assert(__wrap_realloc(&storage, large) == nextResult && forwardedPointer == &storage && forwardedSize == large);
    assert(__wrap_memalign(256, large) == nextResult && forwardedOther == 256 && forwardedSize == large);
    nextResult = nullptr;
    assert(__wrap_malloc(large) == nullptr && forwardedSize == large);
    throwNew = true;
    bool threw = false;
    try { (void)__wrap__Znwm(large); } catch (const std::bad_alloc&) { threw = true; }
    assert(threw);
    const auto before = largeAllocationRecords.load();
    (void)__wrap_malloc(0);
    (void)__wrap_malloc(1024U * 1024U - 1);
    assert(largeAllocationRecords == before);
    nearbyRenderDiagnostic.mainTerrainFrames = 16;
    (void)__wrap_malloc(large);
    assert(largeAllocationRecords == before);
    nearbyRenderDiagnostic.mainTerrainFrames = 15;
    for (unsigned i = 0; i < 100; ++i) (void)__wrap_malloc(large);
    assert(largeAllocationRecords == 64);
    std::puts("WP1341_FORWARDING_AND_TRACE_BOUND_PASS wrappers=6 limit=64 null=1 throw=1 overflow=1");
}
