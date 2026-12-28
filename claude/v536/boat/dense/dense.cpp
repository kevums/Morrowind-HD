// Host benchmark (WSL g++): what one small step of a hull costs beside a mesh of many triangles, and where.
//   bash dense.sh        dense HULL.txt MESH.txt [gap]
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <utility>
#define private public
#include HEADER
#undef private
#include <BulletCollision/CollisionShapes/btBvhTriangleMeshShape.h>
#include <BulletCollision/CollisionShapes/btTriangleMesh.h>
#include <array>
#include <string>
using namespace ClaudeHull;
using Clock = std::chrono::steady_clock;

int main(int argc, char** argv)
{
    std::ifstream points(argv[1]), mesh(argv[2]);
    const double gap = argc > 3 ? std::atof(argv[3]) : 4;
    const double yaw = argc > 4 ? std::atof(argv[4]) : 0.6;
    int perimeter;
    points >> perimeter;
    std::vector<double> v;
    for (double x; points >> x;)
        v.push_back(x);
    std::vector<Point> list;
    for (std::size_t i = 0; i + 2 < v.size(); i += 3)
        list.push_back({ v[i], v[i + 1], v[i + 2] });
    double wide = 0;
    for (const Point& p : list)
        wide = std::max(wide, std::abs(p.x));
    std::vector<std::array<std::array<double, 3>, 3>> faces;
    for (std::string line; std::getline(mesh, line);)
    {
        std::istringstream in(line);
        std::array<std::array<double, 3>, 3> f;
        for (auto& p : f)
            for (double& x : p)
                in >> x;
        faces.push_back(f);
    }
    double other = 0;
    for (const auto& f : faces)
        for (const auto& p : f)
            other = std::max(other, std::abs(p[0]));
    Hull hull(std::vector<Point>(list), perimeter);
    // Side by side at one yaw, `gap` units between the two; the mesh stands still, the hull slides along it.
    const double c = std::cos(yaw), s = std::sin(yaw), X = 143000, Y = 39000, Z = 42;
    const auto world = [&](double x, double y, double z) { return std::array<double, 3> { X + c * x + s * y, Y - s * x + c * y, Z + z }; };
    btTriangleMesh data(true, false);
    for (const auto& f : faces)
        data.addTriangle(btVector3(f[0][0], f[0][1], f[0][2]), btVector3(f[1][0], f[1][1], f[1][2]), btVector3(f[2][0], f[2][1], f[2][2]));
    btBvhTriangleMeshShape shape(&data, true, true);
    const auto place = world(wide + other + gap, 0, -4);
    const btTransform transform(btQuaternion(btVector3(0, 0, 1), -yaw), btVector3(place[0], place[1], place[2]));
    const auto fill = [&](Set& set) { addShape(set, shape, transform); };
    Scope scope;
    long moves = 0, steps = 0, casts = 0, near = 0, marked = 0, tested = 0, triangles = 0, pairs = 0, blocks = 0;
    double fillNs = 0, prepareNs = 0, runNs = 0;
    for (int move = 0; move < 400; ++move)
    {
        const double from = -150 + (move % 40) * 7.0, to = from + (argc > 5 ? std::atof(argv[5]) : 10);
        const auto a = world(0, from, 0), b = world(0, to, 0);
        const Way way { a[0], a[1], a[2], yaw, b[0], b[1], b[2], yaw + (move % 3 - 1) * 0.02, 9 };
        const unsigned token = scope.open(b[0] - a[0], b[1] - a[1]);
#ifndef OLD
        scope.turning(way.toYaw - way.yaw);
#endif
        ++moves;
        Pose p = way.at(0);
        for (int part = 1; part <= way.parts; ++part)
        {
            const Pose q = way.at(part);
            auto t0 = Clock::now();
#ifdef OLD
            const Set* set = scope.over(token, 1, hull.reach(p, q, 0), fill);
#else
            const Set* set = scope.over(token, 1, q.c, q.s, [&](double c, double s) { return hull.reach(p, q, 0, c, s); }, fill);
#endif
            auto t1 = Clock::now();
            hull.prepare(*set, p, q, true);
            auto t2 = Clock::now();
            const auto answer = hull.run(set, p, q, 0, hull.segments(), [&](const float*, const float*) { ++casts; return false; }, false, [](const float*, const float*) {});
            auto t3 = Clock::now();
            fillNs += std::chrono::duration<double, std::nano>(t1 - t0).count();
            prepareNs += std::chrono::duration<double, std::nano>(t2 - t1).count();
            runNs += std::chrono::duration<double, std::nano>(t3 - t2).count();
            ++steps;
            tested += answer.tested;
            triangles += set->count();
            near += hull.mNear.count;
            for (std::uint32_t word : hull.mMask)
                marked += __builtin_popcount(word);
            // How many pairs of segment and triangle get as far as the exact test?
            for (int i = 0; i < hull.segments(); ++i)
                if (hull.mMask[i / 32] >> (i % 32) & 1)
                {
                    const Point m = Hull::project(i < perimeter ? p : q, hull.start(i)), n = Hull::project(q, hull.end(i));
                    const float x[3] = { float(m.x), float(m.y), float(m.z) }, y[3] = { float(n.x), float(n.y), float(n.z) };
                    Lanes lo[3], hi[3];
                    for (int k = 0; k < 3; ++k)
                    {
                        const float e = float(x[k] - set->origin()[k]), f = float(y[k] - set->origin()[k]);
                        lo[k] = splat(std::min(e, f));
                        hi[k] = splat(std::max(e, f));
                    }
                    for (unsigned at = 0; at < (hull.mNear.count + 3) / 4; ++at)
                    {
                        ++blocks;
                        const Bits miss = hull.mNear.blocks.data()[at].misses(lo, hi);
                        for (int lane = 0; lane < 4; ++lane)
                            pairs += !miss[lane];
                    }
                }
            p = q;
        }
    }
    {
        struct Nothing final : btTriangleCallback { long n = 0; void processTriangle(btVector3*, int, int) override { ++n; } } nothing;
        const Pose p = { world(0, 0, 0)[0], world(0, 0, 0)[1], world(0, 0, 0)[2], c, s };
        Set set;
#ifdef OLD
        Box box = hull.reach(p, p, 0); box.widen(16, 16, 4); const Box& area = box; set.start(box);
#else
        Area area { c, s, hull.reach(p, p, 0, c, s) }; area.box.widen(14, 14, 4); set.start(area);
#endif
        btVector3 lo, hi;
        localBox(set, transform, lo, hi);
        auto t0 = Clock::now();
        for (int i = 0; i < 300; ++i) shape.processAllTriangles(&nothing, lo, hi);
        auto t1 = Clock::now();
        for (int i = 0; i < 300; ++i) { set.start(area); addShape(set, shape, transform); }
        auto t2 = Clock::now();
        printf("[walk %.0f triangles %.1f us, whole fill %.1f us, kept %u] ", nothing.n / 300., std::chrono::duration<double, std::micro>(t1 - t0).count() / 300,
            std::chrono::duration<double, std::micro>(t2 - t1).count() / 300, set.count());
    }
    printf("%-60s step: triangles %.0f near %.0f marked %.1f casts %.2f | box blocks %.0f exact %.1f | fill/move %.1f us prepare %.2f us run %.2f us\n",
        argv[2], double(triangles) / steps, double(near) / steps, double(marked) / steps, double(casts) / steps, double(blocks) / steps,
        double(pairs) / steps, fillNs / moves / 1000, prepareNs / steps / 1000, runNs / steps / 1000);
}
