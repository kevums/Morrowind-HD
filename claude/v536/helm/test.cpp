// Host test: the switchable header against the headers of 5.34 and 5.35 with the same random calls.
#include <cassert>
#include <cstdio>
#include <random>
#include "new.hpp"
#include "old534.hpp"
#include "old535.hpp"
namespace now = OpenMWPS3::HelmInput;
int main(int argc, char**)
{
    const bool original = argc > 1;
    assert(now::original() == original);
    std::mt19937 r(7);
    unsigned routed = 0, turned = 0;
    for (int i = 0; i < 4000000; ++i)
    {
        const unsigned x = r();
        const bool b = x & 2, c = x & 4, d = x & 8, e = x & 16;
        switch ((x >> 8) % 6)
        {
            case 0: case 1:
            {
                const bool piloting = (x >> 16) % 8 != 0;
                const unsigned got = now::poll(piloting);
                assert(got == (original ? Old534::poll(piloting) : Old535::poll(piloting)));
                break;
            }
            case 2: case 3:
            {
                const bool ready = (x >> 16) % 8 != 0;
                const bool got = now::route(ready, b, c, d, e);
                assert(got == (original ? Old534::route(ready, b, c, d) : Old535::route(ready, b, c, d, e)));
                routed += got;
                break;
            }
            case 4:
            {
                const float yaw = (int(r() % 8043) - 4021) / 1280.f, pitch = (int(r() % 8043) - 4021) / 2560.f;
                const bool got = now::turn(yaw, pitch);
                assert(got == (original ? false : Old535::turn(yaw, pitch)));
                turned += got;
                break;
            }
            default:
                assert(now::claimed() == (original ? false : Old535::claimed()));
        }
        assert(now::packet.load() == (original ? Old534::packet.load() : Old535::packet.load()));
    }
    std::printf("PASS %s: 4,000,000 calls, %u routed, %u turned\n", original ? "like 5.34" : "like 5.35", routed, turned);
}
