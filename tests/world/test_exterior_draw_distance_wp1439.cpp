#include <platform/ps3/world/ExteriorDrawDistance.hpp>
#include <platform/ps3/world/ExteriorStreamingWork.hpp>
#include <array>
#include <cassert>
#include <limits>

using namespace OpenMWPS3::World;

int main()
{
    assert(ExteriorDrawDistance::bounded(81920) == 4096);
    assert(ExteriorDrawDistance::bounded(-1) == 2048);
    assert(ExteriorDrawDistance::bounded(std::numeric_limits<float>::quiet_NaN()) == 2048);
    assert(ExteriorDrawDistance::activation(4096, 3072) == 3072);
    assert(ExteriorDrawDistance::activation(2500, 4096) == 2500);
    float start = 10000, end = 20000;
    ExteriorDrawDistance::constrainFog(3072, start, end);
    assert(end == 3072 && start == 2304);
    start = 100; end = 800;
    ExteriorDrawDistance::constrainFog(4096, start, end);
    assert(start == 100 && end == 800); // Preserve denser weather.
    start = -10; end = std::numeric_limits<float>::infinity();
    ExteriorDrawDistance::constrainFog(4096, start, end);
    assert(start == 0 && end == 4096);

    // Revisit separated areas without clearing the registry: retire by distance
    // and let the same references become eligible again. Change range each trip.
    std::array<bool, 90> resident{};
    for (unsigned trip = 0; trip < 20; ++trip)
    {
        const float radius = ExteriorDrawDistance::activation(trip % 2 ? 4096 : 2048, 4096);
        for (float player : {0.f, 8192.f, 16384.f, 8192.f, 0.f})
        {
            auto nearest = [player](unsigned a, unsigned b) {
                auto position = [](unsigned i) { return (i / 30) * 8192.f + (i % 30) * 100.f; };
                return std::abs(position(a) - player) < std::abs(position(b) - player);
            };
            for (unsigned update = 0; update < 16; ++update)
            {
                ExteriorCandidateQueue<unsigned, 8, decltype(nearest)> queue(nearest);
                for (unsigned i = 0; i < resident.size(); ++i)
                {
                    const float position = (i / 30) * 8192.f + (i % 30) * 100.f;
                    const float distance = std::abs(position - player);
                    if (distance > radius + 512.f) resident[i] = false;
                    if (!resident[i] && distance <= radius) queue.push(i);
                }
                for (unsigned i : queue) resident[i] = true;
            }
            const unsigned area = static_cast<unsigned>(player / 8192.f);
            for (unsigned i = 0; i < resident.size(); ++i)
            {
                if (i / 30 != area || (trip % 2 == 0 && i % 30 >= 26)) assert(!resident[i]);
                if (i / 30 == area && i % 30 < (trip % 2 ? 30 : 21)) assert(resident[i]);
            }
        }
    }

    // A permanently broken closest object must not starve an entire area.
    // Eight failed meshes exceed neither queue capacity nor eventual coverage.
    struct Ref { bool resident = false; ExteriorInsertRetry retry; unsigned attempts = 0; };
    std::array<Ref, 120> refs{};
    auto less = [](unsigned a, unsigned b) { return a < b; };
    for (unsigned trip = 0; trip < 20; ++trip)
    {
        for (auto& ref : refs) ref.resident = false;
        for (unsigned frame = 0; frame < 300; ++frame)
        {
            ExteriorCandidateQueue<unsigned, 8, decltype(less)> queue(less);
            for (unsigned i = 0; i < refs.size(); ++i)
            {
                refs[i].retry.update(1.f / 60.f);
                if (!refs[i].resident && refs[i].retry.ready()) queue.push(i);
            }
            // Model worst case: each failed insertion exhausts the time slice.
            for (unsigned i : queue)
            {
                auto& ref = refs[i];
                ++ref.attempts;
                if (i < 8) { ref.retry.failed(); break; }
                ref.resident = true;
                ref.retry.reset();
            }
        }
        for (unsigned i = 8; i < refs.size(); ++i) assert(refs[i].resident);
    }
    assert(refs[0].attempts < 60);
    ExteriorInsertRetry transient;
    transient.failed();
    transient.update(-2);
    transient.update(std::numeric_limits<float>::quiet_NaN());
    assert(!transient.ready());
    transient.update(2);
    assert(transient.ready());
}
