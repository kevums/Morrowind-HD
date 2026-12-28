#pragma once
// Claude 2026-12-21 (v5.36): the boat's collision segments against the triangles near its hull.
//
// The Watercraft solver asks the physics world about some 270 short segments for every small step of a boat.
// Nearly all of them are nowhere near anything solid, but each one walked the broadphase and the triangle trees on
// its way, the boat's own mesh included. A Set holds the triangles that overlap a box around all these segments,
// collected with one broadphase query. A segment that certainly meets none of them is a miss, and Bullet is not
// asked. Every other segment is still cast by PhysicsSystem::castRay: each hit, its object, point and normal stay
// Bullet's own, and so does the choice between two hits at one distance.
//
// Certainly: Bullet takes a hit when the segment's ends lie on opposite sides of the triangle's plane and the
// crossing is inside the triangle, or outside it by at most 1e-4 of its height over that edge
// (btTriangleRaycastCallback::processTriangle). The slack below is twice that plus a fixed amount far above the
// rounding of a segment's ends (which are the very floats Bullet gets), of the corners kept here, and of the
// double precision transforms.
//
// A Set holds positions only. No Bullet pointer outlives the broadphase query, which holds the engine's shared
// lock on the collision world.
//
// The box is turned with the boat: another boat alongside, or a quay, lies in an upright box around a hull that points
// anywhere but along an axis, and a canoe alone has 3150 triangles.
#include <BulletCollision/BroadphaseCollision/btBroadphaseInterface.h>
#include <BulletCollision/CollisionDispatch/btCollisionObject.h>
#include <BulletCollision/CollisionShapes/btCompoundShape.h>
#include <BulletCollision/CollisionShapes/btConcaveShape.h>
#include <BulletCollision/CollisionShapes/btHeightfieldTerrainShape.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <utility>
#include <vector>
#if defined(__ALTIVEC__)
#include <altivec.h>
#undef vector
#undef bool
#undef pixel
#elif defined(__SSE2__)
#include <emmintrin.h>
#endif

// The game's units are built for size. Lua evaluates each product and sum on its own, so none may be fused here.
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize("O2", "no-fast-math", "fp-contract=off")
#endif
namespace ClaudeHull
{
    typedef float Lanes __attribute__((vector_size(16)));
    typedef int Bits __attribute__((vector_size(16)));
    typedef float Loose __attribute__((may_alias));

    inline Lanes splat(float value)
    {
        return Lanes { value, value, value, value };
    }
    inline Lanes splat(double value) { return splat(static_cast<float>(value)); }
    // One number of a vector in memory. Subscripts would go through a copy of the whole vector on the stack.
    inline Loose& one(Lanes& lanes, unsigned lane) { return reinterpret_cast<Loose*>(&lanes)[lane]; }
    inline float one(const Lanes& lanes, unsigned lane) { return reinterpret_cast<const Loose*>(&lanes)[lane]; }
    inline Lanes smaller(Lanes a, Lanes b) { return a < b ? a : b; }
    inline Lanes larger(Lanes a, Lanes b) { return a > b ? a : b; }
    // Four misses? The answer comes from the condition register: moving a vector to an integer costs a memory
    // round trip on the PPU.
    inline bool allSet(Bits bits)
    {
#if defined(__ALTIVEC__)
        const Bits none = { 0, 0, 0, 0 };
        return vec_all_ne(bits, none);
#else
        return _mm_movemask_ps(reinterpret_cast<__m128>(bits)) == 15;
#endif
    }
    inline double least(double a, double b) { return a < b ? a : b; }
    inline double most(double a, double b) { return a > b ? a : b; }

    constexpr double Slack = 0.02;       // units: float ends at 150000 units step by 1/64, exactly as cast
    constexpr double EdgeSlack = 4e-4;   // of the extent; what Bullet accepts reaches at most 2e-4 of it
#ifndef CLAUDE_HULL_TRIANGLES
#define CLAUDE_HULL_TRIANGLES 4096
#endif
    constexpr unsigned MostTriangles = CLAUDE_HULL_TRIANGLES;
    constexpr unsigned KeptTriangles = 1024;   // room kept between moves, about 60 KB
    constexpr float NoTriangle = 1e30f;
    // Every segment stays this far inside the area of its set, more than Bullet ever accepts beyond a triangle in this
    // game. So nothing that touches no part of the area can matter.
    constexpr double Margin = 1;
#ifndef CLAUDE_HULL_ROOM
#define CLAUDE_HULL_ROOM 1   // a test build without room for the next steps works at the very edge of its sets
#endif

    struct Box
    {
        double lo[3], hi[3];
        void start()
        {
            for (int i = 0; i < 3; ++i)
            {
                lo[i] = 1e30;
                hi[i] = -1e30;
            }
        }
        void grow(const double* point)
        {
            for (int i = 0; i < 3; ++i)
            {
                lo[i] = least(lo[i], point[i]);
                hi[i] = most(hi[i], point[i]);
            }
        }
        void join(const Box& other)
        {
            grow(other.lo);
            grow(other.hi);
        }
        void widen(double x, double y, double z)
        {
            const double by[3] = { x, y, z };
            for (int i = 0; i < 3; ++i)
            {
                lo[i] -= by[i];
                hi[i] += by[i];
            }
        }
        bool holds(const Box& other) const
        {
            for (int i = 0; i < 3; ++i)
                if (!(other.lo[i] >= lo[i] && other.hi[i] <= hi[i]))
                    return false;
            return true;
        }
        bool apart(const Box& other) const
        {
            for (int i = 0; i < 3; ++i)
                if (other.hi[i] < lo[i] || other.lo[i] > hi[i])
                    return true;
            return false;
        }
    };

    // A box turned about the vertical, in the axes x' = c x - s y, y' = s x + c y: a boat's own at a yaw with cosine c
    // and sine s. An upright box has c = 1, s = 0.
    struct Area
    {
        double c = 1, s = 0;
        Box box {};
        // The upright box around it.
        Box upright() const
        {
            Box out;
            out.start();
            for (int k = 0; k < 4; ++k)
            {
                const double x = (k & 1 ? box.hi : box.lo)[0], y = (k & 2 ? box.hi : box.lo)[1];
                const double point[3] = { c * x + s * y, c * y - s * x, (k & 1 ? box.hi : box.lo)[2] };
                out.grow(point);
            }
            return out;
        }
        // The turned axes separate it from an upright box.
        bool apart(const Box& other) const
        {
            const double x = (other.lo[0] + other.hi[0]) * 0.5, y = (other.lo[1] + other.hi[1]) * 0.5;
            const double dx = (other.hi[0] - other.lo[0]) * 0.5, dy = (other.hi[1] - other.lo[1]) * 0.5;
            const double ac = c < 0 ? -c : c, as = s < 0 ? -s : s;
            const double right = c * x - s * y, ahead = s * x + c * y, side = ac * dx + as * dy, length = as * dx + ac * dy;
            return right + side < box.lo[0] || right - side > box.hi[0] || ahead + length < box.lo[1]
                || ahead - length > box.hi[1];
        }
    };

    // Around whatever is inside a box, with what Bullet may accept beyond the edges of a triangle as large as the box.
    inline Box eased(Box box)
    {
        double extent = 0;
        for (int i = 0; i < 3; ++i)
            extent = most(extent, box.hi[i] - box.lo[i]);
        const double by = Slack + EdgeSlack * extent;
        box.widen(by, by, by);
        return box;
    }

    // Four boxes.
    struct Block
    {
        Lanes lo[3], hi[3];
        Bits misses(const Lanes* from, const Lanes* to) const
        {
            return (to[0] < lo[0]) | (from[0] > hi[0]) | (to[1] < lo[1]) | (from[1] > hi[1]) | (to[2] < lo[2])
                | (from[2] > hi[2]);
        }
    };

    // Blocks need 16-byte alignment and never run constructors.
    template <class T>
    class Buffer
    {
    public:
        T* data() { return mData; }
        const T* data() const { return mData; }
        unsigned capacity() const { return mCapacity; }
        void require(unsigned count, unsigned keep)
        {
            if (count <= mCapacity)
                return;
            unsigned next = mCapacity ? mCapacity : 16;
            while (next < count)
                next *= 2;
            std::unique_ptr<unsigned char[]> raw(new unsigned char[next * sizeof(T) + 15]);
            T* data = reinterpret_cast<T*>((reinterpret_cast<std::uintptr_t>(raw.get()) + 15) & ~std::uintptr_t(15));
            if (keep)
                std::memcpy(static_cast<void*>(data), mData, keep * sizeof(T));
            mRaw = std::move(raw);
            mData = data;
            mCapacity = next;
        }
        void release()
        {
            mRaw.reset();
            mData = nullptr;
            mCapacity = 0;
        }

    private:
        std::unique_ptr<unsigned char[]> mRaw;
        T* mData = nullptr;
        unsigned mCapacity = 0;
    };

    inline void put(Block* blocks, unsigned index, const float* lo, const float* hi)
    {
        Block& block = blocks[index / 4];
        const unsigned lane = index % 4;
        for (int i = 0; i < 3; ++i)
        {
            if (!lane)   // unused lanes meet nothing
            {
                block.lo[i] = splat(1e30f);
                block.hi[i] = splat(-1e30f);
            }
            one(block.lo[i], lane) = lo[i];
            one(block.hi[i], lane) = hi[i];
        }
    }

    // Four triangles: at[corner][axis], relative to the set's origin. at[0][0] is NoTriangle for a shape without
    // triangles.
    struct Faces
    {
        Lanes at[3][3];
    };

    // The part of a set that one step of the boat can reach.
    struct Near
    {
        unsigned count = 0;
        Buffer<Block> blocks;
        Buffer<std::uint16_t> index;
        void add(unsigned triangle, const float* lo, const float* hi)
        {
            blocks.require(count / 4 + 1, (count + 3) / 4);
            index.require(count + 1, count);
            put(blocks.data(), count, lo, hi);
            index.data()[count++] = static_cast<std::uint16_t>(triangle);
        }
    };

    class Set
    {
    public:
        // An empty set for segments inside `area`.
        void start(const Area& area)
        {
            if (mFaces.capacity() * 4 > KeptTriangles && mCount * 2 < KeptTriangles)
            {
                mBlocks.release();
                mFaces.release();
                mGroups.release();
            }
            mArea = area;
            mBox = area.upright();
            mCount = 0;
            mFull = false;
            ++mSerial;
            for (int i = 0; i < 3; ++i)
                mOrigin[i] = (mBox.lo[i] + mBox.hi[i]) * 0.5;
        }
        bool full() const { return mFull; }   // too many triangles: every segment is a candidate
        unsigned count() const { return mCount; }
        unsigned serial() const { return mSerial; }
        const Box& box() const { return mBox; }     // upright, around the area
        // For the broadphase: around everything that a triangle of up to 5000 units could add at its edges.
        Box reach() const
        {
            Box box = mBox;
            box.widen(Margin, Margin, Margin);
            return box;
        }
        const Area& area() const { return mArea; }
        bool apart(const Box& other) const { return mBox.apart(other) || mArea.apart(other); }
        const double* origin() const { return mOrigin; }
        const Block* blocks() const { return mBlocks.data(); }
        // One box around each sixteen triangles: Bullet hands out neighbours one after the other.
        const Block* groups() const { return mGroups.data(); }
        const Faces* faces() const { return mFaces.data(); }
        void bounds(unsigned index, float* lo, float* hi) const
        {
            const Block& block = mBlocks.data()[index / 4];
            for (int i = 0; i < 3; ++i)
            {
                lo[i] = one(block.lo[i], index % 4);
                hi[i] = one(block.hi[i], index % 4);
            }
        }

        void triangle(const double (*points)[3])
        {
            Box bounds;
            bounds.start();
            for (int i = 0; i < 3; ++i)
                bounds.grow(points[i]);
            add(points, bounds);
        }
        // A shape without triangles: any segment that meets its box is a candidate.
        void solid(const Box& bounds) { add(nullptr, bounds); }

        // False: the segment meets none of the triangles (of `near`, if given), whatever Bullet's order and
        // rounding. a, b: the floats that castRay would get.
        bool meets(const float* a, const float* b, const Near* near = nullptr) const
        {
            if (mFull)
                return true;
            double p[3], q[3];
            Lanes from[3], to[3];
            for (int i = 0; i < 3; ++i)
            {
                p[i] = static_cast<double>(a[i]) - mOrigin[i];
                q[i] = static_cast<double>(b[i]) - mOrigin[i];
                const float x = static_cast<float>(p[i]), y = static_cast<float>(q[i]);
                from[i] = splat(x < y ? x : y);
                to[i] = splat(x < y ? y : x);
            }
            if (near)
                return among(near->blocks.data(), 0, (near->count + 3) / 4, near->index.data(), from, to, p, q);
            const unsigned blocks = (mCount + 3) / 4, bands = (mCount + 63) / 64;
            for (unsigned band = 0; band < bands; ++band)
            {
                const Bits miss = mGroups.data()[band].misses(from, to);
                if (allSet(miss))
                    continue;
                int lanes[4] __attribute__((aligned(16)));
                std::memcpy(lanes, &miss, sizeof(lanes));
                for (unsigned lane = 0; lane < 4; ++lane)
                {
                    const unsigned first = (band * 4 + lane) * 4;
                    if (!lanes[lane] && among(mBlocks.data(), first, first + 4 < blocks ? first + 4 : blocks, nullptr, from, to, p, q))
                        return true;
                }
            }
            return false;
        }

        unsigned bytes() const
        {
            return (mBlocks.capacity() + mGroups.capacity()) * sizeof(Block) + mFaces.capacity() * sizeof(Faces);
        }

    private:
        // The blocks [first, last), numbered by `index` if there is one.
        bool among(const Block* block, unsigned first, unsigned last, const std::uint16_t* index, const Lanes* from,
            const Lanes* to, const double* p, const double* q) const
        {
            for (unsigned at = first; at < last; ++at)
            {
                const Bits miss = block[at].misses(from, to);
                if (allSet(miss))
                    continue;
                int lanes[4] __attribute__((aligned(16)));
                std::memcpy(lanes, &miss, sizeof(lanes));
                for (unsigned lane = 0; lane < 4; ++lane)
                    if (!lanes[lane] && crosses(index ? index[at * 4 + lane] : at * 4 + lane, p, q))
                        return true;
            }
            return false;
        }

        void add(const double (*points)[3], const Box& bounds)
        {
            if (mFull)
                return;
            float lo[3], hi[3];
            double extent = 0;
            for (int i = 0; i < 3; ++i)
                extent = most(extent, bounds.hi[i] - bounds.lo[i]);
            const double slack = Slack + EdgeSlack * extent;
            for (int i = 0; i < 3; ++i)
            {
                const double down = bounds.lo[i] - slack, up = bounds.hi[i] + slack;
                if (up < mBox.lo[i] || down > mBox.hi[i])
                    return;
                lo[i] = static_cast<float>(down - mOrigin[i]);
                hi[i] = static_cast<float>(up - mOrigin[i]);
            }
            // The same in the area's own axes; the height is done.
            double low[2] = { 1e30, 1e30 }, high[2] = { -1e30, -1e30 };
            for (int k = 0; k < (points ? 3 : 4); ++k)
            {
                const double x = points ? points[k][0] : (k & 1 ? bounds.hi : bounds.lo)[0];
                const double y = points ? points[k][1] : (k & 2 ? bounds.hi : bounds.lo)[1];
                const double own[2] = { mArea.c * x - mArea.s * y, mArea.s * x + mArea.c * y };
                for (int i = 0; i < 2; ++i)
                {
                    low[i] = least(low[i], own[i]);
                    high[i] = most(high[i], own[i]);
                }
            }
            for (int i = 0; i < 2; ++i)
                if (high[i] + slack * 1.5 < mArea.box.lo[i] || low[i] - slack * 1.5 > mArea.box.hi[i])
                    return;
            if (mCount == MostTriangles)
            {
                mFull = true;
                return;
            }
            const unsigned block = mCount / 4, lane = mCount % 4, group = mCount / 16;
            mBlocks.require(block + 1, (mCount + 3) / 4);
            mFaces.require(block + 1, (mCount + 3) / 4);
            mGroups.require(group / 4 + 1, (group + 3) / 4);
            if (mCount % 16 == 0)
                put(mGroups.data(), group, lo, hi);
            else
                for (int i = 0; i < 3; ++i)
                {
                    Loose &down = one(mGroups.data()[group / 4].lo[i], group % 4), &up = one(mGroups.data()[group / 4].hi[i], group % 4);
                    down = lo[i] < down ? lo[i] : down;
                    up = hi[i] > up ? hi[i] : up;
                }
            put(mBlocks.data(), mCount++, lo, hi);
            Faces& faces = mFaces.data()[block];
            if (!lane)
                std::memset(static_cast<void*>(&faces), 0, sizeof(faces));
            if (points)
                for (int k = 0; k < 3; ++k)
                    for (int i = 0; i < 3; ++i)
                        one(faces.at[k][i], lane) = static_cast<float>(points[k][i] - mOrigin[i]);
            else
                one(faces.at[0][0], lane) = NoTriangle;
        }

        static double dot(const double* a, const double* b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
        static void cross(double* out, const double* a, const double* b)
        {
            out[0] = a[1] * b[2] - a[2] * b[1];
            out[1] = a[2] * b[0] - a[0] * b[2];
            out[2] = a[0] * b[1] - a[1] * b[0];
        }

        // Could Bullet count a crossing of this triangle by p-q?
        bool crosses(unsigned triangle, const double* p, const double* q) const
        {
            const Faces& faces = mFaces.data()[triangle / 4];
            if (!(one(faces.at[0][0], triangle % 4) < NoTriangle))
                return true;
            double at[3][3], edge[3][3], normal[3];
            for (int k = 0; k < 3; ++k)
                for (int i = 0; i < 3; ++i)
                    at[k][i] = one(faces.at[k][i], triangle % 4);
            for (int k = 0; k < 3; ++k)
                for (int i = 0; i < 3; ++i)
                    edge[k][i] = at[(k + 1) % 3][i] - at[k][i];
            cross(normal, edge[0], edge[1]);
            const double length = std::sqrt(dot(normal, normal));
            if (!(length > 1e-9))
                return true;   // no plane to speak of: let Bullet decide
            const double offset = dot(normal, at[0]);
            const double before = (dot(normal, p) - offset) / length, after = (dot(normal, q) - offset) / length;
            if ((before > Slack && after > Slack) || (before < -Slack && after < -Slack))
                return false;
            // The part of the segment within the slack of the plane is all that can count.
            double first = 0, last = 1;
            const double change = after - before;
            if (change > 1e-6 || change < -1e-6)
            {
                const double in = (-Slack - before) / change, out = (Slack - before) / change;
                first = most(0.0, least(in, out));
                last = least(1.0, most(in, out));
            }
            for (int k = 0; k < 3; ++k)
            {
                // Distance beyond this edge, in the triangle's plane: positive outside.
                double outward[3];
                cross(outward, edge[k], normal);
                const double size = std::sqrt(dot(outward, outward));
                if (!(size > 1e-12))
                    return true;
                const double base = dot(outward, at[k]);
                const double a = (dot(outward, p) - base) / size, b = (dot(outward, q) - base) / size;
                // The third corner is the triangle's height below this edge; Bullet's tolerance scales with it.
                const double height = (base - dot(outward, at[(k + 2) % 3])) / size;
                const double limit = Slack + EdgeSlack * (height < 0 ? -height : height);
                if (a + (b - a) * first > limit && a + (b - a) * last > limit)
                    return false;
            }
            return true;
        }

        Box mBox {};
        Area mArea;
        double mOrigin[3] {};
        unsigned mCount = 0, mSerial = 0;
        bool mFull = false;
        Buffer<Block> mBlocks, mGroups;
        Buffer<Faces> mFaces;
    };

    struct Point
    {
        double x, y, z;
    };
    // c, s: cosine and sine of the yaw, as Lua computed them.
    struct Pose
    {
        double x, y, z, c, s;
        bool operator==(const Pose& o) const { return x == o.x && y == o.y && z == o.z && c == o.c && s == o.s; }
    };

    // The C library's own functions, as Lua calls them, never a combined one.
    inline __attribute__((noinline)) double cosine(double angle) { return std::cos(angle); }
    inline __attribute__((noinline)) double sine(double angle) { return std::sin(angle); }
    // A straight move in equal parts: the poses that physics.interpolate gives the solver.
    struct Way
    {
        double x, y, z, yaw, toX, toY, toZ, toYaw;
        int parts;
        Pose at(int part) const
        {
            if (part >= parts)
                return { toX, toY, toZ, cosine(toYaw), sine(toYaw) };
            if (part <= 0)
                return { x, y, z, cosine(yaw), sine(yaw) };
            const double t = static_cast<double>(part) / static_cast<double>(parts), turn = yaw + (toYaw - yaw) * t;
            return { x + (toX - x) * t, y + (toY - y) * t, toZ, cosine(turn), sine(turn) };
        }
    };

    // Boxes of segments, sorted along the hull. Sixteen neighbours share one box in `mGroups`.
    class Rows
    {
    public:
        struct Item
        {
            float lo[3], hi[3];
            unsigned segment;
        };
        void build(std::vector<Item>& items)
        {
            std::stable_sort(items.begin(), items.end(),
                [](const Item& a, const Item& b) { return a.lo[1] + a.hi[1] < b.lo[1] + b.hi[1]; });
            mBlockCount = static_cast<unsigned>(items.size() + 3) / 4;
            mGroupBlocks = (mBlockCount + 15) / 16;
            mBlocks.require(mBlockCount + 1, 0);
            mGroups.require(mGroupBlocks + 1, 0);
            mSegment.clear();
            for (unsigned at = 0; at < items.size(); at += 16)
            {
                float lo[3] = { 1e30f, 1e30f, 1e30f }, hi[3] = { -1e30f, -1e30f, -1e30f };
                for (unsigned n = at; n < at + 16 && n < items.size(); ++n)
                {
                    put(mBlocks.data(), n, items[n].lo, items[n].hi);
                    mSegment.push_back(static_cast<std::uint16_t>(items[n].segment));
                    for (int i = 0; i < 3; ++i)
                    {
                        lo[i] = items[n].lo[i] < lo[i] ? items[n].lo[i] : lo[i];
                        hi[i] = items[n].hi[i] > hi[i] ? items[n].hi[i] : hi[i];
                    }
                }
                put(mGroups.data(), at / 16, lo, hi);
            }
        }
        // Sets the bit of every segment whose box meets this one. False: there is none.
        bool mark(const float* low, const float* high, std::uint32_t* mask) const
        {
            Lanes from[3], to[3];
            for (int i = 0; i < 3; ++i)
            {
                from[i] = splat(low[i]);
                to[i] = splat(high[i]);
            }
            bool any = false;
            for (unsigned at = 0; at < mGroupBlocks; ++at)
            {
                const Bits miss = mGroups.data()[at].misses(from, to);
                if (allSet(miss))
                    continue;
                int groups[4] __attribute__((aligned(16)));
                std::memcpy(groups, &miss, sizeof(groups));
                for (unsigned group = 0; group < 4; ++group)
                {
                    if (groups[group])
                        continue;
                    const unsigned first = (at * 4 + group) * 4, last = first + 4 < mBlockCount ? first + 4 : mBlockCount;
                    for (unsigned block = first; block < last; ++block)
                    {
                        const Bits out = mBlocks.data()[block].misses(from, to);
                        if (allSet(out))
                            continue;
                        int lanes[4] __attribute__((aligned(16)));
                        std::memcpy(lanes, &out, sizeof(lanes));
                        for (unsigned lane = 0; lane < 4; ++lane)
                            if (!lanes[lane])   // never an unused lane: those meet nothing
                            {
                                const unsigned segment = mSegment[block * 4 + lane];
                                mask[segment / 32] |= 1u << (segment % 32);
                                any = true;
                            }
                    }
                }
            }
            return any;
        }

    private:
        unsigned mBlockCount = 0, mGroupBlocks = 0;
        Buffer<Block> mBlocks, mGroups;
        std::vector<std::uint16_t> mSegment;
    };

    // One boat model: its perimeter points, each swept from the first pose to the second, then pairs of points
    // that span the hull at the second pose. Segments are numbered from 0 in that order, the solver's own.
    class Hull
    {
    public:
        struct Answer
        {
            int tested;   // segments up to the hit that are not single points
            int hit;      // the segment, or -1
        };

        Hull(std::vector<Point>&& points, int perimeter)
            : mPoints(std::move(points))
            , mPerimeter(perimeter)
            , mSegments(perimeter + (static_cast<int>(mPoints.size()) - perimeter) / 2)
        {
            mBounds.start();
            const int pairs = mSegments - mPerimeter;
            std::vector<Rows::Item> fixed, spans;
            fixed.reserve(static_cast<std::size_t>(mPerimeter));
            spans.reserve(static_cast<std::size_t>(pairs));
            mMask.assign(static_cast<std::size_t>(mSegments / 32 + 1), 0);
            mLong.assign(static_cast<std::size_t>(pairs + 1), 0);
            for (int i = 0; i < mSegments; ++i)
            {
                const Point &p = start(i), &q = end(i);
                Box box;
                box.start();
                box.grow(&p.x);
                box.grow(&q.x);
                mBounds.join(box);
                Rows::Item item;
                for (int k = 0; k < 3; ++k)
                {
                    item.lo[k] = static_cast<float>(box.lo[k]);
                    item.hi[k] = static_cast<float>(box.hi[k]);
                }
                item.segment = static_cast<unsigned>(i);
                if (i < mPerimeter)
                    fixed.push_back(item);
                else
                {
                    spans.push_back(item);
                    mLong[i - mPerimeter + 1] = static_cast<std::int16_t>(mLong[i - mPerimeter] + !brief(p, q));
                }
                mRadius = most(mRadius, most(p.x * p.x + p.y * p.y, q.x * q.x + q.y * q.y));
            }
            mRadius = std::sqrt(mRadius) + 0.01;
            mFixed.build(fixed);
            mPairs.build(spans);
        }
        Hull(const Hull&) = delete;
        Hull& operator=(const Hull&) = delete;

        int perimeter() const { return mPerimeter; }
        int segments() const { return mSegments; }

        // A box around the segments [first, last), upright or in the axes of an Area.
        Box reach(const Pose& a, const Pose& b, int first, double ac = 1, double as = 0) const
        {
            Box box;
            box.start();
            const double cx = (mBounds.lo[0] + mBounds.hi[0]) * 0.5, cy = (mBounds.lo[1] + mBounds.hi[1]) * 0.5;
            const double wide = (mBounds.hi[0] - mBounds.lo[0]) * 0.5, tall = (mBounds.hi[1] - mBounds.lo[1]) * 0.5;
            for (const Pose* pose : { &b, &a })
            {
                const double x = pose->x + pose->c * cx + pose->s * cy, y = pose->y - pose->s * cx + pose->c * cy;
                const double right = ac * x - as * y, ahead = as * x + ac * y;
                const double c = std::fabs(ac * pose->c + as * pose->s), s = std::fabs(as * pose->c - ac * pose->s);
                const double dx = c * wide + s * tall, dy = s * wide + c * tall;
                const double lo[3] = { right - dx, ahead - dy, pose->z + mBounds.lo[2] },
                             hi[3] = { right + dx, ahead + dy, pose->z + mBounds.hi[2] };
                box.grow(lo);
                box.grow(hi);
                if (first >= mPerimeter)
                    break;
            }
            box.widen(Slack, Slack, Slack);
            return box;
        }

        // Tests [first, last) in order. cast(from, to): Bullet's answer. Without a set every segment is cast.
        // doubt(from, to), if `check`: a segment that the set excludes and Bullet hits.
        template <class Cast, class Doubt>
        Answer run(const Set* set, const Pose& a, const Pose& b, int first, int last, Cast&& cast, bool check, Doubt&& doubt)
        {
            if (set && set->full())
                set = nullptr;
            if (set)
                prepare(*set, a, b, first < mPerimeter);
            for (int i = first; i < last; ++i)
            {
                bool may = true;
                if (set)
                {
                    if (!check)
                    {
                        i = next(i, last);
                        if (i >= last)
                            break;
                    }
                    else
                        may = (mMask[static_cast<unsigned>(i) / 32] >> (static_cast<unsigned>(i) % 32)) & 1;
                }
                const Point p = project(i < mPerimeter ? a : b, start(i)), q = project(b, end(i));
                if (brief(p, q))
                    continue;
                const float from[3] = { static_cast<float>(p.x), static_cast<float>(p.y), static_cast<float>(p.z) },
                            to[3] = { static_cast<float>(q.x), static_cast<float>(q.y), static_cast<float>(q.z) };
                may = may && (!set || set->meets(from, to, &mNear));
                if (!may && !check)
                    continue;
                if (!cast(from, to))
                    continue;
                if (!may)
                    doubt(from, to);
                return { counted(first, i + 1, a, b), i };
            }
            return { counted(first, last, a, b), -1 };
        }

        // A whole way, from segment `first` of part `part` on; every later part starts at segment `begin`.
        // step(from, to, first): the answer for one part. The part of a hit, or 0.
        template <class Step>
        static int follow(const Way& way, int part, int first, int begin, Step&& step)
        {
            Pose from = way.at(part - 1);
            for (; part <= way.parts; ++part)
            {
                const Pose to = way.at(part);
                if (step(from, to, first))
                    return part;
                from = to;
                first = begin;
            }
            return 0;
        }

    private:
        const Point& start(int i) const { return mPoints[i < mPerimeter ? i : 2 * i - mPerimeter]; }
        const Point& end(int i) const { return mPoints[i < mPerimeter ? i : 2 * i - mPerimeter + 1]; }
        static Point project(const Pose& p, const Point& q)
        {
            return { p.x + p.c * q.x + p.s * q.y, p.y - p.s * q.x + p.c * q.y, p.z + q.z };
        }
        static bool brief(const Point& p, const Point& q)
        {
            const double dx = p.x - q.x, dy = p.y - q.y, dz = p.z - q.z;
            return dx * dx + dy * dy + dz * dz < 0.000001;
        }

        // The solver paces the collector by the segments it asked for. Pairs keep their length in every pose.
        int counted(int first, int last, const Pose& a, const Pose& b) const
        {
            int count = 0;
            if (last > mPerimeter)
                count = mLong[last - mPerimeter] - mLong[first > mPerimeter ? first - mPerimeter : 0];
            const int end = last < mPerimeter ? last : mPerimeter;
            if (first >= end)
                return count;
            const double dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z, dc = a.c - b.c, ds = a.s - b.s;
            const double moved = std::sqrt(dx * dx + dy * dy + dz * dz), turned = std::sqrt(dc * dc + ds * ds) * mRadius;
            if (moved - turned > 0.002)
                return count + end - first;
            if (moved + turned < 0.0005)
                return count;
            for (int i = first; i < end; ++i)
                count += !brief(project(a, mPoints[i]), project(b, mPoints[i]));
            return count;
        }

        int next(int i, int last) const
        {
            while (i < last)
            {
                const std::uint32_t bits = mMask[static_cast<unsigned>(i) / 32] >> (static_cast<unsigned>(i) % 32);
                if (bits)
                {
                    i += __builtin_ctz(bits);
                    return i < last ? i : last;
                }
                i = (i / 32 + 1) * 32;
            }
            return last;
        }

        // Marks the segments whose boxes meet a triangle's box, in the hull's own axes at the second pose. Those
        // boxes never change, and there they are as slim as the hull is. The marks serve every call for one step.
        void prepare(const Set& set, const Pose& a, const Pose& b, bool moving)
        {
            if (mSerial == set.serial() && mTo == b && (!moving || (mMoving && mFrom == a)))
                return;
            mSerial = set.serial();
            mFrom = a;
            mTo = b;
            mMoving = moving;
            for (std::uint32_t& word : mMask)
                word = 0;
            mNear.count = 0;
            // Where a perimeter point starts, seen from where it ends: `back` for all of them, and up to `turn` either way
            // by the turn of the hull. With a hull that moves ahead no box grows sideways.
            const double ax = a.x - b.x, ay = a.y - b.y;
            const double back[3] = { b.c * ax - b.s * ay, b.s * ax + b.c * ay, a.z - b.z };
            const double bend = std::fabs(a.s * b.c - a.c * b.s), lose = std::fabs(1 - (a.c * b.c + a.s * b.s));
            const double farX = most(-mBounds.lo[0], mBounds.hi[0]), farY = most(-mBounds.lo[1], mBounds.hi[1]);
            const double turn[3] = { lose * farX + bend * farY, bend * farX + lose * farY, 0 };
            const double dx = set.origin()[0] - b.x, dy = set.origin()[1] - b.y, dz = set.origin()[2] - b.z;
            Grow grow {};
            if (moving)
                for (int i = 0; i < 3; ++i)
                {
                    grow.down[i] = static_cast<float>(most(0.0, back[i]) + turn[i] + 1e-3);
                    grow.up[i] = static_cast<float>(most(0.0, -back[i]) + turn[i] + 1e-3);
                }
            const Box region = reach(a, b, moving ? 0 : mPerimeter);
            Lanes from[3], to[3], low[3], high[3];
            for (int i = 0; i < 3; ++i)
            {
                from[i] = splat(region.lo[i] - set.origin()[i]);
                to[i] = splat(region.hi[i] - set.origin()[i]);
                low[i] = splat(mBounds.lo[i] - grow.up[i] - Slack);
                high[i] = splat(mBounds.hi[i] + grow.down[i] + Slack);
            }
            const Lanes c = splat(b.c), s = splat(b.s), right = splat(b.c * dx - b.s * dy), ahead = splat(b.s * dx + b.c * dy),
                        up = splat(dz);
            const unsigned blocks = (set.count() + 3) / 4, bands = (set.count() + 63) / 64;
            const Lanes half = splat(0.5f), across = splat(std::fabs(b.c)), along = splat(std::fabs(b.s));
            for (unsigned band = 0; band < bands; ++band)
            {
                // Sixteen triangles at once, first upright, then in the hull's axes.
                const Block& outer = set.groups()[band];
                Bits away = outer.misses(from, to);
                if (allSet(away))
                    continue;
                const Lanes x = (outer.lo[0] + outer.hi[0]) * half, y = (outer.lo[1] + outer.hi[1]) * half,
                            wide = (outer.hi[0] - outer.lo[0]) * half, tall = (outer.hi[1] - outer.lo[1]) * half;
                const Lanes atX = c * x - s * y + right, atY = s * x + c * y + ahead, sideX = across * wide + along * tall,
                            sideY = along * wide + across * tall;
                away |= (atX + sideX < low[0]) | (atX - sideX > high[0]) | (atY + sideY < low[1]) | (atY - sideY > high[1])
                    | (outer.hi[2] + up < low[2]) | (outer.lo[2] + up > high[2]);
                if (allSet(away))
                    continue;
                int groups[4] __attribute__((aligned(16)));
                std::memcpy(groups, &away, sizeof(groups));
                for (unsigned group = 0; group < 4; ++group)
                    if (!groups[group])   // never an unused lane
                    {
                        const unsigned first = (band * 4 + group) * 4;
                        step(set, first, first + 4 < blocks ? first + 4 : blocks, b, dx, dy, dz, moving, grow,
                            { from, to, low, high, c, s, right, ahead, up });
                    }
            }
        }
        // A triangle's box, made larger instead of the boxes of all the points that move: a point that starts to the
        // right of where it ends meets triangles whose box lies up to so far to its right.
        struct Grow
        {
            float down[3], up[3];
        };
        struct Turn
        {
            const Lanes *from, *to, *low, *high;
            const Lanes &c, &s, &right, &ahead, &up;
        };
        // The triangles of the blocks [first, last), one by one.
        void step(const Set& set, unsigned firstBlock, unsigned lastBlock, const Pose& b, double dx, double dy, double dz, bool moving,
            const Grow& grow, const Turn& turn)
        {
            const Lanes c = turn.c, s = turn.s, right = turn.right, ahead = turn.ahead, up = turn.up, none = splat(NoTriangle);
            const Lanes *from = turn.from, *to = turn.to, *low = turn.low, *high = turn.high;
            // The slack of the set's own boxes, more for the turn (1.5) and for single precision.
            const Lanes fixed = splat(Slack * 1.5), share = splat(EdgeSlack * 1.5);
            for (unsigned at = firstBlock; at < lastBlock; ++at)
            {
                const Bits miss = set.blocks()[at].misses(from, to);
                if (allSet(miss))
                    continue;
                const Faces& faces = set.faces()[at];
                Lanes lo[3], hi[3];
                for (int k = 0; k < 3; ++k)
                {
                    const Lanes x = faces.at[k][0], y = faces.at[k][1];
                    const Lanes point[3] = { c * x - s * y + right, s * x + c * y + ahead, faces.at[k][2] + up };
                    for (int i = 0; i < 3; ++i)
                    {
                        lo[i] = k ? smaller(lo[i], point[i]) : point[i];
                        hi[i] = k ? larger(hi[i], point[i]) : point[i];
                    }
                }
                const Lanes slack = fixed + share * larger(larger(hi[0] - lo[0], hi[1] - lo[1]), hi[2] - lo[2]);
                Bits apart = faces.at[0][0] < none;   // no triangle: decided below
                Bits beyond = { 0, 0, 0, 0 };
                for (int i = 0; i < 3; ++i)
                {
                    lo[i] = lo[i] - slack;
                    hi[i] = hi[i] + slack;
                    beyond |= (hi[i] < low[i]) | (lo[i] > high[i]);
                }
                apart = (apart & beyond) | miss;
                if (allSet(apart))
                    continue;
                int lanes[4] __attribute__((aligned(16)));
                std::memcpy(lanes, &apart, sizeof(lanes));
                for (unsigned lane = 0; lane < 4; ++lane)
                {
                    if (lanes[lane])
                        continue;
                    const unsigned index = at * 4 + lane;
                    float under[3], over[3];
                    if (one(faces.at[0][0], lane) < NoTriangle)
                        for (int i = 0; i < 3; ++i)
                        {
                            under[i] = one(lo[i], lane);
                            over[i] = one(hi[i], lane);
                        }
                    else
                        turned(set, index, b, dx, dy, dz, under, over);
                    bool any = mPairs.mark(under, over, mMask.data());
                    if (moving)
                    {
                        for (int i = 0; i < 3; ++i)
                        {
                            under[i] -= grow.down[i];
                            over[i] += grow.up[i];
                        }
                        any |= mFixed.mark(under, over, mMask.data());
                    }
                    if (any)
                    {
                        float down[3], top[3];
                        set.bounds(index, down, top);
                        mNear.add(index, down, top);
                    }
                }
            }
        }
        // The box of a shape without triangles in the hull's axes.
        static void turned(const Set& set, unsigned index, const Pose& b, double dx, double dy, double dz, float* under, float* over)
        {
            float lo[3], hi[3];
            set.bounds(index, lo, hi);
            Box box;
            box.start();
            for (int k = 0; k < 8; ++k)
            {
                const double x = (k & 1 ? hi : lo)[0] + dx, y = (k & 2 ? hi : lo)[1] + dy, z = (k & 4 ? hi : lo)[2] + dz;
                const double point[3] = { b.c * x - b.s * y, b.s * x + b.c * y, z };
                box.grow(point);
            }
            for (int i = 0; i < 3; ++i)
            {
                under[i] = static_cast<float>(box.lo[i] - Slack);
                over[i] = static_cast<float>(box.hi[i] + Slack);
            }
        }

        std::vector<Point> mPoints;
        const int mPerimeter, mSegments;
        Box mBounds;
        double mRadius = 0;
        Rows mFixed, mPairs;
        std::vector<std::int16_t> mLong;   // pairs before this one that are not single points
        // Of the last step tested:
        Near mNear;
        std::vector<std::uint32_t> mMask;
        Pose mFrom {}, mTo {};
        unsigned mSerial = 0;
        bool mMoving = false;
    };

    // Bullet names these members protected.
    struct Terrain : btHeightfieldTerrainShape
    {
        static int width(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_heightStickWidth); }
        static int length(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_heightStickLength); }
        static int up(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_upAxis); }
        static bool flip(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_flipQuadEdges); }
        static bool diamond(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_useDiamondSubdivision); }
        static const btVector3& origin(const btHeightfieldTerrainShape& s) { return s.*(&Terrain::m_localOrigin); }
    };

    inline Box boundsOf(const btCollisionShape& shape, const btTransform& transform)
    {
        btVector3 lo, hi;
        shape.getAabb(transform, lo, hi);
        return Box { { lo.x(), lo.y(), lo.z() }, { hi.x(), hi.y(), hi.z() } };
    }

    // The set's box in a shape's own coordinates.
    inline void localBox(const Set& set, const btTransform& transform, btVector3& lo, btVector3& hi)
    {
        const Area& area = set.area();
        const Box& box = area.box;
        const btVector3 down(box.lo[0], box.lo[1], box.lo[2]), up(box.hi[0], box.hi[1], box.hi[2]);
        const btVector3 half = (up - down) * btScalar(0.5) + btVector3(1, 1, 1);
        const btVector3 middle = (down + up) * btScalar(0.5);
        const btVector3 centre = transform.invXform(btVector3(
            area.c * middle.x() + area.s * middle.y(), area.c * middle.y() - area.s * middle.x(), middle.z()));
        // The area's axes in the shape's own.
        const btMatrix3x3 back = transform.getBasis().transpose();
        const btVector3 right = (back * btVector3(area.c, -area.s, 0)).absolute(),
                        ahead = (back * btVector3(area.s, area.c, 0)).absolute(), top = (back * btVector3(0, 0, 1)).absolute();
        const btVector3 reach = right * half.x() + ahead * half.y() + top * half.z();
        lo = centre - reach;
        hi = centre + reach;
    }

    struct Gather final : btTriangleCallback
    {
        Set& set;
        const btTransform& transform;
        Gather(Set& s, const btTransform& t)
            : set(s)
            , transform(t)
        {
        }
        void processTriangle(btVector3* triangle, int, int) override
        {
            double points[3][3];
            for (int k = 0; k < 3; ++k)
            {
                const btVector3 p = transform * triangle[k];
                points[k][0] = p.x();
                points[k][1] = p.y();
                points[k][2] = p.z();
            }
            set.triangle(points);
        }
    };

    // The triangles that Bullet's ray test would visit. Its box walk (processAllTriangles) splits the squares of
    // a "diamond" terrain along the other diagonal than its ray walk (ProcessTrianglesAction), so the ray walk's
    // own rule is repeated here.
    inline void addTerrain(Set& set, const btHeightfieldTerrainShape& shape, const btTransform& transform)
    {
        const btVector3& scale = shape.getLocalScaling();
        if (Terrain::up(shape) != 2 || !(scale.x() > 0) || !(scale.y() > 0))
            return set.solid(boundsOf(shape, transform));
        btVector3 lo, hi;
        localBox(set, transform, lo, hi);
        const btVector3& origin = Terrain::origin(shape);
        const int width = Terrain::width(shape) - 1, length = Terrain::length(shape) - 1;
        const auto cell = [](double value, int limit) {
            return static_cast<int>(std::floor(most(-1.0, least(value, static_cast<double>(limit)))));
        };
        const int left = cell(lo.x() / scale.x() + origin.x() - 1, width), low = cell(lo.y() / scale.y() + origin.y() - 1, length);
        const int right = cell(hi.x() / scale.x() + origin.x() + 1, width), high = cell(hi.y() / scale.y() + origin.y() + 1, length);
        Gather gather(set, transform);
        for (int y = low < 0 ? 0 : low; y <= high && y < length; ++y)
            for (int x = left < 0 ? 0 : left; x <= right && x < width; ++x)
            {
                btVector3 corner[4];   // (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)
                double down = 1e30, up = -1e30;
                for (int k = 0; k < 4; ++k)
                {
                    shape.getVertex(x + (k & 1), y + (k >> 1), corner[k]);
                    down = least(down, corner[k].z());
                    up = most(up, corner[k].z());
                }
                if (up < lo.z() - 1 || down > hi.z() + 1)
                    continue;
                const bool flip = Terrain::flip(shape) || (Terrain::diamond(shape) && ((x + y) & 1));
                btVector3 first[3] = { corner[0], corner[flip ? 1 : 2], corner[flip ? 3 : 1] };
                btVector3 second[3] = { corner[flip ? 0 : 1], corner[flip ? 3 : 2], corner[flip ? 2 : 3] };
                gather.processTriangle(first, 0, 0);
                gather.processTriangle(second, 0, 0);
            }
    }

    inline void addShape(Set& set, const btCollisionShape& shape, const btTransform& transform)
    {
        if (shape.isCompound())
        {
            const auto& compound = static_cast<const btCompoundShape&>(shape);
            for (int i = 0; i < compound.getNumChildShapes(); ++i)
            {
                const btCollisionShape& child = *compound.getChildShape(i);
                const btTransform childTransform = transform * compound.getChildTransform(i);
                if (!set.apart(eased(boundsOf(child, childTransform))))
                    addShape(set, child, childTransform);
            }
            return;
        }
        switch (shape.getShapeType())
        {
            case TRIANGLE_MESH_SHAPE_PROXYTYPE:
            case SCALED_TRIANGLE_MESH_SHAPE_PROXYTYPE:
            {
                btVector3 lo, hi;
                localBox(set, transform, lo, hi);
                Gather gather(set, transform);
                static_cast<const btConcaveShape&>(shape).processAllTriangles(&gather, lo, hi);
                break;
            }
            case TERRAIN_SHAPE_PROXYTYPE:
                addTerrain(set, static_cast<const btHeightfieldTerrainShape&>(shape), transform);
                break;
            default:
                set.solid(boundsOf(shape, transform));
        }
    }

    // Everything the engine's ray would consider: RayResultCallback::needsCollision, less the ignored boat.
    struct Collect final : btBroadphaseAabbCallback
    {
        using Passes = bool (*)(const btCollisionObject*);
        Set& set;
        const btCollisionObject* ignored;
        const int mask, group;
        const Passes passes;   // true: an object that never stops a segment (or null: every object does)
        unsigned objects = 0;
        Collect(Set& s, const btCollisionObject* boat, int m, int g, Passes p = nullptr)
            : set(s)
            , ignored(boat)
            , mask(m)
            , group(g)
            , passes(p)
        {
        }
        bool process(const btBroadphaseProxy* proxy) override
        {
            if (!(proxy->m_collisionFilterGroup & mask) || !(group & proxy->m_collisionFilterMask))
                return true;
            const auto* object = static_cast<const btCollisionObject*>(proxy->m_clientObject);
            if (object == ignored || (passes && passes(object)))
                return true;
            const Box around { { proxy->m_aabbMin.x(), proxy->m_aabbMin.y(), proxy->m_aabbMin.z() },
                { proxy->m_aabbMax.x(), proxy->m_aabbMax.y(), proxy->m_aabbMax.z() } };
            if (set.area().apart(eased(around)))
                return true;
            ++objects;
            addShape(set, *object->getCollisionShape(), object->getWorldTransform());
            return true;
        }
    };

    // The set of one move of one boat. A token names the move; an old token never finds a set.
    class Scope
    {
    public:
        // dx, dy: how far the boat means to go, so that one set serves every step of the way.
        unsigned open(double dx, double dy)
        {
            mReady = mCrowded = false;
            const auto sane = [](double value) { return value > -2000 && value < 2000 ? value : 0; };
            mAhead[0] = sane(dx);
            mAhead[1] = sane(dy);
            mTurn = 0.06;
            if (!++mToken)
                ++mToken;
            return mToken;
        }
        // How far the boat means to turn on the way, if somebody knows: the ends of a long hull swing out sideways.
        void turning(double angle)
        {
            if (!mReady)
                mTurn = angle > -0.5 && angle < 0.5 ? std::fabs(angle) : 0.5;
        }
        // needs(c, s): the box around the segments in the axes of an Area with that cosine and sine. c, s: the boat's own.
        // fill(set): the broadphase query for set.reach().
        template <class Needs, class Fill>
        const Set* over(unsigned token, std::uint64_t key, double c, double s, Needs&& needs, Fill&& fill)
        {
            if (!token || token != mToken)
                return nullptr;
            Area area { c, s, {} };
            const bool more = mReady && mKey == key;
            if (more)
            {
                area = mSet.area();
                Box needed = needs(area.c, area.s);
                needed.widen(Margin, Margin, Margin);
                if (area.box.holds(needed))
                    return &mSet;
                area.box.join(needed);
            }
            mReady = false;   // should the query throw
            if (!mCrowded)
            {
                // Room for the solver's next tries: a boat that is stopped slides on or backs off by no more than it
                // meant to move.
                const double room = CLAUDE_HULL_ROOM * least(16.0, 4 + std::sqrt(mAhead[0] * mAhead[0] + mAhead[1] * mAhead[1]));
                if (!more)
                {
                    area.box = needs(c, s);
                    const double wide = area.box.hi[0] - area.box.lo[0], tall = area.box.hi[1] - area.box.lo[1];
                    const double turn = CLAUDE_HULL_ROOM * mTurn * 0.5, dx = CLAUDE_HULL_ROOM * mAhead[0], dy = CLAUDE_HULL_ROOM * mAhead[1];
                    area.box.widen(tall * turn + Margin, wide * turn + Margin, Margin);
                    const double by[2] = { c * dx - s * dy, s * dx + c * dy };
                    for (int i = 0; i < 2; ++i)
                    {
                        area.box.lo[i] += least(0.0, by[i]);
                        area.box.hi[i] += most(0.0, by[i]);
                    }
                }
                area.box.widen(room, room, CLAUDE_HULL_ROOM * 4);
                mSet.start(area);
                fill(mSet);
                mCrowded = mSet.full();
            }
            if (mCrowded)   // from here on, only what one step needs
            {
                area = Area { c, s, needs(c, s) };
                area.box.widen(Margin, Margin, Margin);
                mSet.start(area);
                fill(mSet);
            }
            mReady = true;
            mKey = key;
            return &mSet;
        }
        // The set, if it covers this segment already.
        const Set* covering(unsigned token, std::uint64_t key, const float* a, const float* b) const
        {
            if (!token || token != mToken || !mReady || mKey != key)
                return nullptr;
            const Area& area = mSet.area();
            for (const float* point : { a, b })
            {
                const double x = point[0], y = point[1];
                const double own[3] = { area.c * x - area.s * y, area.s * x + area.c * y, point[2] };
                for (int i = 0; i < 3; ++i)
                    if (!(own[i] >= area.box.lo[i] + Margin && own[i] <= area.box.hi[i] - Margin))
                        return nullptr;
            }
            return &mSet;
        }
        const Set& set() const { return mSet; }

    private:
        Set mSet;
        unsigned mToken = 0;
        std::uint64_t mKey = 0;
        double mAhead[2] {}, mTurn = 0;
        bool mReady = false, mCrowded = false;
    };
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
