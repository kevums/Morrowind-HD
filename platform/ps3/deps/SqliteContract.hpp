#pragma once

#include <cstdint>

struct OpenMWPS3SqliteContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t staticBuildPassed = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t threadPassed = 0;
    std::uint32_t vfsPassed = 0;
    std::uint32_t memoryPassed = 0;
    std::uint32_t filePassed = 0;
    std::uint32_t transactionPassed = 0;
    std::uint32_t lockingPassed = 0;
    std::uint32_t integrityPassed = 0;
    std::uint32_t errorPassed = 0;
    std::uint32_t cleanupPassed = 0;
    std::uint32_t version = 0;
    std::uint32_t pageSize = 0;
    std::uint32_t rows = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3SqliteContractResult openmwPs3RunSqliteContract();
