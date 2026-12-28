#include <platform/ps3/physics/CollisionPoolPolicy.hpp>

#include <BulletCollision/BroadphaseCollision/btDbvtBroadphase.h>
#include <BulletCollision/CollisionDispatch/btCollisionDispatcher.h>
#include <BulletCollision/CollisionDispatch/btCollisionWorld.h>
#include <BulletCollision/CollisionShapes/btBoxShape.h>
#include <BulletCollision/CollisionShapes/btCompoundShape.h>
#include <BulletCollision/CollisionShapes/btSphereShape.h>
#include <LinearMath/btAlignedAllocator.h>
#include <LinearMath/btPoolAllocator.h>

#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <new>
#include <tuple>
#include <vector>

namespace
{
    std::size_t liveBytes = 0;
    struct Allocation { void* raw; std::size_t size; };

    void* allocate(std::size_t size, int requestedAlignment)
    {
        const std::size_t alignment = std::max<std::size_t>(requestedAlignment, alignof(Allocation));
        assert(alignment != 0 && (alignment & (alignment - 1)) == 0);
        void* raw = std::malloc(size + alignment - 1 + sizeof(Allocation));
        assert(raw != nullptr);
        const auto start = reinterpret_cast<std::uintptr_t>(raw) + sizeof(Allocation);
        const auto address = (start + alignment - 1) & ~(alignment - 1);
        new (reinterpret_cast<void*>(address - sizeof(Allocation))) Allocation { raw, size };
        liveBytes += size;
        return reinterpret_cast<void*>(address);
    }

    void release(void* pointer)
    {
        if (pointer == nullptr) return;
        const auto* allocation = reinterpret_cast<Allocation*>(pointer) - 1;
        assert(liveBytes >= allocation->size);
        liveBytes -= allocation->size;
        std::free(allocation->raw);
    }

    struct Contact
    {
        int a, b;
        std::array<btScalar, 10> values;
        bool operator==(const Contact&) const = default;
        bool operator<(const Contact& other) const
        {
            return std::tie(a, b, values) < std::tie(other.a, other.b, other.values);
        }
    };
    struct Result
    {
        std::vector<Contact> contacts;
        std::vector<Contact> recontacts;
        std::vector<std::array<btScalar, 5>> queries;
        std::size_t poolBytes = 0;
        int manifolds = 0;
        int overflowManifolds = 0;
    };

    Result run(bool smaller)
    {
        constexpr int PairCount = 1024;
        const auto info = smaller ? OpenMWPS3::Physics::collisionPoolConfiguration()
                                  : btDefaultCollisionConstructionInfo {};
        assert(info.m_persistentManifoldPool == nullptr && info.m_collisionAlgorithmPool == nullptr);
        assert(info.m_customCollisionAlgorithmMaxElementSize == 0 && info.m_useEpaPenetrationAlgorithm);
        btDefaultCollisionConfiguration configuration(info);
        btCollisionDispatcher dispatcher(&configuration);
        auto* manifolds = configuration.getPersistentManifoldPool();
        auto* algorithms = configuration.getCollisionAlgorithmPool();
        const int expected = smaller ? 512 : 4096;
        assert(manifolds->getMaxCount() == expected && algorithms->getMaxCount() == expected);
        assert((dispatcher.getDispatcherFlags() & btCollisionDispatcher::CD_DISABLE_CONTACTPOOL_DYNAMIC_ALLOCATION) == 0);
        Result result;
        result.poolBytes = std::size_t(expected) * (manifolds->getElementSize() + algorithms->getElementSize());

        // Exercise the dispatcher's actual algorithm overflow/free paths.
        const std::size_t beforeOverflow = liveBytes;
        std::vector<void*> allocated;
        for (int i = 0; i < expected + 17; ++i)
        {
            void* p = dispatcher.allocateCollisionAlgorithm(algorithms->getElementSize());
            assert(p != nullptr && algorithms->validPtr(p) == (i < expected));
            allocated.push_back(p);
        }
        assert(algorithms->getFreeCount() == 0);
        assert(liveBytes == beforeOverflow + 17 * std::size_t(algorithms->getElementSize()));
        for (auto it = allocated.rbegin(); it != allocated.rend(); ++it) dispatcher.freeCollisionAlgorithm(*it);
        assert(liveBytes == beforeOverflow && algorithms->getFreeCount() == expected);

        btDbvtBroadphase broadphase;
        btCollisionWorld world(&dispatcher, &broadphase, &configuration);
        world.setForceUpdateAllAabbs(false);
        btBoxShape box(btVector3(.5, .5, .5));
        btSphereShape sphere(.5);
        btBoxShape child(btVector3(.25, .5, .5));
        btCompoundShape compound;
        for (const btScalar x : { btScalar(-.25), btScalar(.25) })
        {
            btTransform t; t.setIdentity(); t.setOrigin(btVector3(x, 0, 0));
            compound.addChildShape(t, &child);
        }
        std::vector<std::unique_ptr<btCollisionObject>> objects;
        objects.reserve(2 * PairCount);
        for (int i = 0; i < 2 * PairCount; ++i)
        {
            auto object = std::make_unique<btCollisionObject>();
            btCollisionShape* shape = &box;
            if ((i / 2) % 4 == 1 || ((i / 2) % 4 == 2 && (i & 1))) shape = &sphere;
            if ((i / 2) % 4 == 3 && !(i & 1)) shape = &compound;
            object->setCollisionShape(shape);
            object->setCollisionFlags(0);
            object->setUserIndex(i);
            btTransform t; t.setIdentity(); t.setOrigin(btVector3((i / 2) * 4 + (i & 1) * .75, 0, 0));
            object->setWorldTransform(t);
            world.addCollisionObject(object.get());
            objects.push_back(std::move(object));
        }
        auto collect = [&] {
            std::vector<Contact> values;
            for (int i = 0; i < dispatcher.getNumManifolds(); ++i)
            {
                const auto* m = dispatcher.getManifoldByIndexInternal(i);
                const int a = m->getBody0()->getUserIndex(), b = m->getBody1()->getUserIndex();
                assert(a / 2 == b / 2 && a != b);
                for (int c = 0; c < m->getNumContacts(); ++c)
                {
                    const auto& p = m->getContactPoint(c);
                    const auto pa = a < b ? p.getPositionWorldOnA() : p.getPositionWorldOnB();
                    const auto pb = a < b ? p.getPositionWorldOnB() : p.getPositionWorldOnA();
                    const auto normal = a < b ? p.m_normalWorldOnB : -p.m_normalWorldOnB;
                    values.push_back({ std::min(a, b), std::max(a, b), { p.getDistance(), pa.x(), pa.y(), pa.z(),
                        pb.x(), pb.y(), pb.z(), normal.x(), normal.y(), normal.z() } });
                }
            }
            std::sort(values.begin(), values.end());
            return values;
        };
        world.performDiscreteCollisionDetection();
        result.manifolds = dispatcher.getNumManifolds();
        assert(result.manifolds >= PairCount);
        result.contacts = collect();
        for (int i = 0; i < result.manifolds; ++i)
            result.overflowManifolds += !manifolds->validPtr(dispatcher.getManifoldByIndexInternal(i));
        if (smaller) assert(result.overflowManifolds > 0 && manifolds->getFreeCount() == 0 && algorithms->getFreeCount() == 0);
        else assert(result.overflowManifolds == 0);
        for (int pair = 0; pair < PairCount; pair += 31)
        {
            const btVector3 from(pair * 4, 0, -2), to(pair * 4, 0, 2);
            btCollisionWorld::ClosestRayResultCallback ray(from, to);
            world.rayTest(from, to, ray);
            assert(ray.hasHit());
            result.queries.push_back({ btScalar(ray.m_collisionObject->getUserIndex()), ray.m_closestHitFraction,
                ray.m_hitNormalWorld.x(), ray.m_hitNormalWorld.y(), ray.m_hitNormalWorld.z() });
            btSphereShape cast(.1);
            btTransform a, b; a.setIdentity(); b.setIdentity(); a.setOrigin(from); b.setOrigin(to);
            btCollisionWorld::ClosestConvexResultCallback sweep(from, to);
            world.convexSweepTest(&cast, a, b, sweep);
            assert(sweep.hasHit());
            result.queries.push_back({ btScalar(sweep.m_hitCollisionObject->getUserIndex()), sweep.m_closestHitFraction,
                sweep.m_hitNormalWorld.x(), sweep.m_hitNormalWorld.y(), sweep.m_hitNormalWorld.z() });
        }
        for (int phase = 0; phase < 2; ++phase)
        {
            for (int i = 1; i < 2 * PairCount; i += 2)
            {
                auto t = objects[i]->getWorldTransform(); t.getOrigin().setZ(phase == 0 ? 4 : 0);
                objects[i]->setWorldTransform(t); world.updateSingleAabb(objects[i].get());
            }
            world.performDiscreteCollisionDetection();
            if (phase == 0)
            {
                const auto separated = collect();
                std::printf("WP1346_HOST_SEPARATED entries=%d manifolds=%d contacts=%zu\n",
                    expected, dispatcher.getNumManifolds(), separated.size());
                // The broadphase may retain empty manifolds until deferred
                // pair cleanup. Separation must remove the actual contacts.
                assert(separated.empty());
            }
            else
            {
                result.recontacts = collect();
                assert(!result.recontacts.empty());
            }
        }
        for (auto& object : objects) world.removeCollisionObject(object.get());
        assert(dispatcher.getNumManifolds() == 0);
        assert(manifolds->getFreeCount() == expected && algorithms->getFreeCount() == expected);
        std::printf("WP1346_HOST_POOLS entries=%d manifold_element=%d algorithm_element=%d bytes=%zu manifolds=%d overflow=%d contacts=%zu queries=%zu\n",
            expected, manifolds->getElementSize(), algorithms->getElementSize(), result.poolBytes, result.manifolds,
            result.overflowManifolds, result.contacts.size(), result.queries.size());
        return result;
    }
}

int main()
{
    static_assert(sizeof(btScalar) == 8);
    btAlignedAllocSetCustomAligned(allocate, release);
    const auto baseline = run(false);
    assert(liveBytes == 0);
    const auto candidate = run(true);
    assert(liveBytes == 0);
    assert(baseline.contacts == candidate.contacts && baseline.recontacts == candidate.recontacts
        && baseline.queries == candidate.queries);
    assert(baseline.manifolds == candidate.manifolds && baseline.poolBytes == candidate.poolBytes * 8);
    std::printf("WP1346_COLLISION_POOLS_HOST_PASS saved_bytes=%zu contacts=%zu queries=%zu overflow=1 release=1 recontact=1 leaks=0\n",
        baseline.poolBytes - candidate.poolBytes, candidate.contacts.size(), candidate.queries.size());
}
