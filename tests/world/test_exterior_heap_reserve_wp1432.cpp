#include <platform/ps3/world/ExteriorHeapSegments.hpp>
#include <cassert>
#include <cstdlib>
#include <stdexcept>

using namespace OpenMWPS3::World;
struct Backend
{
    ExteriorHeapSnapshot state{0, 7446528, 150114304, 0, 9836912};
    unsigned attempts=0, allocations=0, releases=0;
    unsigned failAt=0, growAt=0, queryFailAt=0, dropAt=0, mapAt=0;
    ExteriorHeapSnapshot sample() const { return state; }
    void* allocate(std::size_t bytes)
    {
        assert(bytes==64*1024); // Heap consists of small reusable blocks.
        ++attempts;
        if (attempts==failAt) return nullptr;
        void* p=std::malloc(bytes); assert(p); ++allocations;
        state.free-=bytes;
        if (attempts==growAt) state.arena+=bytes;
        if (attempts==queryFailAt) state.query=-1;
        if (attempts==dropAt) state.kernelFree-=131072;
        if (attempts==mapAt) state.mapped+=bytes;
        return p;
    }
    void release(void* p) { ++releases; std::free(p); state.free+=64*1024; }
};
using Reserve=ExteriorHeapReserve<Backend>;
int main()
{
    Backend b;
    for (unsigned visit=0; visit<100; ++visit)
    {
        Reserve guard(b);
        assert(guard.admit(Reserve::NearReserve));
        assert(guard.bytesHeld()==2*1024*1024);
        for (unsigned i=0;i<4;++i) assert(guard.admit(Reserve::NearReserve));
        assert(b.allocations==(visit+1)*32 && b.releases==visit*32);
    }
    assert(b.allocations==b.releases && b.state.free==9836912);
    for (unsigned mode=0; mode<9; ++mode)
    {
        Backend test;
        if (mode==0) test.state.query=-1;
        if (mode==1) test.state.kernelFree=Reserve::KernelMinimum-1;
        if (mode==2) test.state.free=Reserve::GuardBytes;
        if (mode==3) test.failAt=1;
        if (mode==4) test.failAt=17; // Roll back partially reserved blocks.
        if (mode==5) test.growAt=17;
        if (mode==6) test.queryFailAt=17;
        if (mode==7) test.dropAt=17;
        if (mode==8) test.mapAt=17;
        { Reserve guard(test); assert(!guard.admit(Reserve::NearReserve) && !guard.held()); }
        assert(test.allocations==test.releases);
    }
    // Reproduce the baseline's lower kernel reading, using a larger real guard.
    {
        Backend test; test.state.kernelFree=5742592;
        Reserve guard(test); assert(guard.admit(Reserve::NearReserve));
        assert(test.state.kernelFree+guard.bytesHeld()>=Reserve::NearReserve);
        assert(guard.bytesHeld()==2686976);
        test.state.kernelFree=Reserve::KernelMinimum;
        assert(guard.admit(Reserve::NearReserve) && guard.bytesHeld()==4*1024*1024);
        test.state.kernelFree=Reserve::KernelMinimum-1;
        assert(!guard.admit(Reserve::NearReserve) && !guard.held());
        assert(test.allocations==test.releases);
    }
    { Reserve guard(b); assert(!guard.admit(12*1024*1024) && !guard.held()); }
    try { Reserve guard(b); assert(guard.admit(Reserve::NearReserve)); throw std::runtime_error("insert"); }
    catch (const std::runtime_error&) {}
    assert(b.allocations==b.releases);
}
