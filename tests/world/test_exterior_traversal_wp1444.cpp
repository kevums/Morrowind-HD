#include <platform/ps3/world/ExteriorTraversal.hpp>
#include <platform/ps3/world/ExteriorStreamingWork.hpp>
#include <cassert>
#include <cmath>
#include <limits>
#include <vector>

int main()
{
    using P = OpenMWPS3::World::ExteriorTraversal;
    using H = OpenMWPS3::World::ExteriorHeapSnapshot;
    constexpr unsigned M = 1024 * 1024;
    using G = OpenMWPS3::World::HeapGrowthGuard;
    assert(G::allow(-1, 0, 0) && G::allow(-1, 0, -65536));
    assert(!G::allow(-1, 100*M, 1));
    assert(!G::allow(0, 2*M, 1));
    assert(!G::allow(0, 2*M + G::Region - 1, 1));
    assert(G::allow(0, 2*M + G::Region, 1));
    assert(G::allow(0, 2*M + G::Region, G::Region));
    assert(!G::allow(0, 2*M + G::Region, G::Region + 1));
    assert(!G::allow(0, 256*M, std::numeric_limits<std::int64_t>::max()));
    assert(P::distance(std::numeric_limits<float>::quiet_NaN()) == 4096.f);
    assert(P::distance(100000.f) == 6144.f);
    assert(P::distance(0.f) == 2048.f);
    for (float setting : {2048.f, 4096.f, 6144.f})
    {
        float start = setting * .9f, end = setting * 2;
        P::fog(setting, start, end);
        assert(end == setting && start == setting * .65f);
        assert(P::loadRadius(setting) > end);
        assert(P::retireRadius(setting) > P::loadRadius(setting));
        start = 100; end = 600; P::fog(setting, start, end);
        assert(start == 100 && end == 600); // Dense weather survives.
    }
    assert(P::admit(H{0, 5*M, 150*M, 0, 6*M}, false)); // Reuse existing arena blocks.
    assert(!P::admit(H{0, 3*M, 150*M, 0, 2*M}, false));
    assert(!P::admit(H{-1, 100*M, 150*M, 0, 20*M}, false));
    assert(!P::admit(H{0, M/2, 150*M, 0, 30*M}, false)); // Separate system reserve.
    assert(P::admit(H{0, 3*M, 150*M, 0, 30*M}, false)); // Reuse after arena growth.
    assert(!P::admit(H{0, 2*M-1, 150*M, 0, 30*M}, false));
    // Closed run 0010 stayed at seven residents for 659 samples despite this
    // reusable heap. Crossing the old kernel-only floor must not latch it off.
    const H stalledReload{0, 3121152, 154427392, 0, 10757616};
    assert(P::admit(stalledReload, false));
    assert(P::admit(stalledReload, true));
    assert(!P::admit(H{0, 3121152, 154427392, 0, 4000000}, false));
    assert(!P::admit(H{0, 20*M, 10*M, 0, 11*M}, false)); // Invalid heap accounting.
    assert(P::reusable(H{0, 2*M, 150*M, 0, 100*M}) == 12*M);
    assert(!P::admit(H{0, 5*M, 150*M, 0, 6*M}, true));
    assert(P::admit(H{0, 5*M, 150*M, 0, 7*M}, true));
    // The failed native revisit had >9.6 MiB available, but the 50% discount
    // misclassified it below the 8 MiB insertion reserve and blocked forever.
    const H stalledRevisit{0, 5873664, 151769088, 0, 4208992};
    assert(stalledRevisit.kernelFree + stalledRevisit.free / 2 < 8*M);
    assert(P::admit(stalledRevisit, false));
    assert(!P::admit(H{0, 5*M, 150*M, 0, 2*M}, false));

    // Repeated traversals across a broad synthetic world exercise the queue and
    // distance bands, independently of native gameplay or its physical RAM limit.
    struct Ref { float x; bool resident=false; unsigned loads=0; };
    std::vector<Ref> refs;
    for (int i=-2000;i<=2000;++i) refs.push_back({float(i*256)});
    auto less=[](const std::pair<unsigned,float>& a,const std::pair<unsigned,float>& b){return a.second<b.second;};
    unsigned peak=0;
    for (unsigned trip=0;trip<4;++trip)
        for (int step=0;step<1600;++step)
        {
            const float pos=(step<800 ? step : 1599-step)*256.f;
            for (auto& ref:refs) if (std::abs(ref.x-pos)>P::retireRadius(6144)) ref.resident=false;
            for (int settle=0;settle<4;++settle)
            {
                OpenMWPS3::World::ExteriorCandidateQueue<std::pair<unsigned,float>,32,decltype(less)> queue(less);
                for (unsigned i=0;i<refs.size();++i)
                    if (!refs[i].resident && std::abs(refs[i].x-pos)<=P::loadRadius(6144))
                        queue.push({i,std::abs(refs[i].x-pos)});
                for (const auto& item:queue) { refs[item.first].resident=true; ++refs[item.first].loads; }
            }
            unsigned residents=0;
            for (const auto& ref:refs)
            {
                residents+=ref.resident;
                if (std::abs(ref.x-pos)<=6144) assert(ref.resident);
            }
            peak=std::max(peak,residents);
        }
    assert(peak<65 && refs[2000].loads>=4);
}
