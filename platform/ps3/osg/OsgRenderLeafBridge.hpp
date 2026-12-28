#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include <osg/Array>
#include <osg/Referenced>
#include <osgUtil/RenderBin>

#include "../renderer/NativeWorldBackend.hpp"

namespace osg
{
    class Geometry;
    class Material;
    class PrimitiveSet;
    class Program;
    class State;
    class StateSet;
    class Texture2D;
}

namespace osgUtil
{
    class RenderLeaf;
}

namespace OpenMWPS3::OSG
{
    struct FirstPersonExtractionContext;
    using Renderer::CullMode;
    using Renderer::DepthCompare;
    using Renderer::FrontWinding;

    inline constexpr const char* WorldRenderBinName = "OpenMWPS3WorldBin";
    inline constexpr const char* Tes3mpRemoteActorStateSetName
        = "OpenMWPS3Tes3mpRemoteActor";
    inline constexpr const char* Tes3mpRemoteActorUpdatedStateSetName
        = "OpenMWPS3Tes3mpRemoteActorUpdated";
    inline constexpr const char* SkyEnvironmentStateSetName
        = "OpenMWPS3SkyEnvironment";
    inline constexpr const char* TerrainBaseEnvironmentStateSetName
        = "OpenMWPS3TerrainBaseEnvironment";
    inline constexpr const char* TerrainWeightedBaseEnvironmentStateSetName
        = "OpenMWPS3TerrainWeightedBaseEnvironment";
    inline constexpr const char* TerrainBlendEnvironmentStateSetName
        = "OpenMWPS3TerrainBlendEnvironment";
    inline constexpr const char* TerrainBlendContractEnvironmentStateSetName
        = "OpenMWPS3TerrainBlendContractEnvironment";
    inline constexpr const char* TerrainBlendThirdLayerEnvironmentStateSetName
        = "OpenMWPS3TerrainBlendEnvironmentLayer3";
    inline constexpr const char* TerrainBlendFourthLayerEnvironmentStateSetName
        = "OpenMWPS3TerrainBlendEnvironmentLayer4";
    inline constexpr const char* WaterEnvironmentStateSetName
        = "OpenMWPS3WaterEnvironment";

    enum class EnvironmentRouteCategory : std::uint8_t
    {
        None,
        Sky,
        TerrainBase,
        TerrainBlend,
    };

    enum class ColorArrayFormat : std::uint8_t
    {
        None,
        Float4,
        UnsignedByte4,
    };

    struct ResolvedShadowBinding
    {
        std::uint64_t textureIdentity = 0;
        std::uint32_t sourceTextureUnit = 0;
        const osg::Texture2D* texture = nullptr;
        std::array<float, 16> matrix {};
    };

    enum class RejectReason : std::uint8_t
    {
        None,
        InvalidStateStack,
        UnsupportedBinCallback,
        NullLeaf,
        MissingStateGraph,
        DynamicDrawable,
        UnsupportedDrawable,
        DrawableCallback,
        MissingMatrices,
        MissingPositions,
        UnsupportedPositionArray,
        MissingNormals,
        UnsupportedNormalArray,
        MissingTexCoords,
        UnsupportedTexCoordArray,
        UnsupportedColorArray,
        MissingBaseTexture,
        UnsupportedBaseTexture,
        ExtraTextureUnit,
        MissingProgram,
        BlendingEnabled,
        AlphaTestEnabled,
        DepthWriteDisabled,
        UnsupportedDepthFunction,
        InvalidViewport,
        InvalidScissor,
        MissingPrimitives,
        UnsupportedPrimitiveMode,
        UnsupportedPrimitiveType,
        InvalidPrimitiveRange,
        IndexOutOfRange,
        SinkRejected,
        DiagnosticRouteSuppressed,
        UnsupportedBlendFunction,
        MissingBlendTexture,
        UnsupportedBlendTexture,
        UnsupportedSkyPass,
        MissingSkyOpacity,
        UnsupportedParticleSystem,
        FirstPersonTargetUnavailable,
        FirstPersonViewMismatch,
        FirstPersonTraversalFailed,
    };

    struct Rejection
    {
        RejectReason reason = RejectReason::None;
        const osgUtil::RenderLeaf* leaf = nullptr;
        const osgUtil::RenderBin* bin = nullptr;
        std::uint32_t primitiveSet = 0;
        bool wp1128TargetTree = false;
    };

    struct ResolvedDraw
    {
        std::uint64_t sequence = 0;
        std::uint64_t meshIdentity = 0;
        std::uint64_t materialIdentity = 0;
        std::uint64_t textureIdentity = 0;
        std::uint64_t blendTextureIdentity = 0;
        std::uint64_t programIdentity = 0;
        std::uint32_t traversalOrder = 0;
        std::uint32_t primitiveSet = 0;
        std::uint32_t first = 0;
        std::uint32_t count = 0;
        std::uint64_t activeTextureUnitMask = 0;
        std::uint8_t shadowBindingCount = 0;
        std::uint8_t shadowSamplerUniformMask = 0;
        std::uint8_t shadowSamplerValueMask = 0;
        std::uint8_t shadowMatrixUniformMask = 0;
        std::uint8_t shadowMatrixValueMask = 0;
        std::uint8_t shadowPublishedMatrixMask = 0;
        std::uint8_t shadowTextureMask = 0;
        int binNumber = 0;
        bool indexed = false;
        bool depthTest = false;
        bool depthWrite = true;
        std::uint8_t colorWriteMask = Renderer::ColorWriteAll;
        bool cullFace = false;
        DepthCompare depthCompare = DepthCompare::Less;
        Renderer::NativeBlendMode blendMode
            = Renderer::NativeBlendMode::Disabled;
        CullMode cullMode = CullMode::None;
        FrontWinding frontWinding = FrontWinding::CounterClockwise;
        float depthNear = 0.f;
        float depthFar = 1.f;
        std::array<Renderer::NativeWorldLight, 8> lights {};
        std::uint8_t lightCount = 0;
        float emissiveMultiplier = 1.f;
        float specularStrength = 1.f;
        float alphaRef = 0.f;
        bool alphaTest = false;
        bool simpleWater = false;
        // Set only by the finite shader sink after the exact captured
        // untextured program and its white diffuse inputs have been checked.
        bool constantWhiteDiffuse = false;
        bool singleTraversal = false;
        bool particle = false;
        bool wp1128TargetTree = false;
        std::uint8_t skyPass = 0xffU;
        float skyOpacity = 1.f;
        std::array<float, 4> moonBlend {};
        std::array<float, 4> atmosphereFade {};
        bool tes3mpRemoteActor = false;
        bool tes3mpRemoteActorUpdated = false;
        bool tes3mpRemoteActorDiagnosticHighlight = false;
        bool tes3mpRemoteActorDiagnosticPreserveRasterState = false;
        bool tes3mpRemoteActorDiagnosticPreserveSourceTexture = false;
        bool tes3mpRemoteActorDiagnosticPreserveMaterial = false;
        EnvironmentRouteCategory environmentRoute
            = EnvironmentRouteCategory::None;
        bool singlePlayerWorldDiagnosticBoundsTransform = false;
        bool singlePlayerWorldDiagnosticTriangle = false;
        bool singlePlayerWorldDiagnosticUnlitColor = false;
        bool singlePlayerWorldDiagnosticWorldVertexConstantFragment = false;
        bool singlePlayerWorldDiagnosticWorldVertexLightingFragment = false;
        bool singlePlayerWorldDiagnosticWorldPositionConstantColor = false;
        bool singlePlayerWorldDiagnosticWorldPositionVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldSignatureVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldInputVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldViewPositionVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldShadow0VertexColor = false;
        bool singlePlayerWorldDiagnosticWorldShadow1VertexColor = false;
        bool singlePlayerWorldDiagnosticWorldShadow2VertexColor = false;
        bool singlePlayerWorldDiagnosticWorldSecondaryVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldViewShadowsVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor = false;
        bool singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor = false;
        Renderer::NativeViewport viewport {};
        Renderer::NativeScissor scissor {};
        ColorArrayFormat colorFormat = ColorArrayFormat::None;
        const osg::Geometry* geometry = nullptr;
        const osg::PrimitiveSet* primitives = nullptr;
        const osg::Vec3Array* positions = nullptr;
        const osg::Vec3Array* normals = nullptr;
        const osg::Vec2Array* texCoords = nullptr;
        const osg::Array* colors = nullptr;
        const osg::Material* material = nullptr;
        const osg::Texture2D* baseTexture = nullptr;
        const osg::Texture2D* blendTexture = nullptr;
        const osg::Program* program = nullptr;
        std::array<ResolvedShadowBinding, 3> shadowBindings {};
        std::array<float, 16> projection {};
        std::array<float, 16> modelView {};
        std::array<float, 16> textureMatrix {};
        std::array<float, 16> blendTextureMatrix {};
        Renderer::NativeWorldFrameState frameState {};
    };

    [[nodiscard]] std::uint64_t resolvedDrawMatrixHash(
        const ResolvedDraw& draw) noexcept;
    [[nodiscard]] std::uint64_t resolvedDrawProjectionHash(
        const ResolvedDraw& draw) noexcept;

    struct ExtractionStats
    {
        bool passed = false;
        bool aborted = false;
        std::uint32_t binsVisited = 0;
        std::uint32_t unsupportedBins = 0;
        std::uint32_t routedCallbackBins = 0;
        std::uint32_t singleTraversalBins = 0;
        std::uint32_t singleTraversalLeaves = 0;
        std::uint32_t opaqueDepthSnapshots = 0;
        std::uint32_t firstPersonBins = 0;
        std::uint32_t firstPersonColorLeaves = 0;
        std::uint32_t firstPersonDepthLeaves = 0;
        std::uint32_t particleSystems = 0;
        std::uint32_t emptyParticleSystems = 0;
        std::uint32_t leavesVisited = 0;
        std::uint32_t leavesRejected = 0;
        std::uint32_t drawsEmitted = 0;
        std::uint32_t stereoLeftDrawsEmitted = 0;
        std::uint32_t stereoRightDrawsEmitted = 0;
        std::uint32_t untaggedDrawsEmitted = 0;
        std::uint32_t skyLeavesVisited = 0;
        std::uint32_t skyLeavesRejected = 0;
        std::uint32_t skyDrawsEmitted = 0;
        RejectReason skyLastReject = RejectReason::None;
        std::array<RejectReason, 8> skyRejectReasons {};
        std::uint32_t skyRejectReasonCount = 0;
        std::uint32_t terrainBaseLeavesVisited = 0;
        std::uint32_t terrainBaseLeavesRejected = 0;
        std::uint32_t terrainBaseDrawsEmitted = 0;
        RejectReason terrainBaseLastReject = RejectReason::None;
        std::uint32_t terrainBlendLeavesVisited = 0;
        std::uint32_t terrainBlendLeavesRejected = 0;
        std::uint32_t terrainBlendDrawsEmitted = 0;
        RejectReason terrainBlendLastReject = RejectReason::None;
    };

    class ResolvedDrawSink
    {
    public:
        virtual ~ResolvedDrawSink() = default;
        virtual bool emit(const ResolvedDraw& draw) = 0;
        virtual void reject(const Rejection& rejection) = 0;
    };

    ExtractionStats extractRenderBin(osgUtil::RenderBin& root, osg::State& state,
        osgUtil::RenderLeaf*& previous, ResolvedDrawSink& sink,
        const osgUtil::RenderBin::DrawCallback* rootCallback = nullptr,
        const FirstPersonExtractionContext* firstPerson = nullptr);

    // The caller owns the returned prototype for the application lifetime and
    // may unregister it with osgUtil::RenderBin::removeRenderBinPrototype().
    osg::ref_ptr<osgUtil::RenderBin> installWorldRenderBinPrototype(ResolvedDrawSink& sink);
    void routeToWorldRenderBin(osg::StateSet& stateSet);

    class RenderBinDrawCallback final : public osgUtil::RenderBin::DrawCallback
    {
    public:
        explicit RenderBinDrawCallback(ResolvedDrawSink& sink)
            : mSink(sink)
        {
        }

        void drawImplementation(
            osgUtil::RenderBin* bin, osg::RenderInfo& renderInfo, osgUtil::RenderLeaf*& previous) override;

        [[nodiscard]] const ExtractionStats& lastStats() const { return mLastStats; }

    protected:
        ~RenderBinDrawCallback() override = default;

    private:
        ResolvedDrawSink& mSink;
        ExtractionStats mLastStats {};
    };
}
