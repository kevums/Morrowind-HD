#include <platform/ps3/world/ExteriorWorkingSet.hpp>
#include <platform/ps3/world/ExteriorHeapBudget.hpp>
#include <array>
#include <cassert>
#include <limits>

using namespace OpenMWPS3::World;
constexpr unsigned MiB = 1024 * 1024;

int main()
{
    ExteriorWorkingSet budget;
    for (int i = 0; i < 600; ++i) budget.update(1.f / 60.f, 4096.f, 0, 10 * MiB);
    assert(budget.radius() == ExteriorWorkingSet::MinimumRadius);
    // Fluctuating pressure cannot repeatedly unload/reload a boundary ring.
    for (int i = 0; i < 600; ++i)
        budget.update(1.f / 60.f, 4096.f, 0, (i % 2 ? 15 : 17) * MiB);
    assert(budget.radius() == ExteriorWorkingSet::MinimumRadius);
    for (int i = 0; i < 3600; ++i) budget.update(1.f / 60.f, 4096.f, 0, 20 * MiB);
    assert(budget.radius() == 4096.f);
    budget.update(0.f, 2048.f, 0, 20 * MiB);
    assert(budget.radius() == 2048.f); // Slider reduction is immediate.
    for (int i = 0; i < 60; ++i) budget.update(.05f, 4096.f, -1, 0);
    assert(budget.radius() == ExteriorWorkingSet::MinimumRadius);
    const auto before = budget.radius();
    budget.update(std::numeric_limits<float>::quiet_NaN(), 4096.f, 0, 20 * MiB);
    assert(budget.radius() == before);
    float start = 2304, end = 3072;
    ExteriorWorkingSet::constrainFog(budget.radius(), start, end);
    assert(end < budget.radius() && start < end);
    start = 10; end = 200;
    ExteriorWorkingSet::constrainFog(budget.radius(), start, end);
    assert(start == 10 && end == 200); // Denser weather survives.

    // Retiring the old ring restores enough budget to admit a revisited area;
    // all references persist through repeated directional reversals.
    struct Backend { ExteriorHeapSnapshot sample() const { return {0, 5 * MiB, 140 * MiB, 0, 8 * MiB}; } } backend;
    ExteriorHeapBudget<Backend> admission(backend);
    assert(admission.admit(8 * MiB));
    assert(!admission.admit(12 * MiB)); // Far reserve has not been weakened.
    static_assert(ExteriorHeapBudget<Backend>::KernelMinimum == 4 * MiB);
    std::array<bool, 80> refs{};
    for (int trip = 0; trip < 10; ++trip)
        for (float position : {0.f, 5000.f, 0.f})
        {
            for (unsigned i = 0; i < refs.size(); ++i)
            {
                const float distance = std::abs(float(i / 40) * 5000 + float(i % 40) * 64 - position);
                if (distance > budget.radius() + 256) refs[i] = false;
                if (distance <= budget.radius() && admission.admit(8 * MiB)) refs[i] = true;
            }
            const unsigned area = position == 0.f ? 0 : 40;
            for (unsigned i = 0; i < 24; ++i) assert(refs[area + i]);
            for (unsigned i = 0; i < 40; ++i) assert(!refs[(area == 0 ? 40 : 0) + i]);
        }
}
