// Host test (WSL g++): Hull::run with a Scope against the loop that 5.35's HullPlan535::run performs, in random
// worlds of real Bullet shapes. Segment count, segment of the first hit, object, fraction and normal must agree,
// also when a sweep resumes after a hit, tests one part only, or repeats a step.
#include "scene.hpp"
using namespace ClaudeHull;

struct Model
{
    std::vector<Point> points;
    int perimeter = 0;
};
// The proportions of the mod's boats: level outlines, slices across, keel probes.
static Model model(Random& r)
{
    Model m;
    const int levels = r.whole(1, 4), corners = r.whole(6, 24);
    const double length = r.real(120, 420), width = r.real(30, 150);
    std::vector<std::array<double, 2>> outline;
    for (int i = 0; i < corners; ++i)
    {
        const double t = 6.283185307179586 * i / corners;
        outline.push_back({ width * .5 * std::sin(t) * r.real(.9, 1), length * .5 * std::cos(t) * r.real(.9, 1) });
    }
    std::vector<double> heights;
    for (int i = 0; i < levels; ++i)
        heights.push_back(-12 + 14. * i + r.real(-1, 1));
    for (double z : heights)
        for (int i = 0; i < corners; ++i)
        {
            const auto &a = outline[i], &b = outline[(i + 1) % corners];
            const int n = std::max(1, int(std::ceil(std::hypot(b[0] - a[0], b[1] - a[1]) / 24)));
            for (int k = 0; k < n; ++k)
                m.points.push_back({ a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, z });
        }
    m.perimeter = int(m.points.size());
    const auto pair = [&](double ax, double ay, double az, double bx, double by, double bz) {
        m.points.push_back({ ax, ay, az });
        m.points.push_back({ bx, by, bz });
    };
    for (double z : heights)
    {
        for (int i = 0; i < corners; ++i)
            pair(outline[i][0], outline[i][1], z, outline[(i + 1) % corners][0], outline[(i + 1) % corners][1], z);
        for (double y = -length * .45; y < length * .45; y += 24)
            pair(-width * r.real(.2, .5), y, z, r.whole(0, 20) ? width * .4 : -width * .3, y, z);
        if (!r.whole(0, 3))
            pair(1, 2, z, 1, 2, z);   // a point: skipped, but numbered
    }
    for (int i = 0; i < 6; ++i)
        pair(r.real(-width, width) * .4, length * (i - 2.5) / 6, 4, r.whole(0, 9) ? 0. : 3, length * (i - 2.5) / 6, -20);
    return m;
}

struct Outcome
{
    int tested = 0, hit = -1;
    double fraction = 0, normal[3] = {};
    const btCollisionObject* object = nullptr;
    bool operator==(const Outcome& o) const
    {
        return tested == o.tested && hit == o.hit && object == o.object && std::memcmp(&fraction, &o.fraction, 32) == 0;
    }
};
static void keep(Outcome& out, const Closest& closest)
{
    out.fraction = closest.m_closestHitFraction;
    for (int i = 0; i < 3; ++i)
        out.normal[i] = closest.m_hitNormalWorld[i];
    out.object = closest.m_collisionObject;
}

int main(int argc, char** argv)
{
    const unsigned seed = argc > 1 ? std::atoi(argv[1]) : 1;
    const long wanted = argc > 2 ? std::atol(argv[2]) : 2000000;
    Random r(seed);
    long segments = 0, casts = 0, hits = 0, sweeps = 0, wrong = 0, doubts = 0, builds = 0, moves = 0, clear = 0, most = 0, crowded = 0, ways = 0, singles = 0, missed = 0;
    while (segments < wanted)
    {
        Scene scene(r);
        std::vector<std::unique_ptr<Hull>> hulls;
        std::vector<Model> models;
        for (int i = 0; i < 3; ++i)
        {
            models.push_back(model(r));
            hulls.push_back(std::make_unique<Hull>(std::vector<Point>(models.back().points), models.back().perimeter));
        }
        Scope scope;
        for (int move = 0; move < 60 && segments < wanted; ++move)
        {
            ++moves;
            const int which = r.whole(0, 2);
            Hull& hull = *hulls[which];
            const auto& points = models[which].points;
            const auto pose = [](double x, double y, double z, double yaw) { return Pose { x, y, z, std::cos(yaw), std::sin(yaw) }; };
            double x = scene.far[0] + r.real(-450, 450), y = scene.far[1] + r.real(-450, 450), z = scene.far[2] + r.real(-25, 25), yaw = r.real(-3.2, 3.2);
            const double far = r.whole(0, 9) ? 30 : 150, dx = r.real(-far, far), dy = r.real(-far, far), turn = !r.whole(0, 2) ? 0 : r.whole(0, 5) ? r.real(-.1, .1) : r.real(-1, 1);
            // The hint may be wrong, or not a number: then sets are made again on the way.
            const int hint = r.whole(0, 5);
            const unsigned token = r.whole(0, 60) ? scope.open(hint == 0 ? 0 : hint == 1 ? -dx : dx, hint == 2 ? 1e300 * 1e300 : dy) : 0;
            const std::uint64_t key = 7 + r.whole(0, 40) / 40;
            // The axes of the set are the boat's own in the game; any others must do as well.
            const double odd = r.whole(0, 4) ? 0 : r.real(-3.2, 3.2);
            const auto needs = [&](const Pose& from, const Pose& to, int start) {
                return [&hull, from, to, start](double c, double s) { return hull.reach(from, to, start, c, s); };
            };
            const auto axes = [&](const Pose& to) {
                return std::array<double, 2> { odd ? std::cos(odd) : to.c, odd ? std::sin(odd) : to.s };
            };
            const auto fill = [&](Set& set) {
                ++builds;
                scene.fill(set);
                most = std::max(most, long(set.count()));
                crowded += set.full();
            };
            // As in HullPlan535::run.
            const auto brute = [&](const Pose& from, const Pose& to, int first, int last) {
                Outcome expected;
                for (int i = first; i < last; ++i)
                {
                    const bool moving = i < hull.perimeter();
                    const int at = moving ? i : 2 * i - hull.perimeter();
                    const auto project = [](const Pose& p, const Point& q) {
                        return Point { p.x + p.c * q.x + p.s * q.y, p.y - p.s * q.x + p.c * q.y, p.z + q.z };
                    };
                    const Point p = project(moving ? from : to, points[at]), q = project(to, points[at + (moving ? 0 : 1)]);
                    const double ex = p.x - q.x, ey = p.y - q.y, ez = p.z - q.z;
                    if (ex * ex + ey * ey + ez * ez < 0.000001)
                        continue;
                    ++expected.tested;
                    const float a[3] = { float(p.x), float(p.y), float(p.z) }, b[3] = { float(q.x), float(q.y), float(q.z) };
                    Closest closest(btVector3(a[0], a[1], a[2]), btVector3(b[0], b[1], b[2]), scene.boat);
                    if (scene.cast(a, b, closest))
                    {
                        expected.hit = i;
                        keep(expected, closest);
                        break;
                    }
                }
                return expected;
            };
            for (int probe = 0; probe < 8; ++probe)
            {
                const int steps = r.whole(1, 6);
                Pose from = pose(x, y, z, yaw);
                double tx = x + dx * r.real(-.2, 1.1), ty = y + dy * r.real(-.2, 1.1), tyaw = yaw + turn * r.real(0, 1), tz = r.whole(0, 9) ? z : z + r.real(-3, 3);
                if (!r.whole(0, 5))
                    tx = x, ty = y, tz = z, tyaw = yaw;   // a check in place
                else if (!r.whole(0, 9))
                    tx = x + 5e-4, ty = y, tz = z;   // hardly any motion: where a point counts as a segment
                if (r.whole(0, 1))
                {
                    // One call for the whole way, resumed after every hit, as the solver does.
                    const Way way { x, y, z, yaw, tx, ty, tz, tyaw, steps };
                    const int begin = r.whole(0, 2) ? 0 : hull.perimeter();
                    int part = 1, first = begin;
                    if (r.whole(0, 3))
                        scope.turning(r.whole(0, 5) ? tyaw - yaw : r.real(-1, 1));
                    for (int again = 0; again < 40; ++again)
                    {
                        Outcome expected, got;
                        int stop = 0;
                        for (int at = part, start = first; at <= steps && !stop; ++at, start = begin)
                        {
                            const auto lua = [&](int step) {   // physics.interpolate
                                if (step == steps)
                                    return pose(tx, ty, tz, tyaw);
                                if (!step)
                                    return pose(x, y, z, yaw);
                                const double t = double(step) / double(steps);
                                return pose(x + (tx - x) * t, y + (ty - y) * t, tz, yaw + (tyaw - yaw) * t);
                            };
                            const Outcome one = brute(lua(at - 1), lua(at), start, hull.segments());
                            const int tested = expected.tested + one.tested;
                            expected = one;
                            expected.tested = tested;
                            if (one.hit >= 0)
                                stop = at;
                        }
                        const int where = Hull::follow(way, part, first, begin, [&](const Pose& a, const Pose& b, int start) {
                            if (start >= hull.segments())
                                return false;
                            const Set* set = scope.over(token, key, axes(b)[0], axes(b)[1], needs(a, b, start), fill);
                            const Hull::Answer answer = hull.run(set, a, b, start, hull.segments(),
                                [&](const float* p, const float* q) {
                                    ++casts;
                                    Closest closest(btVector3(p[0], p[1], p[2]), btVector3(q[0], q[1], q[2]), scene.boat);
                                    if (!scene.cast(p, q, closest))
                                        return false;
                                    keep(got, closest);
                                    return true;
                                },
                                false, [&](const float*, const float*) { ++doubts; });
                            got.tested += answer.tested;
                            got.hit = answer.hit;
                            return answer.hit >= 0;
                        });
                        ++ways;
                        segments += expected.tested;
                        hits += expected.hit >= 0;
                        clear += expected.hit < 0;
                        if ((!(expected == got) || where != stop) && ++wrong < 10)
                            std::printf("WRONG WAY seed %u move %ld: part %d/%d tested %d/%d hit %d/%d\n", seed, moves, stop, where,
                                expected.tested, got.tested, expected.hit, got.hit);
                        if (!stop)
                            break;
                        part = stop;
                        first = expected.hit + 1;
                    }
                    // Single segments around the hull, as ps3HullNear asks for them.
                    for (int i = 0; i < 12; ++i)
                    {
                        const double u = r.real(-1, 1), v = r.real(-1, 1), px = tx + u * 220 * std::sin(tyaw) + v * 90 * std::cos(tyaw),
                                     py = ty + u * 220 * std::cos(tyaw) - v * 90 * std::sin(tyaw), pz = tz + r.real(-20, 30);
                        const float a[3] = { float(px), float(py), float(pz) },
                                    b[3] = { float(px + r.real(-30, 30)), float(py + r.real(-30, 30)), float(pz + (r.whole(0, 3) ? 0 : r.real(-20, 20))) };
                        const Set* set = scope.covering(token, key, a, b);
                        if (!set)
                            continue;
                        ++singles;
                        if (set->meets(a, b))
                            continue;
                        ++missed;
                        Closest closest(btVector3(a[0], a[1], a[2]), btVector3(b[0], b[1], b[2]), scene.boat);
                        if (scene.cast(a, b, closest) && ++wrong < 10)
                            std::printf("WRONG SINGLE seed %u move %ld\n", seed, moves);
                    }
                    if (!r.whole(0, 3))
                        x = tx, y = ty, z = tz, yaw = tyaw;
                    continue;
                }
                for (int step = 1; step <= steps; ++step)
                {
                    const double t = double(step) / steps;
                    const Pose to = pose(x + (tx - x) * t, y + (ty - y) * t, tz, yaw + (tyaw - yaw) * t);
                    int first = r.whole(0, 2) ? 0 : hull.perimeter(), last = hull.segments();
                    if (!first && !r.whole(0, 5))
                        last = hull.perimeter();
                    for (int again = 0; again < 40 && first < last; ++again)
                    {
                        Outcome got;
                        const Outcome expected = brute(from, to, first, last);
                        const bool check = !r.whole(0, 9);
                        const Set* set = scope.over(token, key, axes(to)[0], axes(to)[1], needs(from, to, first), fill);
                        const Hull::Answer answer = hull.run(set, from, to, first, last,
                            [&](const float* a, const float* b) {
                                casts += !check;
                                Closest closest(btVector3(a[0], a[1], a[2]), btVector3(b[0], b[1], b[2]), scene.boat);
                                if (!scene.cast(a, b, closest))
                                    return false;
                                keep(got, closest);
                                return true;
                            },
                            check, [&](const float*, const float*) { ++doubts; });
                        got.tested = answer.tested;
                        got.hit = answer.hit;
                        ++sweeps;
                        segments += expected.tested;
                        hits += expected.hit >= 0;
                        clear += expected.hit < 0;
                        if (!(expected == got) && ++wrong < 10)
                            std::printf("WRONG seed %u move %ld: tested %d/%d hit %d/%d fraction %.17g/%.17g token %u first %d last %d\n", seed, moves,
                                expected.tested, got.tested, expected.hit, got.hit, expected.fraction, got.fraction, token, first, last);
                        if (expected.hit < 0)
                            break;
                        first = expected.hit + 1;   // as if the hit did not count
                    }
                    from = to;
                }
                if (!r.whole(0, 3))
                    x = tx, y = ty, z = tz, yaw = tyaw;
            }
        }
    }
    std::printf("seed %u: %ld segments in %ld sweeps and %ld ways (%ld clear, %ld hits), %ld cast, %ld wrong, %ld doubts; %ld moves, %ld sets, "
        "largest %ld, %ld too full; %ld single segments, %ld not cast\n", seed, segments, sweeps, ways, clear, hits, casts, wrong, doubts, moves, builds, most, crowded, singles, missed);
    return wrong || doubts ? 1 : 0;
}
