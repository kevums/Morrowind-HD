#pragma once

#include <cstdint>

struct OpenMWPS3OsgContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t sceneGraphPassed = 0;
    std::uint32_t boundsPassed = 0;
    std::uint32_t cullingPassed = 0;
    std::uint32_t renderOrderPassed = 0;
    std::uint32_t frontendOnlyPassed = 0;
    std::uint32_t threadStartPassed = 0;
    std::uint32_t mutexConditionPassed = 0;
    std::uint32_t barrierPassed = 0;
    std::uint32_t atomicPassed = 0;
    std::uint32_t threadsStarted = 0;
    std::uint32_t threadsJoined = 0;
    std::uint32_t uniqueThreadIds = 0;
    std::uint32_t visibleBounds = 0;
    std::uint32_t culledBounds = 0;
    std::uint32_t orderedLeaves = 0;
    std::uint32_t glCalls = 0;
    std::uint32_t apiErrors = 0;
    std::int64_t boundMinXQ3 = 0;
    std::int64_t boundMinYQ3 = 0;
    std::int64_t boundMinZQ3 = 0;
    std::int64_t boundMaxXQ3 = 0;
    std::int64_t boundMaxYQ3 = 0;
    std::int64_t boundMaxZQ3 = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3OsgContractResult openmwPs3RunOsgContract();
