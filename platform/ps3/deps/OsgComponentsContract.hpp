#pragma once

#include <cstdint>

struct OpenMWPS3OsgComponentsContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t animationPassed = 0;
    std::uint32_t databasePassed = 0;
    std::uint32_t eventPassed = 0;
    std::uint32_t effectsPassed = 0;
    std::uint32_t particlePassed = 0;
    std::uint32_t textPassed = 0;
    std::uint32_t shadowPassed = 0;
    std::uint32_t simulationPassed = 0;
    std::uint32_t viewerPassed = 0;
    std::uint32_t staticLoaderPassed = 0;
    std::uint32_t eventCount = 0;
    std::uint32_t textCodepoints = 0;
    std::uint32_t textBytes = 0;
    std::uint32_t glCalls = 0;
    std::uint32_t apiErrors = 0;
    std::int64_t particleXQ3 = 0;
    std::int64_t particleYQ3 = 0;
    std::int64_t particleZQ3 = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3OsgComponentsContractResult openmwPs3RunOsgComponentsContract();
