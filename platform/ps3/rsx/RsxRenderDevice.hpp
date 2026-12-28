#ifndef OPENMW_PS3_PLATFORM_PS3_RSX_RENDER_DEVICE_HPP
#define OPENMW_PS3_PLATFORM_PS3_RSX_RENDER_DEVICE_HPP

#include <array>
#include <cstddef>
#include <cstdint>

#include <rsx/rsx.h>

#include "RsxContext.hpp"
#include "RsxNativeWorldBackend.hpp"
#include "RsxUploadArena.hpp"
#include "../renderer/CombinedLoadPerformanceTelemetry.hpp"
#include "../renderer/DisplayProfilePolicy.hpp"
#include "../renderer/NativeFrameLifecycle.hpp"
#include "../renderer/NativeFirstPersonTargets.hpp"
#include "../renderer/PresentationCadencePolicy.hpp"
#include "../renderer/PresentationFilterPolicy.hpp"
#include "../renderer/VideoModeRestorePolicy.hpp"
#include "../renderer/VideoModeTransitionPolicy.hpp"
#include "../stereo/StereoPresentationPolicy.hpp"

namespace OpenMWPS3::Rsx
{
    class LegacyGlRsxCommandSink;

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
    struct NifSceneProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t sourceShapes = 0;
        std::uint32_t renderedShapes = 0;
        std::uint32_t excludedShapes = 0;
        std::uint32_t vertices = 0;
        std::uint32_t indices = 0;
        std::uint32_t triangles = 0;
        std::uint32_t textures = 0;
        std::uint32_t draws = 0;
        std::uint32_t rsxBatches = 0;
        std::uint32_t sampledPixels = 0;
        std::uint32_t nonClearSamples = 0;
        std::uint32_t clearPixel = 0;
        std::uint32_t centerPixel = 0;
        std::uint32_t extractionIterations = 0;
        std::uint32_t replayIterations = 0;
        std::uint64_t extractionMicroseconds = 0;
        std::uint64_t replayMicroseconds = 0;
        std::uint64_t recordHash = 0;
        std::uint64_t replayHash = 0;
        std::uint64_t sampleHash = 0;
        std::uint64_t imageHash = 0;
        std::uint64_t vertexBytes = 0;
        std::uint64_t indexBytes = 0;
        std::uint64_t textureBytes = 0;
        std::uint64_t dumpBytes = 0;
        bool fixtureValid = false;
        bool shaderLoaded = false;
        bool recordsExtracted = false;
        bool recordsReplayed = false;
        bool imagePassed = false;
        bool imageDumped = false;
    };
#endif

    struct ProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t framesPresented = 0;
        std::uint32_t sampledPixels = 0;
        std::uint32_t nonClearSamples = 0;
        std::uint32_t observedClearPixel = 0;
        std::uint64_t sampleHash = 0;
        bool shaderLoaded = false;
        bool triangleSubmitted = false;
        bool readbackPassed = false;
    };

    struct TextureStateProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t framesPresented = 0;
        std::array<std::uint32_t, 3> mipPixels {};
        std::uint32_t scissorInsidePixel = 0;
        std::uint32_t scissorOutsidePixel = 0;
        std::uint32_t blendPixel = 0;
        std::uint32_t depthPixel = 0;
        std::uint32_t cullVisiblePixel = 0;
        std::uint32_t cullRejectedPixel = 0;
        std::uint32_t viewportInsidePixel = 0;
        std::uint32_t viewportOutsidePixel = 0;
        std::uint32_t alphaRejectedPixel = 0;
        std::uint32_t alphaPassedPixel = 0;
        std::uint64_t textureSampleHash = 0;
        std::uint64_t stateSampleHash = 0;
        bool texturedShadersLoaded = false;
        bool indexedDrawSubmitted = false;
        bool mipSamplingPassed = false;
        bool scissorPassed = false;
        bool blendPassed = false;
        bool depthPassed = false;
        bool cullPassed = false;
        bool viewportPassed = false;
        bool alphaTestPassed = false;
    };

    struct CompressedTextureProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t framesPresented = 0;
        std::array<std::uint32_t, 3> mipPixels {};
        std::array<std::uint32_t, 3> dxt23MipPixels {};
        std::array<std::uint32_t, 3> dxt45MipPixels {};
        std::uint64_t textureSampleHash = 0;
        bool texturedShadersLoaded = false;
        bool indexedDrawSubmitted = false;
        bool dxt1ByteOrderPassed = false;
        bool dxt23ByteOrderPassed = false;
        bool dxt45ByteOrderPassed = false;
        bool mipSamplingPassed = false;
    };

    struct RenderTargetProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t offscreenWidth = 0;
        std::uint32_t offscreenHeight = 0;
        std::uint32_t framesPresented = 0;
        std::uint64_t eyeTargetBytes = 0;
        std::uint32_t colorTargetClearPixel = 0;
        std::uint32_t colorTargetDrawPixel = 0;
        std::array<std::uint32_t, 3> shadowDepthRaw {};
        std::uint32_t shadowNearPixel = 0;
        std::uint32_t shadowFarPixel = 0;
        std::uint32_t leftEyeClearPixel = 0;
        std::uint32_t leftEyeDrawPixel = 0;
        std::uint32_t rightEyeClearPixel = 0;
        std::uint32_t rightEyeDrawPixel = 0;
        std::uint64_t colorTargetHash = 0;
        std::uint64_t shadowTargetHash = 0;
        std::uint64_t eyeCompositeHash = 0;
        bool targetsAllocated = false;
        bool colorRenderToTexturePassed = false;
        bool shadowDepthWritePassed = false;
        bool shadowDepthSamplePassed = false;
        bool eyeTargetsPassed = false;
    };

    struct UploadEpochProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t framesPresented = 0;
        std::uint32_t segmentCount = 0;
        std::uint32_t segmentBytes = 0;
        std::uint32_t arenaBytes = 0;
        std::uint32_t allocations = 0;
        std::uint32_t bytesUploaded = 0;
        std::uint32_t highWaterBytes = 0;
        std::array<std::uint32_t, static_cast<std::size_t>(UploadKind::Count)> allocationsByKind {};
        std::array<std::uint32_t, static_cast<std::size_t>(UploadKind::Count)> bytesByKind {};
        std::uint32_t segmentTransitions = 0;
        std::uint32_t wraps = 0;
        std::uint32_t fencesSubmitted = 0;
        std::uint32_t cpuStalls = 0;
        std::uint32_t explicitFinishes = 0;
        std::uint32_t preventedUnretiredReuses = 0;
        std::uint32_t unretiredReuseViolations = 0;
        std::array<std::uint32_t, RsxUploadArena::SegmentCount> expectedLabels {};
        std::array<std::uint32_t, RsxUploadArena::SegmentCount> observedLabels {};
        std::array<std::uint32_t, 4> monoPixels {};
        std::array<std::uint32_t, 8> stereoPixels {};
        std::uint64_t monoSampleHash = 0;
        std::uint64_t stereoSampleHash = 0;
        bool pendingFenceObservedBeforeFinish = false;
        bool allFencesRetired = false;
        bool monoPressurePassed = false;
        bool stereoPressurePassed = false;
        bool policyPassed = false;
    };

    struct FramePackedStereoProbeResult
    {
        std::int32_t availabilityCode = 0;
        std::int32_t configureResult = -1;
        std::uint32_t baselineResolution = 0;
        std::uint32_t configuredResolution = 0;
        std::uint32_t surfaceWidth = 0;
        std::uint32_t surfaceHeight = 0;
        std::uint32_t eyeWidth = 0;
        std::uint32_t eyeHeight = 0;
        std::uint32_t blankingY = 0;
        std::uint32_t blankingHeight = 0;
        std::uint32_t leftEyeY = 0;
        std::uint32_t rightEyeY = 0;
        std::uint32_t eyePasses = 0;
        std::uint32_t stereoPairsPresented = 0;
        std::uint32_t flipsSubmitted = 0;
        std::uint32_t leftEyeClearPixel = 0;
        std::uint32_t leftEyeDrawPixel = 0;
        std::uint32_t rightEyeClearPixel = 0;
        std::uint32_t rightEyeDrawPixel = 0;
        std::array<std::uint32_t, 3> blankingPixels {};
        std::uint64_t sampleHash = 0;
        std::uint64_t dumpBytes = 0;
        float zeroDepthLeftOffset = 0.0F;
        float zeroDepthRightOffset = 0.0F;
        float defaultDepthScale = 0.0F;
        float maximumDepthScale = 0.0F;
        bool requested = false;
        bool baseline720 = false;
        bool modeAvailable = false;
        bool modeConfigured = false;
        bool layoutMatched = false;
        bool passOrderCorrect = false;
        bool zeroDepthKeepsTwoPasses = false;
        bool depthPolicyPassed = false;
        bool eyeIdentityPassed = false;
        bool viewportScissorIsolationPassed = false;
        bool oneFlipPerPair = false;
        bool imageDumped = false;
        bool textResultWritten = false;
    };

    struct NativeWorldBackendProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t clearPixel = 0;
        std::uint32_t centerPixel = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t frameTextureRegistrations = 0;
        std::uint32_t frameTextureLookups = 0;
        std::uint32_t frameTextureHits = 0;
        std::uint32_t frameTextureMisses = 0;
        std::uint32_t drawsSubmitted = 0;
        std::uint32_t drawsRejected = 0;
        std::uint32_t submissionFlushes = 0;
        std::uint32_t resourceRetirements = 0;
        std::uint32_t retirementFences = 0;
        std::uint32_t retirementReclaims = 0;
        std::uint32_t retirementStalls = 0;
        std::size_t residentGeometryBytesBeforeRelease = 0;
        std::size_t residentTextureBytesBeforeRelease = 0;
        std::size_t residentGeometryBytesAfterRelease = 0;
        std::size_t residentTextureBytesAfterRelease = 0;
        std::size_t allocatedGeometryBytesBeforeReclaim = 0;
        std::size_t allocatedTextureBytesBeforeReclaim = 0;
        std::size_t allocatedGeometryBytesAfterReclaim = 0;
        std::size_t allocatedTextureBytesAfterReclaim = 0;
        bool backendInitialized = false;
        bool geometryUploaded = false;
        bool textureUploaded = false;
        bool frameTexturesResolved = false;
        bool frameStateUpdated = false;
        bool lateFrameStateRejected = false;
        bool validPacketSubmitted = false;
        bool invalidPacketRejected = false;
        bool staleHandlesRejected = false;
        bool imagePassed = false;
    };

    struct NativeUiBackendProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t clearPixel = 0;
        std::uint32_t centerPixel = 0;
        std::uint32_t outsidePixel = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t uiDrawsSubmitted = 0;
        std::uint32_t drawsRejected = 0;
        bool bindingInstalled = false;
        bool frameLifecycleInstalled = false;
        bool frameBegun = false;
        bool duplicateBeginIdempotent = false;
        bool framePresented = false;
        bool inactivePresentRejected = false;
        bool exactlyOneFlip = false;
        bool geometryUploaded = false;
        bool textureUploaded = false;
        bool invalidPacketRejected = false;
        bool validPacketSubmitted = false;
        bool scissorPassed = false;
        bool imagePassed = false;
    };

    struct NativeFrameLifecycleStats
    {
        std::uint32_t beginRequests = 0;
        std::uint32_t framesBegun = 0;
        std::uint32_t duplicateBegins = 0;
        std::uint32_t presentRequests = 0;
        std::uint32_t framesPresented = 0;
        std::uint32_t rejectedRequests = 0;
        std::uint32_t shadowAdmissionRequests = 0;
        std::uint32_t shadowPassesSuppressed = 0;
        std::uint32_t shadowBeginRequests = 0;
        std::uint32_t shadowPassesBegun = 0;
        std::uint32_t shadowEndRequests = 0;
        std::uint32_t shadowPassesPublished = 0;
        std::uint32_t shadowPassesDiscarded = 0;
        std::uint32_t shadowEnsureRequests = 0;
        std::uint32_t neutralCascadesPublished = 0;
        std::uint32_t shadowRequestsRejected = 0;
    };

    struct PresentationFilterStats
    {
        std::uint32_t frameRequests = 0;
        std::uint32_t disabledFrames = 0;
        std::uint32_t performanceProtectedFrames = 0;
        std::uint32_t filteredFrames = 0;
        std::uint32_t drawsSubmitted = 0;
        std::uint32_t eyePasses = 0;
        std::uint32_t intermediateCopies = 0;
        std::uint32_t rejectedFrames = 0;
    };

    struct PresentationCadenceStats
    {
        std::uint64_t sleptUsecs = 0;
        std::uint64_t missedSlots = 0;
        std::uint32_t planRequests = 0;
        std::uint32_t waitRequests = 0;
        std::uint32_t overrunEvents = 0;
        std::uint32_t clockResets = 0;
        std::uint32_t rejectedRequests = 0;
        std::uint8_t targetPresentationsPerSecond = 0;
    };

    struct NativeShadowCascadeProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::array<std::uint32_t, 3> mapOffsets {};
        std::array<std::uint32_t, 3> transparentSamples {};
        std::array<std::uint32_t, 3> opaqueSamples {};
        std::array<std::uint64_t, 3> mapHashes {};
        std::uint32_t cascadePasses = 0;
        std::uint32_t casterDraws = 0;
        std::uint32_t drawsRejected = 0;
        std::uint32_t frameTextureRegistrations = 0;
        bool targetsDistinct = false;
        bool frameTexturesResolved = false;
        bool frameGraphHandoffPassed = false;
        bool neutralFallbackPassed = false;
        bool shadowShaderSubmitted = false;
        bool alphaCutoutPassed = false;
        bool cascadeDepthsDistinct = false;
    };

#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
    struct LiveWorldCaptureProbeResult
    {
        std::uint32_t width = 0;
        std::uint32_t height = 0;
        std::uint32_t geometry = 0;
        std::uint32_t textures = 0;
        std::uint32_t packets = 0;
        std::uint32_t triangles = 0;
        std::uint32_t shadowGeometry = 0;
        std::uint32_t shadowTextures = 0;
        std::uint32_t shadowPacketsPerPass = 0;
        std::uint32_t shadowTrianglesPerPass = 0;
        std::uint32_t shadowCascadePasses = 0;
        std::uint32_t shadowCasterDraws = 0;
        std::uint32_t worldDrawsSubmitted = 0;
        std::array<std::uint32_t, 2> shadowPassChangedPixels {};
        std::array<std::uint64_t, 2> shadowPassHashes {};
        std::array<std::uint32_t, 3> shadowNonWhitePixels {};
        std::array<std::uint64_t, 3> shadowMapHashes {};
        std::uint32_t sampledPixels = 0;
        std::uint32_t nonClearSamples = 0;
        std::uint32_t clearPixel = 0;
        std::uint32_t centerPixel = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t drawsSubmitted = 0;
        std::uint32_t drawsRejected = 0;
        std::uint32_t submissionFlushes = 0;
        std::uint32_t submissionStalls = 0;
        std::uint32_t packetBoundaryRotations = 0;
        std::uint32_t frameTextureRegistrations = 0;
        std::uint32_t resourceRetirements = 0;
        std::uint32_t retirementReclaims = 0;
        std::uint32_t retirementStalls = 0;
        std::uint64_t fixtureBytes = 0;
        std::uint64_t replayBytes = 0;
        std::uint64_t shadowFixtureBytes = 0;
        std::uint64_t shadowReplayBytes = 0;
        std::uint64_t sampleHash = 0;
        std::uint64_t imageHash = 0;
        std::uint64_t dumpBytes = 0;
        std::size_t residentGeometryAfter = 0;
        std::size_t residentTextureAfter = 0;
        std::size_t allocatedGeometryAfter = 0;
        std::size_t allocatedTextureAfter = 0;
        bool fixtureValid = false;
        bool shadowFixtureValid = false;
        bool shadowReplayPassed = false;
        bool shadowMapsPopulated = false;
        bool shadowMapsDistinct = false;
        bool frameTexturesResolved = false;
        bool replayPassed = false;
        bool imagePassed = false;
        bool imageDumped = false;
    };
#endif

    class RsxRenderDevice final : public Renderer::NativeFrameLifecycle,
                                  public Renderer::NativeWorldFrameGraph,
                                  public Renderer::NativeFirstPersonTargets
    {
    public:
        RsxRenderDevice() = default;
        ~RsxRenderDevice();

        RsxRenderDevice(const RsxRenderDevice&) = delete;
        RsxRenderDevice& operator=(const RsxRenderDevice&) = delete;

        bool adoptRsxContext(const RsxContextHandle& handle);
        bool setPresentationFilterMode(
            Renderer::PresentationFilterMode mode);
        bool setDisplayProfile(Renderer::DisplayProfile profile,
            std::uint8_t stereoDepthStep);
        bool initialize();
        [[nodiscard]] bool beginFrame() override;
        [[nodiscard]] bool presentFrame() override;
        [[nodiscard]] Renderer::NativeFrameSurface frameSurface() const override;
        [[nodiscard]] bool frameActive() const override;
        [[nodiscard]] std::size_t releaseTransientReadback() override;
        [[nodiscard]] const RsxNativeWorldStats& nativeWorldStats() const
        {
            return mNativeWorld.stats();
        }
        bool shouldRenderShadowCascade(
            const Renderer::NativeShadowCascadeRequest& request) override;
        bool beginShadowCascade(
            const Renderer::NativeShadowCascadeRequest& request) override;
        bool endShadowCascade(bool publish) override;
        bool ensureShadowCascade(
            const Renderer::NativeFrameTextureRequest& request) override;
        bool describeFirstPersonView(Renderer::FirstPersonView view,
            std::uint64_t cameraIdentity, std::uint32_t frameNumber,
            Renderer::FirstPersonViewRequest& request) const override;
        bool captureOpaqueDepth(const Renderer::FirstPersonViewRequest& request) override;
        bool beginFirstPersonColor(const Renderer::FirstPersonViewRequest& request,
            std::uint32_t clearDepthStencil) override;
        bool beginFirstPersonDepth() override;
        bool endFirstPersonPasses() override;
        [[nodiscard]] std::size_t firstPersonDepthBytes() const { return mFirstPersonDepthBytes; }
        [[nodiscard]] NativeFrameLifecycleStats frameLifecycleStats() const;
        [[nodiscard]] PresentationFilterStats presentationFilterStats() const
        {
            return mPresentationFilterStats;
        }
        [[nodiscard]] PresentationCadenceStats presentationCadenceStats() const
        {
            return mPresentationCadenceStats;
        }
        [[nodiscard]] Renderer::CombinedLoadPerformanceStats
            combinedLoadPerformanceStats() const
        {
            return Renderer::combinedLoadPerformanceStats();
        }
        bool writeCombinedLoadCheckpoint(const char* phase);
        [[nodiscard]] Renderer::PresentationFilterMode
            presentationFilterMode() const
        {
            return mPresentationFilterMode;
        }
        [[nodiscard]] bool reusedPreGameDisplayBuffers() const
        {
            return mReusedPreGameDisplayBuffers;
        }
        bool runClearTriangleProbe(std::uint32_t frameCount, ProbeResult& result);
        bool runTextureStateProbe(TextureStateProbeResult& result);
        bool runCompressedTextureProbe(CompressedTextureProbeResult& result);
        bool runRenderTargetProbe(RenderTargetProbeResult& result);
        bool runUploadEpochProbe(UploadEpochProbeResult& result);
        bool runFramePackedStereoProbe(FramePackedStereoProbeResult& result);
        bool runNativeWorldBackendProbe(NativeWorldBackendProbeResult& result);
        bool runFirstPersonDepthProbe();
        bool runColorVisibilityProbe();
        bool runNativeUiBackendProbe(NativeUiBackendProbeResult& result);
        bool runNativeShadowCascadeProbe(NativeShadowCascadeProbeResult& result);
#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
        bool runLiveWorldCaptureProbe(LiveWorldCaptureProbeResult& result);
#endif
#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        bool runNifSceneProbe(NifSceneProbeResult& result);
#endif
        void shutdown();

    private:
        friend class LegacyGlRsxCommandSink;

        struct FrameBuffer
        {
            std::uint32_t* address = nullptr;
            std::uint32_t offset = 0;
        };

        struct RenderTarget
        {
            std::uint32_t* colorAddress = nullptr;
            std::uint32_t colorOffset = 0;
            std::uint32_t colorPitch = 0;
            std::uint32_t* depthAddress = nullptr;
            std::uint32_t depthOffset = 0;
            std::uint32_t depthPitch = 0;
            std::uint32_t width = 0;
            std::uint32_t height = 0;
            std::size_t allocationBytes = 0;
        };

        struct Vertex
        {
            float position[4];
            float color[4];
        };

        struct TexturedVertex
        {
            float position[4];
            float texcoord[2];
            float color[4];
        };

        static constexpr std::uint32_t FrameBufferCount = 2;
        static constexpr std::uint32_t IoMappingAlignment = 1024 * 1024;
        static constexpr std::uint32_t CompletionLabel = 250;
        static constexpr std::uint32_t ClearColor = 0x102040ff;
        static constexpr std::uint32_t TextureMipLevels = 4;
        static constexpr std::uint32_t TextureWidth = 32;
        static constexpr std::uint32_t TextureHeight = 32;
        static constexpr std::uint32_t TexturePitch = TextureWidth * sizeof(std::uint32_t);
        static constexpr std::uint32_t OffscreenSize = 256;
        static constexpr std::uint32_t UploadSegmentBytes = 384;
        static constexpr std::uint8_t UploadFirstLabel = 240;
        static constexpr std::uint32_t OffscreenClearColor = 0x10401020;
        static constexpr std::uint32_t LeftEyeClearColor = 0x10602020;
        static constexpr std::uint32_t RightEyeClearColor = 0x10202060;
        static constexpr std::uint32_t FramePackedBlankingColor = 0x00000000;

        gcmContextData* mContext = nullptr;
        void* mHostMemory = nullptr;
        std::array<RsxDisplayBufferHandle, FrameBufferCount>
            mAdoptedDisplayBuffers {};
        std::array<FrameBuffer, FrameBufferCount> mFrameBuffers {};
        std::uint32_t* mDepthBuffer = nullptr;
        std::uint32_t mDepthOffset = 0;
        RenderTarget mColorTarget {};
        std::array<RenderTarget, 3> mShadowTargets {};
        std::array<RenderTarget, 2> mEyeTargets {};
        struct FirstPersonDepthStorage
        {
            void* address = nullptr;
            std::uint32_t offset = 0;
        };
        // Shared first-person Z24S8, then opaque Z24S8 for mono/left and right.
        std::array<FirstPersonDepthStorage, 3> mFirstPersonDepthTargets {};
        Renderer::FirstPersonDepthLayout mFirstPersonDepthLayout {};
        std::uint16_t mFirstPersonDepthWidth = 0;
        std::uint16_t mFirstPersonDepthHeight = 0;
        std::size_t mFirstPersonDepthBytes = 0;
        std::array<Renderer::FirstPersonViewRequest, 2> mOpaqueDepthRequests {};
        Renderer::FirstPersonViewRequest mActiveFirstPersonView {};
        Renderer::FirstPersonPhase mFirstPersonPhase = Renderer::FirstPersonPhase::Idle;
        std::uint8_t mOpaqueDepthReadyMask = 0;
        std::uint8_t mFirstPersonUsedMask = 0;
        std::uint32_t* mReadbackBuffer = nullptr;
        std::uint32_t mReadbackOffset = 0;
        std::uint32_t mReadbackPitch = 0;
        std::size_t mReadbackBytes = 0;
        std::size_t mReadbackMappedBytes = 0;
        bool mReadbackMapped = false;
        bool mReadbackSystemAllocated = false;
        std::uint32_t mColorPitch = 0;
        std::uint32_t mDepthPitch = 0;
        std::uint16_t mDisplayBufferCapacityHeight = 0;
        std::uint32_t mWidth = 0;
        std::uint32_t mHeight = 0;
        std::uint32_t mRenderIndex = 0;
        std::uint32_t mCompletionValue = 1;
        Vertex* mVertices = nullptr;
        std::uint32_t mVertexOffset = 0;
        Vertex* mPresentationFilterVertices = nullptr;
        std::uint32_t mPresentationFilterVertexOffset = 0;
        std::uint32_t mPresentationFilterVertexCount = 0;
        rsxVertexProgram* mVertexProgram = nullptr;
        rsxFragmentProgram* mFragmentProgram = nullptr;
        void* mVertexMicrocode = nullptr;
        std::uint32_t* mFragmentMicrocode = nullptr;
        std::uint32_t mFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mPositionAttribute = nullptr;
        rsxProgramAttrib* mColorAttribute = nullptr;
        rsxVertexProgram* mTexturedVertexProgram = nullptr;
        rsxFragmentProgram* mTexturedFragmentProgram = nullptr;
        void* mTexturedVertexMicrocode = nullptr;
        std::uint32_t* mTexturedFragmentMicrocode = nullptr;
        std::uint32_t mTexturedFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mTexturedPositionAttribute = nullptr;
        rsxProgramAttrib* mTexturedTexcoordAttribute = nullptr;
        rsxProgramAttrib* mTexturedColorAttribute = nullptr;
        rsxProgramAttrib* mTextureSamplerAttribute = nullptr;
        rsxProgramConst* mTextureLodConstant = nullptr;
        TexturedVertex* mTexturedVertices = nullptr;
        std::uint32_t mTexturedVertexOffset = 0;
        std::uint16_t* mTexturedIndices = nullptr;
        std::uint32_t mTexturedIndexOffset = 0;
        std::uint32_t* mTexturePixels = nullptr;
        std::uint32_t mTextureOffset = 0;
        Vertex* mStateVertices = nullptr;
        std::uint32_t mStateVertexOffset = 0;
        Vertex* mShadowVertices = nullptr;
        std::uint32_t mShadowVertexOffset = 0;
        TexturedVertex* mCompositionVertices = nullptr;
        std::uint32_t mCompositionVertexOffset = 0;
        std::uint16_t* mCompositionIndices = nullptr;
        std::uint32_t mCompositionIndexOffset = 0;
        RsxUploadArena mUploadArena;
        RsxNativeWorldBackend mNativeWorld;
        bool mInitialized = false;
        bool mReusedPreGameDisplayBuffers = false;
        bool mFlipPending = false;
        bool mGameFrameActive = false;
        std::uint32_t mGameFrameWorldDrawBaseline = 0;
        bool mGameShadowCascadeActive = false;
        std::uint8_t mGameShadowReadyMask = 0;
        Renderer::NativeShadowCascadeRequest mActiveGameShadow {};
        std::array<Renderer::NativeFrameTextureRequest, 3> mGameShadowTextures {};
        NativeFrameLifecycleStats mFrameLifecycleStats {};
        bool mNativeWorldPresentationReported = false;
        bool mNativeWorldReadbackRequested = false;
        bool mNativeWorldReadbackReported = false;
        bool mCanonicalNewGameReadbackRequested = false;
        bool mCanonicalNewGameWorldObserved = false;
        std::uint32_t mCanonicalNewGameFirstWorldFrame = 0;
        bool mCanonicalNewGameReadbackCaptureAttempted = false;
        bool mCanonicalNewGameReadbackCaptured = false;
        bool mTes3mpRemoteActorAbRequested = false;
        bool mTes3mpRemoteActorPresentCaptureAttempted = false;
        bool mTes3mpRemoteActorPresentCaptured = false;
        bool mTes3mpRemoteActorAbsentCaptureAttempted = false;
        bool mTes3mpRemoteActorAbsentCaptured = false;
        bool mTes3mpSustainedActorRequested = false;
        bool mTes3mpSustainedActorPresentCaptured = false;
        bool mTes3mpSustainedActorCaptureFailed = false;
        std::uint32_t mTes3mpSustainedActorCapturedEpochs = 0;
        bool mSinglePlayerWorldAbRequested = false;
        bool mSinglePlayerWorldPresentCaptureAttempted = false;
        bool mSinglePlayerWorldPresentCaptured = false;
        bool mSinglePlayerWorldAbsentCaptureAttempted = false;
        bool mSinglePlayerWorldAbsentCaptured = false;
        bool mGameplayPresentationTraceRequested = false;
        bool mPostChargenVisibleUiReadbackRequested = false;
        bool mPostChargenVisibleUiReadbackCaptureAttempted = false;
        bool mPostChargenVisibleUiReadbackCaptured = false;
        bool mDoorTransitionReadbackRequested = false;
        bool mDoorTransitionReadbackWaitForWp982 = false;
        bool mDoorTransitionReadbackWaitForWp983 = false;
        bool mDoorTransitionReadbackWaitForWp985 = false;
        bool mDoorTransitionReadbackWaitForWp986 = false;
        bool mDoorTransitionReadbackWaitForWp987 = false;
        bool mDoorTransitionReadbackCaptureAttempted = false;
        bool mDoorTransitionReadbackCaptured = false;
        bool mExteriorStreamingReadbackRequested = false;
        bool mExteriorStreamingReadbackCaptureAttempted = false;
        bool mExteriorStreamingReadbackCaptured = false;
        bool mDynamicResidencyReadbackRequested = false;
        bool mDynamicResidencyReadbackCaptureAttempted = false;
        bool mDynamicResidencyReadbackCaptured = false;
        bool mReturnTraversalReadbackRequested = false;
        bool mReturnTraversalReadbackCaptureAttempted = false;
        bool mReturnTraversalReadbackCaptured = false;
        bool mMultiCellRoamingReadbackRequested = false;
        bool mMultiCellRoamingOutboundReadbackCaptureAttempted = false;
        bool mMultiCellRoamingOutboundReadbackCaptured = false;
        bool mMultiCellRoamingReturnReadbackCaptureAttempted = false;
        bool mMultiCellRoamingReturnReadbackCaptured = false;
        PresentationFilterStats mPresentationFilterStats {};
        PresentationCadenceStats mPresentationCadenceStats {};
        Renderer::PresentationCadenceState mPresentationCadenceState {};
        Renderer::PresentationFilterMode mPresentationFilterMode
            = Renderer::PresentationFilterMode::Off;
        Renderer::DisplayProfile mDisplayProfile
            = Renderer::DisplayProfile::Hd720p60;
        Renderer::StereoPresentationMode mStereoMode
            = Renderer::StereoPresentationMode::Mono;
        std::uint8_t mStereoDepthStep
            = Renderer::StereoDepthDefaultStep;
        std::uint8_t mTargetPresentationsPerSecond = 60;
        std::int32_t mFramePackedAvailability = 0;
        std::int32_t mFramePackedBaselineConfigureResult = -1;
        std::int32_t mFramePackedConfigureResult = -1;
        std::uint8_t mOriginalVideoResolution = 0;
        std::uint8_t mOriginalVideoAspect = 0;
        std::uint16_t mOriginalVideoWidth = 0;
        std::uint16_t mOriginalVideoHeight = 0;
        std::uint8_t mRequestedVideoResolution = 0;
        std::uint8_t mRequestedVideoAspect = 0;
        std::uint8_t mConfiguredVideoResolution = 0;
        Renderer::VideoModeTransitionPlan mVideoTransitionPlan {};
        bool mFramePackedRequested = false;
        bool mFramePackedBaseline720 = false;
        bool mFramePackedActive = false;
        bool mStereoRequested = false;
        bool mStereoActive = false;
        bool mVideoModeChanged = false;

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        rsxVertexProgram* mWorldVertexProgram = nullptr;
        rsxFragmentProgram* mWorldFragmentProgram = nullptr;
        void* mWorldVertexMicrocode = nullptr;
        std::uint32_t* mWorldFragmentMicrocode = nullptr;
        std::uint32_t mWorldFragmentMicrocodeOffset = 0;
        rsxProgramAttrib* mWorldPositionAttribute = nullptr;
        rsxProgramAttrib* mWorldNormalAttribute = nullptr;
        rsxProgramAttrib* mWorldTexcoordAttribute = nullptr;
        rsxProgramAttrib* mWorldColorAttribute = nullptr;
        rsxProgramAttrib* mWorldDiffuseSampler = nullptr;
        std::array<rsxProgramAttrib*, 3> mWorldShadowSamplers {};
        rsxProgramConst* mWorldModelViewProjection = nullptr;
        rsxProgramConst* mWorldModelView = nullptr;
        rsxProgramConst* mWorldTextureMatrix = nullptr;
        std::array<rsxProgramConst*, 3> mWorldShadowMatrices {};
        std::array<rsxProgramConst*, 8> mWorldLightPosition {};
        std::array<rsxProgramConst*, 8> mWorldLightAmbient {};
        std::array<rsxProgramConst*, 8> mWorldLightDiffuse {};
        std::array<rsxProgramConst*, 8> mWorldLightSpecular {};
        std::array<rsxProgramConst*, 8> mWorldLightAttenuation {};
        rsxProgramConst* mWorldPointLightCount = nullptr;
        rsxProgramConst* mWorldMaterialAmbient = nullptr;
        rsxProgramConst* mWorldMaterialDiffuse = nullptr;
        rsxProgramConst* mWorldMaterialEmission = nullptr;
        rsxProgramConst* mWorldMaterialSpecular = nullptr;
        rsxProgramConst* mWorldMaterialShininess = nullptr;
        rsxProgramConst* mWorldGlobalAmbient = nullptr;
        rsxProgramConst* mWorldEmissiveMult = nullptr;
        rsxProgramConst* mWorldSpecularStrength = nullptr;
        rsxProgramConst* mWorldFogColor = nullptr;
        rsxProgramConst* mWorldFogStart = nullptr;
        rsxProgramConst* mWorldFogScale = nullptr;
        rsxProgramConst* mWorldMaximumShadowDistance = nullptr;
        rsxProgramConst* mWorldShadowFadeStart = nullptr;
        rsxProgramConst* mWorldShadowDepthBias = nullptr;
        rsxProgramConst* mWorldShadowCompareSign = nullptr;
        rsxProgramConst* mWorldAlphaRef = nullptr;
        rsxProgramConst* mWorldAlphaTestEnabled = nullptr;
        rsxProgramConst* mWorldAmbientFloor = nullptr;
        void* mNifVertices = nullptr;
        std::uint32_t mNifVertexOffset = 0;
        std::uint16_t* mNifIndices = nullptr;
        std::uint32_t mNifIndexOffset = 0;
        std::uint32_t* mNifTexturePixels = nullptr;
        std::uint32_t mNifTextureOffset = 0;

        bool initializeNifSceneProbe();
        bool initializeWorldShader();
#endif

        bool initializeVideo();
        bool configureVideo();
        bool restoreVideoMode();
        bool allocateSurfaces();
        bool initializeShaders();
        bool initializeGeometry();
        bool initializePresentationFilterGeometry();
        bool initializeTextureProbe();
        bool initializeStateGeometry();
        bool initializeRenderTargets();
        bool initializeCompositionGeometry();
        bool initializeUploadArena();
        bool initializeReadback();
        bool releaseReadback();
        bool allocateRenderTarget(RenderTarget& target, std::uint32_t width, std::uint32_t height);
        void freeRenderTarget(RenderTarget& target);
        bool allocateFirstPersonDepthTargets(std::uint16_t width, std::uint16_t height);
        void freeFirstPersonDepthTargets();
        bool firstPersonSceneSurface(const Renderer::FirstPersonViewRequest& request,
            RsxDrawSurface& surface, std::size_t& index) const;
        bool bindFirstPersonDepthSurface(const Renderer::FirstPersonViewRequest& request,
            std::size_t depthIndex);
        void setSurface(std::uint32_t index);
        void setSurface(const RenderTarget& target);
        void setSurface(std::uint32_t colorOffset, std::uint32_t colorPitch,
            std::uint32_t depthOffset, std::uint32_t depthPitch,
            std::uint32_t width, std::uint32_t height);
        void setDrawState();
        void setDrawState(std::uint32_t width, std::uint32_t height);
        void setViewport(std::uint16_t x, std::uint16_t y, std::uint16_t width, std::uint16_t height);
        void bindSolidPipeline(std::uint32_t vertexOffset);
        void bindCompositionPipeline();
        void bindUploadPipeline(std::uint32_t vertexOffset, const float* lod);
        void bindTexture(const RenderTarget& target, bool depthTexture);
        void drawTriangle();
        void drawTextureMipFrame();
        void drawCompressedTextureMipFrame(std::uint32_t textureOffset,
            std::uint8_t textureFormat, std::uint32_t texturePitch);
        void drawStateMatrixFrame();
        void drawColorTargetFrame();
        void drawShadowTarget(RenderTargetProbeResult& result);
        void drawEyeCompositeFrame();
        void drawFramePackedStereoFrame();
        void clearStereoEyeTargets();
        void compositeFramePackedEyeTargets();
        void compositeSideBySideEyeTargets();
        void compositeSequentialEyeTarget(std::uint8_t eyeIndex);
        bool drawUploadEpochFrame();
        bool applyPresentationFilter();
        bool recordNativeWorldPresentationStage(std::uint8_t stage,
            const char* status, std::uint32_t bufferIndex) const;
        bool captureNativeWorldFrame(std::uint32_t bufferIndex);
        bool captureNativeWorldFrameTo(std::uint32_t bufferIndex,
            const char* markerPath, const char* imagePath);
        bool pacePresentation();
        void drawCompositionQuad(const RenderTarget& target, std::uint32_t quadIndex, bool depthTexture);
        bool present();
        void waitForFlip();
        void waitForIdle();
        void transferFrameToReadback(std::uint32_t index);
        void transferSurfaceToReadback(std::uint32_t sourceOffset, std::uint32_t sourcePitch,
            std::uint32_t width, std::uint32_t height, std::uint32_t sourceY = 0);
        void transferDepthSurfaceToReadback(std::uint32_t sourceOffset, std::uint32_t sourcePitch,
            std::uint32_t width, std::uint32_t height, std::uint32_t sourceY = 0);
        void flushReadbackCache() const;
        ProbeResult readback() const;
        std::uint32_t readPixel(float normalizedX, float normalizedY) const;
        std::uint64_t sampleGridHash() const;
        TextureStateProbeResult readTextureResult() const;
        CompressedTextureProbeResult readCompressedTextureResult() const;
        void readStateResult(TextureStateProbeResult& result) const;
        std::uint32_t readRawPixel(std::uint32_t x, std::uint32_t y) const;
        void readColorTargetResult(RenderTargetProbeResult& result) const;
        void readShadowTargetResult(RenderTargetProbeResult& result) const;
        void readEyeTargetResult(RenderTargetProbeResult& result) const;
        void readUploadMonoResult(UploadEpochProbeResult& result) const;
        void readUploadStereoResult(UploadEpochProbeResult& result) const;
    };
}

#endif
