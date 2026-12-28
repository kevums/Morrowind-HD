#ifndef OPENMW_PS3_PLATFORM_PS3_DEPS_RECAST_CONTRACT_HPP
#define OPENMW_PS3_PLATFORM_PS3_DEPS_RECAST_CONTRACT_HPP

#include <cstdint>

namespace OpenMWPS3::Dependencies
{
    struct RecastContractResult
    {
        std::uint32_t gridWidth = 0;
        std::uint32_t gridHeight = 0;
        std::uint32_t walkableTriangles = 0;
        std::uint32_t navDataBytes = 0;
        std::uint32_t pathPolygons = 0;
        std::uint32_t straightPathPoints = 0;
        std::uint64_t semanticHash = 0;
        bool passed = false;
    };

    RecastContractResult runRecastContract();
}

#endif
