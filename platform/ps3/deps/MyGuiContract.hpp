#pragma once

#include <cstdint>

struct OpenMWPS3MyGuiContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t version = 0;
    std::uint32_t staticBuildPassed = 0;
    std::uint32_t pluginsDisabledPassed = 0;
    std::uint32_t unicodePassed = 0;
    std::uint32_t xmlPassed = 0;
    std::uint32_t valueParsingPassed = 0;
    std::uint32_t memoryStreamPassed = 0;
    std::uint32_t fontObjectPassed = 0;
    std::uint32_t freetypePassed = 0;
    std::uint32_t xmlBytes = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3MyGuiContractResult openmwPs3RunMyGuiContract();
