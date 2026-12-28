#pragma once

#include <cstdint>

struct OpenMWPS3OsgPluginsContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t bmpPassed = 0;
    std::uint32_t ddsPassed = 0;
    std::uint32_t freetypePassed = 0;
    std::uint32_t jpegPassed = 0;
    std::uint32_t osgPassed = 0;
    std::uint32_t pngPassed = 0;
    std::uint32_t serializersOsgPassed = 0;
    std::uint32_t tgaPassed = 0;
    std::uint32_t registeredPlugins = 0;
    std::uint32_t imageRoundTrips = 0;
    std::uint32_t glCalls = 0;
    std::uint32_t apiErrors = 0;
    std::uint64_t encodedBytes = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3OsgPluginsContractResult openmwPs3RunOsgPluginsContract();
