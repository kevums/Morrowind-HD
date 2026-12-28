#pragma once

#include <cstdint>

struct OpenMWPS3LuaContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t staticBuildPassed = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t abiPassed = 0;
    std::uint32_t allocatorPassed = 0;
    std::uint32_t librariesPassed = 0;
    std::uint32_t languagePassed = 0;
    std::uint32_t coroutinePassed = 0;
    std::uint32_t bytecodePassed = 0;
    std::uint32_t errorsPassed = 0;
    std::uint32_t allocatorReleasedPassed = 0;
    std::uint32_t version = 0;
    std::uint32_t integerBits = 0;
    std::uint32_t numberBits = 0;
    std::uint32_t bytecodeBytes = 0;
    std::uint32_t peakBytes = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3LuaContractResult openmwPs3RunLuaContract();
