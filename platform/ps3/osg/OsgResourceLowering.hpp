#pragma once

#include <cstddef>
#include <cstdint>
#include <span>

#include "../renderer/NativeWorldBackend.hpp"
#include "OsgRenderLeafBridge.hpp"

namespace OpenMWPS3::OSG
{
    using Renderer::GeometryLoweringPlan;
    using Renderer::NativeFilterMode;
    using Renderer::NativeTextureEncoding;
    using Renderer::NativeWorldVertex;
    using Renderer::NativeWrapMode;
    using Renderer::SourceTextureEncoding;
    using Renderer::TextureLoweringPlan;

    enum class ResourceLowerStatus : std::uint8_t
    {
        Ready,
        NullResource,
        InvalidDimensions,
        ResourceTooLarge,
        UnsupportedImageDepth,
        UnsupportedPixelFormat,
        UnsupportedDataType,
        InvalidImageData,
        InvalidCompressedPayload,
        UnsupportedWrapMode,
        UnsupportedFilterMode,
        UnsupportedTextureParameters,
        DestinationTooSmall,
        InvalidGeometryData,
        UnsupportedColorArray,
        UnsupportedPrimitiveType,
        UnsupportedProgram,
        UnsupportedAuxiliaryTextures,
        UnresolvedFrameTexture,
        CacheFull,
        BudgetExceeded,
        StagingAllocationFailed,
        BackendRejected,
    };

    [[nodiscard]] ResourceLowerStatus describeGeometry(
        const ResolvedDraw& draw, GeometryLoweringPlan& plan);
    [[nodiscard]] ResourceLowerStatus writeGeometryVertices(
        const ResolvedDraw& draw, std::span<NativeWorldVertex> destination);

    [[nodiscard]] ResourceLowerStatus describeTexture(
        const ResolvedDraw& draw, TextureLoweringPlan& plan);
    [[nodiscard]] ResourceLowerStatus forceTexturePlanArgb8(
        TextureLoweringPlan& plan);
    [[nodiscard]] ResourceLowerStatus writeTextureArgb8(
        const ResolvedDraw& draw, const TextureLoweringPlan& plan,
        std::span<std::uint32_t> destination);
    [[nodiscard]] ResourceLowerStatus writeTextureNative(
        const ResolvedDraw& draw, const TextureLoweringPlan& plan,
        std::span<std::uint32_t> destination);
}
