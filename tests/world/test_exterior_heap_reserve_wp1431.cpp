#include <platform/ps3/world/ExteriorHeapReserve.hpp>
#include <cassert>
#include <cstdlib>
#include <stdexcept>

using namespace OpenMWPS3::World;
struct Backend
{
    ExteriorHeapSnapshot state{0, 7839744, 149422080, 0, 5351168};
    unsigned allocations = 0, releases = 0;
    bool fail = false, grow = false, queryFail = false, kernelDrop = false;
    ExteriorHeapSnapshot sample() const { return state; }
    void* allocate(std::size_t bytes)
    {
        ++allocations;
        if (fail) return nullptr;
        void* p = std::malloc(bytes);
        assert(p);
        state.free -= bytes;
        if (grow) state.arena += bytes;
        if (queryFail) state.query = -1;
        if (kernelDrop) state.kernelFree -= 131072;
        return p;
    }
    void release(void* p) { ++releases; std::free(p); state.free += 2 * 1024 * 1024; }
};
using Reserve = ExteriorHeapReserve<Backend>;
int main()
{
    Backend b;
    for (unsigned transition = 0; transition < 100; ++transition)
    {
        Reserve guard(b);
        assert(guard.admit(Reserve::NearReserve) && guard.held());
        assert(!guard.admit(12 * 1024 * 1024));
        for (unsigned i = 0; i < 4; ++i) assert(guard.admit(Reserve::NearReserve));
        assert(b.allocations == transition + 1 && b.releases == transition);
    }
    assert(b.allocations == b.releases && b.state.free == 5351168);
    for (unsigned mode = 0; mode < 7; ++mode)
    {
        Backend test;
        if (mode == 0) test.state.query = -1;
        if (mode == 1) test.state.kernelFree = Reserve::KernelMinimum - 1;
        if (mode == 2) test.state.free = Reserve::GuardBytes;
        if (mode == 3) test.fail = true; // Fragmented heap cannot supply a block.
        if (mode == 4) test.grow = true;
        if (mode == 5) test.queryFail = true;
        if (mode == 6) test.kernelDrop = true;
        { Reserve guard(test); assert(!guard.admit(Reserve::NearReserve) && !guard.held()); }
        assert(test.allocations == test.releases + (test.fail ? 1U : 0U));
    }
    { Reserve guard(b); assert(guard.admit(Reserve::NearReserve));
      b.state.kernelFree = Reserve::KernelMinimum - 1;
      assert(!guard.admit(Reserve::NearReserve)); }
    assert(b.allocations == b.releases);
    b.state.kernelFree = 7839744;
    try { Reserve guard(b); assert(guard.admit(Reserve::NearReserve)); throw std::runtime_error("insert"); }
    catch (const std::runtime_error&) {}
    assert(b.allocations == b.releases);
}
