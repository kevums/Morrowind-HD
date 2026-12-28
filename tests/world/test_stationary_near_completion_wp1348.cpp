#include <platform/ps3/world/StationaryNearCompletion.hpp>

#include <algorithm>
#include <cassert>
#include <cstdio>
#include <vector>

namespace World = OpenMWPS3::World;
namespace
{
    constexpr unsigned Reserve = 8 * 1024 * 1024, Cost = 64 * 1024, Budget = 8;
    struct Ref { bool resident, near, enabled = true; };
    struct Scene
    {
        std::vector<Ref> refs;
        unsigned available = 13 * 1024 * 1024;
        unsigned residents() const
        {
            return std::count_if(refs.begin(), refs.end(), [](const Ref& r) { return r.resident; });
        }
        unsigned step(bool armed = true, bool legacyWork = false)
        {
            const bool near = std::any_of(refs.begin(), refs.end(), [](const Ref& r) {
                return !r.resident && r.enabled && r.near;
            });
            const bool nearOnly = World::stationaryNearCompletionRequired(armed, residents(), 124, legacyWork, near);
            if (!legacyWork && !nearOnly) return 0;
            unsigned loaded = 0;
            for (auto& ref : refs)
            {
                if (ref.resident || !ref.enabled || !World::stationaryCandidateAllowed(nearOnly, ref.near)) continue;
                if (loaded == Budget || available < Reserve) break;
                ref.resident = true; ++loaded; available -= Cost;
            }
            return loaded;
        }
    };
    Scene observedGap()
    {
        Scene scene;
        // The enabled WP1347 set has 128 residents, 14 missing near references,
        // and 43 eligible far references. Put far entries first to ensure the
        // near-only filter, not test ordering, prevents their activation.
        scene.refs.insert(scene.refs.end(), 128, { true, true });
        scene.refs.insert(scene.refs.end(), 43, { false, false });
        scene.refs.insert(scene.refs.end(), 14, { false, true });
        scene.refs.push_back({ false, true, false });
        return scene;
    }
}

int main()
{
    auto scene = observedGap();
    assert(scene.step() == 8 && scene.residents() == 136);
    assert(scene.step() == 6 && scene.residents() == 142);
    assert(scene.step() == 0);
    assert(std::none_of(scene.refs.begin() + 128, scene.refs.begin() + 171, [](const Ref& r) { return r.resident; }));
    assert(!scene.refs.back().resident);
    scene.refs.back().enabled = true;
    assert(scene.step() == 1 && scene.residents() == 143);
    assert(scene.step() == 0);

    auto memory = observedGap(); memory.available = Reserve + Cost;
    assert(memory.step() == 2 && memory.residents() == 130 && memory.available == Reserve - Cost);
    assert(memory.step() == 0);
    memory.available = 13 * 1024 * 1024;
    assert(memory.step() == 8 && memory.step() == 4 && memory.residents() == 142);

    auto unarmed = observedGap(); assert(unarmed.step(false) == 0);
    auto legacy = observedGap();
    assert(legacy.step(true, true) == 8);
    assert(legacy.refs[128].resident && !legacy.refs[171].resident);
    auto noNear = observedGap();
    for (auto& ref : noNear.refs) ref.near = false;
    assert(noNear.step() == 0);
    assert(noNear.step(true, true) == 8);
    assert(!World::stationaryNearCompletionRequired(true, 123, 124, false, true));
    assert(World::stationaryNearCompletionRequired(true, 124, 124, false, true));
    std::puts("WP1348_STATIONARY_NEAR_HOST_PASS batches=8,6 far_unchanged=1 memory_stop_resume=1 enable_after_settling=1 legacy_preserved=1");
}
