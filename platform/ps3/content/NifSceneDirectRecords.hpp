#pragma once

#include "NifSceneFixtureTypes.hpp"
#include "../renderer/FrontendReplayTypes.hpp"

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Content
{
    struct NifSceneExtractionStats
    {
        bool passed = false;
        std::uint32_t sourceLeaves = 0;
        std::uint32_t emittedRecords = 0;
        std::uint32_t triangles = 0;
        std::uint32_t sourceBytes = 0;
        std::uint32_t recordBytes = 0;
        std::uint64_t recordHash = Renderer::FnvOffset;
    };

    [[nodiscard]] bool extractNifSceneDirectRecords(
        const NifSceneShape* shapes,
        std::size_t shapeCount,
        Renderer::DirectRecord* records,
        std::size_t recordCapacity,
        NifSceneExtractionStats& stats);
}
