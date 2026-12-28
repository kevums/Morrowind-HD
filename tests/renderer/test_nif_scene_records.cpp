#include "NifSceneDirectRecords.hpp"

#include <array>
#include <cstdint>

int main()
{
    using OpenMWPS3::Content::NifSceneShape;
    using OpenMWPS3::Renderer::DirectRecord;

    std::array<NifSceneShape, 2> shapes {};
    shapes[0].vertexCount = 12;
    shapes[0].indexCount = 18;
    shapes[0].depthCompare = 1;
    shapes[0].passKey = 1;
    shapes[0].programKey = 2;
    shapes[0].materialKey = 3;
    shapes[0].meshKey = 4;
    shapes[1] = shapes[0];
    shapes[1].indexCount = 24;
    shapes[1].meshKey = 5;

    std::array<DirectRecord, 2> records {};
    OpenMWPS3::Content::NifSceneExtractionStats stats;
    if (!OpenMWPS3::Content::extractNifSceneDirectRecords(
            shapes.data(), shapes.size(), records.data(), records.size(), stats))
        return 1;
    if (!stats.passed || stats.sourceLeaves != 2 || stats.emittedRecords != 2
        || stats.triangles != 14 || stats.sourceBytes != sizeof(shapes)
        || stats.recordBytes != sizeof(records) || records[0].count != 18
        || records[1].count != 24 || records[0].mode != 4 || !records[1].indexed)
        return 2;

    const std::uint64_t expectedHash = stats.recordHash;
    OpenMWPS3::Content::NifSceneExtractionStats secondStats;
    if (!OpenMWPS3::Content::extractNifSceneDirectRecords(
            shapes.data(), shapes.size(), records.data(), records.size(), secondStats)
        || secondStats.recordHash != expectedHash)
        return 3;

    shapes[1].indexCount = 23;
    if (OpenMWPS3::Content::extractNifSceneDirectRecords(
            shapes.data(), shapes.size(), records.data(), records.size(), stats))
        return 4;
    if (OpenMWPS3::Content::extractNifSceneDirectRecords(
            shapes.data(), shapes.size(), records.data(), 1, stats))
        return 5;
    return 0;
}
