#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

#include <osg/Geometry>
#include <osg/Image>
#include <osg/PrimitiveSet>

#include "../renderer/NativeWorldBackend.hpp"
#include "OsgFiniteShaderSink.hpp"
#include "OsgResourceLowering.hpp"

namespace OpenMWPS3::OSG
{
    using Renderer::GeometryLoweringPlan;
    using Renderer::InvalidNativeResource;
    using Renderer::NativeDrawPacket;
    using Renderer::NativeFrameTextureRequest;
    using Renderer::NativeFrameTextureRole;
    using Renderer::NativeMaterial;
    using Renderer::NativeResourceBackend;
    using Renderer::NativeResourceBudget;
    using Renderer::NativeResourceHandle;
    using Renderer::NativeWorldVertex;
    using Renderer::TextureLoweringPlan;

    struct NativeResourceSinkStats
    {
        std::uint32_t drawsVisited = 0;
        std::uint32_t drawsSubmitted = 0;
        std::uint32_t drawsSkipped = 0;
        std::uint32_t skyDrawsVisited = 0;
        std::uint32_t skyDrawsSubmitted = 0;
        std::uint32_t terrainBaseDrawsVisited = 0;
        std::uint32_t terrainBaseDrawsSubmitted = 0;
        std::uint32_t terrainBaseProgramRejections = 0;
        ProgramMapStatus terrainBaseLastProgramStatus
            = ProgramMapStatus::Mapped;
        Hash::Sha256Hex terrainBaseLastProgramSha256 {};
        std::uint32_t terrainBlendDrawsVisited = 0;
        std::uint32_t terrainBlendDrawsSubmitted = 0;
        std::uint32_t terrainBlendProgramRejections = 0;
        ProgramMapStatus terrainBlendLastProgramStatus
            = ProgramMapStatus::Mapped;
        Hash::Sha256Hex terrainBlendLastProgramSha256 {};
        std::uint64_t terrainBlendLastActiveTextureUnitMask = 0;
        Renderer::NativeBlendMode terrainBlendLastBlendMode
            = Renderer::NativeBlendMode::Disabled;
        Renderer::DepthCompare terrainBlendLastDepthCompare
            = Renderer::DepthCompare::Less;
        std::uint32_t wp980OrthographicTerrainDrawsSuppressed = 0;
        std::uint32_t wp980OrthographicTerrainBaseDrawsSuppressed = 0;
        std::uint32_t wp980OrthographicTerrainBlendDrawsSuppressed = 0;
        std::uint32_t wp980PerspectiveTerrainDrawsSubmitted = 0;
        std::uint32_t wp980PerspectiveTerrainBaseDrawsSubmitted = 0;
        std::uint32_t wp980PerspectiveTerrainBlendDrawsSubmitted = 0;
        std::uint32_t wp981PerspectiveWorldLitDrawsSubmitted = 0;
        std::uint32_t wp981PerspectiveWorldLitUniqueDraws = 0;
        std::uint32_t wp982PerspectiveWorldLitDrawsRetained = 0;
        std::uint32_t wp982PostDoorMixedWDrawsSuppressed = 0;
        std::uint32_t wp982UniqueDrawDecisions = 0;
        std::uint32_t wp982InitialCabinUniqueRetained = 0;
        std::uint32_t wp982PostDoorExteriorUniqueDecisions = 0;
        std::uint32_t wp982PostDoorMixedWUniqueCandidates = 0;
        std::uint32_t wp983PerspectiveWorldLitDrawsRetained = 0;
        std::uint32_t wp983PostDoorAllNegativeWDrawsSuppressed = 0;
        std::uint32_t wp983PostDoorAllNegativeWCandidateRepeats = 0;
        std::uint32_t wp983UniqueDrawDecisions = 0;
        std::uint32_t wp983InitialCabinUniqueRetained = 0;
        std::uint32_t wp983PostDoorExteriorUniqueDecisions = 0;
        std::uint32_t wp983PostDoorAllNegativeWUniqueCandidates = 0;
        std::uint32_t tes3mpRemoteActorDrawsVisited = 0;
        std::uint32_t tes3mpRemoteActorDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorUpdatedDrawsVisited = 0;
        std::uint32_t tes3mpRemoteActorUpdatedDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorUpdatedWorldDrawsVisited = 0;
        std::uint32_t tes3mpRemoteActorUpdatedWorldDrawsSubmitted = 0;
        std::uint64_t tes3mpRemoteActorUpdatedFirstSequence = 0;
        std::uint64_t tes3mpRemoteActorUpdatedFirstProjectionHash = 0;
        std::uint64_t tes3mpRemoteActorUpdatedFirstMatrixHash = 0;
        std::uint32_t tes3mpRemoteActorDiagnosticDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted = 0;
        std::uint32_t tes3mpRemoteActorDiagnosticTextureUploads = 0;
        std::uint32_t singlePlayerWorldDiagnosticBoundsDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticBoundsIndexedDrawsSubmitted = 0;
        std::uint64_t singlePlayerWorldDiagnosticBoundsVerticesSubmitted = 0;
        std::uint64_t singlePlayerWorldDiagnosticBoundsElementsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticTriangleDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticTriangleUploads = 0;
        std::uint32_t singlePlayerWorldDiagnosticUnlitDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticUnlitUploads = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldVertexConstantFragmentDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldVertexLightingFragmentDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldPositionConstantColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldPositionVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldInputVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldViewPositionVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldShadow0VertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldShadow1VertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldShadow2VertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldSecondaryVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldViewShadowsVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted = 0;
        std::uint32_t singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted = 0;
        std::uint32_t shaderRejections = 0;
        std::uint32_t bridgeRejections = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t geometryHits = 0;
        std::uint32_t geometryInvalidations = 0;
        std::uint32_t geometryCapacityEvictions = 0;
        std::uint64_t geometryLookupSlots = 0;
        std::uint32_t geometryLookupMaximumSpan = 0;
        std::uint32_t geometryFrontLookups = 0;
        std::uint32_t geometryFrontHits = 0;
        std::uint32_t geometryDescriptionBypasses = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t compressedTextureFallbackAttempts = 0;
        std::uint32_t compressedTextureFallbacks = 0;
        std::uint32_t textureHits = 0;
        std::uint32_t textureInvalidations = 0;
        std::uint32_t textureCapacityEvictions = 0;
        std::uint64_t textureLookupSlots = 0;
        std::uint32_t textureLookupMaximumSpan = 0;
        std::uint32_t textureFrontLookups = 0;
        std::uint32_t textureFrontHits = 0;
        std::uint32_t frameTextureLookups = 0;
        std::uint32_t frameTextureHits = 0;
        std::uint32_t frameTextureMisses = 0;
        std::uint32_t frameTextureBypasses = 0;
        std::uint32_t geometryResidents = 0;
        std::uint32_t textureResidents = 0;
        std::size_t residentGeometryBytes = 0;
        std::size_t residentTextureBytes = 0;
        std::size_t stagedVertexBytes = 0;
        std::size_t stagedTextureBytes = 0;
    };

    class OsgNativeResourceSink final : public FiniteShaderDownstream
    {
    public:
        static constexpr std::size_t MaxGeometryResidents = 4096;
        static constexpr std::size_t MaxTextureResidents = 2048;
        static constexpr std::size_t GeometryFrontSlots = 8192;
        static constexpr std::size_t TextureFrontSlots = 4096;

        OsgNativeResourceSink(NativeResourceBackend& backend, NativeResourceBudget budget,
            bool resolveFrameTextures = true)
            : mBackend(backend)
            , mBudget(budget)
            , mResolveFrameTextures(resolveFrameTextures)
        {
        }
        ~OsgNativeResourceSink() override;

        bool emit(const ResolvedDraw& draw, const ShaderPack::Permutation& permutation) override;
        void reject(const Rejection& rejection) override;
        void rejectProgram(const ResolvedDraw& draw, const ProgramMapping& mapping) override;

        [[nodiscard]] bool finishWp985ContributionAtlas();
        [[nodiscard]] bool finishWp986IdentityOverlay();
        [[nodiscard]] bool finishWp987DominantShapeSuppression();
        void clear();
        [[nodiscard]] const NativeResourceSinkStats& stats() const { return mStats; }
        [[nodiscard]] ResourceLowerStatus lastResourceStatus() const { return mLastResourceStatus; }
        [[nodiscard]] Renderer::NativeBackendRejectReason lastBackendRejectReason() const
        {
            return mBackend.lastRejectReason();
        }

    private:
        struct GeometryEntry
        {
            osg::ref_ptr<const osg::Geometry> geometry;
            osg::ref_ptr<const osg::PrimitiveSet> primitives;
            osg::ref_ptr<const osg::Array> positions;
            osg::ref_ptr<const osg::Array> normals;
            osg::ref_ptr<const osg::Array> texCoords;
            osg::ref_ptr<const osg::Array> colors;
            NativeResourceHandle handle = InvalidNativeResource;
            std::size_t nativeBytes = 0;
            std::array<std::uint32_t, 5> modifiedCounts {};
        };

        struct TextureEntry
        {
            osg::ref_ptr<const osg::Image> image;
            NativeResourceHandle handle = InvalidNativeResource;
            std::size_t nativeBytes = 0;
            std::uint32_t modifiedCount = 0;
        };

        struct Wp985ContributionAtlasEntry
        {
            NativeDrawPacket packet {};
            std::uint64_t sequence = 0;
            std::uint32_t traversal = 0;
            std::uint64_t meshIdentity = 0;
            std::uint64_t primitiveIdentity = 0;
            std::uint32_t vertexCount = 0;
            std::uint32_t triangleCount = 0;
            std::uint32_t visibleTriangleCount = 0;
            std::array<float, 2> ndcMinimum {};
            std::array<float, 2> ndcMaximum {};
            bool visible = false;
        };

        [[nodiscard]] bool ensureGeometry(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, NativeResourceHandle& handle);
        [[nodiscard]] bool reuseGeometry(const ResolvedDraw& draw,
            GeometryLoweringPlan& plan, NativeResourceHandle& handle);
        [[nodiscard]] bool ensureTexture(const ResolvedDraw& draw,
            TextureLoweringPlan& plan, NativeResourceHandle& handle,
            NativeResourceHandle protectedHandle = InvalidNativeResource);
        [[nodiscard]] bool evictGeometryForBackendCapacity(
            GeometryEntry*& destination);
        [[nodiscard]] bool evictTextureForBackendCapacity(
            TextureEntry*& destination, NativeResourceHandle protectedHandle);
        [[nodiscard]] bool ensureDiagnosticTexture(
            NativeResourceHandle& handle, bool tes3mpDiagnostic);
        [[nodiscard]] bool ensureDiagnosticTriangle(
            GeometryLoweringPlan& plan, NativeResourceHandle& handle);
        [[nodiscard]] bool ensureDiagnosticUnlitTriangle(
            GeometryLoweringPlan& plan, NativeResourceHandle& handle);
        void cacheWp985ContributionAtlas(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, const NativeDrawPacket& packet);
        void skip(ResourceLowerStatus status);

        NativeResourceBackend& mBackend;
        NativeResourceBudget mBudget;
        bool mResolveFrameTextures = true;
        std::array<GeometryEntry, MaxGeometryResidents> mGeometry {};
        std::array<TextureEntry, MaxTextureResidents> mTextures {};
        // Direct-mapped accelerators contain resident-array index + 1. Every
        // hit is validated against the strong pointer/modified-count key, so
        // collisions and stale slots fall back to the authoritative scan.
        std::array<std::uint16_t, GeometryFrontSlots> mGeometryFront {};
        std::array<std::uint16_t, TextureFrontSlots> mTextureFront {};
        std::size_t mGeometryScanLength = 0;
        std::size_t mTextureScanLength = 0;
        std::size_t mGeometryEvictionCursor = 0;
        std::size_t mTextureEvictionCursor = 0;
        std::vector<NativeWorldVertex> mStagedVertices;
        std::vector<std::uint32_t> mStagedPixels;
        NativeResourceHandle mDiagnosticTexture = InvalidNativeResource;
        NativeResourceHandle mDiagnosticTriangle = InvalidNativeResource;
        NativeResourceHandle mDiagnosticUnlitTriangle = InvalidNativeResource;
        static constexpr std::size_t Wp985MaximumContributionAtlasEntries = 64;
        std::array<Wp985ContributionAtlasEntry,
            Wp985MaximumContributionAtlasEntries> mWp985ContributionAtlasEntries {};
        std::size_t mWp985ContributionAtlasEntryCount = 0;
        std::size_t mWp985ContributionAtlasObservedCount = 0;
        std::uint16_t mWp985ContributionAtlasEpoch = 0;
        std::uint16_t mWp986IdentityOverlayEpoch = 0;
        NativeResourceSinkStats mStats {};
        ResourceLowerStatus mLastResourceStatus = ResourceLowerStatus::Ready;
    };
}
