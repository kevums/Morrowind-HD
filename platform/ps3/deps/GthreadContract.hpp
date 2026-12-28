#ifndef OPENMW_PS3_PLATFORM_PS3_DEPS_GTHREAD_CONTRACT_HPP
#define OPENMW_PS3_PLATFORM_PS3_DEPS_GTHREAD_CONTRACT_HPP

#include <cstdint>

struct OpenMWPS3GthreadContractResult
{
    std::uint32_t threadCount = 0;
    std::uint32_t iterationsPerThread = 0;
    std::uint32_t threadsCreated = 0;
    std::uint32_t threadsJoined = 0;
    std::uint32_t readyThreads = 0;
    std::uint32_t counter = 0;
    std::uint32_t criticalOverlaps = 0;
    std::uint32_t onceCalls = 0;
    std::uint32_t threadLocalChecks = 0;
    std::uint32_t threadLocalDestructors = 0;
    std::uint32_t distinctThreadIds = 0;
    std::uint32_t futureValues = 0;
    std::uint32_t sharedMutexValue = 0;
    std::uint32_t recursiveMutexPassed = 0;
    std::uint32_t conditionPassed = 0;
    std::uint32_t timedWaitPassed = 0;
    std::uint32_t asyncPassed = 0;
    std::uint32_t yieldPassed = 0;
    std::uint32_t apiErrors = 0;
    std::uint64_t semanticHash = 0;
    std::uint32_t passed = 0;
};

OpenMWPS3GthreadContractResult openmwPs3RunGthreadContract();

#endif
