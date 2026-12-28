#include "platform/ps3/world/ExteriorStreamingWork.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>

struct Candidate { unsigned index=0; unsigned distance=0; bool near=false; bool visible=false; };
int main()
{
    const auto less=[](const Candidate& a,const Candidate& b) {
        if(a.near!=b.near) return a.near;
        if(a.visible!=b.visible) return a.visible;
        return a.distance<b.distance;
    };
    std::mt19937 random(1435);
    for(unsigned trial=0;trial<200;++trial)
    {
        OpenMWPS3::World::ExteriorCandidateQueue<Candidate,8,decltype(less)> queue(less);
        std::vector<Candidate> reference;
        const unsigned count=trial<20?trial:10000;
        for(unsigned i=0;i<count;++i)
        {
            Candidate c{i,static_cast<unsigned>(random()%100),bool(random()%2),bool(random()%2)};
            reference.push_back(c); queue.push(c);
        }
        std::stable_sort(reference.begin(),reference.end(),less);
        assert(queue.size()==std::min<std::size_t>(8,count) && queue.eligible()==count);
        unsigned rank=0;
        for(const auto& c:queue) { assert(c.index==reference[rank].index); ++rank; }
    }
    using Retry=OpenMWPS3::World::ExteriorStreamingRetry;
    assert(!Retry::moved(63,0) && Retry::moved(64,0) && Retry::moved(0,-64));
    assert(Retry::elapsedAfter(false,0,0,.05F)==0);
    assert(Retry::elapsedAfter(true,1,0,.05F)==0);
    assert(Retry::elapsedAfter(true,0,1,.05F)==0);
    assert(Retry::elapsedAfter(true,0,0,.05F)<-.44F);
    // Ten blocked retries per five seconds, with no busy-loop work between.
    float elapsed=0; unsigned attempts=0;
    for(unsigned frame=0;frame<300;++frame) {
        elapsed+=1.F/60;
        if(elapsed>=.05F) { ++attempts; elapsed=Retry::elapsedAfter(true,0,0,.05F); }
    }
    assert(attempts>=9 && attempts<=11);
    std::printf("WP1435_WORK_PASS stable_nearest_trials=200 largest_population=10000 idle_retries=%u\n",attempts);
}
