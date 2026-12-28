#ifndef OPENMW_PS3_PLATFORM_PS3_DEPS_ICU_CONTRACT_HPP
#define OPENMW_PS3_PLATFORM_PS3_DEPS_ICU_CONTRACT_HPP

#include <cstdint>

struct OpenMWPS3IcuContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t dataLoaded = 0;
    std::uint32_t dataBytes = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t utfRoundTripPassed = 0;
    std::uint32_t normalizationPassed = 0;
    std::uint32_t localeCasePassed = 0;
    std::uint32_t messageFormatPassed = 0;
    std::uint32_t workersCreated = 0;
    std::uint32_t workersJoined = 0;
    std::uint32_t concurrentPasses = 0;
    std::uint32_t expectedConcurrentPasses = 0;
    std::uint32_t apiErrors = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3IcuContractResult openmwPs3RunIcuContract();

#endif
