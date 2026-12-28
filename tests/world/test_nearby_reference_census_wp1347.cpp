#include <platform/ps3/world/NearbyReferenceCensus.hpp>

#include <algorithm>
#include <cassert>
#include <cstdio>
#include <limits>
#include <vector>

namespace World = OpenMWPS3::World;

int main()
{
    using Kind = World::NearbyReferenceKind;
    World::NearbyReferenceCensus<> census(2048, 3072);
    std::vector<std::pair<float, std::size_t>> expected;
    // Deliberately unordered distances and ties must select the same nearest
    // sixteen as an independent full sort, without truncating aggregate counts.
    for (std::size_t index = 0; index < 200; ++index)
    {
        const float distance = static_cast<float>((199 - index) % 73);
        const auto kind = static_cast<Kind>(index % 8);
        census.observe(index, kind, true, false, true, false, true, distance * distance);
        expected.emplace_back(distance * distance, index);
    }
    std::sort(expected.begin(), expected.end());
    assert(census.total.dormant == 200 && census.total.eligibleDormant == 200);
    assert(census.total.nearDormant == 200 && census.nearestCount == 16);
    for (std::size_t i = 0; i < 16; ++i)
        assert(census.nearest[i].distanceSquared == expected[i].first && census.nearest[i].index == expected[i].second);
    for (const auto& counts : census.byKind) assert(counts.eligibleDormant == 25);

    World::NearbyReferenceCensus<2> edges(2048, 3072);
    edges.observe(0, Kind::Npc, true, false, true, true, true, 2048.f * 2048.f);
    edges.observe(1, Kind::Door, true, false, true, false, true, 3072.f * 3072.f);
    edges.observe(2, Kind::Static, true, false, true, false, false, 2050.f * 2050.f);
    edges.observe(3, Kind::Static, true, false, true, true, false, 4000.f * 4000.f);
    edges.observe(4, Kind::Npc, false, true, false, true, true, 0);
    edges.observe(5, Kind::Npc, true, true, false, false, true, 0);
    edges.observe(6, Kind::Npc, true, false, false, false, true, 0);
    edges.observe(7, Kind::Npc, true, false, true, false, true, -1);
    edges.observe(8, Kind::Npc, true, false, true, false, true, std::numeric_limits<float>::infinity());
    edges.observe(9, Kind::Npc, true, false, true, false, true, std::numeric_limits<float>::quiet_NaN());
    assert(edges.registered == 10 && edges.registeredResidents == 3);
    assert(edges.inactive == 1 && edges.deletedCount == 1 && edges.disabled == 1 && edges.invalidPosition == 3);
    assert(edges.total.resident == 2 && edges.total.dormant == 2);
    assert(edges.total.eligibleResident == 1 && edges.total.eligibleDormant == 1);
    assert(edges.total.nearResident == 1 && edges.total.nearDormant == 0);
    assert(edges.total.radiusResident == 1 && edges.total.radiusDormant == 2);
    assert(edges.nearestCount == 1 && edges.nearest[0].index == 1);
    World::NearbyReferenceCensus<0> noDetails(2048, 3072);
    noDetails.observe(0, static_cast<Kind>(999), true, false, true, false, true, 0);
    assert(noDetails.nearestCount == 0 && noDetails.total.eligibleDormant == 1);
    assert(noDetails.byKind[static_cast<unsigned>(Kind::Other)].dormant == 1);
    std::puts("WP1347_REFERENCE_CENSUS_HOST_PASS ordered_nearest=1 ties=1 exclusions=1 boundaries=1 aggregate_complete=1 zero_capacity=1");
}
