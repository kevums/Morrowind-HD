#pragma once

#include <cstdint>

struct OpenMWPS3BoostContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t version = 0;
    std::uint32_t platformPassed = 0;
    std::uint32_t threadsPassed = 0;
    std::uint32_t pthreadsPassed = 0;
    std::uint32_t commandLinePassed = 0;
    std::uint32_t configFilePassed = 0;
    std::uint32_t invalidOptionPassed = 0;
    std::uint32_t iostreamsPassed = 0;
    std::uint32_t payloadBytes = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3BoostContractResult openmwPs3RunBoostContract();
