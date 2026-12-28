#pragma once
// Random collision worlds for the host tests, made of the same Bullet shapes as the game's (WSL g++).
#include "HullScope.hpp"
#include <BulletCollision/BroadphaseCollision/btDbvtBroadphase.h>
#include <BulletCollision/CollisionDispatch/btCollisionDispatcher.h>
#include <BulletCollision/CollisionDispatch/btCollisionWorld.h>
#include <BulletCollision/CollisionDispatch/btDefaultCollisionConfiguration.h>
#include <BulletCollision/CollisionShapes/btBoxShape.h>
#include <BulletCollision/CollisionShapes/btBvhTriangleMeshShape.h>
#include <BulletCollision/CollisionShapes/btScaledBvhTriangleMeshShape.h>
#include <BulletCollision/CollisionShapes/btSphereShape.h>
#include <BulletCollision/CollisionShapes/btTriangleMesh.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

// The engine's callback (mwphysics/closestnotmerayresultcallback.cpp) for PhysicsSystem::castRay's defaults.
struct Closest final : btCollisionWorld::ClosestRayResultCallback
{
    const btCollisionObject* ignored;
    std::vector<const btCollisionObject*> more;
    Closest(const btVector3& a, const btVector3& b, const btCollisionObject* boat)
        : ClosestRayResultCallback(a, b)
        , ignored(boat)
    {
        m_collisionFilterGroup = 0xff;
        m_collisionFilterMask = 1 | 2 | 8;
    }
    btScalar addSingleResult(btCollisionWorld::LocalRayResult& r, bool world) override
    {
        if (r.m_collisionObject == ignored || std::find(more.begin(), more.end(), r.m_collisionObject) != more.end())
            return 1.f;
        return ClosestRayResultCallback::addSingleResult(r, world);
    }
};

struct Random
{
    std::mt19937 rng;
    explicit Random(unsigned seed)
        : rng(seed)
    {
    }
    double real(double a, double b) { return std::uniform_real_distribution<double>(a, b)(rng); }
    int whole(int a, int b) { return std::uniform_int_distribution<int>(a, b)(rng); }
    btScalar single(double a, double b) { return btScalar(float(real(a, b))); }
};

struct Scene
{
    double far[3];
    btDefaultCollisionConfiguration config;
    btCollisionDispatcher dispatcher { &config };
    btDbvtBroadphase broad;
    btCollisionWorld world { &dispatcher, &broad, &config };
    std::vector<std::unique_ptr<btTriangleMesh>> meshes;
    std::vector<std::unique_ptr<btCollisionShape>> shapes;
    std::vector<std::unique_ptr<btCollisionObject>> objects;
    std::vector<float> heights;
    std::vector<btVector3> corners;   // in the world, for grazing segments
    const btCollisionObject* boat = nullptr;
    long scaled = 0, terrain = 0;

    btBvhTriangleMeshShape* mesh(Random& r)
    {
        auto data = std::make_unique<btTriangleMesh>(true, false);
        const auto box = [&](const btVector3& c, const btVector3& h) {
            btVector3 v[8];
            for (int i = 0; i < 8; ++i)
                v[i] = c + btVector3(i & 1 ? h.x() : -h.x(), i & 2 ? h.y() : -h.y(), i & 4 ? h.z() : -h.z());
            static const int f[12][3] = { { 0, 1, 3 }, { 0, 3, 2 }, { 4, 7, 5 }, { 4, 6, 7 }, { 0, 5, 1 }, { 0, 4, 5 },
                { 2, 3, 7 }, { 2, 7, 6 }, { 0, 2, 6 }, { 0, 6, 4 }, { 1, 5, 7 }, { 1, 7, 3 } };
            for (const auto& t : f)
                data->addTriangle(v[t[0]], v[t[1]], v[t[2]]);
        };
        const int parts = r.whole(1, 14);
        for (int i = 0; i < parts; ++i)
            if (r.whole(0, 3))
            {
                const btVector3 c(r.single(-250, 250), r.single(-250, 250), r.single(-60, 60));
                box(c, btVector3(r.single(1, 120), r.single(1, 20), r.single(1, 90)));
            }
            else
            {
                btVector3 v[3];
                const double size = r.whole(0, 6) ? 300 : 6000;   // now and then a face far larger than a boat
                for (auto& p : v)
                    p = btVector3(r.single(-size, size), r.single(-size, size), r.single(-80, 80));
                if (!r.whole(0, 5))
                    v[2] = v[0] + (v[1] - v[0]) * btScalar(0.4) + btVector3(btScalar(1e-3), 0, 0);   // a sliver
                data->addTriangle(v[0], v[1], v[2]);
            }
        auto shape = std::make_unique<btBvhTriangleMeshShape>(data.get(), true, true);
        meshes.push_back(std::move(data));
        auto* result = shape.get();
        shapes.push_back(std::move(shape));
        return result;
    }
    void place(btCollisionShape* shape, const btTransform& t, int group)
    {
        auto object = std::make_unique<btCollisionObject>();
        object->setCollisionShape(shape);
        object->setWorldTransform(t);
        world.addCollisionObject(object.get(), group, 4 | 16);
        objects.push_back(std::move(object));
    }

    explicit Scene(Random& r)
    {
        far[0] = r.real(-150000, 150000);
        far[1] = r.real(-150000, 150000);
        far[2] = r.real(-50, 200);
        world.setForceUpdateAllAabbs(false);
        const int solids = r.whole(0, 9);
        for (int i = 0; i < solids; ++i)
        {
            // The engine builds these from float positions and a quaternion of float angles.
            btQuaternion q(btVector3(0, 0, 1), r.single(-3.2, 3.2));
            if (r.whole(0, 2) == 0)
                q *= btQuaternion(btVector3(btScalar(r.real(-1, 1)), btScalar(r.real(-1, 1)), btScalar(.2)).normalized(), r.single(-.6, .6));
            const btTransform t(q, btVector3(btScalar(float(far[0] + r.real(-500, 500))), btScalar(float(far[1] + r.real(-500, 500))),
                btScalar(float(far[2] + r.real(-60, 60)))));
            btCollisionShape* shape = nullptr;
            const int kind = r.whole(0, 9);
            if (kind < 4)
            {
                // As BulletNifLoader makes them: a compound of meshes with child transforms.
                auto compound = std::make_unique<btCompoundShape>(true);
                const int n = r.whole(1, 5);
                for (int k = 0; k < n; ++k)
                {
                    btTransform child(btQuaternion(btVector3(0, 0, 1), btScalar(r.real(-3, 3))),
                        btVector3(btScalar(r.real(-200, 200)), btScalar(r.real(-200, 200)), btScalar(r.real(-40, 40))));
                    btCollisionShape* part = mesh(r);
                    if (r.whole(0, 1))
                    {
                        const btScalar s(r.real(.3, 2.5));
                        shapes.push_back(std::make_unique<btScaledBvhTriangleMeshShape>(static_cast<btBvhTriangleMeshShape*>(part), btVector3(s, s, s)));
                        part = shapes.back().get();
                        ++scaled;
                    }
                    compound->addChildShape(child, part);
                }
                shapes.push_back(std::move(compound));
                shape = shapes.back().get();
            }
            else if (kind < 6)
                shape = mesh(r);
            else if (kind < 8)
            {
                auto* part = mesh(r);
                shapes.push_back(std::make_unique<btScaledBvhTriangleMeshShape>(part,
                    btVector3(btScalar(r.real(.4, 2)), btScalar(r.whole(0, 5) ? r.real(.4, 2) : -r.real(.4, 2)), btScalar(r.real(.4, 2)))));
                shape = shapes.back().get();
                ++scaled;
            }
            else if (kind == 8)
            {
                shapes.push_back(std::make_unique<btBoxShape>(btVector3(btScalar(r.real(2, 90)), btScalar(r.real(2, 90)), btScalar(r.real(2, 60)))));
                shape = shapes.back().get();
            }
            else
            {
                shapes.push_back(std::make_unique<btSphereShape>(btScalar(r.real(4, 80))));
                shape = shapes.back().get();
            }
            place(shape, t, r.whole(0, 3) ? 1 : r.whole(0, 1) ? 2 : 4);
        }
        if (r.whole(0, 3))
        {
            // One cell of land as mwphysics/heightfield.cpp makes it: 65 x 65, 128 units, diamond, accelerated.
            heights.resize(65 * 65);
            const double level = far[2] + r.real(-90, 10), slope = r.real(-.4, .4), turn = r.real(0, 6.3), rough = r.real(0, 40);
            float low = 1e9f, high = -1e9f;
            for (int y = 0; y < 65; ++y)
                for (int x = 0; x < 65; ++x)
                {
                    const float h = float(level + slope * 128 * ((x - 32) * std::cos(turn) + (y - 32) * std::sin(turn)) + r.real(-rough, rough));
                    heights[y * 65 + x] = h;
                    low = std::min(low, h);
                    high = std::max(high, h);
                }
            auto land = std::make_unique<btHeightfieldTerrainShape>(65, 65, heights.data(), btScalar(low), btScalar(high), 2, false);
            land->setUseDiamondSubdivision(true);
            land->setLocalScaling(btVector3(128, 128, 1));
            land->buildAccelerator();
            const btVector3 at(btScalar(std::floor(far[0] / 128) * 128 + 64 * r.whole(-20, 20)),
                btScalar(std::floor(far[1] / 128) * 128 + 64 * r.whole(-20, 20)), btScalar(low + (high - low) * .5));
            place(land.get(), btTransform(btQuaternion::getIdentity(), at), 8);
            shapes.push_back(std::move(land));
            ++terrain;
        }
        if (!objects.empty() && r.whole(0, 2))
            boat = objects[r.whole(0, int(objects.size()) - 1)].get();
        struct Corners final : btTriangleCallback
        {
            std::vector<btVector3>& out;
            btTransform t;
            explicit Corners(std::vector<btVector3>& o)
                : out(o)
            {
            }
            void processTriangle(btVector3* v, int, int) override
            {
                for (int k = 0; k < 3 && out.size() < 6000; ++k)
                    out.push_back(t * v[k]);
            }
        } corner(corners);
        for (auto& object : objects)
            if (object->getCollisionShape()->isConcave())
            {
                corner.t = object->getWorldTransform();
                const btVector3 at = corner.t.invXform(btVector3(btScalar(far[0]), btScalar(far[1]), btScalar(far[2])));
                static_cast<btConcaveShape*>(object->getCollisionShape())
                    ->processAllTriangles(&corner, at - btVector3(700, 700, 300), at + btVector3(700, 700, 300));
            }
    }
    ~Scene()
    {
        for (auto& object : objects)
            world.removeCollisionObject(object.get());
    }
    // Things fixed to the boat: a segment that hits one is cast again without it (cargo-ray.lua).
    static bool attached(const btCollisionObject* object) { return object->getUserIndex() == 77; }
    void attach(Random& r)
    {
        for (auto& object : objects)
            if (object.get() != boat && !r.whole(0, 3))
                object->setUserIndex(77);
    }
    bool castPast(const float* a, const float* b)
    {
        std::vector<const btCollisionObject*> list;
        while (true)
        {
            Closest closest(btVector3(a[0], a[1], a[2]), btVector3(b[0], b[1], b[2]), boat);
            closest.more = list;
            if (!cast(a, b, closest))
                return false;
            if (!attached(closest.m_collisionObject))
                return true;
            list.push_back(closest.m_collisionObject);
        }
    }
    void fill(ClaudeHull::Set& set, bool past = false)
    {
        const ClaudeHull::Box box = set.reach();
        ClaudeHull::Collect collect(set, boat, 1 | 2 | 8, 0xff, past ? attached : nullptr);
        broad.aabbTest(btVector3(btScalar(box.lo[0]), btScalar(box.lo[1]), btScalar(box.lo[2])),
            btVector3(btScalar(box.hi[0]), btScalar(box.hi[1]), btScalar(box.hi[2])), collect);
    }
    // PhysicsSystem::castRay: nothing for a point.
    bool cast(const float* a, const float* b, Closest& closest)
    {
        if (a[0] == b[0] && a[1] == b[1] && a[2] == b[2])
            return false;
        world.rayTest(closest.m_rayFromWorld, closest.m_rayToWorld, closest);
        return closest.hasHit();
    }
};
