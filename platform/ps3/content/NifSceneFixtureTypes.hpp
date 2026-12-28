#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Content
{
    struct NifSceneVertex
    {
        float position[4];
        float normal[3];
        float texcoord[2];
        float color[4];
    };

    struct NifSceneShape
    {
        std::uint32_t firstVertex;
        std::uint32_t vertexCount;
        std::uint32_t firstIndex;
        std::uint32_t indexCount;
        std::uint32_t textureIndex;
        std::uint8_t alphaThreshold;
        bool alphaTest;
        std::uint8_t depthCompare;
        float materialAmbient[4];
        float materialDiffuse[4];
        float materialEmission[4];
        float materialSpecular[4];
        float materialShininess;
        std::uint64_t passKey;
        std::uint64_t programKey;
        std::uint64_t materialKey;
        std::uint64_t meshKey;
    };

    struct NifSceneTexture
    {
        std::uint32_t width;
        std::uint32_t height;
        std::uint32_t pixelOffset;
        std::uint32_t pitch;
    };

    struct NifSceneBatch
    {
        std::uint32_t firstVertex;
        std::uint32_t vertexCount;
        std::uint32_t firstIndex;
        std::uint32_t indexCount;
        std::uint32_t textureIndex;
        bool indexed;
        float materialAmbient[4];
        float materialDiffuse[4];
        float materialEmission[4];
        float materialSpecular[4];
        float materialShininess;
        std::uint64_t materialKey;
    };

    struct NifSceneLight
    {
        float position[4];
        float ambient[4];
        float diffuse[4];
        float specular[4];
        float attenuation[4];
    };

    struct NifSceneEnvironment
    {
        float eye[3];
        float target[3];
        float globalAmbient[4];
        float fogColor[4];
        float fieldOfViewDegrees;
        float nearPlane;
        float farPlane;
    };

    struct NifSceneFixtureSummary
    {
        const char* sourceSha256;
        const char* shaderPermutationSha256;
        std::uint32_t sourceShapes;
        std::uint32_t renderedShapes;
        std::uint32_t excludedShapes;
        std::uint32_t vertexCount;
        std::uint32_t indexCount;
        std::uint32_t textureCount;
        std::uint32_t batchCount;
        std::uint32_t objectInstances;
        std::uint32_t texturePixels;
        std::uint32_t vertexBytes;
        std::uint32_t indexBytes;
        std::uint32_t textureBytes;
        std::uint64_t contentHash;
    };
}
