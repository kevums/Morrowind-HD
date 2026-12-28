#include "platform/ps3/world/ExteriorStreamingPolicy.hpp"
#include "platform/ps3/world/ExteriorHeapBudget.hpp"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>

using Policy = OpenMWPS3::World::ExteriorStreamingPolicy;
using Snapshot = OpenMWPS3::World::ExteriorHeapSnapshot;
struct Backend
{
    Snapshot state {0, 7184384, 150421504, 0, 7109360};
    Snapshot sample() const { return state; }
};

int main()
{
    assert(!Policy::canReplace(4000*4000, 0, true, false));
    assert(!Policy::canReplace(4000*4000, 0, false, true));
    assert(!Policy::canReplace(1024*1024, 0, false, false));
    assert(!Policy::canReplace(1512*1512, 1000*1000, false, false));
    assert(Policy::canReplace(1513*1513, 1000*1000, false, false));
    assert(!Policy::canReplace(std::numeric_limits<float>::infinity(), 0, false, false));
    assert(!Policy::canReplace(4000*4000, -1, false, false));
    assert(!Policy::batchComplete(0, true, 999999));
    assert(!Policy::batchComplete(3, true, 2999));
    assert(Policy::batchComplete(4, true, 0));
    assert(Policy::batchComplete(1, false, 3000));
    assert(Policy::UpdateSeconds <= 0.05F);
    Backend backend;
    OpenMWPS3::World::ExteriorHeapBudget<Backend> budget(backend);
    assert(budget.admit(8*1024*1024));
    backend.state.kernelFree = 4194303;
    assert(!budget.admit(8*1024*1024));
    backend.state.query = -1;
    assert(!budget.admit(8*1024*1024));

    // Saturated scenery cache: closest new object cannot fit, but the old
    // outer residents are still inside normal retirement hysteresis (2560).
    // No distance-only retirement occurs; pressure replacement must progress.
    std::vector<float> old {1500, 1750, 2000, 2250};
    assert(std::none_of(old.begin(), old.end(), [](float x){ return x > 2560; }));
    assert(Policy::canReplace(old.back()*old.back(), 0, false, false));

    // Revisit a finite-capacity scenery set repeatedly in both directions.
    // Registration survives eviction. The same original reference must become
    // resident again, without accumulating objects on each visit.
    struct Ref { float x; bool resident=false; unsigned activations=0; };
    std::vector<Ref> refs;
    for (int x=-4000; x<=12000; x+=250) refs.push_back({float(x)});
    constexpr unsigned capacity=12;
    unsigned replacements=0;
    for (int tour=0; tour<20; ++tour)
    {
        for (float player : {0.F, 2000.F, 4000.F, 8000.F, 4000.F, 2000.F, 0.F})
        {
            for (auto& r:refs) if(std::abs(r.x-player)>2560) r.resident=false;
            for (unsigned pass=0; pass<80; ++pass)
            {
                auto pending=refs.end(); float closest=2048*2048;
                for(auto it=refs.begin(); it!=refs.end(); ++it)
                {
                    const float d=(it->x-player)*(it->x-player);
                    if(!it->resident && d<=closest) { pending=it; closest=d; }
                }
                if(pending==refs.end()) break;
                auto count=std::count_if(refs.begin(),refs.end(),[](const Ref& r){ return r.resident; });
                if(count==capacity)
                {
                    auto victim=refs.end(); float farthest=0;
                    for(auto it=refs.begin(); it!=refs.end(); ++it)
                    {
                        const float d=(it->x-player)*(it->x-player);
                        if(it->resident && d>farthest && Policy::canReplace(d,closest,false,false))
                        { victim=it; farthest=d; }
                    }
                    if(victim==refs.end()) break;
                    victim->resident=false; ++replacements;
                }
                pending->resident=true; ++pending->activations;
                assert(std::count_if(refs.begin(),refs.end(),[](const Ref& r){return r.resident;})<=capacity);
            }
            for(const auto& r:refs) if(std::abs(r.x-player)<=1000) assert(r.resident);
        }
    }
    assert(replacements>0);
    const auto origin=std::find_if(refs.begin(),refs.end(),[](const Ref& r){return r.x==0;});
    assert(origin->resident && origin->activations>=21);
    std::printf("WP1434_STREAM_POLICY_PASS tours=20 origin_reactivations=%u replacements=%u\n", origin->activations,replacements);
}
