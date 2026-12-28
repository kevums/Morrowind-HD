#include <platform/ps3/world/ExteriorStreamingPolicy.hpp>
#include <platform/ps3/world/ExteriorStreamingWork.hpp>
#include <cassert>
#include <cstdio>

namespace osg
{
    struct Vec3f
    {
        float px = 0, py = 0;
        float x() const { return px; }
        float y() const { return py; }
        Vec3f operator-(const Vec3f& other) const { return {px - other.px, py - other.py}; }
    };
}
constexpr float ps3ExteriorResidencyUpdateSeconds = OpenMWPS3::World::ExteriorStreamingPolicy::UpdateSeconds;
struct State
{
    float mPs3ExteriorResidencyElapsed = -0.45F;
    osg::Vec3f mPs3ExteriorResidencyLastPosition;
    bool mPs3ExteriorResidencyPositionInitialized = true;
    unsigned scans = 0;
};

// The checker inserts the actual scene gate, completed-work body, and ordinary
// position update from each source revision, rather than copying their logic.
/* EXACT_SCENE_METHODS */

int main()
{
    Legacy old;
    Candidate current;
    for (int frame = 0; frame < 300; ++frame)
    {
        old.update({65, 0}, 1.0F / 60, true, false);
        current.update({65, 0}, 1.0F / 60, true, false);
    }
    assert(old.scans == 300);
    assert(current.scans >= 9 && current.scans <= 11);
    const auto completedScans = current.scans;
    current.update({129, 0}, 0, true, false);
    assert(current.scans == completedScans + 1);
    current.update({129, 0}, 0, true, false);
    assert(current.scans == completedScans + 1);
    current.update({129, 64}, 0, true, false);
    assert(current.scans == completedScans + 2);

    Candidate blocked;
    for (int frame = 0; frame < 300; ++frame)
        blocked.update({65, 0}, 1.0F / 60, false, true);
    assert(blocked.scans >= 9 && blocked.scans <= 11);
    auto previous = blocked.scans;
    blocked.update({129, 0}, 0, false, true);
    assert(blocked.scans == previous + 1);

    Candidate active;
    active.mPs3ExteriorResidencyElapsed = 0;
    for (int frame = 0; frame < 300; ++frame)
        active.update({}, 1.0F / 60, false, false);
    assert(active.scans >= 99 && active.scans <= 101);

    Candidate walking;
    for (int step = 1; step <= 100; ++step)
        walking.update({65.0F * step, 0}, 0, true, false);
    assert(walking.scans == 100);
    std::printf("WP1436_WAKE_PASS old_idle_scans=%u fixed_idle_scans=%u blocked_scans=%u active_scans=%u movement_wakes=%u\n",
        old.scans, completedScans, blocked.scans, active.scans, walking.scans);
}
