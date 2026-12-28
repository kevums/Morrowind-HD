#include "platform/ps3/world/ExteriorTransitionRecovery.hpp"
#include <cassert>
#include <stdexcept>
#include <vector>

using Recovery = OpenMWPS3::World::ExteriorTransitionRecovery;

int main()
{
    constexpr unsigned nearFloor = 8 * 1024 * 1024;
    constexpr unsigned farFloor = 12 * 1024 * 1024;
    Recovery recovery;
    unsigned calls = 0;
    unsigned free = nearFloor - 1;
    int queryResult = 0;
    std::vector<int> order;
    const auto query = [&] { order.push_back(1); return Recovery::Memory{queryResult, free}; };
    const auto release = [&] { order.push_back(2); ++calls; free = nearFloor; };
    assert(!recovery.admit(nearFloor, query, release).allowed && calls == 0);
    recovery.begin();
    auto a = recovery.admit(nearFloor, query, release);
    assert(a.recovered && a.allowed && a.before.available == nearFloor-1 && a.after.available == nearFloor);
    assert((order == std::vector<int>{1,1,2,1}) && calls == 1);
    free = nearFloor - 1;
    for (int i=0;i<10000;++i) assert(!recovery.admit(nearFloor, query, release).allowed);
    assert(calls == 1); // persistent blocked frames cannot repeat the flush
    recovery.begin();
    queryResult = -1;
    a = recovery.admit(nearFloor, query, release);
    assert(!a.allowed && !a.recovered && calls == 1); // failed query remains fail-closed
    queryResult = 0;
    a = recovery.admit(farFloor, query, release);
    assert(!a.allowed && a.recovered && a.after.available == nearFloor && calls == 2);
    assert(!recovery.admit(farFloor, query, release).allowed && calls == 2); // far reserve unchanged
    recovery.begin(); free = farFloor;
    a = recovery.admit(farFloor, query, release);
    assert(a.allowed && !a.recovered && calls == 2); // sufficient memory does no extra work
    free = nearFloor - 1;
    bool threw=false;
    try { recovery.admit(nearFloor, query, [] { throw std::runtime_error("reclaim"); }); }
    catch (const std::runtime_error&) { threw=true; }
    assert(threw && !recovery.admit(nearFloor, query, release).allowed && calls==2);
    recovery.begin();
    a = recovery.admit(nearFloor, query, [&] { ++calls; queryResult=-1; });
    assert(!a.allowed && a.recovered && calls==3); // failed post-reclaim sample cannot admit
    assert(recovery.generation()==4);
}
