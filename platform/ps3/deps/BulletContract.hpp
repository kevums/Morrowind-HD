#pragma once

#include <cstdint>

struct OpenMWPS3BulletContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t doublePrecisionPassed = 0;
    std::uint32_t threadSafePassed = 0;
    std::uint32_t shapesPassed = 0;
    std::uint32_t rayPassed = 0;
    std::uint32_t contactPassed = 0;
    std::uint32_t sweepPassed = 0;
    std::uint32_t aabbPassed = 0;
    std::uint32_t concurrencyPassed = 0;
    std::uint32_t threadsCreated = 0;
    std::uint32_t threadsJoined = 0;
    std::uint32_t concurrentIterations = 0;
    std::uint32_t apiErrors = 0;
    std::int64_t boxRayFractionQ6 = 0;
    std::int64_t capsuleRayFractionQ6 = 0;
    std::int64_t floorRayFractionQ6 = 0;
    std::int64_t contactDistanceQ6 = 0;
    std::int64_t sweepFractionQ6 = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3BulletContractResult openmwPs3RunBulletContract();
