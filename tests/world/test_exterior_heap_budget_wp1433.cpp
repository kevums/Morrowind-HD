#include "platform/ps3/world/ExteriorHeapBudget.hpp"
#include <cassert>
#include <cstdio>

using namespace OpenMWPS3::World;
constexpr unsigned MiB = 1024 * 1024;
struct Backend
{
    ExteriorHeapSnapshot memory{0, 7184384, 150421504, 0, 7109360};
    unsigned queries = 0;
    ExteriorHeapSnapshot sample() { ++queries; return memory; }
    // Deliberately no allocation interface: the failed WP1432 probe must not run.
};
int main()
{
    Backend backend;
    ExteriorHeapBudget<Backend> budget(backend);
    assert(budget.admit(8 * MiB)); // Exact rejected door-return trace.
    assert(budget.creditBytes() == 3554680);
    assert(!budget.admit(12 * MiB)); // Far tier remains kernel-only.
    backend.memory.query = -1;
    assert(!budget.admit(8 * MiB));
    backend.memory.query = 0;
    backend.memory.kernelFree = 4 * MiB - 1;
    backend.memory.free = 64 * MiB;
    assert(!budget.admit(8 * MiB));
    backend.memory.kernelFree = 4 * MiB;
    assert(budget.admit(8 * MiB) && budget.creditBytes() == 4 * MiB);
    backend.memory.free = 8 * MiB - 1;
    assert(!budget.admit(8 * MiB));
    backend.memory.kernelFree = 7 * MiB;
    backend.memory.free = 2 * MiB;
    assert(budget.admit(8 * MiB));
    --backend.memory.free;
    assert(!budget.admit(8 * MiB));
    backend.memory.free = static_cast<std::uint64_t>(-1);
    assert(!budget.admit(8 * MiB));
    backend.memory.free = 10 * MiB;
    backend.memory.arena = static_cast<std::uint64_t>(-1);
    assert(!budget.admit(8 * MiB));
    backend.memory.arena = 150421504;
    for (unsigned visit = 0; visit < 100; ++visit)
    {
        backend.memory.kernelFree = 7184384;
        backend.memory.free = 7109360;
        assert(budget.admit(8 * MiB));
        // Consumption by the real object must affect the next decision.
        backend.memory.kernelFree = 5 * MiB;
        backend.memory.free = 2 * MiB;
        assert(!budget.admit(8 * MiB));
        backend.memory.free = 8 * MiB;
        assert(budget.admit(8 * MiB)); // Retired objects restore capacity.
    }
    assert(backend.queries >= 300);
    assert(budget.PressureBatch == 1);
    std::puts("WP1433_BUDGET_PASS exact_failure_trace=1 repeated_visits=100 no_probe_allocations=1");
}
