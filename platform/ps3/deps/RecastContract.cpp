#include "RecastContract.hpp"

#include <DetourNavMesh.h>
#include <DetourNavMeshBuilder.h>
#include <DetourNavMeshQuery.h>
#include <Recast.h>

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace OpenMWPS3::Dependencies
{
    namespace
    {
        constexpr std::uint64_t FnvOffset = 1469598103934665603ULL;
        constexpr std::uint64_t FnvPrime = 1099511628211ULL;

        void hashU32(std::uint64_t& hash, std::uint32_t value)
        {
            for (unsigned int shift : { 0U, 8U, 16U, 24U })
            {
                hash ^= (value >> shift) & 0xffU;
                hash *= FnvPrime;
            }
        }

        std::uint32_t millimetres(float value)
        {
            return static_cast<std::uint32_t>(
                std::max(0.0F, value) * 1000.0F + 0.5F);
        }
    }

    RecastContractResult runRecastContract()
    {
        RecastContractResult result;

        constexpr std::array<float, 18> sourceVertices {
            0.0F, 0.0F, 0.0F,
            0.0F, 0.0F, 10.0F,
            10.0F, 0.0F, 10.0F,
            10.0F, 0.0F, 0.0F,
            20.0F, 0.0F, 10.0F,
            20.0F, 0.0F, 0.0F,
        };
        constexpr std::array<int, 12> sourceTriangles {
            0, 1, 2,
            0, 2, 3,
            3, 2, 4,
            3, 4, 5,
        };
        std::array<unsigned char, 4> triangleAreas {};
        float sourceMinimum[3] {};
        float sourceMaximum[3] {};
        rcCalcBounds(sourceVertices.data(), 6,
            sourceMinimum, sourceMaximum);
        int gridWidth = 0;
        int gridHeight = 0;
        rcCalcGridSize(sourceMinimum, sourceMaximum, 1.0F,
            &gridWidth, &gridHeight);
        rcMarkWalkableTriangles(nullptr, 45.0F, sourceVertices.data(), 6,
            sourceTriangles.data(), 4, triangleAreas.data());
        result.gridWidth = static_cast<std::uint32_t>(gridWidth);
        result.gridHeight = static_cast<std::uint32_t>(gridHeight);
        result.walkableTriangles = static_cast<std::uint32_t>(std::count(
            triangleAreas.begin(), triangleAreas.end(), RC_WALKABLE_AREA));

        constexpr std::array<unsigned short, 18> meshVertices {
            0, 0, 0,
            10, 0, 0,
            10, 0, 10,
            0, 0, 10,
            20, 0, 0,
            20, 0, 10,
        };
        constexpr unsigned short NoNeighbour = RC_MESH_NULL_IDX;
        constexpr std::array<unsigned short, 16> meshPolygons {
            0, 1, 2, 3,
            NoNeighbour, 1, NoNeighbour, NoNeighbour,
            1, 4, 5, 2,
            NoNeighbour, NoNeighbour, NoNeighbour, 0,
        };
        constexpr std::array<unsigned short, 2> polygonFlags { 1, 1 };
        constexpr std::array<unsigned char, 2> polygonAreas {
            RC_WALKABLE_AREA, RC_WALKABLE_AREA,
        };

        dtNavMeshCreateParams parameters {};
        parameters.verts = meshVertices.data();
        parameters.vertCount = 6;
        parameters.polys = meshPolygons.data();
        parameters.polyFlags = polygonFlags.data();
        parameters.polyAreas = polygonAreas.data();
        parameters.polyCount = 2;
        parameters.nvp = 4;
        parameters.bmin[0] = 0.0F;
        parameters.bmin[1] = 0.0F;
        parameters.bmin[2] = 0.0F;
        parameters.bmax[0] = 20.0F;
        parameters.bmax[1] = 2.0F;
        parameters.bmax[2] = 10.0F;
        parameters.walkableHeight = 2.0F;
        parameters.walkableRadius = 0.5F;
        parameters.walkableClimb = 0.5F;
        parameters.cs = 1.0F;
        parameters.ch = 1.0F;
        parameters.buildBvTree = true;

        unsigned char* navData = nullptr;
        int navDataBytes = 0;
        if (!dtCreateNavMeshData(&parameters, &navData, &navDataBytes)
            || navData == nullptr || navDataBytes <= 0)
            return result;
        result.navDataBytes = static_cast<std::uint32_t>(navDataBytes);

        dtNavMesh navigation;
        if (dtStatusFailed(navigation.init(
                navData, navDataBytes, DT_TILE_FREE_DATA)))
        {
            dtFree(navData);
            return result;
        }

        dtNavMeshQuery query;
        if (dtStatusFailed(query.init(&navigation, 64)))
            return result;
        const dtQueryFilter filter;
        constexpr float extents[3] { 3.0F, 4.0F, 3.0F };
        constexpr float requestedStart[3] { 2.0F, 0.0F, 5.0F };
        constexpr float requestedEnd[3] { 18.0F, 0.0F, 5.0F };
        dtPolyRef startRef = 0;
        dtPolyRef endRef = 0;
        float start[3] {};
        float end[3] {};
        if (dtStatusFailed(query.findNearestPoly(requestedStart, extents,
                &filter, &startRef, start))
            || dtStatusFailed(query.findNearestPoly(requestedEnd, extents,
                &filter, &endRef, end))
            || startRef == 0 || endRef == 0 || startRef == endRef)
            return result;

        std::array<dtPolyRef, 8> path {};
        int pathCount = 0;
        if (dtStatusFailed(query.findPath(startRef, endRef, start, end,
                &filter, path.data(), &pathCount, path.size())))
            return result;
        result.pathPolygons = static_cast<std::uint32_t>(pathCount);

        std::array<float, 24> straightPath {};
        std::array<unsigned char, 8> straightFlags {};
        std::array<dtPolyRef, 8> straightRefs {};
        int straightCount = 0;
        if (dtStatusFailed(query.findStraightPath(start, end, path.data(),
                pathCount, straightPath.data(), straightFlags.data(),
                straightRefs.data(), &straightCount, straightRefs.size())))
            return result;
        result.straightPathPoints
            = static_cast<std::uint32_t>(straightCount);

        std::uint64_t hash = FnvOffset;
        hashU32(hash, result.gridWidth);
        hashU32(hash, result.gridHeight);
        hashU32(hash, result.walkableTriangles);
        hashU32(hash, result.navDataBytes);
        hashU32(hash, result.pathPolygons);
        hashU32(hash, result.straightPathPoints);
        for (int index = 0; index < straightCount * 3; ++index)
            hashU32(hash, millimetres(straightPath[index]));
        result.semanticHash = hash;
        result.passed = result.gridWidth == 20 && result.gridHeight == 10
            && result.walkableTriangles == 4 && result.navDataBytes > 0
            && result.pathPolygons == 2 && result.straightPathPoints == 2;
        return result;
    }
}

namespace
{
    constexpr const char* ResultPath
        = "/dev_hdd0/tmp/openmw_ps3_wp360_recast.txt";

    void writeResult(const OpenMWPS3::Dependencies::RecastContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* output = std::fopen(ResultPath, "wb");
        if (output == nullptr)
            return;
        std::fprintf(output,
            "schema=1\npassed=%u\ngrid_width=%u\ngrid_height=%u\n"
            "walkable_triangles=%u\nnav_data_bytes=%u\npath_polygons=%u\n"
            "straight_path_points=%u\nsemantic_hash=%016llx\n",
            result.passed ? 1U : 0U, result.gridWidth, result.gridHeight,
            result.walkableTriangles, result.navDataBytes,
            result.pathPolygons, result.straightPathPoints,
            static_cast<unsigned long long>(result.semanticHash));
        std::fclose(output);
#else
        static_cast<void>(result);
#endif
    }
}

int main()
{
    using OpenMWPS3::Dependencies::RecastContractResult;
    std::printf("OPENMW_PS3_WP360_RECAST schema=1\n");
    const RecastContractResult result
        = OpenMWPS3::Dependencies::runRecastContract();
    std::printf(
        "recast_result passed=%u grid=%ux%u walkable=%u nav_bytes=%u "
        "path=%u straight=%u hash=%016llx\n",
        result.passed ? 1U : 0U, result.gridWidth, result.gridHeight,
        result.walkableTriangles, result.navDataBytes,
        result.pathPolygons, result.straightPathPoints,
        static_cast<unsigned long long>(result.semanticHash));
    writeResult(result);
    std::printf("OPENMW_PS3_WP360_RECAST_END failures=%u\n",
        result.passed ? 0U : 1U);
    return result.passed ? 0 : 1;
}
