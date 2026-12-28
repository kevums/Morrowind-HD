#include "BulletContract.hpp"

#include <BulletCollision/BroadphaseCollision/btDbvtBroadphase.h>
#include <BulletCollision/CollisionDispatch/btCollisionDispatcher.h>
#include <BulletCollision/CollisionDispatch/btCollisionObject.h>
#include <BulletCollision/CollisionDispatch/btCollisionWorld.h>
#include <BulletCollision/CollisionDispatch/btDefaultCollisionConfiguration.h>
#include <BulletCollision/CollisionShapes/btBvhTriangleMeshShape.h>
#include <BulletCollision/CollisionShapes/btBoxShape.h>
#include <BulletCollision/CollisionShapes/btCapsuleShape.h>
#include <BulletCollision/CollisionShapes/btSphereShape.h>
#include <BulletCollision/CollisionShapes/btTriangleMesh.h>
#include <LinearMath/btScalar.h>
#include <LinearMath/btTransform.h>

#include <array>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <memory>
#include <thread>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr std::uint32_t sThreadCount = 4;
    constexpr std::uint32_t sIterationsPerThread = 64;

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    void hashI64(std::uint64_t& hash, std::int64_t value)
    {
        const auto bits = static_cast<std::uint64_t>(value);
        for (unsigned int byte = 0; byte < 8; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(bits >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    std::int64_t quantize(btScalar value)
    {
        const double scaled = static_cast<double>(value) * 1000000.0;
        return static_cast<std::int64_t>(
            scaled >= 0.0 ? scaled + 0.5 : scaled - 0.5);
    }

    btTransform translated(btScalar x, btScalar y, btScalar z)
    {
        btTransform result;
        result.setIdentity();
        result.setOrigin(btVector3(x, y, z));
        return result;
    }

    struct ContactCounter final : btCollisionWorld::ContactResultCallback
    {
        std::uint32_t count = 0;
        btScalar minimumDistance = BT_LARGE_FLOAT;

        btScalar addSingleResult(btManifoldPoint& point,
            const btCollisionObjectWrapper*, int, int,
            const btCollisionObjectWrapper*, int, int) override
        {
            ++count;
            if (point.getDistance() < minimumDistance)
                minimumDistance = point.getDistance();
            return btScalar(0);
        }
    };

    struct Scene
    {
        btDefaultCollisionConfiguration configuration;
        btCollisionDispatcher dispatcher{ &configuration };
        btDbvtBroadphase broadphase;
        btCollisionWorld world{ &dispatcher, &broadphase, &configuration };
        btTriangleMesh terrainMesh{ true, false };
        std::unique_ptr<btBvhTriangleMeshShape> terrainShape;
        btBoxShape boxShape{ btVector3(1, 1, 1) };
        btCapsuleShapeZ capsuleShape{ btScalar(0.5), btScalar(1.0) };
        btCollisionObject terrain;
        btCollisionObject box;
        btCollisionObject capsule;

        Scene()
        {
            terrainMesh.addTriangle(btVector3(-20, -20, 0),
                btVector3(20, -20, 0), btVector3(20, 20, 0), true);
            terrainMesh.addTriangle(btVector3(-20, -20, 0),
                btVector3(20, 20, 0), btVector3(-20, 20, 0), true);
            terrainShape
                = std::make_unique<btBvhTriangleMeshShape>(
                    &terrainMesh, true, true);

            terrain.setCollisionShape(terrainShape.get());
            terrain.setWorldTransform(btTransform::getIdentity());
            box.setCollisionShape(&boxShape);
            box.setWorldTransform(translated(0, 0, 1));
            capsule.setCollisionShape(&capsuleShape);
            capsule.setWorldTransform(translated(3, 0, 1));

            world.addCollisionObject(&terrain);
            world.addCollisionObject(&box);
            world.addCollisionObject(&capsule);
            world.performDiscreteCollisionDetection();
        }

        ~Scene()
        {
            world.removeCollisionObject(&capsule);
            world.removeCollisionObject(&box);
            world.removeCollisionObject(&terrain);
        }
    };

    struct QueryResult
    {
        std::uint32_t passed = 0;
        std::uint32_t rayPassed = 0;
        std::uint32_t contactPassed = 0;
        std::uint32_t sweepPassed = 0;
        std::uint32_t aabbPassed = 0;
        std::int64_t boxRayFractionQ6 = 0;
        std::int64_t capsuleRayFractionQ6 = 0;
        std::int64_t floorRayFractionQ6 = 0;
        std::int64_t contactDistanceQ6 = 0;
        std::int64_t sweepFractionQ6 = 0;
        std::uint64_t hash = sFnvOffset;
    };

    QueryResult runQueries(Scene& scene)
    {
        QueryResult result;

        btCollisionWorld::ClosestRayResultCallback boxRay(
            btVector3(0, 0, 5), btVector3(0, 0, -5));
        scene.world.rayTest(boxRay.m_rayFromWorld, boxRay.m_rayToWorld, boxRay);
        result.boxRayFractionQ6 = quantize(boxRay.m_closestHitFraction);

        btCollisionWorld::ClosestRayResultCallback capsuleRay(
            btVector3(3, 0, 5), btVector3(3, 0, -5));
        scene.world.rayTest(capsuleRay.m_rayFromWorld,
            capsuleRay.m_rayToWorld, capsuleRay);
        result.capsuleRayFractionQ6 = quantize(capsuleRay.m_closestHitFraction);

        btCollisionWorld::ClosestRayResultCallback floorRay(
            btVector3(10, 0, 5), btVector3(10, 0, -5));
        scene.world.rayTest(floorRay.m_rayFromWorld,
            floorRay.m_rayToWorld, floorRay);
        result.floorRayFractionQ6 = quantize(floorRay.m_closestHitFraction);

        result.rayPassed = boxRay.hasHit()
                && boxRay.m_collisionObject == &scene.box
                && result.boxRayFractionQ6 == 300000
                && capsuleRay.hasHit()
                && capsuleRay.m_collisionObject == &scene.capsule
                && result.capsuleRayFractionQ6 == 300000
                && floorRay.hasHit()
                && floorRay.m_collisionObject == &scene.terrain
                && result.floorRayFractionQ6 == 500000
            ? 1U
            : 0U;

        btSphereShape contactShape(btScalar(0.75));
        btCollisionObject contactProbe;
        contactProbe.setCollisionShape(&contactShape);
        contactProbe.setWorldTransform(translated(0, 0, btScalar(2.25)));
        ContactCounter contact;
        scene.world.contactTest(&contactProbe, contact);
        result.contactDistanceQ6 = quantize(contact.minimumDistance);
        result.contactPassed = contact.count != 0
                && result.contactDistanceQ6 == -500000
            ? 1U
            : 0U;

        btSphereShape sweepShape(btScalar(0.5));
        const btTransform sweepFrom = translated(-4, 0, 1);
        const btTransform sweepTo = translated(4, 0, 1);
        btCollisionWorld::ClosestConvexResultCallback sweep(
            sweepFrom.getOrigin(), sweepTo.getOrigin());
        scene.world.convexSweepTest(&sweepShape, sweepFrom, sweepTo, sweep);
        result.sweepFractionQ6 = quantize(sweep.m_closestHitFraction);
        result.sweepPassed = sweep.hasHit()
                && sweep.m_hitCollisionObject == &scene.box
                && result.sweepFractionQ6 == 312500
            ? 1U
            : 0U;

        btVector3 aabbMin;
        btVector3 aabbMax;
        scene.boxShape.getAabb(scene.box.getWorldTransform(), aabbMin, aabbMax);
        result.aabbPassed = quantize(aabbMin.x()) == -1000000
                && quantize(aabbMin.y()) == -1000000
                && quantize(aabbMin.z()) == 0
                && quantize(aabbMax.x()) == 1000000
                && quantize(aabbMax.y()) == 1000000
                && quantize(aabbMax.z()) == 2000000
            ? 1U
            : 0U;

        result.passed = result.rayPassed != 0 && result.contactPassed != 0
                && result.sweepPassed != 0 && result.aabbPassed != 0
            ? 1U
            : 0U;
        hashU32(result.hash, result.passed);
        hashU32(result.hash, result.rayPassed);
        hashU32(result.hash, result.contactPassed);
        hashU32(result.hash, result.sweepPassed);
        hashU32(result.hash, result.aabbPassed);
        hashI64(result.hash, result.boxRayFractionQ6);
        hashI64(result.hash, result.capsuleRayFractionQ6);
        hashI64(result.hash, result.floorRayFractionQ6);
        hashI64(result.hash, result.contactDistanceQ6);
        hashI64(result.hash, result.sweepFractionQ6);
        return result;
    }

    struct WorkerResult
    {
        std::uint32_t passed = 0;
        std::uint32_t iterations = 0;
        std::uint32_t apiErrors = 0;
        std::uint64_t hash = sFnvOffset;
    };

    void worker(WorkerResult* result)
    {
        try
        {
            Scene scene;
            for (std::uint32_t iteration = 0;
                 iteration < sIterationsPerThread; ++iteration)
            {
                const QueryResult query = runQueries(scene);
                if (query.passed == 0)
                {
                    ++result->apiErrors;
                    break;
                }
                hashI64(result->hash, static_cast<std::int64_t>(query.hash));
                ++result->iterations;
            }
            result->passed = result->iterations == sIterationsPerThread
                    && result->apiErrors == 0
                ? 1U
                : 0U;
        }
        catch (const std::exception&)
        {
            ++result->apiErrors;
        }
        catch (...)
        {
            ++result->apiErrors;
        }
    }

    void writeResult(const OpenMWPS3BulletContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp415_bullet.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "bullet_result passed=%u version=%u double=%u threadsafe=%u "
            "shapes=%u ray=%u contact=%u sweep=%u aabb=%u concurrent=%u "
            "created=%u joined=%u iterations=%u api_errors=%u hash=%016llx\n",
            result.passed, result.versionPassed, result.doublePrecisionPassed,
            result.threadSafePassed, result.shapesPassed, result.rayPassed,
            result.contactPassed, result.sweepPassed, result.aabbPassed,
            result.concurrencyPassed, result.threadsCreated,
            result.threadsJoined, result.concurrentIterations,
            result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fprintf(file,
            "bullet_values box_ray_q6=%lld capsule_ray_q6=%lld "
            "floor_ray_q6=%lld contact_distance_q6=%lld sweep_q6=%lld\n",
            static_cast<long long>(result.boxRayFractionQ6),
            static_cast<long long>(result.capsuleRayFractionQ6),
            static_cast<long long>(result.floorRayFractionQ6),
            static_cast<long long>(result.contactDistanceQ6),
            static_cast<long long>(result.sweepFractionQ6));
        std::fprintf(file, "OPENMW_PS3_WP415_BULLET_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3BulletContractResult openmwPs3RunBulletContract()
{
    OpenMWPS3BulletContractResult result;
    result.versionPassed = btGetVersion() == 317 ? 1U : 0U;
    result.doublePrecisionPassed
        = sizeof(btScalar) == sizeof(double) ? 1U : 0U;
#if BT_THREADSAFE
    result.threadSafePassed = 1U;
#endif
    result.shapesPassed = sizeof(btScalar) == 8
            && btCapsuleShapeZ(btScalar(0.5), btScalar(1.0)).getUpAxis() == 2
        ? 1U
        : 0U;

    Scene scene;
    const QueryResult query = runQueries(scene);
    result.rayPassed = query.rayPassed;
    result.contactPassed = query.contactPassed;
    result.sweepPassed = query.sweepPassed;
    result.aabbPassed = query.aabbPassed;
    result.boxRayFractionQ6 = query.boxRayFractionQ6;
    result.capsuleRayFractionQ6 = query.capsuleRayFractionQ6;
    result.floorRayFractionQ6 = query.floorRayFractionQ6;
    result.contactDistanceQ6 = query.contactDistanceQ6;
    result.sweepFractionQ6 = query.sweepFractionQ6;

    std::array<WorkerResult, sThreadCount> workerResults;
    std::array<std::thread, sThreadCount> threads;
    for (std::uint32_t index = 0; index < sThreadCount; ++index)
    {
        try
        {
            threads[index] = std::thread(worker, &workerResults[index]);
            ++result.threadsCreated;
        }
        catch (const std::exception&)
        {
            ++result.apiErrors;
            break;
        }
    }
    for (std::uint32_t index = 0; index < result.threadsCreated; ++index)
    {
        if (threads[index].joinable())
        {
            threads[index].join();
            ++result.threadsJoined;
        }
    }

    std::uint64_t workerHash = workerResults[0].hash;
    result.concurrencyPassed = result.threadsCreated == sThreadCount
            && result.threadsJoined == sThreadCount
        ? 1U
        : 0U;
    for (const WorkerResult& workerResult : workerResults)
    {
        result.concurrentIterations += workerResult.iterations;
        result.apiErrors += workerResult.apiErrors;
        result.concurrencyPassed = result.concurrencyPassed != 0
                && workerResult.passed != 0
                && workerResult.hash == workerHash
            ? 1U
            : 0U;
    }

    result.passed = result.versionPassed != 0
            && result.doublePrecisionPassed != 0
            && result.threadSafePassed != 0 && result.shapesPassed != 0
            && query.passed != 0 && result.concurrencyPassed != 0
            && result.concurrentIterations
                == sThreadCount * sIterationsPerThread
            && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.doublePrecisionPassed);
    hashU32(result.semanticHash, result.threadSafePassed);
    hashU32(result.semanticHash, result.shapesPassed);
    hashU32(result.semanticHash, result.rayPassed);
    hashU32(result.semanticHash, result.contactPassed);
    hashU32(result.semanticHash, result.sweepPassed);
    hashU32(result.semanticHash, result.aabbPassed);
    hashU32(result.semanticHash, result.concurrencyPassed);
    hashU32(result.semanticHash, result.threadsCreated);
    hashU32(result.semanticHash, result.threadsJoined);
    hashU32(result.semanticHash, result.concurrentIterations);
    hashU32(result.semanticHash, result.apiErrors);
    hashI64(result.semanticHash, result.boxRayFractionQ6);
    hashI64(result.semanticHash, result.capsuleRayFractionQ6);
    hashI64(result.semanticHash, result.floorRayFractionQ6);
    hashI64(result.semanticHash, result.contactDistanceQ6);
    hashI64(result.semanticHash, result.sweepFractionQ6);
    hashI64(result.semanticHash, static_cast<std::int64_t>(workerHash));
    return result;
}

int main()
{
    const OpenMWPS3BulletContractResult result = openmwPs3RunBulletContract();
    std::printf("OPENMW_PS3_WP415_BULLET schema=1\n");
    std::printf(
        "bullet_result passed=%u version=%u double=%u threadsafe=%u "
        "shapes=%u ray=%u contact=%u sweep=%u aabb=%u concurrent=%u "
        "created=%u joined=%u iterations=%u api_errors=%u hash=%016llx\n",
        result.passed, result.versionPassed, result.doublePrecisionPassed,
        result.threadSafePassed, result.shapesPassed, result.rayPassed,
        result.contactPassed, result.sweepPassed, result.aabbPassed,
        result.concurrencyPassed, result.threadsCreated, result.threadsJoined,
        result.concurrentIterations, result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    std::printf(
        "bullet_values box_ray_q6=%lld capsule_ray_q6=%lld "
        "floor_ray_q6=%lld contact_distance_q6=%lld sweep_q6=%lld\n",
        static_cast<long long>(result.boxRayFractionQ6),
        static_cast<long long>(result.capsuleRayFractionQ6),
        static_cast<long long>(result.floorRayFractionQ6),
        static_cast<long long>(result.contactDistanceQ6),
        static_cast<long long>(result.sweepFractionQ6));
    writeResult(result);
    std::printf("OPENMW_PS3_WP415_BULLET_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
