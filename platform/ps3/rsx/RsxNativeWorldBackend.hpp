#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

#include <rsx/rsx.h>

#include "../renderer/NativeWorldBackend.hpp"
#include "../renderer/WorldFragmentState.hpp"
#include "../renderer/StereoDrawRoutingPolicy.hpp"

namespace OpenMWPS3::Rsx
{
    enum class ObservedRsxSurfaceKind : std::uint8_t
    {
        Unknown,
        MainDisplay,
        ShadowCascade,
        StereoEye,
        OffscreenColor,
    };

    struct RsxFrameTextureSurface
    {
        std::uint32_t offset = 0;
        std::uint32_t pitch = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        bool depth = false;
    };

    struct RsxDrawSurface
    {
        std::uint32_t colorOffset = 0;
        std::uint32_t colorPitch = 0;
        std::uint32_t depthOffset = 0;
        std::uint32_t depthPitch = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;

        bool operator==(const RsxDrawSurface&) const = default;
    };

    struct RsxNativeWorldStats
    {
        std::uint32_t geometryUploads = 0;
        std::uint32_t geometryReleases = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t textureReleases = 0;
        std::uint32_t frameTextureRegistrations = 0;
        std::uint32_t frameTextureLookups = 0;
        std::uint32_t frameTextureHits = 0;
        std::uint32_t frameTextureMisses = 0;
        std::uint32_t drawsSubmitted = 0;
        std::uint32_t worldDrawsSubmitted = 0;
        std::uint32_t terrainBaseDrawsSubmitted = 0;
        std::uint32_t terrainBlendDrawsSubmitted = 0;
        std::uint32_t shadowDrawsSubmitted = 0;
        std::uint32_t uiDrawsSubmitted = 0;
        std::uint32_t diagnosticUnlitDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldVertexConstantFragmentDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldVertexLightingFragmentDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldPositionConstantColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldPositionVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldSignatureVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldInputVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldViewPositionVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldShadow0VertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldShadow1VertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldShadow2VertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldSecondaryVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldViewShadowsVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldGlobalAmbientVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldMaterialAmbientVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldAmbientEmissionVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted = 0;
        std::uint32_t diagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted = 0;
        std::uint32_t drawsRejected = 0;
        std::uint32_t shadowCascadePasses = 0;
        std::uint32_t submissionFlushes = 0;
        std::uint32_t submissionStalls = 0;
        std::uint32_t constantStateUpdates = 0;
        std::uint32_t constantStateReuses = 0;
        std::uint32_t packetBoundaryRotations = 0;
        std::uint32_t resourceRetirements = 0;
        std::uint32_t retirementFences = 0;
        std::uint32_t retirementReclaims = 0;
        std::uint32_t retirementStalls = 0;
        std::uint32_t stereoRoutePlans = 0;
        std::uint32_t stereoRouteRejections = 0;
        std::uint32_t stereoDrawsClipped = 0;
        std::uint32_t eyeSurfaceBinds = 0;
        std::uint32_t uiEyeDuplications = 0;
        std::uint32_t fixedUiAuthoritativeDuplications = 0;
        std::uint32_t fixedUiRedundantSuppressions = 0;
        std::uint32_t stereoUiMrtDraws = 0;
        std::uint32_t stereoUiDrawsSaved = 0;
        std::uint32_t deferredStereoUiPackets = 0;
        std::uint32_t flushedStereoUiPackets = 0;
        std::uint32_t stereoUiFlushes = 0;
        std::uint32_t stereoUiQueueOverflows = 0;
        std::uint32_t leftEyePerspectiveDraws = 0;
        std::uint32_t rightEyePerspectiveDraws = 0;
        std::uint32_t leftEyeUiDraws = 0;
        std::uint32_t rightEyeUiDraws = 0;
        std::size_t residentGeometryBytes = 0;
        std::size_t residentTextureBytes = 0;
        std::size_t allocatedGeometryBytes = 0;
        std::size_t allocatedTextureBytes = 0;
    };

    class RsxNativeWorldBackend final : public Renderer::NativeResourceBackend
    {
    public:
        static constexpr std::size_t MaxGeometryResources = 577;
        // The corrected nearby view thrashes 127 world slots while using less
        // than 3 MiB. Allow 255 world entries without changing byte budgets or
        // taking the fixed UI reservation; retirement accounting still bounds
        // live plus in-flight texture allocations.
        static constexpr std::size_t MaxTextureResources = 385;
        // MyGUI owns bounded fixed-UI caches in the same backend. Keep those
        // slots plus the explicit cursor geometry/texture available even when
        // a newly streamed world fills its cache. The texture reservation also
        // includes MyGUI's existing dummy texture.
        static constexpr std::size_t ReservedUiGeometryResources = 129;
        static constexpr std::size_t ReservedUiTextureResources = 130;
        static constexpr std::size_t MaxWorldGeometryResources
            = MaxGeometryResources - ReservedUiGeometryResources;
        static constexpr std::size_t MaxWorldTextureResources
            = MaxTextureResources - ReservedUiTextureResources;
        static constexpr std::size_t MaxFrameTextures = 8;
        static constexpr std::size_t MaxDeferredStereoUiPackets = 256;
        static constexpr std::size_t RetirementEpochCount = 3;
        static constexpr std::size_t MaxWorldFragmentVariants = 8;
        static constexpr std::size_t Wp986IdentityPaletteSize = 8;
        static constexpr std::size_t MaxRetiredAllocations
            = MaxGeometryResources + MaxTextureResources;
        static constexpr std::size_t GeometryBudgetBytes = 64U * 1024U * 1024U;
        static constexpr std::size_t TextureBudgetBytes = 64U * 1024U * 1024U;
        static constexpr std::uint32_t SubmissionFlushDraws = 32;
        static constexpr std::uint32_t ShadowSubmissionStallDraws = 64;
        // A full WorldLit diagnostic upload includes six matrices, 32 light
        // vectors, material constants, and the vertex program itself. Reserve
        // enough room to keep that packet away from PSL1GHT's fragment jump.
        static constexpr std::uint32_t SubmissionPacketHeadroomWords = 2048;

        RsxNativeWorldBackend() = default;
        ~RsxNativeWorldBackend() override;

        RsxNativeWorldBackend(const RsxNativeWorldBackend&) = delete;
        RsxNativeWorldBackend& operator=(const RsxNativeWorldBackend&) = delete;

        bool initialize(gcmContextData* context);
        void shutdown();
        bool beginWorldFrame(std::uint16_t width, std::uint16_t height,
            const Renderer::NativeWorldFrameState& state, bool shadowSamplingEnabled = true);
        void endWorldFrame();
        bool configureStereoRouting(
            const std::array<RsxDrawSurface, 2>& eyeSurfaces,
            std::uint16_t logicalWidth, std::uint16_t logicalHeight);
        bool configureFramePackedRouting(
            const std::array<RsxDrawSurface, 2>& eyeSurfaces,
            std::uint16_t logicalWidth, std::uint16_t logicalHeight);
        void disableFramePackedRouting();
        void invalidateDrawSurfaceBinding();
        // A scoped hand pass may replace only the depth attachment of one view.
        // All other view routes fail until the owner restores the scene target.
        bool beginDepthSurfaceOverride(Renderer::NativeDrawTarget view,
            const RsxDrawSurface& surface, bool colorHasAlpha);
        void endDepthSurfaceOverride();
        void observeRsxSurface(ObservedRsxSurfaceKind kind,
            std::uint8_t index, std::uint32_t colorOffset,
            std::uint32_t colorPitch, std::uint32_t depthOffset,
            std::uint32_t depthPitch, std::uint16_t width,
            std::uint16_t height);
        bool beginShadowCascade(
            std::uint8_t cascadeIndex, std::uint16_t width, std::uint16_t height);
        void endShadowCascade();
        bool registerFrameTexture(const Renderer::NativeFrameTextureRequest& request,
            const RsxFrameTextureSurface& surface);
        void clearFrameTextures();

        bool updateWorldFrameState(
            const Renderer::NativeWorldFrameState& state) override;
        bool uploadGeometry(const Renderer::GeometryLoweringPlan& plan,
            std::span<const Renderer::NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices,
            Renderer::NativeResourceHandle& handle) override;
        bool uploadTexture(const Renderer::TextureLoweringPlan& plan,
            std::span<const std::uint32_t> argbPixels,
            Renderer::NativeResourceHandle& handle) override;
        Renderer::NativeResourceHandle resolveFrameTexture(
            const Renderer::NativeFrameTextureRequest& request) override;
        bool submit(const Renderer::NativeDrawPacket& packet) override;
        [[nodiscard]] Renderer::NativeBackendRejectReason
        lastRejectReason() const override
        {
            return mLastRejectReason;
        }
        void releaseGeometry(Renderer::NativeResourceHandle handle) override;
        void releaseTexture(Renderer::NativeResourceHandle handle) override;

        [[nodiscard]] bool initialized() const { return mInitialized; }
        [[nodiscard]] const RsxNativeWorldStats& stats() const { return mStats; }

    private:
        struct GeometryResource
        {
            void* vertices = nullptr;
            std::uint16_t* indices = nullptr;
            std::uint32_t vertexOffset = 0;
            std::uint32_t indexOffset = 0;
            std::uint32_t vertexCount = 0;
            std::uint32_t indexCount = 0;
            std::uint16_t generation = 0;
            std::size_t bytes = 0;
            Renderer::NativeResourceClass resourceClass
                = Renderer::NativeResourceClass::World;
            bool valid = false;
        };

        struct TextureResource
        {
            void* pixels = nullptr;
            std::uint32_t offset = 0;
            std::uint32_t pitch = 0;
            std::uint16_t width = 0;
            std::uint16_t height = 0;
            Renderer::NativeTextureEncoding encoding
                = Renderer::NativeTextureEncoding::Argb8;
            std::uint8_t mipLevels = 1;
            std::uint16_t generation = 0;
            std::size_t bytes = 0;
            Renderer::NativeResourceClass resourceClass
                = Renderer::NativeResourceClass::World;
            bool depth = false;
            bool owned = false;
            bool valid = false;
        };

        struct FrameTextureEntry
        {
            Renderer::NativeFrameTextureRequest request {};
            Renderer::NativeResourceHandle handle = Renderer::InvalidNativeResource;
            bool valid = false;
        };

        struct RetiredAllocation
        {
            void* primary = nullptr;
            void* secondary = nullptr;
            std::size_t geometryBytes = 0;
            std::size_t textureBytes = 0;
        };

        struct RetirementEpoch
        {
            volatile std::uint32_t* labelAddress = nullptr;
            std::array<RetiredAllocation, MaxRetiredAllocations> allocations {};
            std::size_t count = 0;
            std::uint32_t expectedFence = 0;
            std::uint32_t nextFence = 1;
            bool inFlight = false;
        };

        struct WorldFragmentVariant
        {
            std::uint32_t* microcode = nullptr;
            std::uint32_t offset = 0;
            Renderer::WorldFragmentKey key {};
            bool prepared = false;
        };

        struct TerrainFragmentEpoch
        {
            std::uint32_t* microcode = nullptr;
            std::uint32_t offset = 0;
            bool prepared = false;
        };

        struct DiagnosticIdentityFragmentVariant
        {
            std::uint32_t* microcode = nullptr;
            std::uint32_t offset = 0;
        };

        static Renderer::NativeResourceHandle makeHandle(
            std::size_t index, std::uint16_t generation);
        static bool decodeHandle(Renderer::NativeResourceHandle handle,
            std::size_t limit, std::size_t& index, std::uint16_t& generation);
        static std::uint16_t nextGeneration(std::uint16_t generation);

        GeometryResource* geometry(Renderer::NativeResourceHandle handle);
        const GeometryResource* geometry(Renderer::NativeResourceHandle handle) const;
        TextureResource* texture(Renderer::NativeResourceHandle handle);
        const TextureResource* texture(Renderer::NativeResourceHandle handle) const;
        bool bindTexture(rsxProgramAttrib* sampler, const TextureResource& resource,
            Renderer::NativeWrapMode wrapS, Renderer::NativeWrapMode wrapT,
            Renderer::NativeFilterMode minFilter, Renderer::NativeFilterMode magFilter,
            float maxAnisotropy, float lodBias);
        bool initializeRetirementEpochs();
        bool queueRetirement(const RetiredAllocation& allocation);
        void reclaimCompletedRetirements();
        void reclaimEpoch(RetirementEpoch& epoch);
        void forceRetirementProgress();
        void freeRetiredAllocation(const RetiredAllocation& allocation);
        bool retirementBudgetAvailable(std::size_t geometryBytes, std::size_t textureBytes);
        bool submitUi(const Renderer::NativeDrawPacket& packet,
            bool stereoMrt = false);
        bool submitWorld(const Renderer::NativeDrawPacket& packet);
        bool submitTerrainBase(const Renderer::NativeDrawPacket& packet);
        bool submitTerrainBlend(const Renderer::NativeDrawPacket& packet);
        bool submitSky(const Renderer::NativeDrawPacket& packet);
        bool submitShadowCaster(const Renderer::NativeDrawPacket& packet);
        void traceWp972RsxWorldDraw(
            const Renderer::NativeDrawPacket& packet) const;
        bool selectWorldFragmentVariant(const Renderer::NativeDrawPacket& packet);
        void releaseWorldFragmentVariants();
        void rejectDraw();
        void acceptDraw(ShaderPack::ProgramId program);
        bool submitRouted(const Renderer::NativeDrawPacket& packet,
            Renderer::StereoDrawKind kind);
        bool deferStereoUi(const Renderer::NativeDrawPacket& packet);
        void flushDeferredStereoUi();
        bool bindDrawTarget(Renderer::NativeDrawTarget target);
        bool bindSurface(const RsxDrawSurface& surface, bool colorHasAlpha = false);
        bool bindStereoUiMrtSurface();
        static bool isValid(const RsxDrawSurface& surface);

        gcmContextData* mContext = nullptr;
        rsxVertexProgram* mVertexProgram = nullptr;
        rsxFragmentProgram* mFragmentProgram = nullptr;
        void* mVertexMicrocode = nullptr;
        std::array<std::array<WorldFragmentVariant, MaxWorldFragmentVariants>,
            RetirementEpochCount> mWorldFragmentVariants {};
        std::size_t mWorldFragmentMicrocodeBytes = 0;
        std::size_t mActiveWorldFragmentEpoch = 0;
        std::size_t mWorldFragmentVariantCount = 0;
        std::size_t mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        rsxProgramAttrib* mPositionAttribute = nullptr;
        rsxProgramAttrib* mNormalAttribute = nullptr;
        rsxProgramAttrib* mTexcoordAttribute = nullptr;
        rsxProgramAttrib* mColorAttribute = nullptr;
        rsxProgramAttrib* mDiffuseSampler = nullptr;
        std::array<rsxProgramAttrib*, 3> mShadowSamplers {};
        rsxProgramConst* mModelViewProjection = nullptr;
        rsxProgramConst* mModelView = nullptr;
        rsxProgramConst* mTextureMatrix = nullptr;
        std::array<rsxProgramConst*, 3> mShadowMatrices {};
        std::array<rsxProgramConst*, 8> mLightPosition {};
        std::array<rsxProgramConst*, 8> mLightAmbient {};
        std::array<rsxProgramConst*, 8> mLightDiffuse {};
        std::array<rsxProgramConst*, 8> mLightSpecular {};
        std::array<rsxProgramConst*, 8> mLightAttenuation {};
        rsxProgramConst* mPointLightCount = nullptr;
        rsxProgramConst* mMaterialAmbient = nullptr;
        rsxProgramConst* mMaterialDiffuse = nullptr;
        rsxProgramConst* mMaterialEmission = nullptr;
        rsxProgramConst* mMaterialSpecular = nullptr;
        rsxProgramConst* mMaterialShininess = nullptr;
        rsxProgramConst* mGlobalAmbient = nullptr;
        rsxProgramConst* mEmissiveMultiplier = nullptr;
        rsxProgramConst* mSpecularStrength = nullptr;
        rsxProgramConst* mFogColor = nullptr;
        rsxProgramConst* mFogStart = nullptr;
        rsxProgramConst* mFogScale = nullptr;
        rsxProgramConst* mMaximumShadowDistance = nullptr;
        rsxProgramConst* mShadowFadeStart = nullptr;
        rsxProgramConst* mShadowDepthBias = nullptr;
        rsxProgramConst* mShadowCompareSign = nullptr;
        rsxProgramConst* mShadowContribution = nullptr;
        rsxProgramConst* mAlphaRef = nullptr;
        rsxProgramConst* mAlphaTestEnabled = nullptr;
        rsxProgramConst* mAmbientFloor = nullptr;
        rsxVertexProgram* mTerrainVertexProgram = nullptr;
        rsxFragmentProgram* mTerrainFragmentProgram = nullptr;
        void* mTerrainVertexMicrocode = nullptr;
        std::array<TerrainFragmentEpoch, RetirementEpochCount>
            mTerrainFragmentEpochs {};
        std::size_t mTerrainFragmentMicrocodeBytes = 0;
        rsxProgramAttrib* mTerrainPositionAttribute = nullptr;
        rsxProgramAttrib* mTerrainNormalAttribute = nullptr;
        rsxProgramAttrib* mTerrainTexcoordAttribute = nullptr;
        rsxProgramAttrib* mTerrainColorAttribute = nullptr;
        rsxProgramAttrib* mTerrainDiffuseSampler = nullptr;
        rsxProgramConst* mTerrainModelViewProjection = nullptr;
        rsxProgramConst* mTerrainModelView = nullptr;
        rsxProgramConst* mTerrainTextureMatrix = nullptr;
        std::array<rsxProgramConst*, 8> mTerrainLightPosition {};
        std::array<rsxProgramConst*, 8> mTerrainLightAmbient {};
        std::array<rsxProgramConst*, 8> mTerrainLightDiffuse {};
        std::array<rsxProgramConst*, 8> mTerrainLightSpecular {};
        std::array<rsxProgramConst*, 8> mTerrainLightAttenuation {};
        rsxProgramConst* mTerrainPointLightCount = nullptr;
        rsxProgramConst* mTerrainMaterialEmission = nullptr;
        rsxProgramConst* mTerrainMaterialSpecular = nullptr;
        rsxProgramConst* mTerrainMaterialShininess = nullptr;
        rsxProgramConst* mTerrainGlobalAmbient = nullptr;
        rsxProgramConst* mTerrainFogColor = nullptr;
        rsxProgramConst* mTerrainFogStart = nullptr;
        rsxProgramConst* mTerrainFogScale = nullptr;
        rsxVertexProgram* mTerrainBlendVertexProgram = nullptr;
        rsxFragmentProgram* mTerrainBlendFragmentProgram = nullptr;
        void* mTerrainBlendVertexMicrocode = nullptr;
        std::array<TerrainFragmentEpoch, RetirementEpochCount>
            mTerrainBlendFragmentEpochs {};
        std::size_t mTerrainBlendFragmentMicrocodeBytes = 0;
        rsxProgramAttrib* mTerrainBlendPositionAttribute = nullptr;
        rsxProgramAttrib* mTerrainBlendNormalAttribute = nullptr;
        rsxProgramAttrib* mTerrainBlendTexcoordAttribute = nullptr;
        rsxProgramAttrib* mTerrainBlendColorAttribute = nullptr;
        rsxProgramAttrib* mTerrainBlendDiffuseSampler = nullptr;
        rsxProgramAttrib* mTerrainBlendMapSampler = nullptr;
        rsxProgramConst* mTerrainBlendModelViewProjection = nullptr;
        rsxProgramConst* mTerrainBlendModelView = nullptr;
        rsxProgramConst* mTerrainBlendTextureMatrix = nullptr;
        rsxProgramConst* mTerrainBlendMapTextureMatrix = nullptr;
        std::array<rsxProgramConst*, 8> mTerrainBlendLightPosition {};
        std::array<rsxProgramConst*, 8> mTerrainBlendLightAmbient {};
        std::array<rsxProgramConst*, 8> mTerrainBlendLightDiffuse {};
        std::array<rsxProgramConst*, 8> mTerrainBlendLightSpecular {};
        std::array<rsxProgramConst*, 8> mTerrainBlendLightAttenuation {};
        rsxProgramConst* mTerrainBlendPointLightCount = nullptr;
        rsxProgramConst* mTerrainBlendMaterialEmission = nullptr;
        rsxProgramConst* mTerrainBlendMaterialSpecular = nullptr;
        rsxProgramConst* mTerrainBlendMaterialShininess = nullptr;
        rsxProgramConst* mTerrainBlendGlobalAmbient = nullptr;
        rsxProgramConst* mTerrainBlendFogColor = nullptr;
        rsxProgramConst* mTerrainBlendFogStart = nullptr;
        rsxProgramConst* mTerrainBlendFogScale = nullptr;
        rsxVertexProgram* mSkyVertexProgram = nullptr;
        rsxFragmentProgram* mSkyFragmentProgram = nullptr;
        void* mSkyVertexMicrocode = nullptr;
        std::uint32_t* mSkyFragmentMicrocode = nullptr;
        std::uint32_t mSkyFragmentMicrocodeOffset = 0;
        rsxFragmentProgram* mDiagnosticWposDepthFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticWposDepthFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticWposDepthFragmentMicrocodeOffset = 0;
        rsxFragmentProgram* mDiagnosticWposDepthCenteredFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticWposDepthCenteredFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticWposDepthCenteredFragmentMicrocodeOffset = 0;
        rsxFragmentProgram* mDiagnosticCloudFragmentInputsProgram = nullptr;
        std::array<std::uint32_t*, 4>
            mDiagnosticCloudFragmentInputsMicrocodes {};
        std::array<std::uint32_t, 4>
            mDiagnosticCloudFragmentInputsMicrocodeOffsets {};
        std::size_t mDiagnosticCloudFragmentInputsMicrocodeBytes = 0;
        rsxProgramAttrib* mDiagnosticCloudFragmentInputsDiffuseSampler = nullptr;
        rsxProgramConst* mDiagnosticCloudFragmentInputsSelector = nullptr;
        rsxFragmentProgram* mDiagnosticCloudFinalOutputProgram = nullptr;
        std::uint32_t* mDiagnosticCloudFinalOutputMicrocode = nullptr;
        std::uint32_t mDiagnosticCloudFinalOutputMicrocodeOffset = 0;
        rsxProgramAttrib* mDiagnosticCloudFinalOutputDiffuseSampler = nullptr;
        rsxProgramAttrib* mSkyPositionAttribute = nullptr;
        rsxProgramAttrib* mSkyTexcoordAttribute = nullptr;
        rsxProgramAttrib* mSkyColorAttribute = nullptr;
        rsxProgramAttrib* mSkyDiffuseSampler = nullptr;
        rsxProgramConst* mSkyModelViewProjection = nullptr;
        rsxProgramConst* mSkyTextureMatrix = nullptr;
        rsxProgramConst* mSkyMaterialEmission = nullptr;
        rsxProgramConst* mSkyFogColor = nullptr;
        rsxProgramConst* mSkyParameters = nullptr;
        rsxVertexProgram* mShadowVertexProgram = nullptr;
        rsxFragmentProgram* mShadowFragmentProgram = nullptr;
        void* mShadowVertexMicrocode = nullptr;
        std::uint32_t* mShadowFragmentMicrocode = nullptr;
        std::uint32_t mShadowFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mShadowPositionAttribute = nullptr;
        rsxProgramAttrib* mShadowTexcoordAttribute = nullptr;
        rsxProgramAttrib* mShadowColorAttribute = nullptr;
        rsxProgramAttrib* mShadowDiffuseSampler = nullptr;
        rsxProgramConst* mShadowModelViewProjection = nullptr;
        rsxProgramConst* mShadowTextureMatrix = nullptr;
        rsxProgramConst* mShadowMaterialAlpha = nullptr;
        rsxVertexProgram* mUiVertexProgram = nullptr;
        rsxFragmentProgram* mUiFragmentProgram = nullptr;
        rsxFragmentProgram* mUiStereoMrtFragmentProgram = nullptr;
        void* mUiVertexMicrocode = nullptr;
        std::uint32_t* mUiFragmentMicrocode = nullptr;
        std::uint32_t mUiFragmentMicrocodeOffset = 0;
        std::uint32_t* mUiStereoMrtFragmentMicrocode = nullptr;
        std::uint32_t mUiStereoMrtFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mUiPositionAttribute = nullptr;
        rsxProgramAttrib* mUiTexcoordAttribute = nullptr;
        rsxProgramAttrib* mUiColorAttribute = nullptr;
        rsxProgramAttrib* mUiDiffuseSampler = nullptr;
        rsxProgramAttrib* mUiStereoMrtDiffuseSampler = nullptr;
        rsxProgramConst* mUiTextureMatrix = nullptr;
        rsxVertexProgram* mDiagnosticWorldPositionConstantColorVertexProgram = nullptr;
        void* mDiagnosticWorldPositionConstantColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPositionConstantColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPositionConstantColorTexcoordAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldPositionConstantColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldPositionConstantColorTextureMatrix = nullptr;
        rsxVertexProgram* mDiagnosticWorldPositionVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldPositionVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPositionVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPositionVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPositionVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldPositionVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldPositionVertexColorTextureMatrix = nullptr;
        rsxVertexProgram* mDiagnosticWorldSignatureVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldSignatureVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSignatureVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSignatureVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSignatureVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSignatureVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldSignatureVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldSignatureVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldSignatureVertexColorTextureMatrix = nullptr;
        std::array<rsxProgramConst*, 3>
            mDiagnosticWorldSignatureVertexColorShadowMatrices {};
        rsxVertexProgram* mDiagnosticWorldInputVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldInputVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldInputVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldInputVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldInputVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldInputVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldInputVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldInputVertexColorTextureMatrix = nullptr;
        rsxVertexProgram* mDiagnosticWorldViewPositionVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldViewPositionVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewPositionVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewPositionVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewPositionVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewPositionVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldViewPositionVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldViewPositionVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldViewPositionVertexColorTextureMatrix = nullptr;
        rsxVertexProgram* mDiagnosticWorldShadow0VertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldShadow0VertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow0VertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow0VertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow0VertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow0VertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow0VertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow0VertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow0VertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow0VertexColorShadowMatrix0 = nullptr;
        rsxVertexProgram* mDiagnosticWorldShadow1VertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldShadow1VertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow1VertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow1VertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow1VertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow1VertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow1VertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow1VertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow1VertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow1VertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow1VertexColorShadowMatrix1 = nullptr;
        rsxVertexProgram* mDiagnosticWorldShadow2VertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldShadow2VertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow2VertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow2VertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow2VertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldShadow2VertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldShadow2VertexColorShadowMatrix2 = nullptr;
        rsxVertexProgram* mDiagnosticWorldSecondaryVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldSecondaryVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSecondaryVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSecondaryVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSecondaryVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldSecondaryVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldSecondaryVertexColorShadowMatrix2 = nullptr;
        rsxVertexProgram* mDiagnosticWorldViewShadowsVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldViewShadowsVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewShadowsVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewShadowsVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldViewShadowsVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldViewShadowsVertexColorShadowMatrix2 = nullptr;
        rsxVertexProgram* mDiagnosticWorldGlobalAmbientVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldGlobalAmbientVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldGlobalAmbientVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix2 = nullptr;
        rsxProgramConst* mDiagnosticWorldGlobalAmbientVertexColorGlobalAmbient = nullptr;
        rsxVertexProgram* mDiagnosticWorldMaterialAmbientVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldMaterialAmbientVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldMaterialAmbientVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix2 = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorGlobalAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldMaterialAmbientVertexColorMaterialAmbient = nullptr;
        rsxVertexProgram* mDiagnosticWorldAmbientEmissionVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldAmbientEmissionVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldAmbientEmissionVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix2 = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorGlobalAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorMaterialAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorMaterialEmission = nullptr;
        rsxProgramConst* mDiagnosticWorldAmbientEmissionVertexColorEmissiveMultiplier = nullptr;
        rsxVertexProgram* mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldDirectionalDiffuseVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix2 = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorLightPosition0 = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorLightDiffuse0 = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorGlobalAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorMaterialAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorMaterialDiffuse = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorMaterialEmission = nullptr;
        rsxProgramConst* mDiagnosticWorldDirectionalDiffuseVertexColorEmissiveMultiplier = nullptr;
        rsxVertexProgram* mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram = nullptr;
        void* mDiagnosticWorldPointLightPrimaryVertexColorVertexMicrocode = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute = nullptr;
        rsxProgramAttrib* mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorModelViewProjection = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorModelView = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorTextureMatrix = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix0 = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix1 = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix2 = nullptr;
        std::array<rsxProgramConst*, 8> mDiagnosticWorldPointLightPrimaryVertexColorLightPosition {};
        std::array<rsxProgramConst*, 8> mDiagnosticWorldPointLightPrimaryVertexColorLightAmbient {};
        std::array<rsxProgramConst*, 8> mDiagnosticWorldPointLightPrimaryVertexColorLightDiffuse {};
        std::array<rsxProgramConst*, 8> mDiagnosticWorldPointLightPrimaryVertexColorLightAttenuation {};
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorPointLightCount = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorGlobalAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorMaterialAmbient = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorMaterialDiffuse = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorMaterialEmission = nullptr;
        rsxProgramConst* mDiagnosticWorldPointLightPrimaryVertexColorEmissiveMultiplier = nullptr;
        rsxFragmentProgram* mDiagnosticConstantMagentaFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticConstantMagentaFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticConstantMagentaFragmentMicrocodeOffset = 0;
        rsxFragmentProgram* mDiagnosticTerrainFixedUvFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticTerrainFixedUvFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticTerrainFixedUvFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mDiagnosticTerrainFixedUvDiffuseSampler = nullptr;
        rsxFragmentProgram* mDiagnosticTerrainInterpolatedUvFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticTerrainInterpolatedUvFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticTerrainInterpolatedUvFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mDiagnosticTerrainInterpolatedUvDiffuseSampler = nullptr;
        rsxFragmentProgram* mDiagnosticConstantGreenFragmentProgram = nullptr;
        std::uint32_t* mDiagnosticConstantGreenFragmentMicrocode = nullptr;
        std::uint32_t mDiagnosticConstantGreenFragmentMicrocodeOffset = 0;
        rsxFragmentProgram* mDiagnosticConstantColorFragmentProgram = nullptr;
        rsxProgramConst* mDiagnosticConstantColor = nullptr;
        std::array<DiagnosticIdentityFragmentVariant,
            Wp986IdentityPaletteSize> mDiagnosticIdentityFragmentVariants {};
        std::array<GeometryResource, MaxGeometryResources> mGeometry {};
        std::array<TextureResource, MaxTextureResources> mTextures {};
        std::array<FrameTextureEntry, MaxFrameTextures> mFrameTextures {};
        std::array<RetirementEpoch, RetirementEpochCount> mRetirementEpochs {};
        RsxNativeWorldStats mStats {};
        std::array<Renderer::NativeDrawPacket,
            MaxDeferredStereoUiPackets> mDeferredStereoUiPackets {};
        std::size_t mDeferredStereoUiPacketCount = 0;
        std::size_t mAllocatedGeometryBytes = 0;
        std::size_t mAllocatedTextureBytes = 0;
        std::size_t mWorldGeometryResources = 0;
        std::size_t mWorldTextureResources = 0;
        std::size_t mCurrentRetirementEpoch = 0;
        std::size_t mLastSealedRetirementEpoch = 0;
        std::uint32_t mRetirementFinishReference = 0x13080001U;
        std::uint16_t mFrameWidth = 0;
        std::uint16_t mFrameHeight = 0;
        std::uint16_t mWorldFrameWidth = 0;
        std::uint16_t mWorldFrameHeight = 0;
        std::array<RsxDrawSurface, 2> mEyeSurfaces {};
        RsxDrawSurface mDepthOverrideSurface {};
        Renderer::NativeDrawTarget mDepthOverrideView = Renderer::NativeDrawTarget::Current;
        bool mDepthOverrideActive = false;
        bool mDepthOverrideBound = false;
        bool mDepthOverrideColorHasAlpha = false;
        std::uint16_t mStereoLogicalWidth = 0;
        std::uint16_t mStereoLogicalHeight = 0;
        std::uint16_t mStereoEyeWidth = 0;
        std::uint16_t mStereoEyeHeight = 0;
        Renderer::NativeDrawTarget mBoundDrawTarget
            = Renderer::NativeDrawTarget::Current;
        std::uint8_t mActiveShadowCascade = 0;
        ObservedRsxSurfaceKind mObservedSurfaceKind
            = ObservedRsxSurfaceKind::Unknown;
        std::uint8_t mObservedSurfaceIndex = 0xffU;
        std::uint32_t mObservedSurfaceColorOffset = 0;
        std::uint32_t mObservedSurfaceColorPitch = 0;
        std::uint32_t mObservedSurfaceDepthOffset = 0;
        std::uint32_t mObservedSurfaceDepthPitch = 0;
        std::uint16_t mObservedSurfaceWidth = 0;
        std::uint16_t mObservedSurfaceHeight = 0;
        std::uint64_t mObservedSurfaceSerial = 0;
        Renderer::NativeDrawPacket mLastConstantState {};
        Renderer::NativeWorldFrameState mWorldFrameState {};
        Renderer::NativeBackendRejectReason mLastRejectReason
            = Renderer::NativeBackendRejectReason::None;
        std::array<float, 4> mSkyAtmosphereBackground {};
        bool mHaveConstantState = false;
        bool mHaveSkyAtmosphereBackground = false;
        bool mHaveSealedRetirementEpoch = false;
        bool mShadowSamplingEnabled = true;
        bool mInitialized = false;
        bool mFrameActive = false;
        bool mShadowCascadeActive = false;
        bool mStereoRoutingEnabled = false;
    };
}
