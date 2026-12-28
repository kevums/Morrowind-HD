#include "NifSceneDirectRecords.hpp"

#include <limits>

namespace OpenMWPS3::Content
{
    bool extractNifSceneDirectRecords(
        const NifSceneShape* shapes,
        std::size_t shapeCount,
        Renderer::DirectRecord* records,
        std::size_t recordCapacity,
        NifSceneExtractionStats& stats)
    {
        stats = {};
        if ((shapeCount != 0 && (shapes == nullptr || records == nullptr))
            || shapeCount > recordCapacity
            || shapeCount > std::numeric_limits<std::uint32_t>::max())
            return false;

        stats.sourceLeaves = static_cast<std::uint32_t>(shapeCount);
        stats.sourceBytes = static_cast<std::uint32_t>(shapeCount * sizeof(NifSceneShape));
        stats.recordBytes = static_cast<std::uint32_t>(shapeCount * sizeof(Renderer::DirectRecord));
        for (std::size_t index = 0; index < shapeCount; ++index)
        {
            const NifSceneShape& shape = shapes[index];
            if (shape.vertexCount == 0 || shape.indexCount == 0 || shape.indexCount % 3 != 0
                || shape.depthCompare != 1
                || shape.passKey == 0 || shape.programKey == 0 || shape.materialKey == 0
                || shape.meshKey == 0)
                return false;
            Renderer::DirectRecord& record = records[index];
            record.passKey = shape.passKey;
            record.programKey = shape.programKey;
            record.materialKey = shape.materialKey;
            record.meshKey = shape.meshKey;
            record.mode = 4;
            record.count = shape.indexCount;
            record.indexed = true;
            Renderer::mixU64(stats.recordHash, record.passKey);
            Renderer::mixU64(stats.recordHash, record.programKey);
            Renderer::mixU64(stats.recordHash, record.materialKey);
            Renderer::mixU64(stats.recordHash, record.meshKey);
            Renderer::mixU64(stats.recordHash, record.mode);
            Renderer::mixU64(stats.recordHash, record.count);
            Renderer::mixU64(stats.recordHash, 1);
            ++stats.emittedRecords;
            stats.triangles += record.count / 3;
        }
        stats.passed = stats.emittedRecords == shapeCount;
        return stats.passed;
    }
}
