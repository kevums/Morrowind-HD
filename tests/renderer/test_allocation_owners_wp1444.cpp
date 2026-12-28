#include <cassert>
#include <cstdlib>
#include <new>
#include "native_allocation_owners_wp1444.cpp"

bool failRealloc = false, throwNew = false;
extern "C" void* __real_malloc(std::size_t n) { return std::malloc(n); }
extern "C" void* __real_calloc(std::size_t c, std::size_t n) { return std::calloc(c, n); }
extern "C" void* __real_realloc(void* p, std::size_t n) { return failRealloc ? nullptr : std::realloc(p, n); }
extern "C" void* __real_memalign(std::size_t a, std::size_t n)
{ void* p = nullptr; return posix_memalign(&p, a, n) ? nullptr : p; }
extern "C" void* __real__Znwm(std::size_t n)
{ if (throwNew) throw std::bad_alloc(); return __wrap_malloc(n); }
extern "C" void* __real__Znam(std::size_t n) { return __wrap_malloc(n); }
extern "C" void __real_free(void* p) { std::free(p); }
extern "C" void __real__ZdlPv(void* p) { __wrap_free(p); }
extern "C" void __real__ZdaPv(void* p) { __wrap_free(p); }
extern "C" void __real__ZdlPvm(void* p, std::size_t) { __wrap_free(p); }
extern "C" void __real__ZdaPvm(void* p, std::size_t) { __wrap_free(p); }

int main()
{
    void* p = __wrap_malloc(Threshold);
    assert(records == 1 && locate(reinterpret_cast<std::uintptr_t>(p), false) < Slots);
    failRealloc = true;
    assert(__wrap_realloc(p, Threshold * 2) == nullptr);
    assert(locate(reinterpret_cast<std::uintptr_t>(p), false) < Slots);
    failRealloc = false;
    p = __wrap_realloc(p, Threshold * 2);
    assert(p && records == 2);
    p = __wrap_realloc(p, 16);
    assert(p && locate(reinterpret_cast<std::uintptr_t>(p), false) == Slots);
    __wrap_free(p);
    p = __wrap__Znwm(Threshold);
    assert(records == 3); // Nested malloc must not double count.
    __wrap__ZdlPv(p);
    p = __wrap__Znam(Threshold);
    assert(records == 4);
    __wrap__ZdaPvm(p, Threshold);
    p = __wrap_calloc(2, Threshold);
    assert(records == 5 && static_cast<unsigned char*>(p)[Threshold] == 0);
    __wrap_free(p);
    p = __wrap_memalign(256, Threshold);
    assert(records == 6 && reinterpret_cast<std::uintptr_t>(p) % 256 == 0);
    __wrap_free(p);
    throwNew = true;
    try { __wrap__Znwm(Threshold); assert(false); } catch (const std::bad_alloc&) {}
    assert(depth == 0 && records == 6);
    for (unsigned i = 0; i < 5000; ++i)
    {
        const auto address = std::uintptr_t(0x10000) + i * 0x10000;
        record(reinterpret_cast<void*>(address), Threshold, nullptr);
        forget(address);
    }
    assert(records == 4096);
    for (auto address : pointers) assert(address <= 1);
    std::puts("PASS forwarding nested_allocations failed_realloc exception bounded_tracking");
}
