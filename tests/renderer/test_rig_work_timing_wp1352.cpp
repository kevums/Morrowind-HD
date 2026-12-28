#include <platform/ps3/renderer/RigWorkTiming.hpp>
#include <cassert>
#include <cstdio>
#include <stdexcept>

struct FakeClock
{
    inline static std::int64_t tick = 0;
    inline static unsigned calls = 0;
    static std::int64_t now() { ++calls; return tick; }
};
using T = OpenMWPS3::Renderer::BasicRigWorkTiming<FakeClock>;

int main()
{
    { T::Window disabled(0, 1, 1, false); T::Scope inert(1); inert.mark(T::Skin); inert.group(9, true, true); }
    assert(!FakeClock::calls && !T::activeScopes.load() && T::window == -1);
    {
        T::Window update(0, 12, 12, true);
        T::Scope bounds(12, true); FakeClock::tick += 9;
    }
    assert(T::data[0].boundsUs == 9 && T::data[0].counts[T::BoundsCalls] == 1 && !T::data[0].invalid);
    {
        T::Window render(1, 12, 12, true);
        {
            T::Scope rig(12);
            FakeClock::tick += 1; rig.outcome(false, 4); rig.mark(T::Bones);
            FakeClock::tick += 2; rig.mark(T::Matrices);
            FakeClock::tick += 3; rig.mark(T::Skin);
            rig.group(8, true, false); rig.group(5, false, true);
            FakeClock::tick += 4; rig.mark(T::Dirty);
            FakeClock::tick += 5; rig.mark(T::Apply);
            FakeClock::tick += 6; rig.mark(T::Cleanup);
            FakeClock::tick += 7;
        }
        { T::Scope cached(12); cached.outcome(true); cached.mark(T::Apply); FakeClock::tick += 8; }
        { T::Scope failed(12); FakeClock::tick += 10; }
    }
    const auto& d = T::data[1];
    assert(d.cullUs == 46 && !d.invalid && d.counts[T::CullCalls] == 3);
    assert(d.counts[T::Updated] == 1 && d.counts[T::Cached] == 1 && d.counts[T::Failed] == 1);
    assert(d.counts[T::Vertices] == 13 && d.counts[T::Normals] == 8 && d.counts[T::Tangents] == 5);
    assert(d.counts[T::Groups] == 2 && d.counts[T::BoneCount] == 4);
    std::uint64_t sum = 0; for (const auto& phase : d.phases) sum += phase;
    assert(sum == d.cullUs && d.phases[T::Skin] == 4 && d.phases[T::Apply] == 14);
    T::report(1, 12, 12, true);
    try { T::Window w(1, 13, 13, true); T::Scope s(13); throw std::runtime_error("cleanup"); }
    catch (const std::runtime_error&) {}
    assert(T::window == -1 && T::activeScopes == 0);
    { T::Window w(1, 14, 14, true); T::Scope stale(13); }
    assert(T::data[1].invalid);
    { T::Window w(1, 15, 15, true); T::Scope a(15); T::Scope nested(15); }
    assert(T::data[1].invalid);
    { T::Window w(1, 16, 16, true); T::Scope s(16); --FakeClock::tick; }
    assert(T::data[1].invalid);
    {
        T::Window outer(0, 17, 17, true);
        T::Window inner(1, 17, 17, true);
    }
    assert(T::data[0].invalid && T::data[1].invalid);
    {
        T::Scope* escaped = nullptr;
        { T::Window w(1, 18, 18, true); escaped = new T::Scope(18); }
        assert(T::data[1].invalid);
        delete escaped;
    }
    { T::Window w(1, 19, 19, true); T::Scope good(19); FakeClock::tick += 2; }
    assert(!T::data[1].invalid && T::data[1].cullUs == 2 && !T::activeScopes.load());
    std::puts("WP1352_RIG_WORK_HOST_PASS partition=1 counters=1 disabled=1 exception=1 stale=1 nested=1 clock=1 overlap=1 escaped=1 recovery=1");
}
