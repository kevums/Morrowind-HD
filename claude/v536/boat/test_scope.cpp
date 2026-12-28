// Host test (WSL g++) of HullScope.hpp against Bullet 3.17 itself, double precision as in the PS3 build.
// A segment that the set calls a certain miss must be a miss for btCollisionWorld::rayTest, always.
#include "scene.hpp"
using ClaudeHull::Box;

int main(int argc, char** argv)
{
    const unsigned seed = argc > 1 ? std::atoi(argv[1]) : 1;
    const long wanted = argc > 2 ? std::atol(argv[2]) : 2000000;
    Random r(seed);
    long fixed = 0, rays = 0, hits = 0, candidates = 0, wrong = 0, scenes = 0, triangles = 0, empty = 0, scaled = 0, terrain = 0;
    while (rays < wanted)
    {
        ++scenes;
        Scene scene(r);
        scaled += scene.scaled;
        terrain += scene.terrain;
        const auto& far = scene.far;
        const auto& corners = scene.corners;
        const bool past = scenes % 2;   // with things fixed to the boat, which are left out of the set
        if (past)
            scene.attach(r);
        ClaudeHull::Set set;
        ClaudeHull::Near near;
        for (int step = 0; step < 40 && rays < wanted; ++step)
        {
            // Segments as the solver asks for them: along the motion, along the hull, across it, and down.
            const double centre[3] = { far[0] + r.real(-400, 400), far[1] + r.real(-400, 400), far[2] + r.real(-30, 30) };
            const double yaw = r.real(-3.2, 3.2), c = std::cos(yaw), s = std::sin(yaw), move = r.real(0, 9);
            std::vector<std::array<float, 6>> list;
            const auto local = [&](double x, double y, double z, double ahead, double* out) {
                out[0] = centre[0] + c * x + s * (y + ahead);
                out[1] = centre[1] - s * x + c * (y + ahead);
                out[2] = centre[2] + z;
            };
            for (int i = 0; i < 200; ++i)
            {
                double a[3], b[3];
                const double x = r.real(-60, 60), y = r.real(-250, 250), z = r.real(-14, 30);
                const int kind = r.whole(0, 4);
                local(x, y, z, 0, a);
                if (kind == 0)
                    local(x, y, z, move, b);
                else if (kind == 1)
                    local(x + r.real(-9, 9), y + r.real(-28, 28), z, 0, b);
                else if (kind == 2)
                    local(-x, y, z, 0, b);
                else if (kind == 3)
                {
                    local(x, y, 4, 0, a);
                    local(x, y, -20, 0, b);
                }
                else if (!corners.empty())
                {
                    // Grazing: through a point on or barely off a triangle's corner or edge.
                    const btVector3 &u = corners[r.whole(0, int(corners.size()) - 1)], &v = corners[r.whole(0, int(corners.size()) - 1)];
                    const double w = r.whole(0, 1) ? 0 : r.real(0, 1), off = std::pow(10., r.real(-6, -.5));
                    for (int k = 0; k < 3; ++k)
                    {
                        const double at = u[k] + (v[k] - u[k]) * (r.whole(0, 1) ? 0 : w) + r.real(-off, off), d = r.real(-20, 20);
                        a[k] = at - d;
                        b[k] = at + d * r.real(.01, 1.5);
                    }
                    if (std::abs(a[0] - centre[0]) > 1500 || std::abs(a[1] - centre[1]) > 1500)
                        continue;
                }
                else
                    continue;
                list.push_back({ float(a[0]), float(a[1]), float(a[2]), float(b[0]), float(b[1]), float(b[2]) });
            }
            Box box;
            box.start();
            for (const auto& ray : list)
            {
                const double a[3] = { ray[0], ray[1], ray[2] }, b[3] = { ray[3], ray[4], ray[5] };
                box.grow(a);
                box.grow(b);
            }
            ClaudeHull::Area wide;
            if (r.whole(0, 3))   // turned with the boat, or anyhow
            {
                const double turn = r.whole(0, 3) ? yaw : r.real(-3.2, 3.2);
                wide.c = std::cos(turn);
                wide.s = std::sin(turn);
            }
            wide.box.start();
            for (const auto& ray : list)
                for (int k = 0; k < 6; k += 3)
                {
                    const double x = ray[k], y = ray[k + 1], own[3] = { wide.c * x - wide.s * y, wide.s * x + wide.c * y, ray[k + 2] };
                    wide.box.grow(own);
                }
            if (step % 2)   // a set for a whole move, larger than one step
                for (int k = 0; k < 3; ++k)
                {
                    wide.box.lo[k] -= r.real(0, 60);
                    wide.box.hi[k] += r.real(0, 60);
                }
            set.start(wide);
            scene.fill(set, past);
            triangles += set.count();
            near.count = 0;
            for (unsigned n = 0; n < set.count(); ++n)
            {
                float lo[3], hi[3];
                set.bounds(n, lo, hi);
                bool apart = false;
                for (int k = 0; k < 3; ++k)
                    apart = apart || float(box.hi[k] - set.origin()[k]) < lo[k] || float(box.lo[k] - set.origin()[k]) > hi[k];
                if (!apart)
                    near.add(n, lo, hi);
            }
            empty += !near.count;
            for (const auto& ray : list)
            {
                ++rays;
                Closest closest(btVector3(ray[0], ray[1], ray[2]), btVector3(ray[3], ray[4], ray[5]), scene.boat);
                const bool hit = scene.cast(&ray[0], &ray[3], closest) && (!past || scene.castPast(&ray[0], &ray[3]));
                fixed += past && !hit && closest.hasHit();
                const bool meets = set.meets(&ray[0], &ray[3], step % 3 ? &near : nullptr);
                hits += hit;
                candidates += meets;
                if (hit && !meets && ++wrong < 10)
                    std::printf("WRONG seed %u scene %ld ray %.9g,%.9g,%.9g - %.9g,%.9g,%.9g fraction %.17g type %d\n", seed, scenes, ray[0], ray[1],
                        ray[2], ray[3], ray[4], ray[5], double(closest.m_closestHitFraction), closest.m_collisionObject->getCollisionShape()->getShapeType());
            }
        }
    }
    std::printf("seed %u: %ld segments, %ld hits, %ld candidates, %ld wrong misses; %ld scenes, %ld terrain, %ld scaled, "
        "%.0f triangles a set, %ld empty steps, %ld segments stopped by fixed things only\n", seed, rays, hits, candidates, wrong,
        scenes, terrain, scaled, double(triangles) / std::max(1L, rays / 200), empty, fixed);
    return wrong ? 1 : 0;
}
