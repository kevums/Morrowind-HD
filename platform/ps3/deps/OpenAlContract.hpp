#pragma once

#include <cstdint>

struct OpenMWPS3OpenAlContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t staticBuildPassed = 0;
    std::uint32_t devicePassed = 0;
    std::uint32_t contextPassed = 0;
    std::uint32_t frequencyPassed = 0;
    std::uint32_t coreExtensionsPassed = 0;
    std::uint32_t bufferPassed = 0;
    std::uint32_t efxPassed = 0;
    std::uint32_t queuePassed = 0;
    std::uint32_t playbackPassed = 0;
    std::uint32_t frequency = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3OpenAlContractResult openmwPs3RunOpenAlContract();
