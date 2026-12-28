#include "RsxRenderDevice.hpp"
#include "SequentialStereoPresenter.hpp"
#include "../renderer/RenderWorkTiming.hpp"
#include "RsxReadbackTransfer.h"

#include "../renderer/NativeUiBackendBinding.hpp"
#include "../renderer/NativeWorldBackendBinding.hpp"
#include "../renderer/StereoLayoutPolicy.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"
#include "../renderer/LaterSceneDiagnostic.hpp"

#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
#include "../renderer/NativeWorldCaptureReplay.hpp"
#endif

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
#include "GeneratedNifSceneFixture.hpp"
#include "NifSceneDirectRecords.hpp"
#include "../renderer/DirectRecordAdapter.hpp"
#endif

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <malloc.h>
#include <unistd.h>
#include <vector>

#include <sys/systime.h>
#include <sysutil/video.h>

extern "C"
{
    extern const unsigned char solid_color_vpo[];
    extern const unsigned char solid_color_fpo[];
    extern const unsigned char textured_lod_vpo[];
    extern const unsigned char textured_lod_fpo[];
#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
    extern const unsigned char openmw_ps3_live_world_fixture[];
    extern const unsigned char openmw_ps3_live_world_fixture_end[];
#endif
#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
    extern const unsigned char openmw_ps3_live_shadow_fixture[];
    extern const unsigned char openmw_ps3_live_shadow_fixture_end[];
#endif
#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
    extern const unsigned char world_lit_branch_free_primary_vpo[];
    extern const unsigned char world_lit_fpo[];
#endif
}

namespace OpenMWPS3::Rsx
{
    namespace
    {
        constexpr std::uint32_t StateVertexCount = 54;
        constexpr std::uint32_t PresentationFilterLineCount = 90;
        constexpr std::uint32_t PresentationFilterBorderQuadCount = 4;
        constexpr std::uint32_t VerticesPerQuad = 6;
        // The generated triangle is lit only by the diagnostic cell's 0.08
        // ambient term. A primary-color vertex therefore resolves to about 20
        // summed RGB units; keep a margin above near-black transfer noise.
        constexpr std::uint32_t NativeWorldNonBlackLumaThreshold = 16;
        constexpr const char* NativeWorldReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp800-native-world-readback.enabled";
        constexpr const char* NativeWorldReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt";
        constexpr const char* NativeWorldReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_frame.ppm";
        constexpr const char* CanonicalNewGameReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1052-canonical-new-game.enabled";
        constexpr std::uint32_t CanonicalNewGameReadbackDelayFrames = 120;
        constexpr const char* Wp972CameraPassSurfaceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp972-camera-pass-surface.enabled";
        constexpr const char* Wp1022CloudProductionAlphaSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1022-cloud-production-alpha.enabled";
        constexpr const char* Wp1025MainDisplayA8SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1025-main-display-a8.enabled";
        constexpr const char* Wp1025MainDisplayA8MarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1025_main_display_a8.txt";
        constexpr const char* Tes3mpRemoteActorAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp898-remote-actor-ab.enabled";
        constexpr const char* Tes3mpRemoteActorUpdatedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp897_remote_actor_update_render.txt";
        constexpr const char* Tes3mpRemoteActorSuppressRequestPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_suppress.request";
        constexpr const char* Tes3mpRemoteActorSuppressedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_suppressed_render.txt";
        constexpr const char* Tes3mpRemoteActorPresentMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_present.txt";
        constexpr const char* Tes3mpRemoteActorPresentImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_present.ppm";
        constexpr const char* Tes3mpRemoteActorAbsentMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_absent.txt";
        constexpr const char* Tes3mpRemoteActorAbsentImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_absent.ppm";
        constexpr const char* Tes3mpRemoteActorAbResultPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_ab.txt";
        constexpr const char* Tes3mpSustainedActorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1051-sustained-actor.enabled";
        constexpr const char* Tes3mpSustainedActorResultPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_readbacks.txt";
        constexpr std::uint32_t Tes3mpSustainedActorExpectedReadbackPairs = 2;
        constexpr const char* SinglePlayerWorldAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp903-single-player-world-ab.enabled";
        constexpr const char* SinglePlayerWorldReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_ready.txt";
        constexpr const char* SinglePlayerWorldSuppressRequestPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_suppress.request";
        constexpr const char* SinglePlayerWorldSuppressedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_suppressed.txt";
        constexpr const char* SinglePlayerWorldPresentMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_present.txt";
        constexpr const char* SinglePlayerWorldPresentImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_present.ppm";
        constexpr const char* SinglePlayerWorldAbsentMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_absent.txt";
        constexpr const char* SinglePlayerWorldAbsentImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_absent.ppm";
        constexpr const char* SinglePlayerWorldAbResultPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_ab.txt";
        constexpr const char* GameplayPresentationTraceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp888-gameplay-motion.enabled";
        constexpr std::uint32_t GameplayPresentationTraceInterval = 120;
        constexpr const char* DoorTransitionReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp961-door-activation.enabled";
        constexpr const char* PostChargenVisibleUiReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1182-post-chargen-visible-ui.enabled";
        constexpr const char* PostChargenVisibleUiReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt";
        constexpr const char* PostChargenVisibleUiReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt";
        constexpr const char* PostChargenVisibleUiReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm";
        constexpr const char* DoorTransitionReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_ready.txt";
        constexpr const char* DoorTransitionReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_readback.txt";
        constexpr const char* DoorTransitionReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_frame.ppm";
        constexpr const char* PostDoorMixedWGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp982-post-door-mixed-w-guard.enabled";
        constexpr const char* PostDoorMixedWGuardArmedMarkerPath
            = "/dev_hdd0/tmp/"
              "openmw_ps3_wp982_post_door_mixed_w_guard_armed.txt";
        constexpr const char* PostDoorAllNegativeWGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp983-post-door-all-negative-w-guard.enabled";
        constexpr const char* PostDoorAllNegativeWControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp983-post-door-all-negative-w-control.enabled";
        constexpr const char* PostDoorAllNegativeWGuardArmedMarkerPath
            = "/dev_hdd0/tmp/"
              "openmw_ps3_wp983_post_door_all_negative_w_guard_armed.txt";
        constexpr const char* ContributionAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp985-contribution-atlas.enabled";
        constexpr const char* ContributionAtlasReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp985_contribution_atlas_ready.txt";
        constexpr const char* IdentityOverlaySentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp986-identity-overlay.enabled";
        constexpr const char* IdentityOverlayReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay_ready.txt";
        constexpr const char* DominantShapeSuppressionSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp987-dominant-shape-suppression.enabled";
        constexpr const char* DominantShapeControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp987-dominant-shape-control.enabled";
        constexpr const char* DominantShapeSuppressionReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp987_dominant_shape_suppression_ready.txt";
        constexpr const char* ExteriorStreamingReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp962-exterior-streaming.enabled";
        constexpr const char* ExteriorStreamingReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp962_exterior_streaming_ready.txt";
        constexpr const char* ExteriorStreamingReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp962_exterior_streaming_readback.txt";
        constexpr const char* ExteriorStreamingReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp962_exterior_streaming_frame.ppm";
        constexpr const char* DynamicResidencyReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp963-dynamic-residency.enabled";
        constexpr const char* DynamicResidencyReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp963_dynamic_residency_ready.txt";
        constexpr const char* DynamicResidencyReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp963_dynamic_residency_readback.txt";
        constexpr const char* DynamicResidencyReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp963_dynamic_residency_frame.ppm";
        constexpr const char* ReturnTraversalReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp964-return-traversal.enabled";
        constexpr const char* ReturnTraversalReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp964_return_traversal_ready.txt";
        constexpr const char* ReturnTraversalReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp964_return_traversal_readback.txt";
        constexpr const char* ReturnTraversalReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp964_return_traversal_frame.ppm";
        constexpr const char* MultiCellRoamingReadbackSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp965-multi-cell-roaming.enabled";
        constexpr const char* MultiCellRoamingOutboundReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_outbound_ready.txt";
        constexpr const char* MultiCellRoamingOutboundReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_outbound_readback.txt";
        constexpr const char* MultiCellRoamingOutboundReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_outbound_frame.ppm";
        constexpr const char* MultiCellRoamingReturnReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_return_ready.txt";
        constexpr const char* MultiCellRoamingReturnReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_return_readback.txt";
        constexpr const char* MultiCellRoamingReturnReadbackImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_return_frame.ppm";
        constexpr const char* RsxInitializationTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt";
        constexpr const char* VideoTransitionTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt";
        constexpr const char* VideoConfirmationTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt";

        bool recordRsxInitializationStage(std::uint32_t sequence,
            const char* stage, const char* phase, bool succeeded,
            Renderer::DisplayProfile profile,
            Renderer::StereoPresentationMode stereoMode)
        {
            std::FILE* const file = std::fopen(RsxInitializationTracePath,
                sequence == 1 ? "wb" : "ab");
            const bool written = file != nullptr
                && std::fprintf(file,
                    "OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=%u "
                    "stage=%s phase=%s value=%u display_profile=%u "
                    "stereo_mode=%u\n",
                    static_cast<unsigned int>(sequence), stage, phase,
                    succeeded ? 1U : 0U,
                    static_cast<unsigned int>(profile),
                    static_cast<unsigned int>(stereoMode)) > 0;
            const bool closed = file != nullptr && std::fclose(file) == 0;
            return written && closed;
        }

        bool recordVideoTransitionStage(std::uint32_t sequence,
            const char* phase, std::int32_t result,
            std::uint8_t configuredResolution,
            std::uint8_t targetResolution, std::uint32_t pitch,
            std::uint32_t capacityHeight, bool reusedAdopted)
        {
            std::FILE* const file = std::fopen(VideoTransitionTracePath,
                sequence == 1 ? "wb" : "ab");
            const bool written = file != nullptr
                && std::fprintf(file,
                    "OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=%u "
                    "phase=%s result=%d configured=0x%02x target=0x%02x "
                    "pitch=%u capacity_height=%u reused_adopted=%u\n",
                    static_cast<unsigned int>(sequence), phase,
                    static_cast<int>(result),
                    static_cast<unsigned int>(configuredResolution),
                    static_cast<unsigned int>(targetResolution),
                    static_cast<unsigned int>(pitch),
                    static_cast<unsigned int>(capacityHeight),
                    reusedAdopted ? 1U : 0U) > 0;
            const bool closed = file != nullptr && std::fclose(file) == 0;
            return written && closed;
        }

        bool recordVideoConfirmation(std::int32_t resolutionResult,
            std::uint16_t observedWidth, std::uint16_t observedHeight,
            std::uint16_t expectedWidth, std::uint16_t expectedHeight,
            std::int32_t stateResult, std::uint8_t observedResolution,
            std::uint8_t expectedResolution, bool resolutionMatches,
            bool stateMatches)
        {
            std::FILE* const file
                = std::fopen(VideoConfirmationTracePath, "wb");
            const bool written = file != nullptr
                && std::fprintf(file,
                    "OPENMW_PS3_VIDEO_CONFIRMATION schema=1 "
                    "resolution_result=%d observed_size=%ux%u "
                    "expected_size=%ux%u state_result=%d "
                    "observed_resolution=0x%02x expected_resolution=0x%02x "
                    "resolution_match=%u state_match=%u accepted=1\n",
                    static_cast<int>(resolutionResult),
                    static_cast<unsigned int>(observedWidth),
                    static_cast<unsigned int>(observedHeight),
                    static_cast<unsigned int>(expectedWidth),
                    static_cast<unsigned int>(expectedHeight),
                    static_cast<int>(stateResult),
                    static_cast<unsigned int>(observedResolution),
                    static_cast<unsigned int>(expectedResolution),
                    resolutionMatches ? 1U : 0U,
                    stateMatches ? 1U : 0U) > 0;
            const bool closed = file != nullptr && std::fclose(file) == 0;
            return written && closed;
        }

        bool fileExists(const char* const path)
        {
            std::FILE* const file = std::fopen(path, "rb");
            if (file == nullptr)
                return false;
            static_cast<void>(std::fclose(file));
            return true;
        }

        bool wp972CameraPassSurfaceEnabled() noexcept
        {
            static const bool Enabled
                = fileExists(Wp972CameraPassSurfaceSentinelPath);
            return Enabled;
        }

        bool wp1022CloudProductionAlphaEnabled() noexcept
        {
            static const bool Enabled
                = fileExists(Wp1022CloudProductionAlphaSentinelPath);
            return Enabled;
        }

        bool wp1025MainDisplayA8Enabled() noexcept
        {
            static const bool Enabled
                = fileExists(Wp1025MainDisplayA8SentinelPath);
            return Enabled;
        }

        void traceWp972FrameGraph(const char* const stage,
            const char* const result,
            const Renderer::NativeFrameTextureRequest& texture,
            const std::uint16_t sourceWidth, const std::uint16_t sourceHeight,
            const bool shadowActive, const std::uint8_t readyMask,
            const std::uint32_t colorOffset, const std::uint32_t colorPitch,
            const std::uint32_t depthOffset, const std::uint32_t depthPitch,
            const std::uint32_t targetWidth, const std::uint32_t targetHeight)
        {
            constexpr std::uint32_t MaximumRecords = 256;
            static std::uint32_t records = 0;
            if (!wp972CameraPassSurfaceEnabled() || records >= MaximumRecords)
                return;
            ++records;
            std::printf(
                "OPENMW_PS3_WP972_FRAMEGRAPH schema=1 ordinal=%u "
                "stage=%s result=%s cascade=%u texture=%llu unit=%u "
                "source_width=%u source_height=%u shadow_active=%u "
                "ready_mask=%u color_offset=%u color_pitch=%u "
                "depth_offset=%u depth_pitch=%u target_width=%u "
                "target_height=%u\n",
                records, stage, result,
                static_cast<unsigned int>(texture.roleIndex),
                static_cast<unsigned long long>(texture.textureIdentity),
                texture.sourceTextureUnit,
                static_cast<unsigned int>(sourceWidth),
                static_cast<unsigned int>(sourceHeight),
                shadowActive ? 1U : 0U,
                static_cast<unsigned int>(readyMask),
                colorOffset, colorPitch, depthOffset, depthPitch,
                targetWidth, targetHeight);
            std::fflush(stdout);
        }

        bool writeTextFile(const char* const path, const char* const text)
        {
            std::FILE* const file = std::fopen(path, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fputs(text, file) >= 0;
            return std::fclose(file) == 0 && written;
        }

#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
        class SharedCaptureReplayBackend final : public Renderer::NativeResourceBackend
        {
        public:
            explicit SharedCaptureReplayBackend(RsxNativeWorldBackend& backend)
                : mBackend(backend)
            {
            }

            ~SharedCaptureReplayBackend() override { releaseResources(); }

            void beginPass(bool reuse)
            {
                mReuse = reuse;
                mGeometryIndex = 0;
                mTextureIndex = 0;
            }

            [[nodiscard]] bool finishPass() const
            {
                return !mReuse || (mGeometryIndex == mGeometryCount
                    && mTextureIndex == mTextureCount);
            }

            bool uploadGeometry(const Renderer::GeometryLoweringPlan& plan,
                std::span<const Renderer::NativeWorldVertex> vertices,
                std::span<const std::uint16_t> indices,
                Renderer::NativeResourceHandle& handle) override
            {
                if (mGeometryIndex >= mGeometry.size())
                    return false;
                if (mReuse)
                {
                    if (mGeometryIndex >= mGeometryCount
                        || plan.identity != mGeometryIndex + 1)
                        return false;
                    handle = mGeometry[mGeometryIndex++];
                    return handle != Renderer::InvalidNativeResource;
                }
                if (!mBackend.uploadGeometry(plan, vertices, indices, handle)
                    || handle == Renderer::InvalidNativeResource)
                    return false;
                mGeometry[mGeometryIndex++] = handle;
                mGeometryCount = mGeometryIndex;
                return true;
            }

            bool uploadTexture(const Renderer::TextureLoweringPlan& plan,
                std::span<const std::uint32_t> pixels,
                Renderer::NativeResourceHandle& handle) override
            {
                if (mTextureIndex >= mTextures.size())
                    return false;
                if (mReuse)
                {
                    if (mTextureIndex >= mTextureCount
                        || plan.textureIdentity != mTextureIndex + 1)
                        return false;
                    handle = mTextures[mTextureIndex++];
                    return handle != Renderer::InvalidNativeResource;
                }
                if (!mBackend.uploadTexture(plan, pixels, handle)
                    || handle == Renderer::InvalidNativeResource)
                    return false;
                mTextures[mTextureIndex++] = handle;
                mTextureCount = mTextureIndex;
                return true;
            }

            Renderer::NativeResourceHandle resolveFrameTexture(
                const Renderer::NativeFrameTextureRequest& request) override
            {
                return mBackend.resolveFrameTexture(request);
            }

            bool submit(const Renderer::NativeDrawPacket& packet) override
            {
                return mBackend.submit(packet);
            }

            void releaseGeometry(Renderer::NativeResourceHandle) override {}
            void releaseTexture(Renderer::NativeResourceHandle) override {}

            void releaseResources()
            {
                for (std::size_t index = 0; index < mGeometryCount; ++index)
                {
                    mBackend.releaseGeometry(mGeometry[index]);
                    mGeometry[index] = Renderer::InvalidNativeResource;
                }
                for (std::size_t index = 0; index < mTextureCount; ++index)
                {
                    mBackend.releaseTexture(mTextures[index]);
                    mTextures[index] = Renderer::InvalidNativeResource;
                }
                mGeometryCount = 0;
                mTextureCount = 0;
            }

        private:
            RsxNativeWorldBackend& mBackend;
            std::array<Renderer::NativeResourceHandle,
                RsxNativeWorldBackend::MaxGeometryResources> mGeometry {};
            std::array<Renderer::NativeResourceHandle,
                RsxNativeWorldBackend::MaxTextureResources> mTextures {};
            std::size_t mGeometryCount = 0;
            std::size_t mTextureCount = 0;
            std::size_t mGeometryIndex = 0;
            std::size_t mTextureIndex = 0;
            bool mReuse = false;
        };
#endif

        std::uint8_t red(std::uint32_t pixel)
        {
            return static_cast<std::uint8_t>(pixel >> 16);
        }

        std::uint8_t green(std::uint32_t pixel)
        {
            return static_cast<std::uint8_t>(pixel >> 8);
        }

        std::uint8_t blue(std::uint32_t pixel)
        {
            return static_cast<std::uint8_t>(pixel);
        }

        bool isRed(std::uint32_t pixel)
        {
            return red(pixel) >= 200 && green(pixel) <= 64 && blue(pixel) <= 64;
        }

        bool isGreen(std::uint32_t pixel)
        {
            return red(pixel) <= 64 && green(pixel) >= 200 && blue(pixel) <= 64;
        }

        bool isBlue(std::uint32_t pixel)
        {
            return red(pixel) <= 64 && green(pixel) <= 64 && blue(pixel) >= 200;
        }

        bool isYellow(std::uint32_t pixel)
        {
            return red(pixel) >= 200 && green(pixel) >= 200 && blue(pixel) <= 64;
        }

        bool isAlphaBlend(std::uint32_t pixel)
        {
            return red(pixel) >= 96 && red(pixel) <= 176 && green(pixel) <= 48
                && blue(pixel) >= 96 && blue(pixel) <= 176;
        }

        bool isGrayscale(std::uint32_t pixel)
        {
            const int r = red(pixel);
            const int g = green(pixel);
            const int b = blue(pixel);
            return std::abs(r - g) <= 2 && std::abs(r - b) <= 2;
        }

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        constexpr const char* NifSceneDumpPath = "/dev_hdd0/tmp/openmw_ps3_wp130.ppm";

        struct Vec3
        {
            float x;
            float y;
            float z;
        };

        struct Matrix4
        {
            std::array<float, 16> values {};
        };

        Vec3 subtract(const Vec3& left, const Vec3& right)
        {
            return { left.x - right.x, left.y - right.y, left.z - right.z };
        }

        float dot(const Vec3& left, const Vec3& right)
        {
            return left.x * right.x + left.y * right.y + left.z * right.z;
        }

        Vec3 cross(const Vec3& left, const Vec3& right)
        {
            return {
                left.y * right.z - left.z * right.y,
                left.z * right.x - left.x * right.z,
                left.x * right.y - left.y * right.x,
            };
        }

        Vec3 normalize(const Vec3& value)
        {
            const float length = std::sqrt(dot(value, value));
            if (length <= 0.000001F)
                return { 0.0F, 0.0F, 0.0F };
            return { value.x / length, value.y / length, value.z / length };
        }

        Matrix4 identityMatrix()
        {
            Matrix4 result;
            result.values = {
                1.0F, 0.0F, 0.0F, 0.0F,
                0.0F, 1.0F, 0.0F, 0.0F,
                0.0F, 0.0F, 1.0F, 0.0F,
                0.0F, 0.0F, 0.0F, 1.0F,
            };
            return result;
        }

        Matrix4 multiply(const Matrix4& left, const Matrix4& right)
        {
            Matrix4 result;
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t column = 0; column < 4; ++column)
                {
                    float value = 0.0F;
                    for (std::size_t inner = 0; inner < 4; ++inner)
                        value += left.values[row * 4 + inner] * right.values[inner * 4 + column];
                    result.values[row * 4 + column] = value;
                }
            }
            return result;
        }

        Matrix4 lookAt(const Vec3& eye, const Vec3& target)
        {
            const Vec3 forward = normalize(subtract(target, eye));
            const Vec3 right = normalize(cross(forward, { 0.0F, 0.0F, 1.0F }));
            const Vec3 up = cross(right, forward);
            Matrix4 result = identityMatrix();
            result.values = {
                right.x, right.y, right.z, -dot(right, eye),
                up.x, up.y, up.z, -dot(up, eye),
                -forward.x, -forward.y, -forward.z, dot(forward, eye),
                0.0F, 0.0F, 0.0F, 1.0F,
            };
            return result;
        }

        Matrix4 perspective(float fieldOfViewRadians, float aspect, float nearPlane, float farPlane)
        {
            const float scale = 1.0F / std::tan(fieldOfViewRadians * 0.5F);
            Matrix4 result;
            result.values = {
                scale / aspect, 0.0F, 0.0F, 0.0F,
                0.0F, scale, 0.0F, 0.0F,
                0.0F, 0.0F, (farPlane + nearPlane) / (nearPlane - farPlane),
                    (2.0F * farPlane * nearPlane) / (nearPlane - farPlane),
                0.0F, 0.0F, -1.0F, 0.0F,
            };
            return result;
        }

        Matrix4 disabledShadowMatrix()
        {
            Matrix4 result;
            result.values = {
                0.0F, 0.0F, 0.0F, 2.0F,
                0.0F, 0.0F, 0.0F, 2.0F,
                0.0F, 0.0F, 0.0F, 0.0F,
                0.0F, 0.0F, 0.0F, 1.0F,
            };
            return result;
        }

        bool allPresent(const std::array<rsxProgramConst*, 8>& values)
        {
            return std::all_of(values.begin(), values.end(), [](const auto* value) { return value != nullptr; });
        }

        bool allPresentAfterFirst(const std::array<rsxProgramConst*, 8>& values)
        {
            return std::all_of(values.begin() + 1, values.end(),
                [](const auto* value) { return value != nullptr; });
        }
#endif
    }

    RsxRenderDevice::~RsxRenderDevice()
    {
        shutdown();
    }

    bool RsxRenderDevice::adoptRsxContext(const RsxContextHandle& handle)
    {
        // Keep this translation unit rebuilt with the inline handle contract:
        // the physical boot profile and renderer must agree on both RSX sizes.
        if (mInitialized || mContext != nullptr || mHostMemory != nullptr
            || !handle.ready())
            return false;
        mContext = handle.context;
        mHostMemory = handle.hostMemory;
        mAdoptedDisplayBuffers = handle.displayBuffers;
        return true;
    }

    bool RsxRenderDevice::setPresentationFilterMode(
        Renderer::PresentationFilterMode mode)
    {
        if (mInitialized || !Renderer::isValid(mode))
            return false;
        mPresentationFilterMode = mode;
        return true;
    }

    bool RsxRenderDevice::setDisplayProfile(
        Renderer::DisplayProfile profile, std::uint8_t stereoDepthStep)
    {
        if (mInitialized || !Renderer::isValid(profile)
            || !Renderer::isValidStereoDepthStep(stereoDepthStep))
            return false;
        mDisplayProfile = profile;
        mStereoDepthStep = stereoDepthStep;
        return true;
    }

    bool RsxRenderDevice::initialize()
    {
        if (mInitialized)
            return true;

        std::uint32_t initializationSequence = 0;
        const auto recordInitialization = [this, &initializationSequence](
                                              const char* stage,
                                              const char* phase,
                                              bool succeeded)
        {
            ++initializationSequence;
            const bool durable = recordRsxInitializationStage(
                initializationSequence, stage, phase, succeeded,
                mDisplayProfile, mStereoMode);
            std::printf(
                "OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=%u "
                "stage=%s phase=%s value=%u display_profile=%u "
                "stereo_mode=%u durable=%u\n",
                static_cast<unsigned int>(initializationSequence),
                stage, phase, succeeded ? 1U : 0U,
                static_cast<unsigned int>(mDisplayProfile),
                static_cast<unsigned int>(mStereoMode),
                durable ? 1U : 0U);
            std::fflush(stdout);
        };
        recordInitialization("initialize", "begin", false);

        if (mContext == nullptr)
        {
            if (mHostMemory != nullptr)
            {
                recordInitialization("context", "complete", false);
                return false;
            }
            mHostMemory = allocateContextHostMemory();
            if (mHostMemory == nullptr)
            {
                recordInitialization("context_host_memory", "complete", false);
                return false;
            }
            std::memset(mHostMemory, 0, ContextHostMemoryBytes);

            if (rsxInit(&mContext, ContextCommandBufferBytes,
                    ContextHostMemoryBytes, mHostMemory) != 0
                || mContext == nullptr)
            {
                recordInitialization("context_initialize", "complete", false);
                return false;
            }
        }
        else if (mHostMemory == nullptr)
        {
            recordInitialization("adopted_context", "complete", false);
            return false;
        }
        recordInitialization("context", "complete", true);
        const auto runStage = [&recordInitialization](const char* stage,
                                  const auto& operation)
        {
            recordInitialization(stage, "begin", false);
            const bool succeeded = operation();
            recordInitialization(stage, "complete", succeeded);
            if (!succeeded)
                std::printf("OPENMW_PS3_RSX_INIT_FAIL stage=%s\n", stage);
            return succeeded;
        };
        if (!runStage("video_plan", [this] { return initializeVideo(); })
            || !runStage("display_surfaces", [this] { return allocateSurfaces(); })
            || !runStage("video_configure", [this] { return configureVideo(); })
            || !runStage("probe_shaders", [this] { return initializeShaders(); })
            || !runStage("probe_geometry", [this] { return initializeGeometry(); })
            || !runStage("presentation_filter_geometry",
                [this] { return initializePresentationFilterGeometry(); })
            || !runStage("probe_texture", [this] { return initializeTextureProbe(); })
            || !runStage("state_geometry", [this] { return initializeStateGeometry(); })
            || !runStage("render_targets", [this] { return initializeRenderTargets(); })
            || !runStage("composition_geometry",
                [this] { return initializeCompositionGeometry(); })
            || !runStage("upload_arena", [this] { return initializeUploadArena(); })
            || !runStage("native_world",
                [this] { return mNativeWorld.initialize(mContext); }))
            return false;
        if (mStereoActive)
        {
            const Renderer::StereoLayoutPlan layout
                = Renderer::stereoLayoutPlan(mDisplayProfile);
            const auto surface = [](const RenderTarget& target)
            {
                return RsxDrawSurface {
                    target.colorOffset,
                    target.colorPitch,
                    target.depthOffset,
                    target.depthPitch,
                    static_cast<std::uint16_t>(target.width),
                    static_cast<std::uint16_t>(target.height),
                };
            };
            if (!runStage("stereo_routing", [this, &layout, &surface]
                {
                    return Renderer::isValid(layout)
                        && mNativeWorld.configureStereoRouting(
                            { surface(mEyeTargets[0]), surface(mEyeTargets[1]) },
                            layout.logicalWidth, layout.logicalHeight);
                }))
                return false;
            std::printf(
                "OPENMW_PS3_STEREO_TARGETS schema=1 profile=%u mode=%u "
                "surface=%ux%u logical=%ux%u eye=%ux%u targets=2 "
                "bytes=%llu depth_step=%u "
                "left_color=0x%08x left_color_pitch=%u "
                "left_depth=0x%08x left_depth_pitch=%u "
                "right_color=0x%08x right_color_pitch=%u "
                "right_depth=0x%08x right_depth_pitch=%u\n",
                static_cast<unsigned int>(mDisplayProfile),
                static_cast<unsigned int>(mStereoMode),
                static_cast<unsigned int>(mWidth),
                static_cast<unsigned int>(mHeight),
                static_cast<unsigned int>(layout.logicalWidth),
                static_cast<unsigned int>(layout.logicalHeight),
                static_cast<unsigned int>(mEyeTargets[0].width),
                static_cast<unsigned int>(mEyeTargets[0].height),
                static_cast<unsigned long long>(
                    mEyeTargets[0].allocationBytes
                    + mEyeTargets[1].allocationBytes),
                static_cast<unsigned int>(mStereoDepthStep),
                mEyeTargets[0].colorOffset, mEyeTargets[0].colorPitch,
                mEyeTargets[0].depthOffset, mEyeTargets[0].depthPitch,
                mEyeTargets[1].colorOffset, mEyeTargets[1].colorPitch,
                mEyeTargets[1].depthOffset, mEyeTargets[1].depthPitch);
            std::fflush(stdout);
        }
#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        if (!runStage("nif_scene_probe",
                [this] { return initializeNifSceneProbe(); }))
            return false;
#endif

        gcmSetFlipMode(GCM_FLIP_VSYNC);
        gcmResetFlipStatus();
        setSurface(mRenderIndex);
        mInitialized = true;
        mGameFrameActive = false;
        mFrameLifecycleStats = {};
        mNativeWorldPresentationReported = false;
        Renderer::nearbyRenderDiagnostic.reset(fileExists(
            "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1298-nearby-render-census.enabled"));
        Renderer::laterSceneDiagnostic.reset(Renderer::nearbyRenderDiagnostic.enabled.load() && fileExists(
            "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1324-later-scene-capture.enabled"));
        if (Renderer::laterSceneDiagnostic.enabled.load())
        {
            std::printf("OPENMW_PS3_WP1324_LATE_DIAGNOSTIC schema=1 enabled=1 "
                "post_window_main_passes=32,96,192 early_main_frames=16 "
                "early_capture_main_frame=8 settled_claim=0\n");
            std::fflush(stdout);
        }
        if (Renderer::nearbyRenderDiagnostic.enabled.load())
        {
            std::printf("OPENMW_PS3_WP1298_NEARBY_DIAGNOSTIC schema=2 enabled=1 "
                "max_passes=96 max_callbacks=1024 main_frames=16 capture_after_main_terrain_frames=8 "
                "primary_scene_required=1 max_rejection_details=32\n");
            std::fflush(stdout);
        }
        mNativeWorldReadbackRequested = false;
        if (std::FILE* const sentinel
            = std::fopen(NativeWorldReadbackSentinelPath, "rb"))
        {
            mNativeWorldReadbackRequested = true;
            static_cast<void>(std::fclose(sentinel));
        }
        mCanonicalNewGameReadbackRequested
            = fileExists(CanonicalNewGameReadbackSentinelPath);
        mCanonicalNewGameWorldObserved = false;
        mCanonicalNewGameFirstWorldFrame = 0;
        mCanonicalNewGameReadbackCaptureAttempted = false;
        mCanonicalNewGameReadbackCaptured = false;
        mTes3mpRemoteActorAbRequested
            = fileExists(Tes3mpRemoteActorAbSentinelPath);
        mTes3mpRemoteActorPresentCaptureAttempted = false;
        mTes3mpRemoteActorPresentCaptured = false;
        mTes3mpRemoteActorAbsentCaptureAttempted = false;
        mTes3mpRemoteActorAbsentCaptured = false;
        mTes3mpSustainedActorRequested
            = fileExists(Tes3mpSustainedActorSentinelPath);
        mTes3mpSustainedActorPresentCaptured = false;
        mTes3mpSustainedActorCaptureFailed = false;
        mTes3mpSustainedActorCapturedEpochs = 0;
        static_cast<void>(std::remove(Tes3mpRemoteActorSuppressRequestPath));
        static_cast<void>(
            std::remove(Tes3mpRemoteActorSuppressedRenderMarkerPath));
        mSinglePlayerWorldAbRequested
            = fileExists(SinglePlayerWorldAbSentinelPath);
        mSinglePlayerWorldPresentCaptureAttempted = false;
        mSinglePlayerWorldPresentCaptured = false;
        mSinglePlayerWorldAbsentCaptureAttempted = false;
        mSinglePlayerWorldAbsentCaptured = false;
        static_cast<void>(std::remove(SinglePlayerWorldSuppressRequestPath));
        static_cast<void>(
            std::remove(SinglePlayerWorldSuppressedRenderMarkerPath));
        mPostChargenVisibleUiReadbackRequested
            = fileExists(PostChargenVisibleUiReadbackSentinelPath);
        mPostChargenVisibleUiReadbackCaptureAttempted = false;
        mPostChargenVisibleUiReadbackCaptured = false;
        const bool readbackReady = (mNativeWorldReadbackRequested
            || mTes3mpRemoteActorAbRequested
            || mTes3mpSustainedActorRequested
            || mSinglePlayerWorldAbRequested
            || mPostChargenVisibleUiReadbackRequested)
            && initializeReadback();
        const bool nativeWorldReadbackReady
            = mNativeWorldReadbackRequested && readbackReady;
        mNativeWorldReadbackReported = false;
        std::printf(
            "OPENMW_PS3_TES3MP_REMOTE_ACTOR_AB_CONFIG schema=1 enabled=%u\n",
            mTes3mpRemoteActorAbRequested ? 1U : 0U);
        std::printf(
            "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_READBACK_CONFIG schema=1 "
            "enabled=%u capture_epochs=1,6 expected_pairs=%u ready=%u\n",
            mTes3mpSustainedActorRequested ? 1U : 0U,
            Tes3mpSustainedActorExpectedReadbackPairs,
            mTes3mpSustainedActorRequested && readbackReady ? 1U : 0U);
        std::printf(
            "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_CONFIG schema=1 enabled=%u\n",
            mSinglePlayerWorldAbRequested ? 1U : 0U);
        mGameplayPresentationTraceRequested = false;
        if (std::FILE* const sentinel
            = std::fopen(GameplayPresentationTraceSentinelPath, "rb"))
        {
            mGameplayPresentationTraceRequested = true;
            static_cast<void>(std::fclose(sentinel));
        }
        std::printf(
            "OPENMW_PS3_GAMEPLAY_PRESENT_CONFIG schema=1 enabled=%u interval=%u\n",
            mGameplayPresentationTraceRequested ? 1U : 0U,
            static_cast<unsigned int>(GameplayPresentationTraceInterval));
        std::printf(
            "OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG schema=1 enabled=%u "
            "ready=%u isolated_paths=1\n",
            mPostChargenVisibleUiReadbackRequested ? 1U : 0U,
            mPostChargenVisibleUiReadbackRequested && readbackReady ? 1U : 0U);
        mDoorTransitionReadbackRequested
            = fileExists(DoorTransitionReadbackSentinelPath)
            && !fileExists(ExteriorStreamingReadbackSentinelPath);
        mDoorTransitionReadbackWaitForWp982
            = fileExists(PostDoorMixedWGuardSentinelPath);
        mDoorTransitionReadbackWaitForWp983
            = fileExists(PostDoorAllNegativeWGuardSentinelPath)
            || fileExists(PostDoorAllNegativeWControlSentinelPath);
        mDoorTransitionReadbackWaitForWp985
            = fileExists(ContributionAtlasSentinelPath);
        mDoorTransitionReadbackWaitForWp986
            = fileExists(IdentityOverlaySentinelPath);
        mDoorTransitionReadbackWaitForWp987
            = fileExists(DominantShapeSuppressionSentinelPath)
            || fileExists(DominantShapeControlSentinelPath);
        mDoorTransitionReadbackCaptureAttempted = false;
        mDoorTransitionReadbackCaptured = false;
        std::printf(
            "OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 enabled=%u "
            "wait_for_wp982=%u wait_for_wp983=%u wait_for_wp985=%u "
            "wait_for_wp986=%u wait_for_wp987=%u\n",
            mDoorTransitionReadbackRequested ? 1U : 0U,
            mDoorTransitionReadbackWaitForWp982 ? 1U : 0U,
            mDoorTransitionReadbackWaitForWp983 ? 1U : 0U,
            mDoorTransitionReadbackWaitForWp985 ? 1U : 0U,
            mDoorTransitionReadbackWaitForWp986 ? 1U : 0U,
            mDoorTransitionReadbackWaitForWp987 ? 1U : 0U);
        mExteriorStreamingReadbackRequested
            = fileExists(ExteriorStreamingReadbackSentinelPath);
        mExteriorStreamingReadbackCaptureAttempted = false;
        mExteriorStreamingReadbackCaptured = false;
        std::printf(
            "OPENMW_PS3_WP962_EXTERIOR_STREAMING_READBACK_CONFIG schema=1 "
            "enabled=%u\n",
            mExteriorStreamingReadbackRequested ? 1U : 0U);
        mDynamicResidencyReadbackRequested
            = fileExists(DynamicResidencyReadbackSentinelPath);
        mDynamicResidencyReadbackCaptureAttempted = false;
        mDynamicResidencyReadbackCaptured = false;
        std::printf(
            "OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READBACK_CONFIG schema=1 "
            "enabled=%u\n",
            mDynamicResidencyReadbackRequested ? 1U : 0U);
        mReturnTraversalReadbackRequested
            = fileExists(ReturnTraversalReadbackSentinelPath);
        mReturnTraversalReadbackCaptureAttempted = false;
        mReturnTraversalReadbackCaptured = false;
        std::printf(
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_READBACK_CONFIG schema=1 "
            "enabled=%u\n",
            mReturnTraversalReadbackRequested ? 1U : 0U);
        mMultiCellRoamingReadbackRequested
            = fileExists(MultiCellRoamingReadbackSentinelPath);
        mMultiCellRoamingOutboundReadbackCaptureAttempted = false;
        mMultiCellRoamingOutboundReadbackCaptured = false;
        mMultiCellRoamingReturnReadbackCaptureAttempted = false;
        mMultiCellRoamingReturnReadbackCaptured = false;
        std::printf(
            "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK_CONFIG schema=1 "
            "enabled=%u minimum_frame_world_draws=4\n",
            mMultiCellRoamingReadbackRequested ? 1U : 0U);
        std::printf(
            "OPENMW_PS3_NATIVE_WORLD_READBACK_CONFIG schema=1 enabled=%u "
            "ready=%u deferred=%u bytes=%llu mapped_bytes=%llu offset=0x%08x\n",
            mNativeWorldReadbackRequested ? 1U : 0U,
            nativeWorldReadbackReady ? 1U : 0U,
            mNativeWorldReadbackRequested && !nativeWorldReadbackReady ? 1U : 0U,
            static_cast<unsigned long long>(mReadbackBytes),
            static_cast<unsigned long long>(mReadbackMappedBytes),
            mReadbackOffset);
        std::printf(
            "OPENMW_PS3_WP1052_CANONICAL_READBACK_CONFIG schema=1 "
            "enabled=%u delay_frames=%u ready=%u\n",
            mCanonicalNewGameReadbackRequested ? 1U : 0U,
            CanonicalNewGameReadbackDelayFrames,
            mCanonicalNewGameReadbackRequested && nativeWorldReadbackReady
                ? 1U
                : 0U);
        mPresentationFilterStats = {};
        mPresentationCadenceState = {};
        mPresentationCadenceStats = {};
        mPresentationCadenceStats.targetPresentationsPerSecond
            = mTargetPresentationsPerSecond;
        std::printf(
            "OPENMW_PS3_PRESENTATION_CADENCE_CONFIG schema=1 "
            "target_fps=%u queue_lead_us=%u display_profile=%u\n",
            static_cast<unsigned int>(mTargetPresentationsPerSecond),
            static_cast<unsigned int>(
                Renderer::PresentationCadenceQueueLeadUsecs),
            static_cast<unsigned int>(mDisplayProfile));
        Renderer::installNativeUiBackend(&mNativeWorld);
        Renderer::installNativeWorldBackend(&mNativeWorld, this);
        Renderer::installNativeFrameLifecycle(this);
        recordInitialization("initialize", "complete", true);
        return true;
    }

    bool RsxRenderDevice::beginFrame()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::FrameBegin);
        ++mFrameLifecycleStats.beginRequests;
        if (!mInitialized || mContext == nullptr || !mNativeWorld.initialized())
        {
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }
        if (mGameFrameActive)
        {
            ++mFrameLifecycleStats.duplicateBegins;
            return true;
        }

        const std::int64_t frameBeginUsecs = sysGetSystemTime();
        waitForFlip();
        std::uint16_t logicalWidth = static_cast<std::uint16_t>(mWidth);
        std::uint16_t logicalHeight = static_cast<std::uint16_t>(mHeight);
        if (mStereoActive)
        {
            const Renderer::StereoLayoutPlan layout
                = Renderer::stereoLayoutPlan(mDisplayProfile);
            if (!Renderer::isValid(layout))
            {
                ++mFrameLifecycleStats.rejectedRequests;
                return false;
            }
            logicalWidth = layout.logicalWidth;
            logicalHeight = layout.logicalHeight;
            clearStereoEyeTargets();
        }
        else
        {
            setSurface(mRenderIndex);
            setDrawState();
            rsxSetClearColor(mContext, ClearColor);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
        }
        const Renderer::NativeWorldFrameState state;
        if (!mNativeWorld.beginWorldFrame(
                logicalWidth, logicalHeight, state, true))
        {
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }
        mGameFrameActive = true;
        mOpaqueDepthReadyMask = mFirstPersonUsedMask = 0;
        mOpaqueDepthRequests = {};
        mGameFrameWorldDrawBaseline = mNativeWorld.stats().worldDrawsSubmitted;
        mGameShadowCascadeActive = false;
        mGameShadowReadyMask = 0;
        mActiveGameShadow = {};
        mGameShadowTextures = {};
        if (frameBeginUsecs >= 0)
        {
            static_cast<void>(Renderer::recordCombinedLoadFrameBegin(
                static_cast<std::uint64_t>(frameBeginUsecs)));
        }
        ++mFrameLifecycleStats.framesBegun;
        Renderer::nearbyRenderDiagnostic.beginFrame(mFrameLifecycleStats.framesBegun);
        return true;
    }

    bool RsxRenderDevice::shouldRenderShadowCascade(
        const Renderer::NativeShadowCascadeRequest& request)
    {
        ++mFrameLifecycleStats.shadowAdmissionRequests;
        const Renderer::NativeFrameTextureRequest& texture = request.texture;
        const Renderer::CombinedLoadQualityDirectives directives
            = Renderer::combinedLoadQualityDirectives();
        const bool validCascade
            = texture.role == Renderer::NativeFrameTextureRole::ShadowCascade
            && texture.roleIndex < mShadowTargets.size();
        const bool render = !validCascade
            || Renderer::shouldRenderCombinedLoadShadowCascade(
                texture.roleIndex, directives);
        if (!render)
            ++mFrameLifecycleStats.shadowPassesSuppressed;
        const RenderTarget* const target = validCascade
            ? &mShadowTargets[texture.roleIndex] : nullptr;
        traceWp972FrameGraph("admission",
            !validCascade ? "invalid_render" : (render ? "render" : "suppress"),
            texture, request.sourceWidth, request.sourceHeight,
            mGameShadowCascadeActive, mGameShadowReadyMask,
            target != nullptr ? target->colorOffset : 0U,
            target != nullptr ? target->colorPitch : 0U,
            target != nullptr ? target->depthOffset : 0U,
            target != nullptr ? target->depthPitch : 0U,
            target != nullptr ? target->width : 0U,
            target != nullptr ? target->height : 0U);
        return render;
    }

    bool RsxRenderDevice::beginShadowCascade(
        const Renderer::NativeShadowCascadeRequest& request)
    {
        ++mFrameLifecycleStats.shadowBeginRequests;
        const Renderer::NativeFrameTextureRequest& texture = request.texture;
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive
            || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || texture.role != Renderer::NativeFrameTextureRole::ShadowCascade
            || texture.roleIndex >= mShadowTargets.size() || texture.textureIdentity == 0
            || texture.sourceTextureUnit == 0 || texture.sourceTextureUnit >= 64
            || request.sourceWidth == 0 || request.sourceHeight == 0
            || (mGameShadowReadyMask & (1U << texture.roleIndex)) != 0)
        {
            ++mFrameLifecycleStats.shadowRequestsRejected;
            traceWp972FrameGraph("begin", "invalid_state", texture,
                request.sourceWidth, request.sourceHeight,
                mGameShadowCascadeActive, mGameShadowReadyMask,
                0, 0, 0, 0, 0, 0);
            return false;
        }

        const RenderTarget& target = mShadowTargets[texture.roleIndex];
        setSurface(target);
        setDrawState(target.width, target.height);
        rsxSetClearColor(mContext, 0xffffffffU);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                | GCM_CLEAR_S | GCM_CLEAR_Z);
        if (!mNativeWorld.beginShadowCascade(texture.roleIndex,
                static_cast<std::uint16_t>(target.width),
                static_cast<std::uint16_t>(target.height)))
        {
            setSurface(mRenderIndex);
            setDrawState();
            mNativeWorld.invalidateDrawSurfaceBinding();
            ++mFrameLifecycleStats.shadowRequestsRejected;
            traceWp972FrameGraph("begin", "backend_rejected", texture,
                request.sourceWidth, request.sourceHeight,
                mGameShadowCascadeActive, mGameShadowReadyMask,
                target.colorOffset, target.colorPitch,
                target.depthOffset, target.depthPitch,
                target.width, target.height);
            return false;
        }
        mActiveGameShadow = request;
        mGameShadowCascadeActive = true;
        ++mFrameLifecycleStats.shadowPassesBegun;
        traceWp972FrameGraph("begin", "accepted", texture,
            request.sourceWidth, request.sourceHeight,
            mGameShadowCascadeActive, mGameShadowReadyMask,
            target.colorOffset, target.colorPitch,
            target.depthOffset, target.depthPitch,
            target.width, target.height);
        return true;
    }

    bool RsxRenderDevice::endShadowCascade(bool publish)
    {
        ++mFrameLifecycleStats.shadowEndRequests;
        if (!mInitialized || !mGameFrameActive || !mGameShadowCascadeActive)
        {
            ++mFrameLifecycleStats.shadowRequestsRejected;
            traceWp972FrameGraph("end", "invalid_state", {}, 0, 0,
                mGameShadowCascadeActive, mGameShadowReadyMask,
                0, 0, 0, 0, 0, 0);
            return false;
        }
        const Renderer::NativeFrameTextureRequest request = mActiveGameShadow.texture;
        const RenderTarget& target = mShadowTargets[request.roleIndex];
        mNativeWorld.endShadowCascade();
        bool succeeded = true;
        if (publish)
        {
            succeeded = mNativeWorld.registerFrameTexture(request, {
                target.colorOffset,
                target.colorPitch,
                static_cast<std::uint16_t>(target.width),
                static_cast<std::uint16_t>(target.height),
                false,
            });
            if (succeeded)
            {
                const std::uint8_t bit = static_cast<std::uint8_t>(1U << request.roleIndex);
                mGameShadowTextures[request.roleIndex] = request;
                mGameShadowReadyMask |= bit;
                ++mFrameLifecycleStats.shadowPassesPublished;
            }
            else
                ++mFrameLifecycleStats.shadowRequestsRejected;
        }
        else
            ++mFrameLifecycleStats.shadowPassesDiscarded;
        traceWp972FrameGraph("end",
            publish ? (succeeded ? "published" : "publish_rejected") : "discarded",
            request, mActiveGameShadow.sourceWidth,
            mActiveGameShadow.sourceHeight, mGameShadowCascadeActive,
            mGameShadowReadyMask, target.colorOffset, target.colorPitch,
            target.depthOffset, target.depthPitch, target.width, target.height);
        mGameShadowCascadeActive = false;
        mActiveGameShadow = {};
        setSurface(mRenderIndex);
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
        return succeeded;
    }

    bool RsxRenderDevice::ensureShadowCascade(
        const Renderer::NativeFrameTextureRequest& request)
    {
        ++mFrameLifecycleStats.shadowEnsureRequests;
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive
            || request.role != Renderer::NativeFrameTextureRole::ShadowCascade
            || request.roleIndex >= mShadowTargets.size() || request.textureIdentity == 0
            || request.sourceTextureUnit == 0 || request.sourceTextureUnit >= 64)
        {
            ++mFrameLifecycleStats.shadowRequestsRejected;
            traceWp972FrameGraph("ensure", "invalid_state", request, 0, 0,
                mGameShadowCascadeActive, mGameShadowReadyMask,
                0, 0, 0, 0, 0, 0);
            return false;
        }
        const std::uint8_t bit = static_cast<std::uint8_t>(1U << request.roleIndex);
        if ((mGameShadowReadyMask & bit) != 0)
        {
            const bool matched = mGameShadowTextures[request.roleIndex] == request;
            if (!matched)
                ++mFrameLifecycleStats.shadowRequestsRejected;
            const RenderTarget& target = mShadowTargets[request.roleIndex];
            traceWp972FrameGraph("ensure",
                matched ? "already_ready" : "identity_mismatch",
                request, 0, 0, mGameShadowCascadeActive,
                mGameShadowReadyMask, target.colorOffset, target.colorPitch,
                target.depthOffset, target.depthPitch,
                target.width, target.height);
            return matched;
        }

        const RenderTarget& target = mShadowTargets[request.roleIndex];
        setSurface(target);
        setDrawState(target.width, target.height);
        rsxSetClearColor(mContext, 0xffffffffU);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                | GCM_CLEAR_S | GCM_CLEAR_Z);
        const bool registered = mNativeWorld.registerFrameTexture(request, {
            target.colorOffset,
            target.colorPitch,
            static_cast<std::uint16_t>(target.width),
            static_cast<std::uint16_t>(target.height),
            false,
        });
        if (registered)
        {
            mGameShadowTextures[request.roleIndex] = request;
            mGameShadowReadyMask |= bit;
            ++mFrameLifecycleStats.neutralCascadesPublished;
        }
        else
            ++mFrameLifecycleStats.shadowRequestsRejected;
        traceWp972FrameGraph("ensure",
            registered ? "neutral_published" : "neutral_rejected",
            request, 0, 0, mGameShadowCascadeActive,
            mGameShadowReadyMask, target.colorOffset, target.colorPitch,
            target.depthOffset, target.depthPitch, target.width, target.height);
        setSurface(mRenderIndex);
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
        return registered;
    }

    bool RsxRenderDevice::allocateFirstPersonDepthTargets(std::uint16_t width, std::uint16_t height)
    {
        if (mFirstPersonDepthBytes != 0)
            return width == mFirstPersonDepthWidth && height == mFirstPersonDepthHeight;
        const auto layout = Renderer::firstPersonDepthLayout(width, height, mStereoActive);
        if (!layout.valid)
            return false;
        // Transactional allocation: no queued command references these targets
        // until the whole set exists. Color storage remains owned by the scene.
        for (std::size_t index = 0; index <= layout.opaqueSurfaces; ++index)
        {
            auto& depth = mFirstPersonDepthTargets[index];
            depth.address = rsxMemalign(128, layout.surfaceBytes);
            if (depth.address == nullptr || rsxAddressToOffset(depth.address, &depth.offset) != 0)
            {
                freeFirstPersonDepthTargets();
                return false;
            }
        }
        mFirstPersonDepthLayout = layout;
        mFirstPersonDepthWidth = width;
        mFirstPersonDepthHeight = height;
        mFirstPersonDepthBytes = layout.totalBytes;
        return true;
    }

    void RsxRenderDevice::freeFirstPersonDepthTargets()
    {
        for (auto& depth : mFirstPersonDepthTargets)
        {
            if (depth.address != nullptr)
                rsxFree(depth.address);
            depth = {};
        }
        mFirstPersonDepthLayout = {};
        mFirstPersonDepthWidth = mFirstPersonDepthHeight = 0;
        mFirstPersonDepthBytes = 0;
        mOpaqueDepthReadyMask = mFirstPersonUsedMask = 0;
        mOpaqueDepthRequests = {};
        mActiveFirstPersonView = {};
        mFirstPersonPhase = Renderer::FirstPersonPhase::Idle;
    }

    bool RsxRenderDevice::firstPersonSceneSurface(const Renderer::FirstPersonViewRequest& request,
        RsxDrawSurface& surface, std::size_t& index) const
    {
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive
            || request.cameraIdentity == 0 || request.width == 0 || request.height == 0)
            return false;
        using View = Renderer::FirstPersonView;
        index = request.view == View::RightEye ? 1U : 0U;
        if (mStereoActive)
        {
            if (request.view != View::LeftEye && request.view != View::RightEye)
                return false;
            const auto& eye = mEyeTargets[index];
            surface = { eye.colorOffset, eye.colorPitch, eye.depthOffset, eye.depthPitch,
                static_cast<std::uint16_t>(eye.width), static_cast<std::uint16_t>(eye.height) };
        }
        else
        {
            if (request.view != View::Mono)
                return false;
            surface = { mFrameBuffers[mRenderIndex].offset, mColorPitch, mDepthOffset, mDepthPitch,
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight) };
        }
        return request.width == surface.width && request.height == surface.height;
    }

    bool RsxRenderDevice::describeFirstPersonView(Renderer::FirstPersonView view,
        std::uint64_t cameraIdentity, std::uint32_t frameNumber,
        Renderer::FirstPersonViewRequest& request) const
    {
        request = {};
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive
            || cameraIdentity == 0 || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)
            return false;
        using View = Renderer::FirstPersonView;
        if ((mStereoActive && view != View::LeftEye && view != View::RightEye)
            || (!mStereoActive && view != View::Mono))
            return false;
        const auto& eye = mEyeTargets[view == View::RightEye ? 1U : 0U];
        const auto width = mStereoActive ? eye.width : mWidth;
        const auto height = mStereoActive ? eye.height : mHeight;
        if (width == 0 || height == 0 || width > 4096 || height > 4096)
            return false;
        request = { view, static_cast<std::uint16_t>(width),
            static_cast<std::uint16_t>(height), cameraIdentity, frameNumber };
        return true;
    }

    bool RsxRenderDevice::captureOpaqueDepth(const Renderer::FirstPersonViewRequest& request)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        RsxDrawSurface scene;
        std::size_t index = 0;
        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || ((mOpaqueDepthReadyMask | mFirstPersonUsedMask) & (1U << index)) != 0
            || !allocateFirstPersonDepthTargets(request.width, request.height))
            return false;
        // Use a GPU-local image transfer for the live Z24S8 attachment. The raw
        // readback path is deliberately not used (WP1309 observed zero depth).
        rsxSetTransferImage(mContext, GCM_TRANSFER_LOCAL_TO_LOCAL,
            mFirstPersonDepthTargets[index + 1].offset, mFirstPersonDepthLayout.pitch, 0, 0,
            scene.depthOffset, scene.depthPitch, 0, 0, scene.width, scene.height, 4);
        mOpaqueDepthRequests[index] = request;
        mOpaqueDepthReadyMask |= 1U << index;
        return true;
    }

    bool RsxRenderDevice::bindFirstPersonDepthSurface(
        const Renderer::FirstPersonViewRequest& request, std::size_t depthIndex)
    {
        RsxDrawSurface scene;
        std::size_t index = 0;
        if (!firstPersonSceneSurface(request, scene, index)
            || depthIndex >= mFirstPersonDepthTargets.size()
            || mFirstPersonDepthTargets[depthIndex].address == nullptr)
            return false;
        scene.depthOffset = mFirstPersonDepthTargets[depthIndex].offset;
        scene.depthPitch = mFirstPersonDepthLayout.pitch;
        const auto view = !mStereoActive ? Renderer::NativeDrawTarget::Current
            : index == 0 ? Renderer::NativeDrawTarget::LeftEye : Renderer::NativeDrawTarget::RightEye;
        // Preserve the primary color format when replacing only its depth.
        const bool alpha = !mStereoActive
            && (wp1022CloudProductionAlphaEnabled() || wp1025MainDisplayA8Enabled());
        return mNativeWorld.beginDepthSurfaceOverride(view, scene, alpha);
    }

    bool RsxRenderDevice::beginFirstPersonColor(const Renderer::FirstPersonViewRequest& request,
        std::uint32_t clearDepthStencil)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        RsxDrawSurface scene;
        std::size_t index = 0;
        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || (mOpaqueDepthReadyMask & (1U << index)) == 0
            || (mFirstPersonUsedMask & (1U << index)) != 0
            || mOpaqueDepthRequests[index] != request
            || !bindFirstPersonDepthSurface(request, 0))
            return false;
        mActiveFirstPersonView = request;
        mFirstPersonPhase = Renderer::FirstPersonPhase::Color;
        mFirstPersonUsedMask |= 1U << index;
        // Clear only the private depth/stencil surface, across the full view.
        rsxSetScissor(mContext, 0, 0, request.width, request.height);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetClearDepthStencil(mContext, clearDepthStencil);
        rsxClearSurface(mContext, GCM_CLEAR_Z | GCM_CLEAR_S);
        return true;
    }

    bool RsxRenderDevice::beginFirstPersonDepth()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Color)
            return false;
        const std::size_t index = mActiveFirstPersonView.view == Renderer::FirstPersonView::RightEye ? 1U : 0U;
        if (!bindFirstPersonDepthSurface(mActiveFirstPersonView, index + 1U))
            return false;
        mFirstPersonPhase = Renderer::FirstPersonPhase::OpaqueDepth;
        return true;
    }

    bool RsxRenderDevice::endFirstPersonPasses()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        if (mFirstPersonPhase == Renderer::FirstPersonPhase::Idle)
            return true;
        mNativeWorld.endDepthSurfaceOverride();
        mFirstPersonPhase = Renderer::FirstPersonPhase::Idle;
        mActiveFirstPersonView = {};
        if (!mInitialized || mContext == nullptr || !mGameFrameActive)
            return false;
        setSurface(mRenderIndex);
        setDrawState();
        return true;
    }

    bool RsxRenderDevice::presentFrame()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::FramePresent);
        ++mFrameLifecycleStats.presentRequests;
        const RsxNativeWorldStats& requestedWorld = mNativeWorld.stats();
        const bool traceWorldPresentation = !mNativeWorldPresentationReported
            && requestedWorld.worldDrawsSubmitted != 0
            && requestedWorld.geometryUploads != 0;
        const std::uint32_t presentedBuffer = mRenderIndex;
        if (traceWorldPresentation && mCanonicalNewGameReadbackRequested
            && !mCanonicalNewGameWorldObserved)
        {
            mCanonicalNewGameWorldObserved = true;
            mCanonicalNewGameFirstWorldFrame
                = mFrameLifecycleStats.framesPresented;
            std::printf(
                "OPENMW_PS3_WP1052_CANONICAL_READBACK schema=1 "
                "stage=armed first_world_frame=%u delay_frames=%u\n",
                mCanonicalNewGameFirstWorldFrame,
                CanonicalNewGameReadbackDelayFrames);
            std::fflush(stdout);
        }
        if (traceWorldPresentation)
        {
            static_cast<void>(recordNativeWorldPresentationStage(
                1, "requested", presentedBuffer));
        }
        if (!mInitialized || mContext == nullptr || !mGameFrameActive)
        {
            if (traceWorldPresentation)
            {
                static_cast<void>(recordNativeWorldPresentationStage(
                    2, "inactive", presentedBuffer));
                mNativeWorldPresentationReported = true;
            }
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }

        if (mGameShadowCascadeActive)
        {
            endShadowCascade(false);
            Renderer::cancelCombinedLoadFrame();
            if (traceWorldPresentation)
            {
                static_cast<void>(recordNativeWorldPresentationStage(
                    2, "shadow_active", presentedBuffer));
                mNativeWorldPresentationReported = true;
            }
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }
        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)
        {
            static_cast<void>(endFirstPersonPasses());
            ++mFrameLifecycleStats.rejectedRequests;
        }
        const std::int64_t presentBeginUsecs = sysGetSystemTime();
        mNativeWorld.endWorldFrame();
        mGameFrameActive = false;
        Renderer::nearbyRenderDiagnostic.active = false;
        if (traceWorldPresentation)
        {
            static_cast<void>(recordNativeWorldPresentationStage(
                2, "world_frame_ended", presentedBuffer));
        }
        if (mStereoMode == Renderer::StereoPresentationMode::FramePacked)
            compositeFramePackedEyeTargets();
        else if (mStereoMode
            == Renderer::StereoPresentationMode::SideBySide)
            compositeSideBySideEyeTargets();
        else if (mStereoMode
            == Renderer::StereoPresentationMode::FrameSequential)
            compositeSequentialEyeTarget(0);
        if (!applyPresentationFilter())
        {
            Renderer::cancelCombinedLoadFrame();
            if (traceWorldPresentation)
            {
                static_cast<void>(recordNativeWorldPresentationStage(
                    3, "filter_failed", presentedBuffer));
                mNativeWorldPresentationReported = true;
            }
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }
        if (traceWorldPresentation)
        {
            static_cast<void>(recordNativeWorldPresentationStage(
                3, "filter_ready", presentedBuffer));
        }
        if (Renderer::nearbyRenderDiagnostic.takeCaptureRequest())
        {
            const bool captured = initializeReadback() && captureNativeWorldFrameTo(presentedBuffer,
                "/dev_hdd0/tmp/openmw_ps3_wp1298_nearby_readback.txt",
                "/dev_hdd0/tmp/openmw_ps3_wp1298_nearby_frame.ppm");
            std::printf("OPENMW_PS3_WP1298_NEARBY_READBACK schema=1 frame=%u "
                "main_terrain_frames=%u buffer=%u captured=%u\n",
                Renderer::nearbyRenderDiagnostic.frame.load(),
                Renderer::nearbyRenderDiagnostic.mainTerrainFrames.load(), presentedBuffer, captured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (const auto ordinal = Renderer::laterSceneDiagnostic.takeCaptureRequest(
                Renderer::nearbyRenderDiagnostic.frame.load()); ordinal != 0)
        {
            char marker[128], image[128];
            std::snprintf(marker, sizeof(marker), "/dev_hdd0/tmp/openmw_ps3_wp1324_later_%u.txt", ordinal);
            std::snprintf(image, sizeof(image), "/dev_hdd0/tmp/openmw_ps3_wp1324_later_%u.ppm", ordinal);
            const bool captured = initializeReadback() && captureNativeWorldFrameTo(presentedBuffer, marker, image);
            std::printf("OPENMW_PS3_WP1324_LATE_READBACK schema=1 ordinal=%u frame=%u "
                "post_window_main_passes=%u early_main_frames=%u buffer=%u captured=%u settled_claim=0\n",
                ordinal, Renderer::nearbyRenderDiagnostic.frame.load(),
                Renderer::laterSceneDiagnostic.postWindowMainPasses.load(),
                Renderer::nearbyRenderDiagnostic.mainTerrainFrames.load(), presentedBuffer, captured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (traceWorldPresentation && mNativeWorldReadbackRequested
            && !mNativeWorldReadbackReported
            && !mCanonicalNewGameReadbackRequested)
        {
            static_cast<void>(captureNativeWorldFrame(presentedBuffer));
            mNativeWorldReadbackReported = true;
        }
        const std::uint32_t canonicalFrameWorldDraws
            = mNativeWorld.stats().worldDrawsSubmitted
            - mGameFrameWorldDrawBaseline;
        if (mCanonicalNewGameReadbackRequested
            && mCanonicalNewGameWorldObserved
            && !mCanonicalNewGameReadbackCaptureAttempted
            && mFrameLifecycleStats.framesPresented
                - mCanonicalNewGameFirstWorldFrame
                >= CanonicalNewGameReadbackDelayFrames
            && canonicalFrameWorldDraws != 0)
        {
            mCanonicalNewGameReadbackCaptureAttempted = true;
            mCanonicalNewGameReadbackCaptured
                = captureNativeWorldFrame(presentedBuffer);
            mNativeWorldReadbackReported = true;
            std::printf(
                "OPENMW_PS3_WP1052_CANONICAL_READBACK schema=1 "
                "stage=captured frame=%u frame_world_draws=%u captured=%u\n",
                mFrameLifecycleStats.framesPresented,
                canonicalFrameWorldDraws,
                mCanonicalNewGameReadbackCaptured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mDoorTransitionReadbackRequested
            && !mDoorTransitionReadbackCaptureAttempted
            && fileExists(DoorTransitionReadyMarkerPath)
            && (!mDoorTransitionReadbackWaitForWp982
                || fileExists(PostDoorMixedWGuardArmedMarkerPath))
            && (!mDoorTransitionReadbackWaitForWp983
                || fileExists(PostDoorAllNegativeWGuardArmedMarkerPath))
            && (!mDoorTransitionReadbackWaitForWp985
                || fileExists(ContributionAtlasReadyMarkerPath))
            && (!mDoorTransitionReadbackWaitForWp986
                || fileExists(IdentityOverlayReadyMarkerPath))
            && (!mDoorTransitionReadbackWaitForWp987
                || fileExists(DominantShapeSuppressionReadyMarkerPath)))
        {
            mDoorTransitionReadbackCaptureAttempted = true;
            mDoorTransitionReadbackCaptured = captureNativeWorldFrameTo(
                presentedBuffer, DoorTransitionReadbackMarkerPath,
                DoorTransitionReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=%u captured=%u\n",
                presentedBuffer,
                mDoorTransitionReadbackCaptured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mPostChargenVisibleUiReadbackRequested
            && !mPostChargenVisibleUiReadbackCaptureAttempted
            && fileExists(PostChargenVisibleUiReadyMarkerPath))
        {
            mPostChargenVisibleUiReadbackCaptureAttempted = true;
            mPostChargenVisibleUiReadbackCaptured = captureNativeWorldFrameTo(
                presentedBuffer, PostChargenVisibleUiReadbackMarkerPath,
                PostChargenVisibleUiReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP1182_RENDERER_READBACK schema=1 buffer=%u captured=%u isolated_paths=1\n",
                presentedBuffer,
                mPostChargenVisibleUiReadbackCaptured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mExteriorStreamingReadbackRequested
            && !mExteriorStreamingReadbackCaptureAttempted
            && fileExists(ExteriorStreamingReadyMarkerPath))
        {
            mExteriorStreamingReadbackCaptureAttempted = true;
            mExteriorStreamingReadbackCaptured = captureNativeWorldFrameTo(
                presentedBuffer, ExteriorStreamingReadbackMarkerPath,
                ExteriorStreamingReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP962_EXTERIOR_STREAMING_READBACK schema=1 "
                "buffer=%u captured=%u\n",
                presentedBuffer,
                mExteriorStreamingReadbackCaptured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mDynamicResidencyReadbackRequested
            && !mDynamicResidencyReadbackCaptureAttempted
            && fileExists(DynamicResidencyReadyMarkerPath))
        {
            mDynamicResidencyReadbackCaptureAttempted = true;
            mDynamicResidencyReadbackCaptured = captureNativeWorldFrameTo(
                presentedBuffer, DynamicResidencyReadbackMarkerPath,
                DynamicResidencyReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READBACK schema=1 "
                "buffer=%u captured=%u\n",
                presentedBuffer,
                mDynamicResidencyReadbackCaptured ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mReturnTraversalReadbackRequested
            && !mReturnTraversalReadbackCaptureAttempted
            && fileExists(ReturnTraversalReadyMarkerPath)
            && mNativeWorld.stats().worldDrawsSubmitted
                    - mGameFrameWorldDrawBaseline
                >= 20U)
        {
            const std::uint32_t frameWorldDraws
                = mNativeWorld.stats().worldDrawsSubmitted
                - mGameFrameWorldDrawBaseline;
            mReturnTraversalReadbackCaptureAttempted = true;
            mReturnTraversalReadbackCaptured = captureNativeWorldFrameTo(
                presentedBuffer, ReturnTraversalReadbackMarkerPath,
                ReturnTraversalReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP964_RETURN_TRAVERSAL_READBACK schema=1 "
                "buffer=%u captured=%u frame_world_draws=%u\n",
                presentedBuffer,
                mReturnTraversalReadbackCaptured ? 1U : 0U,
                frameWorldDraws);
            std::fflush(stdout);
        }
        if (mMultiCellRoamingReadbackRequested
            && !mMultiCellRoamingOutboundReadbackCaptureAttempted
            && fileExists(MultiCellRoamingOutboundReadyMarkerPath)
            && mNativeWorld.stats().worldDrawsSubmitted
                    - mGameFrameWorldDrawBaseline
                >= 4U)
        {
            const std::uint32_t frameWorldDraws
                = mNativeWorld.stats().worldDrawsSubmitted
                - mGameFrameWorldDrawBaseline;
            mMultiCellRoamingOutboundReadbackCaptureAttempted = true;
            mMultiCellRoamingOutboundReadbackCaptured
                = captureNativeWorldFrameTo(presentedBuffer,
                    MultiCellRoamingOutboundReadbackMarkerPath,
                    MultiCellRoamingOutboundReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 "
                "stage=outbound buffer=%u captured=%u frame_world_draws=%u\n",
                presentedBuffer,
                mMultiCellRoamingOutboundReadbackCaptured ? 1U : 0U,
                frameWorldDraws);
            std::fflush(stdout);
        }
        if (mMultiCellRoamingReadbackRequested
            && !mMultiCellRoamingReturnReadbackCaptureAttempted
            && fileExists(MultiCellRoamingReturnReadyMarkerPath)
            && mNativeWorld.stats().worldDrawsSubmitted
                    - mGameFrameWorldDrawBaseline
                >= 4U)
        {
            const std::uint32_t frameWorldDraws
                = mNativeWorld.stats().worldDrawsSubmitted
                - mGameFrameWorldDrawBaseline;
            mMultiCellRoamingReturnReadbackCaptureAttempted = true;
            mMultiCellRoamingReturnReadbackCaptured
                = captureNativeWorldFrameTo(presentedBuffer,
                    MultiCellRoamingReturnReadbackMarkerPath,
                    MultiCellRoamingReturnReadbackImagePath);
            std::printf(
                "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 "
                "stage=return buffer=%u captured=%u frame_world_draws=%u\n",
                presentedBuffer,
                mMultiCellRoamingReturnReadbackCaptured ? 1U : 0U,
                frameWorldDraws);
            std::fflush(stdout);
        }
        if (mTes3mpRemoteActorAbRequested
            && !mTes3mpRemoteActorPresentCaptureAttempted
            && fileExists(Tes3mpRemoteActorUpdatedRenderMarkerPath))
        {
            mTes3mpRemoteActorPresentCaptureAttempted = true;
            const bool captured = captureNativeWorldFrameTo(presentedBuffer,
                Tes3mpRemoteActorPresentMarkerPath,
                Tes3mpRemoteActorPresentImagePath);
            const bool suppressionRequested = captured && writeTextFile(
                Tes3mpRemoteActorSuppressRequestPath, "schema=1\n");
            mTes3mpRemoteActorPresentCaptured
                = captured && suppressionRequested;
            std::printf(
                "OPENMW_PS3_TES3MP_REMOTE_ACTOR_AB_CAPTURE schema=1 "
                "phase=present buffer=%u captured=%u suppress_requested=%u\n",
                presentedBuffer, captured ? 1U : 0U,
                suppressionRequested ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mTes3mpRemoteActorAbRequested
            && mTes3mpRemoteActorPresentCaptured
            && !mTes3mpRemoteActorAbsentCaptureAttempted
            && fileExists(Tes3mpRemoteActorSuppressedRenderMarkerPath))
        {
            mTes3mpRemoteActorAbsentCaptureAttempted = true;
            const bool captured = captureNativeWorldFrameTo(presentedBuffer,
                Tes3mpRemoteActorAbsentMarkerPath,
                Tes3mpRemoteActorAbsentImagePath);
            const bool suppressionRemoved
                = std::remove(Tes3mpRemoteActorSuppressRequestPath) == 0
                || !fileExists(Tes3mpRemoteActorSuppressRequestPath);
            mTes3mpRemoteActorAbsentCaptured
                = captured && suppressionRemoved;
            const auto writeResult = [this, presentedBuffer,
                                         suppressionRemoved](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_TES3MP_REMOTE_ACTOR_AB schema=1 "
                    "present=%u absent=%u buffer=%u suppress_removed=%u "
                    "passed=%u\n",
                    mTes3mpRemoteActorPresentCaptured ? 1U : 0U,
                    mTes3mpRemoteActorAbsentCaptured ? 1U : 0U,
                    presentedBuffer, suppressionRemoved ? 1U : 0U,
                    mTes3mpRemoteActorPresentCaptured
                            && mTes3mpRemoteActorAbsentCaptured
                        ? 1U : 0U) > 0;
            };
            if (std::FILE* const marker
                = std::fopen(Tes3mpRemoteActorAbResultPath, "wb"))
            {
                static_cast<void>(writeResult(marker));
                static_cast<void>(std::fclose(marker));
            }
            static_cast<void>(writeResult(stdout));
            std::fflush(stdout);
        }
        if (mTes3mpSustainedActorRequested
            && !mTes3mpSustainedActorCaptureFailed
            && mTes3mpSustainedActorCapturedEpochs
                < Tes3mpSustainedActorExpectedReadbackPairs)
        {
            const std::uint32_t epoch
                = mTes3mpSustainedActorCapturedEpochs == 0 ? 1U : 6U;
            char readyPath[160] {};
            char presentMarkerPath[160] {};
            char presentImagePath[160] {};
            char absentMarkerPath[160] {};
            char absentImagePath[160] {};
            const bool pathsReady
                = ::snprintf(readyPath, sizeof(readyPath),
                      "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_"
                      "epoch_%u_ready.txt",
                      epoch) > 0
                && ::snprintf(presentMarkerPath,
                       sizeof(presentMarkerPath),
                       "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_"
                       "epoch_%u_present.txt",
                       epoch) > 0
                && ::snprintf(presentImagePath,
                       sizeof(presentImagePath),
                       "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_"
                       "epoch_%u_present.ppm",
                       epoch) > 0
                && ::snprintf(absentMarkerPath,
                       sizeof(absentMarkerPath),
                       "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_"
                       "epoch_%u_absent.txt",
                       epoch) > 0
                && ::snprintf(absentImagePath,
                       sizeof(absentImagePath),
                       "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_"
                       "epoch_%u_absent.ppm",
                       epoch) > 0;
            if (!pathsReady)
                mTes3mpSustainedActorCaptureFailed = true;
            else if (!mTes3mpSustainedActorPresentCaptured
                && fileExists(readyPath))
            {
                static_cast<void>(std::remove(
                    Tes3mpRemoteActorSuppressedRenderMarkerPath));
                const bool captured = captureNativeWorldFrameTo(
                    presentedBuffer, presentMarkerPath, presentImagePath);
                const bool suppressionRequested = captured && writeTextFile(
                    Tes3mpRemoteActorSuppressRequestPath,
                    "schema=1 work_package=WP-1051\n");
                mTes3mpSustainedActorPresentCaptured
                    = captured && suppressionRequested;
                mTes3mpSustainedActorCaptureFailed
                    = !mTes3mpSustainedActorPresentCaptured;
                std::printf(
                    "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_CAPTURE schema=1 "
                    "epoch=%u phase=present buffer=%u captured=%u "
                    "suppress_requested=%u\n",
                    epoch, presentedBuffer, captured ? 1U : 0U,
                    suppressionRequested ? 1U : 0U);
                std::fflush(stdout);
            }
            else if (mTes3mpSustainedActorPresentCaptured
                && fileExists(Tes3mpRemoteActorSuppressedRenderMarkerPath))
            {
                const bool captured = captureNativeWorldFrameTo(
                    presentedBuffer, absentMarkerPath, absentImagePath);
                const bool suppressionRemoved
                    = std::remove(Tes3mpRemoteActorSuppressRequestPath) == 0
                    || !fileExists(Tes3mpRemoteActorSuppressRequestPath);
                const bool pairPassed = captured && suppressionRemoved;
                if (pairPassed)
                    ++mTes3mpSustainedActorCapturedEpochs;
                else
                    mTes3mpSustainedActorCaptureFailed = true;
                mTes3mpSustainedActorPresentCaptured = false;
                const bool allPassed
                    = mTes3mpSustainedActorCapturedEpochs
                        == Tes3mpSustainedActorExpectedReadbackPairs
                    && !mTes3mpSustainedActorCaptureFailed;
                const auto writeResult
                    = [this, epoch, presentedBuffer, captured,
                          suppressionRemoved, pairPassed,
                          allPassed](std::FILE* output)
                {
                    return std::fprintf(output,
                        "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_READBACK "
                        "schema=1 epoch=%u present=1 absent=%u buffer=%u "
                        "suppress_removed=%u pairs=%u expected=%u "
                        "pair_passed=%u all_passed=%u\n",
                        epoch, captured ? 1U : 0U, presentedBuffer,
                        suppressionRemoved ? 1U : 0U,
                        mTes3mpSustainedActorCapturedEpochs,
                        Tes3mpSustainedActorExpectedReadbackPairs,
                        pairPassed ? 1U : 0U, allPassed ? 1U : 0U) > 0;
                };
                if (std::FILE* const marker = std::fopen(
                        Tes3mpSustainedActorResultPath, "ab"))
                {
                    static_cast<void>(writeResult(marker));
                    static_cast<void>(std::fclose(marker));
                }
                static_cast<void>(writeResult(stdout));
                std::fflush(stdout);
                if (allPassed)
                {
                    const std::size_t releasedBytes = mReadbackMappedBytes;
                    const bool released = releaseReadback();
                    std::printf(
                        "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_READBACK_RELEASE "
                        "schema=1 bytes=%llu released=%u\n",
                        static_cast<unsigned long long>(releasedBytes),
                        released ? 1U : 0U);
                    std::fflush(stdout);
                }
            }
        }
        if (mSinglePlayerWorldAbRequested
            && !mSinglePlayerWorldPresentCaptureAttempted
            && fileExists(SinglePlayerWorldReadyMarkerPath))
        {
            mSinglePlayerWorldPresentCaptureAttempted = true;
            const bool captured = captureNativeWorldFrameTo(presentedBuffer,
                SinglePlayerWorldPresentMarkerPath,
                SinglePlayerWorldPresentImagePath);
            const bool suppressionRequested = captured && writeTextFile(
                SinglePlayerWorldSuppressRequestPath, "schema=1\n");
            mSinglePlayerWorldPresentCaptured
                = captured && suppressionRequested;
            std::printf(
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_CAPTURE schema=1 "
                "phase=present buffer=%u captured=%u suppress_requested=%u\n",
                presentedBuffer, captured ? 1U : 0U,
                suppressionRequested ? 1U : 0U);
            std::fflush(stdout);
        }
        if (mSinglePlayerWorldAbRequested
            && mSinglePlayerWorldPresentCaptured
            && !mSinglePlayerWorldAbsentCaptureAttempted
            && fileExists(SinglePlayerWorldSuppressedRenderMarkerPath))
        {
            mSinglePlayerWorldAbsentCaptureAttempted = true;
            const bool captured = captureNativeWorldFrameTo(presentedBuffer,
                SinglePlayerWorldAbsentMarkerPath,
                SinglePlayerWorldAbsentImagePath);
            const bool suppressionRemoved
                = std::remove(SinglePlayerWorldSuppressRequestPath) == 0
                || !fileExists(SinglePlayerWorldSuppressRequestPath);
            mSinglePlayerWorldAbsentCaptured
                = captured && suppressionRemoved;
            const auto writeResult = [this, presentedBuffer,
                                         suppressionRemoved](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB schema=1 "
                    "present=%u absent=%u buffer=%u suppress_removed=%u "
                    "passed=%u\n",
                    mSinglePlayerWorldPresentCaptured ? 1U : 0U,
                    mSinglePlayerWorldAbsentCaptured ? 1U : 0U,
                    presentedBuffer, suppressionRemoved ? 1U : 0U,
                    mSinglePlayerWorldPresentCaptured
                            && mSinglePlayerWorldAbsentCaptured
                        ? 1U : 0U) > 0;
            };
            if (std::FILE* const marker
                = std::fopen(SinglePlayerWorldAbResultPath, "wb"))
            {
                static_cast<void>(writeResult(marker));
                static_cast<void>(std::fclose(marker));
            }
            static_cast<void>(writeResult(stdout));
            std::fflush(stdout);
        }
        if (!present())
        {
            Renderer::cancelCombinedLoadFrame();
            if (traceWorldPresentation)
            {
                static_cast<void>(recordNativeWorldPresentationStage(
                    4, "flip_failed", presentedBuffer));
                mNativeWorldPresentationReported = true;
            }
            ++mFrameLifecycleStats.rejectedRequests;
            return false;
        }
        ++mFrameLifecycleStats.framesPresented;
        if (mGameplayPresentationTraceRequested
            && mFrameLifecycleStats.framesPresented
                % GameplayPresentationTraceInterval == 0)
        {
            const RsxNativeWorldStats& world = mNativeWorld.stats();
            const std::uint32_t frameWorldDraws
                = world.worldDrawsSubmitted - mGameFrameWorldDrawBaseline;
            std::printf(
                "OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented "
                "frames=%u presents=%u frame_world_draws=%u "
                "world_draws=%u draws=%u geometry_uploads=%u rejected=%u\n",
                mFrameLifecycleStats.framesPresented,
                mFrameLifecycleStats.presentRequests, frameWorldDraws,
                world.worldDrawsSubmitted, world.drawsSubmitted,
                world.geometryUploads, mFrameLifecycleStats.rejectedRequests);
            std::fflush(stdout);
        }
        if (traceWorldPresentation)
        {
            static_cast<void>(recordNativeWorldPresentationStage(
                4, "presented", presentedBuffer));
            mNativeWorldPresentationReported = true;
        }
        const std::int64_t completedUsecs = sysGetSystemTime();
        if (presentBeginUsecs >= 0 && completedUsecs >= presentBeginUsecs)
        {
            const Renderer::CombinedLoadPerformanceDecision decision
                = Renderer::recordCombinedLoadFramePresent(
                    static_cast<std::uint64_t>(presentBeginUsecs),
                    static_cast<std::uint64_t>(completedUsecs),
                    mPresentationCadenceStats.missedSlots);
            const Renderer::CombinedLoadPerformanceStats performance
                = Renderer::combinedLoadPerformanceStats();
            if (decision.requiredMaximumLoad
                && decision.measurementComplete
                && (decision.qualityChanged
                    || (performance.requiredMeasurements != 0
                        && performance.requiredMeasurements % 120U == 0)))
            {
                static_cast<void>(writeCombinedLoadCheckpoint(
                    decision.qualityChanged ? "quality_transition"
                                            : "periodic"));
            }
        }
        else
            Renderer::cancelCombinedLoadFrame();
        return true;
    }

    bool RsxRenderDevice::recordNativeWorldPresentationStage(std::uint8_t stage,
        const char* status, std::uint32_t bufferIndex) const
    {
        constexpr const char* Path
            = "/dev_hdd0/tmp/openmw_ps3_wp795_native_world_present_trace.txt";
        const RsxNativeWorldStats& world = mNativeWorld.stats();
        const auto writeStatus = [this, stage, status, bufferIndex, &world](
                                     std::FILE* output)
        {
            return std::fprintf(output,
                "OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=2 stage=%u "
                "status=%s frames=%u presents=%u buffer=%u world_draws=%u "
                "draws=%u geometry_uploads=%u stereo_routes=%u "
                "stereo_rejected=%u stereo_clipped=%u eye_binds=%u "
                "left_world=%u right_world=%u left_ui=%u right_ui=%u "
                "fixed_ui_authoritative_duplications=%u "
                "fixed_ui_redundant_suppressions=%u "
                "stereo_ui_mrt_draws=%u stereo_ui_draws_saved=%u "
                "ui_eye_duplications=%u stereo_ui_deferred=%u "
                "stereo_ui_flushed=%u stereo_ui_flushes=%u "
                "stereo_ui_queue_overflows=%u\n",
                static_cast<unsigned int>(stage), status,
                mFrameLifecycleStats.framesPresented,
                mFrameLifecycleStats.presentRequests, bufferIndex,
                world.worldDrawsSubmitted, world.drawsSubmitted,
                world.geometryUploads, world.stereoRoutePlans,
                world.stereoRouteRejections, world.stereoDrawsClipped,
                world.eyeSurfaceBinds, world.leftEyePerspectiveDraws,
                world.rightEyePerspectiveDraws, world.leftEyeUiDraws,
                world.rightEyeUiDraws,
                world.fixedUiAuthoritativeDuplications,
                world.fixedUiRedundantSuppressions,
                world.stereoUiMrtDraws,
                world.stereoUiDrawsSaved,
                world.uiEyeDuplications,
                world.deferredStereoUiPackets,
                world.flushedStereoUiPackets,
                world.stereoUiFlushes,
                world.stereoUiQueueOverflows) > 0;
        };
        bool written = false;
        if (std::FILE* const output = std::fopen(Path, "ab"))
        {
            written = writeStatus(output);
            written = std::fclose(output) == 0 && written;
        }
        static_cast<void>(writeStatus(stdout));
        std::fflush(stdout);
        return written;
    }

    bool RsxRenderDevice::captureNativeWorldFrame(std::uint32_t bufferIndex)
    {
        return captureNativeWorldFrameTo(bufferIndex,
            NativeWorldReadbackMarkerPath, NativeWorldReadbackImagePath);
    }

    bool RsxRenderDevice::captureNativeWorldFrameTo(
        const std::uint32_t bufferIndex, const char* const markerPath,
        const char* const imagePath)
    {
        const char* status = "invalid_request";
        std::uint64_t imageHash = 1469598103934665603ULL;
        std::uint64_t pixelCount = 0;
        std::uint64_t differentFromFirst = 0;
        std::uint64_t nonBlackPixels = 0;
        std::uint64_t brightPixels = 0;
        std::uint64_t worldRegionNonBlackPixels = 0;
        std::uint64_t worldRegionBrightPixels = 0;
        std::uint64_t imageBytes = 0;
        std::uint32_t firstPixel = 0;
        std::uint32_t minimumLuma = 0;
        std::uint32_t maximumLuma = 0;
        std::uint32_t worldRegionHeight = 0;
        std::uint32_t worldRegionMinimumLuma = 0;
        std::uint32_t worldRegionMaximumLuma = 0;
        std::uint32_t alternateFirstPixel = 0;
        std::uint64_t alternateDifferentPixels = 0;
        std::uint32_t shadowFirstPixel = 0;
        std::uint64_t shadowDifferentPixels = 0;
        std::uint32_t depthFirstPixel = 0;
        std::uint64_t depthDifferentPixels = 0;
        bool imageWritten = false;

        if (bufferIndex < FrameBufferCount && mWidth != 0 && mHeight != 0)
        {
            if (!initializeReadback())
                status = "readback_init_failed";
            else
            {
                struct TransferSample
                {
                    std::uint32_t first = 0;
                    std::uint64_t different = 0;
                };
                const std::uint32_t rowsPerTransfer
                    = static_cast<std::uint32_t>(mReadbackBytes / mReadbackPitch);
                const auto sampleSurface = [this, rowsPerTransfer](
                                               std::uint32_t sourceOffset,
                                               std::uint32_t sourcePitch,
                                               std::uint32_t width,
                                               std::uint32_t height,
                                               bool depthSurface = false)
                {
                    TransferSample sample;
                    const std::size_t stride
                        = mReadbackPitch / sizeof(std::uint32_t);
                    bool firstSet = false;
                    for (std::uint32_t sourceY = 0; sourceY < height;
                         sourceY += rowsPerTransfer)
                    {
                        const std::uint32_t rows
                            = std::min(rowsPerTransfer, height - sourceY);
                        if (depthSurface)
                            transferDepthSurfaceToReadback(
                                sourceOffset, sourcePitch, width, rows, sourceY);
                        else
                            transferSurfaceToReadback(
                                sourceOffset, sourcePitch, width, rows, sourceY);
                        waitForIdle();
                        flushReadbackCache();
                        if (!firstSet)
                        {
                            sample.first = mReadbackBuffer[0];
                            firstSet = true;
                        }
                        for (std::uint32_t y = 0; y < rows; ++y)
                        {
                            for (std::uint32_t x = 0; x < width; ++x)
                            {
                                if (mReadbackBuffer[static_cast<std::size_t>(y)
                                        * stride + x] != sample.first)
                                    ++sample.different;
                            }
                        }
                    }
                    return sample;
                };

                if (rowsPerTransfer == 0)
                    status = "readback_tile_capacity_invalid";
                else
                {
                    waitForIdle();
                    const std::uint32_t alternateBuffer = bufferIndex ^ 1U;
                    const TransferSample alternate = sampleSurface(
                        mFrameBuffers[alternateBuffer].offset, mColorPitch,
                        mWidth, mHeight);
                    alternateFirstPixel = alternate.first;
                    alternateDifferentPixels = alternate.different;
                    const TransferSample shadow = sampleSurface(
                        mShadowTargets[0].colorOffset,
                        mShadowTargets[0].colorPitch,
                        mShadowTargets[0].width,
                        mShadowTargets[0].height);
                    shadowFirstPixel = shadow.first;
                    shadowDifferentPixels = shadow.different;
                    const TransferSample depth = sampleSurface(
                        mDepthOffset, mDepthPitch, mWidth, mHeight, true);
                    depthFirstPixel = depth.first;
                    depthDifferentPixels = depth.different;

                    const std::size_t stride
                        = mReadbackPitch / sizeof(std::uint32_t);
                    pixelCount = static_cast<std::uint64_t>(mWidth) * mHeight;
                    minimumLuma = 3U * 255U;
                    worldRegionHeight = mHeight * 3U / 4U;
                    worldRegionMinimumLuma = 3U * 255U;
                    status = "image_open_failed";
                    std::FILE* const image = std::fopen(imagePath, "wb");
                    const int headerBytes = image == nullptr
                        ? 0
                        : std::fprintf(image, "P6\n%u %u\n255\n", mWidth, mHeight);
                    bool pixelsWritten = image != nullptr && headerBytes > 0;
                    std::vector<unsigned char> rgbRow(
                        static_cast<std::size_t>(mWidth) * 3U);
                    bool firstPixelSet = false;
                    for (std::uint32_t sourceY = 0; sourceY < mHeight;
                         sourceY += rowsPerTransfer)
                    {
                        const std::uint32_t rows
                            = std::min(rowsPerTransfer, mHeight - sourceY);
                        transferSurfaceToReadback(mFrameBuffers[bufferIndex].offset,
                            mColorPitch, mWidth, rows, sourceY);
                        waitForIdle();
                        flushReadbackCache();
                        for (std::uint32_t tileY = 0; tileY < rows; ++tileY)
                        {
                            const std::uint32_t y = sourceY + tileY;
                            for (std::uint32_t x = 0; x < mWidth; ++x)
                            {
                                const std::uint32_t pixel = mReadbackBuffer[
                                    static_cast<std::size_t>(tileY) * stride + x];
                                if (!firstPixelSet)
                                {
                                    firstPixel = pixel;
                                    firstPixelSet = true;
                                }
                                const std::uint8_t components[3] = {
                                    red(pixel), green(pixel), blue(pixel)
                                };
                                for (const std::uint8_t component : components)
                                {
                                    imageHash ^= component;
                                    imageHash *= 1099511628211ULL;
                                }
                                const std::uint32_t luma
                                    = static_cast<std::uint32_t>(components[0])
                                    + components[1] + components[2];
                                minimumLuma = std::min(minimumLuma, luma);
                                maximumLuma = std::max(maximumLuma, luma);
                                if (pixel != firstPixel)
                                    ++differentFromFirst;
                                if (luma > NativeWorldNonBlackLumaThreshold)
                                    ++nonBlackPixels;
                                if (luma >= 600U)
                                    ++brightPixels;
                                if (y < worldRegionHeight)
                                {
                                    worldRegionMinimumLuma
                                        = std::min(worldRegionMinimumLuma, luma);
                                    worldRegionMaximumLuma
                                        = std::max(worldRegionMaximumLuma, luma);
                                    if (luma > NativeWorldNonBlackLumaThreshold)
                                        ++worldRegionNonBlackPixels;
                                    if (luma >= 600U)
                                        ++worldRegionBrightPixels;
                                }
                                const std::size_t rgbOffset
                                    = static_cast<std::size_t>(x) * 3U;
                                rgbRow[rgbOffset] = components[0];
                                rgbRow[rgbOffset + 1U] = components[1];
                                rgbRow[rgbOffset + 2U] = components[2];
                            }
                            if (pixelsWritten
                                && std::fwrite(rgbRow.data(), 1,
                                       rgbRow.size(), image)
                                    != rgbRow.size())
                                pixelsWritten = false;
                        }
                    }

                    if (image != nullptr)
                    {
                        imageWritten = std::fclose(image) == 0 && pixelsWritten;
                        if (imageWritten)
                        {
                            imageBytes = static_cast<std::uint64_t>(headerBytes)
                                + pixelCount * 3U;
                            status = differentFromFirst != 0
                                    && nonBlackPixels != 0
                                    && worldRegionNonBlackPixels != 0
                                ? "captured" : "world_region_empty";
                        }
                        else
                            status = "image_write_failed";
                    }
                }
            }
        }

        const bool passed = imageWritten && differentFromFirst != 0
            && nonBlackPixels != 0 && maximumLuma > minimumLuma
            && worldRegionNonBlackPixels != 0
            && worldRegionMaximumLuma > worldRegionMinimumLuma;
        const auto writeStatus = [this, status, bufferIndex, imageHash,
                                     pixelCount, differentFromFirst,
                                     nonBlackPixels, brightPixels, imageBytes,
                                     firstPixel, minimumLuma, maximumLuma,
                                     worldRegionHeight,
                                     worldRegionNonBlackPixels,
                                     worldRegionBrightPixels,
                                     worldRegionMinimumLuma,
                                     worldRegionMaximumLuma,
                                     alternateFirstPixel,
                                     alternateDifferentPixels,
                                     shadowFirstPixel, shadowDifferentPixels,
                                     depthFirstPixel, depthDifferentPixels,
                                     imageWritten, passed](std::FILE* output)
        {
            return std::fprintf(output,
                "OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=%s "
                "width=%u height=%u buffer=%u pixels=%llu first=0x%08x "
                "different=%llu nonblack=%llu bright=%llu min_luma=%u "
                "max_luma=%u world_height=%u world_nonblack=%llu "
                "world_bright=%llu world_min_luma=%u world_max_luma=%u "
                "image_hash=%016llx image_bytes=%llu "
                "image_written=%u passed=%u alternate_buffer=%u "
                "alternate_first=0x%08x alternate_different=%llu "
                "shadow_first=0x%08x shadow_different=%llu "
                "depth_first=0x%08x depth_different=%llu\n",
                status, mWidth, mHeight, bufferIndex,
                static_cast<unsigned long long>(pixelCount), firstPixel,
                static_cast<unsigned long long>(differentFromFirst),
                static_cast<unsigned long long>(nonBlackPixels),
                static_cast<unsigned long long>(brightPixels), minimumLuma,
                maximumLuma, worldRegionHeight,
                static_cast<unsigned long long>(worldRegionNonBlackPixels),
                static_cast<unsigned long long>(worldRegionBrightPixels),
                worldRegionMinimumLuma, worldRegionMaximumLuma,
                static_cast<unsigned long long>(imageHash),
                static_cast<unsigned long long>(imageBytes),
                imageWritten ? 1U : 0U, passed ? 1U : 0U,
                bufferIndex ^ 1U, alternateFirstPixel,
                static_cast<unsigned long long>(alternateDifferentPixels),
                shadowFirstPixel,
                static_cast<unsigned long long>(shadowDifferentPixels),
                depthFirstPixel,
                static_cast<unsigned long long>(depthDifferentPixels)) > 0;
        };
        bool markerWritten = false;
        if (std::FILE* const marker = std::fopen(markerPath, "wb"))
        {
            markerWritten = writeStatus(marker);
            markerWritten = std::fclose(marker) == 0 && markerWritten;
        }
        static_cast<void>(writeStatus(stdout));
        std::fflush(stdout);
        const bool result = markerWritten && passed;
        const bool retainForDoorTransition
            = mDoorTransitionReadbackRequested
            && !mDoorTransitionReadbackCaptureAttempted;
        const bool retainForPostChargenVisibleUi
            = mPostChargenVisibleUiReadbackRequested
            && !mPostChargenVisibleUiReadbackCaptureAttempted;
        const bool retainForExteriorStreaming
            = mExteriorStreamingReadbackRequested
            && !mExteriorStreamingReadbackCaptureAttempted;
        if ((mNativeWorldReadbackRequested || mTes3mpRemoteActorAbRequested
                || mSinglePlayerWorldAbRequested)
            && !retainForDoorTransition && !retainForPostChargenVisibleUi
            && !retainForExteriorStreaming)
        {
            const std::size_t releasedBytes = mReadbackMappedBytes;
            const bool released = releaseReadback();
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_READBACK_RELEASE schema=1 "
                "bytes=%llu released=%u\n",
                static_cast<unsigned long long>(releasedBytes),
                released ? 1U : 0U);
            std::fflush(stdout);
        }
        else if (retainForDoorTransition || retainForExteriorStreaming)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_READBACK_RETAIN schema=1 "
                "bytes=%llu reason=%s\n",
                static_cast<unsigned long long>(mReadbackMappedBytes),
                retainForDoorTransition ? "wp961_door_transition"
                                        : "wp962_exterior_streaming");
            std::fflush(stdout);
        }
        return result;
    }

    Renderer::NativeFrameSurface RsxRenderDevice::frameSurface() const
    {
        Renderer::NativeFrameSurface surface;
        if (!mInitialized || mWidth == 0 || mHeight == 0
            || mWidth > 65535U || mHeight > 65535U)
            return surface;
        if (mStereoActive)
        {
            const Renderer::StereoLayoutPlan layout
                = Renderer::stereoLayoutPlan(mDisplayProfile);
            if (!Renderer::isValid(layout))
                return {};
            surface.width = layout.logicalWidth;
            surface.height = layout.logicalHeight;
        }
        else
        {
            surface.width = static_cast<std::uint16_t>(mWidth);
            surface.height = static_cast<std::uint16_t>(mHeight);
        }
        surface.colorBits = 32;
        surface.depthBits = 24;
        surface.stencilBits = 8;
        surface.doubleBuffered = true;
        return surface;
    }

    bool RsxRenderDevice::frameActive() const
    {
        return mGameFrameActive;
    }

    std::size_t RsxRenderDevice::releaseTransientReadback()
    {
        const std::size_t bytes = mReadbackMappedBytes;
        return bytes != 0 && releaseReadback() ? bytes : 0;
    }

    NativeFrameLifecycleStats RsxRenderDevice::frameLifecycleStats() const
    {
        return mFrameLifecycleStats;
    }

    bool RsxRenderDevice::writeCombinedLoadCheckpoint(const char* phase)
    {
        if (phase == nullptr || phase[0] == '\0')
            return false;
        constexpr const char* Path
            = "/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt";
        const Renderer::CombinedLoadPerformanceStats stats
            = Renderer::combinedLoadPerformanceStats();
        if (!stats.configured)
            return false;
        const Renderer::CombinedLoadQualityDirectives& directives
            = stats.lastDecision.directives;
        const auto write = [&stats, &directives, phase](std::FILE* output)
        {
            return output != nullptr && std::fprintf(output,
                "OPENMW_PS3_COMBINED_LOAD schema=2 sequence=%llu phase=%s "
                "required=%u profile=%u stereo_mode=%u frame_packed=%u "
                "target_pairs=%u "
                "input_samples=%llu frames=%llu complete=%llu measured=%llu "
                "floor_pass=%llu floor_miss=%llu incomplete=%llu "
                "fresh_miss=%llu input_unready=%llu hands_incomplete=%llu "
                "input_budget_miss=%llu cadence_missed=%llu max_input_us=%u "
                "max_pair_us=%u max_frame_us=%u tier=%u tier_changes=%llu "
                "shadow_budget=%u terrain_budget_percent=%u "
                "water_ripple_divisor=%u filter_allowed=%u "
                "preserve_move=%u preserve_hands=%u preserve_eyes=%u "
                "preserve_ui=%u\n",
                static_cast<unsigned long long>(stats.checkpointAttempts + 1U),
                phase,
                stats.requiredMaximumLoad ? 1U : 0U,
                static_cast<unsigned int>(stats.configuration.inputProfile),
                static_cast<unsigned int>(stats.configuration.stereoMode),
                stats.configuration.stereoMode
                        == Renderer::StereoPresentationMode::FramePacked
                    ? 1U : 0U,
                static_cast<unsigned int>(
                    stats.configuration.targetPairsPerSecond),
                static_cast<unsigned long long>(stats.inputSamples),
                static_cast<unsigned long long>(stats.framesPresented),
                static_cast<unsigned long long>(stats.completeMeasurements),
                static_cast<unsigned long long>(stats.requiredMeasurements),
                static_cast<unsigned long long>(stats.requiredFloorPasses),
                static_cast<unsigned long long>(stats.requiredFloorMisses),
                static_cast<unsigned long long>(
                    stats.requiredIncompleteMeasurements),
                static_cast<unsigned long long>(stats.missingFreshInput),
                static_cast<unsigned long long>(stats.unreadyInput),
                static_cast<unsigned long long>(stats.incompleteTrackedHands),
                static_cast<unsigned long long>(stats.inputBudgetMisses),
                static_cast<unsigned long long>(stats.cadenceMissedSlots),
                stats.maximumInputUpdateUsecs,
                stats.maximumPairIntervalUsecs,
                stats.maximumFrameWorkUsecs,
                static_cast<unsigned int>(stats.currentQualityTier),
                static_cast<unsigned long long>(stats.qualityTransitions),
                static_cast<unsigned int>(directives.maximumShadowCascades),
                static_cast<unsigned int>(directives.distantTerrainPercent),
                static_cast<unsigned int>(
                    directives.waterRippleUpdateDivisor),
                directives.presentationFilterAllowed ? 1U : 0U,
                directives.preserveMoveTracking ? 1U : 0U,
                directives.preserveTrackedHands ? 1U : 0U,
                directives.preserveStereoEyes ? 1U : 0U,
                directives.preserveFixedUi ? 1U : 0U) > 0;
        };

        std::FILE* const output = std::fopen(Path,
            stats.checkpointWrites == 0 ? "wb" : "ab");
        const bool fileWritten = write(output);
        const bool fileClosed = output != nullptr
            && std::fclose(output) == 0;
        static_cast<void>(write(stdout));
        std::fflush(stdout);
        const bool durable = fileWritten && fileClosed;
        Renderer::noteCombinedLoadCheckpoint(durable);
        return durable;
    }

    bool RsxRenderDevice::initializeVideo()
    {
        videoState state {};
        if (videoGetState(VIDEO_PRIMARY, 0, &state) != 0
            || (state.state != 0 && state.state != VIDEO_STATE_ENABLED))
            return false;

        videoResolution resolution {};
        if (videoGetResolution(state.displayMode.resolution, &resolution) != 0)
            return false;
        mOriginalVideoResolution = state.displayMode.resolution;
        mOriginalVideoAspect = state.displayMode.aspect;
        mOriginalVideoWidth = resolution.width;
        mOriginalVideoHeight = resolution.height;
        mConfiguredVideoResolution = mOriginalVideoResolution;
        if (mOriginalVideoWidth == 0 || mOriginalVideoHeight == 0)
            return false;

        Renderer::DisplayProfile requestedProfile = mDisplayProfile;
#if defined(OPENMW_PS3_FRAME_PACKED_PROBE)
        requestedProfile = Renderer::DisplayProfile::FramePacked720p30;
#endif
        Renderer::DisplayProfilePlan plan
            = Renderer::displayProfilePlan(requestedProfile);
        if (!Renderer::isValid(plan))
            return false;
        mFramePackedBaseline720
            = state.displayMode.resolution == VIDEO_RESOLUTION_720
            && resolution.width == 1280 && resolution.height == 720;

        if (plan.framePacked)
        {
            constexpr Stereo::FramePackedLayout Layout
                = Stereo::framePacked720Layout();
            static_assert(Stereo::isValid(Layout));
            mFramePackedAvailability = videoGetResolutionAvailability(
                VIDEO_PRIMARY, VIDEO_RESOLUTION_720_3D_FRAME_PACKING,
                VIDEO_ASPECT_16_9, 0);
            if (mFramePackedAvailability <= 0)
            {
                requestedProfile = Renderer::DisplayProfile::Hd720p60;
                plan = Renderer::displayProfilePlan(requestedProfile);
                std::printf(
                    "OPENMW_PS3_WP1204_FRAME_PACKED_AVAILABILITY schema=1 "
                    "requested=1 availability=%d eligible=0 fallback=1 "
                    "effective_profile=0 effective_size=1280x720\n",
                    static_cast<int>(mFramePackedAvailability));
                std::fflush(stdout);
            }
            else
            {
                std::printf(
                    "OPENMW_PS3_WP1204_FRAME_PACKED_AVAILABILITY schema=1 "
                    "requested=1 availability=%d eligible=1 fallback=0 "
                    "effective_profile=2 effective_size=1280x1470\n",
                    static_cast<int>(mFramePackedAvailability));
                std::fflush(stdout);
            }
        }

        if (!Renderer::isValid(plan))
            return false;
        mDisplayProfile = requestedProfile;
        mTargetPresentationsPerSecond
            = plan.targetPresentationsPerSecond;
        mStereoMode = plan.stereoMode;
        mStereoRequested = Renderer::isStereo(requestedProfile);
        mFramePackedRequested = plan.framePacked;
        mRequestedVideoResolution = VIDEO_RESOLUTION_720;
        mRequestedVideoAspect = VIDEO_ASPECT_16_9;
        if (requestedProfile == Renderer::DisplayProfile::FullHd1080p30
            || requestedProfile
                == Renderer::DisplayProfile::SideBySide1080p30)
            mRequestedVideoResolution = VIDEO_RESOLUTION_1080;
        else if (requestedProfile
            == Renderer::DisplayProfile::FramePacked720p30)
        {
            mRequestedVideoResolution
                = VIDEO_RESOLUTION_720_3D_FRAME_PACKING;
        }

        videoResolution targetResolution {};
        if (videoGetResolution(
                mRequestedVideoResolution, &targetResolution) != 0
            || targetResolution.width != plan.surfaceWidth
            || targetResolution.height != plan.surfaceHeight)
            return false;
        mWidth = targetResolution.width;
        mHeight = targetResolution.height;

        Renderer::DisplayBufferCapacity adoptedCapacity {};
        const bool adoptedPairReady = std::all_of(
            mAdoptedDisplayBuffers.begin(), mAdoptedDisplayBuffers.end(),
            [](const RsxDisplayBufferHandle& buffer)
            {
                return buffer.ready();
            })
            && mAdoptedDisplayBuffers[0].pitch
                == mAdoptedDisplayBuffers[1].pitch;
        if (adoptedPairReady)
        {
            adoptedCapacity.pitch = mAdoptedDisplayBuffers[0].pitch;
            adoptedCapacity.height = std::min(
                mAdoptedDisplayBuffers[0].height,
                mAdoptedDisplayBuffers[1].height);
            adoptedCapacity.ready = true;
        }
        const Renderer::VideoModeShape original {
            mOriginalVideoWidth,
            mOriginalVideoHeight,
            mOriginalVideoResolution
                == VIDEO_RESOLUTION_720_3D_FRAME_PACKING,
        };
        const Renderer::VideoModeShape target {
            targetResolution.width,
            targetResolution.height,
            plan.framePacked,
        };
        mVideoTransitionPlan = Renderer::planVideoModeTransition(
            original, target, adoptedCapacity);
        if (!mVideoTransitionPlan.valid)
            return false;
        std::printf(
            "OPENMW_PS3_VIDEO_MODE_PLAN schema=1 original=0x%02x "
            "original_size=%ux%u target=0x%02x target_size=%ux%u "
            "pitch=%u capacity_height=%u reuse_adopted=%u baseline=%u "
            "baseline_source=%u\n",
            static_cast<unsigned int>(mOriginalVideoResolution),
            static_cast<unsigned int>(mOriginalVideoWidth),
            static_cast<unsigned int>(mOriginalVideoHeight),
            static_cast<unsigned int>(mRequestedVideoResolution),
            static_cast<unsigned int>(mWidth),
            static_cast<unsigned int>(mHeight),
            static_cast<unsigned int>(
                mVideoTransitionPlan.runtimeBuffers.pitch),
            static_cast<unsigned int>(
                mVideoTransitionPlan.runtimeBuffers.height),
            mVideoTransitionPlan.reuseAdoptedBuffers ? 1U : 0U,
            mVideoTransitionPlan.requiresBaseline720p ? 1U : 0U,
            static_cast<unsigned int>(
                mVideoTransitionPlan.baselineSource));
        return true;
    }

    bool RsxRenderDevice::configureVideo()
    {
        std::uint32_t transitionSequence = 0;
        const auto recordTransition = [this, &transitionSequence](
                                          const char* phase,
                                          std::int32_t result)
        {
            ++transitionSequence;
            const bool durable = recordVideoTransitionStage(
                transitionSequence, phase, result,
                mConfiguredVideoResolution, mRequestedVideoResolution,
                mColorPitch, mDisplayBufferCapacityHeight,
                mReusedPreGameDisplayBuffers);
            std::printf(
                "OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=%u "
                "phase=%s result=%d configured=0x%02x target=0x%02x "
                "pitch=%u capacity_height=%u reused_adopted=%u durable=%u\n",
                static_cast<unsigned int>(transitionSequence), phase,
                static_cast<int>(result),
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(mRequestedVideoResolution),
                static_cast<unsigned int>(mColorPitch),
                static_cast<unsigned int>(mDisplayBufferCapacityHeight),
                mReusedPreGameDisplayBuffers ? 1U : 0U,
                durable ? 1U : 0U);
            std::fflush(stdout);
        };
        recordTransition("begin", 0);
        if (!mVideoTransitionPlan.valid || mFrameBuffers[0].address == nullptr
            || mFrameBuffers[1].address == nullptr || mColorPitch == 0
            || mDisplayBufferCapacityHeight == 0)
        {
            recordTransition("precondition", -1);
            return false;
        }

        const auto configure = [this](std::uint8_t resolutionId,
                                   std::uint8_t aspect, std::uint32_t pitch,
                                   std::int32_t waitForEvent,
                                   std::int32_t& result)
        {
            videoConfiguration configuration {};
            configuration.resolution = resolutionId;
            configuration.format = VIDEO_BUFFER_FORMAT_XRGB;
            configuration.aspect = aspect;
            configuration.pitch = pitch;
            waitForIdle();
            result = videoConfigure(
                VIDEO_PRIMARY, &configuration, nullptr, waitForEvent);
            if (result != 0)
                return false;
            mConfiguredVideoResolution = resolutionId;
            mVideoModeChanged
                = resolutionId != mOriginalVideoResolution;
            return true;
        };
        const auto registerRuntime = [this](
                                         std::uint16_t width,
                                         std::uint16_t height)
        {
            for (std::uint32_t index = 0; index < FrameBufferCount; ++index)
            {
                if (mFrameBuffers[index].address == nullptr
                    || gcmSetDisplayBuffer(index, mFrameBuffers[index].offset,
                        mColorPitch, width, height) != 0)
                    return false;
            }
            if (mStereoMode == Renderer::StereoPresentationMode::FrameSequential)
            {
                if (height != 720 || mDisplayBufferCapacityHeight < 1470)
                    return false;
                for (std::uint32_t index = 0; index < FrameBufferCount; ++index)
                    if (gcmSetDisplayBuffer(index + FrameBufferCount,
                            mFrameBuffers[index].offset + 750U * mColorPitch,
                            mColorPitch, width, height) != 0)
                        return false;
            }
            return true;
        };
        const auto fail = [this, &recordTransition](
                              const char* phase, std::int32_t result)
        {
            recordTransition(phase, result);
            std::printf(
                "OPENMW_PS3_VIDEO_MODE_TRANSITION schema=1 passed=0 "
                "phase=%s result=%d configured=0x%02x target=0x%02x "
                "pitch=%u capacity_height=%u\n",
                phase,
                static_cast<int>(result),
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(mRequestedVideoResolution),
                static_cast<unsigned int>(mColorPitch),
                static_cast<unsigned int>(mDisplayBufferCapacityHeight));
            std::fflush(stdout);
            return false;
        };

        const auto completeTransition = [this, &recordTransition](
                                            const char* phase,
                                            std::uint8_t resolution)
        {
            mConfiguredVideoResolution = resolution;
            mVideoModeChanged
                = mConfiguredVideoResolution != mOriginalVideoResolution;
            mFramePackedActive = mFramePackedRequested;
            mStereoActive = mStereoRequested;
            for (RsxDisplayBufferHandle& buffer : mAdoptedDisplayBuffers)
            {
                if (buffer.address != nullptr)
                    rsxFree(buffer.address);
                buffer = {};
            }
            recordTransition(phase, 0);
            std::printf(
                "OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 "
                "phase=%s result=0 configured=0x%02x target=0x%02x "
                "size=%ux%u pitch=%u capacity_height=%u baseline=%u "
                "baseline_source=%u reused_adopted=%u\n",
                phase,
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(mRequestedVideoResolution),
                static_cast<unsigned int>(mWidth),
                static_cast<unsigned int>(mHeight),
                static_cast<unsigned int>(mColorPitch),
                static_cast<unsigned int>(mDisplayBufferCapacityHeight),
                mVideoTransitionPlan.requiresBaseline720p ? 1U : 0U,
                static_cast<unsigned int>(
                    mVideoTransitionPlan.baselineSource),
                mReusedPreGameDisplayBuffers ? 1U : 0U);
            std::fflush(stdout);
            return true;
        };

        const bool exactConfiguration
            = mRequestedVideoResolution == mOriginalVideoResolution
            && mRequestedVideoAspect == mOriginalVideoAspect
            && mWidth == mOriginalVideoWidth
            && mHeight == mOriginalVideoHeight;
        const Renderer::VideoModeHandoffStrategy handoffStrategy
            = Renderer::videoModeHandoffStrategy(
                mReusedPreGameDisplayBuffers, exactConfiguration);
        if (handoffStrategy
            == Renderer::VideoModeHandoffStrategy::RetainAdopted)
        {
            videoState retainedState {};
            const std::int32_t stateResult
                = videoGetState(VIDEO_PRIMARY, 0, &retainedState);
            recordTransition("retained_state", stateResult);
            if (stateResult != 0
                || retainedState.displayMode.resolution
                    != mRequestedVideoResolution
                || retainedState.displayMode.aspect
                    != mRequestedVideoAspect)
            {
                return fail("retained_confirm", -1);
            }
            return completeTransition("retained_adopted",
                retainedState.displayMode.resolution);
        }

        if (mVideoTransitionPlan.requiresBaseline720p)
        {
            std::uint32_t baselinePitch = mColorPitch;
            if (mVideoTransitionPlan.baselineSource
                == Renderer::VideoModeTransitionBufferSource::Adopted)
            {
                const bool adoptedReady = std::all_of(
                    mAdoptedDisplayBuffers.begin(),
                    mAdoptedDisplayBuffers.end(),
                    [](const RsxDisplayBufferHandle& buffer)
                    {
                        return buffer.ready();
                    })
                    && mAdoptedDisplayBuffers[0].pitch
                        == mAdoptedDisplayBuffers[1].pitch;
                if (!adoptedReady)
                    return fail("baseline_adopted", -1);
                baselinePitch = mAdoptedDisplayBuffers[0].pitch;
            }
            else if (mVideoTransitionPlan.baselineSource
                == Renderer::VideoModeTransitionBufferSource::Runtime)
            {
                if (!registerRuntime(1280, 720))
                    return fail("baseline_buffers", -1);
            }
            else
                return fail("baseline_source", -1);

            if (!configure(VIDEO_RESOLUTION_720, VIDEO_ASPECT_16_9,
                    baselinePitch, 1,
                    mFramePackedBaselineConfigureResult))
            {
                return fail("baseline_configure",
                    mFramePackedBaselineConfigureResult);
            }
        }

        std::int32_t configureResult = -1;
        std::int32_t& targetResult = mFramePackedRequested
            ? mFramePackedConfigureResult : configureResult;
        const std::int32_t waitForEvent
            = mRequestedVideoResolution == mConfiguredVideoResolution ? 0 : 1;
        if (handoffStrategy
            == Renderer::VideoModeHandoffStrategy::ConfigureThenRegisterAdopted)
        {
            if (!configure(mRequestedVideoResolution, mRequestedVideoAspect,
                    mColorPitch, waitForEvent, targetResult))
                return fail("target_configure", targetResult);
            recordTransition("target_configure", targetResult);
            if (!registerRuntime(
                    static_cast<std::uint16_t>(mWidth),
                    static_cast<std::uint16_t>(mHeight)))
                return fail("target_buffers", -1);
            recordTransition("target_buffers", 0);
        }
        else
        {
            if (!registerRuntime(
                    static_cast<std::uint16_t>(mWidth),
                    static_cast<std::uint16_t>(mHeight)))
                return fail("target_buffers", -1);
            recordTransition("target_buffers", 0);
            if (!configure(mRequestedVideoResolution, mRequestedVideoAspect,
                    mColorPitch, waitForEvent, targetResult))
                return fail("target_configure", targetResult);
            recordTransition("target_configure", targetResult);
        }

        videoResolution observedResolution {};
        const std::int32_t resolutionResult = videoGetResolution(
            mRequestedVideoResolution, &observedResolution);
        const bool resolutionMatches = resolutionResult == 0
            && observedResolution.width == mWidth
            && observedResolution.height == mHeight;
        recordTransition("target_resolution_advisory",
            resolutionResult != 0 ? resolutionResult
                                  : (resolutionMatches ? 0 : -1));

        videoState observedState {};
        const std::int32_t stateResult
            = videoGetState(VIDEO_PRIMARY, 0, &observedState);
        const bool stateMatches = stateResult == 0
            && observedState.displayMode.resolution
                == mRequestedVideoResolution;
        recordTransition("target_state_advisory",
            stateResult != 0 ? stateResult : (stateMatches ? 0 : -1));
        const bool confirmationDurable = recordVideoConfirmation(
            resolutionResult, observedResolution.width,
            observedResolution.height,
            static_cast<std::uint16_t>(mWidth),
            static_cast<std::uint16_t>(mHeight), stateResult,
            observedState.displayMode.resolution,
            mRequestedVideoResolution, resolutionMatches, stateMatches);
        std::printf(
            "OPENMW_PS3_VIDEO_CONFIRMATION schema=1 resolution_result=%d "
            "observed_size=%ux%u expected_size=%ux%u state_result=%d "
            "observed_resolution=0x%02x expected_resolution=0x%02x "
            "resolution_match=%u state_match=%u accepted=1 durable=%u\n",
            static_cast<int>(resolutionResult),
            static_cast<unsigned int>(observedResolution.width),
            static_cast<unsigned int>(observedResolution.height),
            static_cast<unsigned int>(mWidth),
            static_cast<unsigned int>(mHeight),
            static_cast<int>(stateResult),
            static_cast<unsigned int>(
                observedState.displayMode.resolution),
            static_cast<unsigned int>(mRequestedVideoResolution),
            resolutionMatches ? 1U : 0U, stateMatches ? 1U : 0U,
            confirmationDurable ? 1U : 0U);
        std::fflush(stdout);
        return completeTransition("complete", mRequestedVideoResolution);
    }

    bool RsxRenderDevice::restoreVideoMode()
    {
        SequentialStereo::stop();

        if (!mVideoModeChanged)
            return true;

        const Renderer::VideoModeShape original {
            mOriginalVideoWidth,
            mOriginalVideoHeight,
            mOriginalVideoResolution
                == VIDEO_RESOLUTION_720_3D_FRAME_PACKING,
        };
        std::array<std::uint32_t, FrameBufferCount> offsets {};
        Renderer::DisplayBufferCapacity capacity {};
        const char* bufferSource = "none";
        const bool runtimeBuffersReady = std::all_of(
            mFrameBuffers.begin(), mFrameBuffers.end(),
            [](const FrameBuffer& buffer)
            {
                return buffer.address != nullptr;
            });
        Renderer::DisplayBufferCapacity runtimeCapacity {};
        if (runtimeBuffersReady && mColorPitch != 0
            && mDisplayBufferCapacityHeight != 0)
        {
            runtimeCapacity.pitch = mColorPitch;
            runtimeCapacity.height = mDisplayBufferCapacityHeight;
            runtimeCapacity.ready = true;
        }
        const bool adoptedBuffersReady = std::all_of(
            mAdoptedDisplayBuffers.begin(), mAdoptedDisplayBuffers.end(),
            [](const RsxDisplayBufferHandle& buffer)
            {
                return buffer.ready();
            })
            && mAdoptedDisplayBuffers[0].pitch
                == mAdoptedDisplayBuffers[1].pitch;
        Renderer::DisplayBufferCapacity adoptedCapacity {};
        if (adoptedBuffersReady)
        {
            adoptedCapacity.pitch = mAdoptedDisplayBuffers[0].pitch;
            adoptedCapacity.height = std::min(
                mAdoptedDisplayBuffers[0].height,
                mAdoptedDisplayBuffers[1].height);
            adoptedCapacity.ready = true;
        }
        const bool preferAdopted = adoptedCapacity.ready
            && Renderer::canRepresent(adoptedCapacity, original)
            && !Renderer::canRepresent(runtimeCapacity, original);
        if (preferAdopted || (!runtimeCapacity.ready && adoptedCapacity.ready))
        {
            capacity = adoptedCapacity;
            for (std::uint32_t index = 0; index < FrameBufferCount; ++index)
                offsets[index] = mAdoptedDisplayBuffers[index].offset;
            bufferSource = "adopted";
        }
        else if (runtimeCapacity.ready)
        {
            capacity = runtimeCapacity;
            for (std::uint32_t index = 0; index < FrameBufferCount; ++index)
                offsets[index] = mFrameBuffers[index].offset;
            bufferSource = "runtime";
        }

        videoResolution currentResolution {};
        if (videoGetResolution(
                mConfiguredVideoResolution, &currentResolution) != 0)
        {
            std::printf(
                "OPENMW_PS3_VIDEO_MODE_RESTORE schema=1 target=invalid "
                "source=%s buffers=0 result=-1 resolution=0x%02x "
                "size=0x0 pitch=%u\n",
                bufferSource,
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(capacity.pitch));
            return false;
        }

        const Renderer::VideoModeShape current {
            currentResolution.width,
            currentResolution.height,
            mConfiguredVideoResolution
                == VIDEO_RESOLUTION_720_3D_FRAME_PACKING,
        };
        const Renderer::VideoModeRestorePlan plan
            = Renderer::planVideoModeRestore(
                mVideoModeChanged, original, current, capacity);
        if (!plan.valid)
        {
            std::printf(
                "OPENMW_PS3_VIDEO_MODE_RESTORE schema=1 target=invalid "
                "source=%s buffers=%u result=-1 resolution=0x%02x "
                "size=%ux%u pitch=%u\n",
                bufferSource,
                capacity.ready ? 1U : 0U,
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(current.width),
                static_cast<unsigned int>(current.height),
                static_cast<unsigned int>(capacity.pitch));
            return false;
        }
        if (!plan.requiresAction)
        {
            std::printf(
                "OPENMW_PS3_VIDEO_MODE_RESTORE schema=1 "
                "target=retained_ordinary source=%s buffers=%u result=0 "
                "resolution=0x%02x size=%ux%u pitch=%u\n",
                bufferSource,
                capacity.ready ? 1U : 0U,
                static_cast<unsigned int>(mConfiguredVideoResolution),
                static_cast<unsigned int>(current.width),
                static_cast<unsigned int>(current.height),
                static_cast<unsigned int>(capacity.pitch));
            return true;
        }

        const bool restoreOriginal
            = plan.target == Renderer::VideoModeRestoreTarget::Original;
        const std::uint8_t targetResolution = restoreOriginal
            ? mOriginalVideoResolution : VIDEO_RESOLUTION_720;
        const std::uint8_t targetAspect = restoreOriginal
            ? mOriginalVideoAspect : VIDEO_ASPECT_16_9;
        const char* targetName = restoreOriginal ? "original" : "safe_720";
        bool displayBuffersRestored = capacity.ready;
        for (std::uint32_t index = 0;
             displayBuffersRestored && index < FrameBufferCount; ++index)
        {
            if (gcmSetDisplayBuffer(index, offsets[index], capacity.pitch,
                    plan.shape.width, plan.shape.height) != 0)
                displayBuffersRestored = false;
        }

        videoConfiguration configuration {};
        configuration.resolution = targetResolution;
        configuration.format = VIDEO_BUFFER_FORMAT_XRGB;
        configuration.aspect = targetAspect;
        configuration.pitch = capacity.pitch;
        std::int32_t restoreResult = -1;
        if (displayBuffersRestored)
        {
            restoreResult
                = videoConfigure(VIDEO_PRIMARY, &configuration, nullptr, 1);
        }
        if (restoreResult == 0)
        {
            mConfiguredVideoResolution = targetResolution;
            mVideoModeChanged
                = targetResolution != mOriginalVideoResolution;
            mFramePackedActive
                = targetResolution
                == VIDEO_RESOLUTION_720_3D_FRAME_PACKING;
        }
        std::printf(
            "OPENMW_PS3_VIDEO_MODE_RESTORE schema=1 target=%s "
            "source=%s buffers=%u result=%d resolution=0x%02x "
            "size=%ux%u pitch=%u\n",
            targetName,
            bufferSource,
            displayBuffersRestored ? 1U : 0U,
            static_cast<int>(restoreResult),
            static_cast<unsigned int>(targetResolution),
            static_cast<unsigned int>(plan.shape.width),
            static_cast<unsigned int>(plan.shape.height),
            static_cast<unsigned int>(capacity.pitch));
        return displayBuffersRestored && restoreResult == 0;
    }

    bool RsxRenderDevice::allocateSurfaces()
    {
        if (!mVideoTransitionPlan.valid
            || !mVideoTransitionPlan.runtimeBuffers.ready)
            return false;
        mColorPitch = mVideoTransitionPlan.runtimeBuffers.pitch;
        mDisplayBufferCapacityHeight
            = mVideoTransitionPlan.runtimeBuffers.height;
        // Two completed pairs, with left/right display banks like NSPS3.
        // Logical output stays 720p; only scanout capacity includes both eyes.
        if (mStereoMode == Renderer::StereoPresentationMode::FrameSequential)
            mDisplayBufferCapacityHeight = std::max<std::uint16_t>(mDisplayBufferCapacityHeight, 1470);
        mDepthPitch = mWidth * sizeof(std::uint32_t);
        const std::size_t colorBytes = static_cast<std::size_t>(mColorPitch)
            * mDisplayBufferCapacityHeight;
        const std::size_t depthBytes = static_cast<std::size_t>(mDepthPitch) * mHeight;

        const bool adoptedBuffersReusable
            = mVideoTransitionPlan.reuseAdoptedBuffers && std::all_of(
            mAdoptedDisplayBuffers.begin(), mAdoptedDisplayBuffers.end(),
            [this](const RsxDisplayBufferHandle& buffer)
            {
                return buffer.ready() && buffer.pitch == mColorPitch
                    && buffer.height >= mDisplayBufferCapacityHeight;
            });

        for (std::uint32_t index = 0; index < FrameBufferCount; ++index)
        {
            FrameBuffer& frameBuffer = mFrameBuffers[index];
            if (adoptedBuffersReusable)
            {
                frameBuffer.address = static_cast<std::uint32_t*>(
                    mAdoptedDisplayBuffers[index].address);
                frameBuffer.offset = mAdoptedDisplayBuffers[index].offset;
            }
            else
            {
                frameBuffer.address = static_cast<std::uint32_t*>(
                    rsxMemalign(64, colorBytes));
                if (frameBuffer.address == nullptr
                    || rsxAddressToOffset(frameBuffer.address,
                        &frameBuffer.offset) != 0)
                    return false;
            }
            std::fill_n(frameBuffer.address,
                colorBytes / sizeof(std::uint32_t), 0x5a5a5a5aU);
        }
        mReusedPreGameDisplayBuffers = adoptedBuffersReusable;
        if (adoptedBuffersReusable)
            mAdoptedDisplayBuffers = {};

        mDepthBuffer = static_cast<std::uint32_t*>(rsxMemalign(64, depthBytes));
        if (mDepthBuffer == nullptr || rsxAddressToOffset(mDepthBuffer, &mDepthOffset) != 0)
            return false;
        std::memset(mDepthBuffer, 0, depthBytes);
        return true;
    }

    bool RsxRenderDevice::allocateRenderTarget(
        RenderTarget& target, std::uint32_t width, std::uint32_t height)
    {
        if (width == 0 || height == 0 || width > 4096 || height > 4096)
            return false;
        target.width = width;
        target.height = height;
        target.colorPitch = (width * sizeof(std::uint32_t) + 63U) & ~63U;
        target.depthPitch = target.colorPitch;
        const std::size_t colorBytes = static_cast<std::size_t>(target.colorPitch) * height;
        const std::size_t depthBytes = static_cast<std::size_t>(target.depthPitch) * height;
        target.allocationBytes = colorBytes + depthBytes;

        target.colorAddress = static_cast<std::uint32_t*>(rsxMemalign(128, colorBytes));
        target.depthAddress = static_cast<std::uint32_t*>(rsxMemalign(128, depthBytes));
        if (target.colorAddress == nullptr || target.depthAddress == nullptr)
            return false;
        std::fill_n(target.colorAddress, colorBytes / sizeof(std::uint32_t), 0x5a5a5a5aU);
        std::fill_n(target.depthAddress, depthBytes / sizeof(std::uint32_t), 0x5a5a5a5aU);
        return rsxAddressToOffset(target.colorAddress, &target.colorOffset) == 0
            && rsxAddressToOffset(target.depthAddress, &target.depthOffset) == 0;
    }

    void RsxRenderDevice::freeRenderTarget(RenderTarget& target)
    {
        if (target.depthAddress != nullptr)
            rsxFree(target.depthAddress);
        if (target.colorAddress != nullptr)
            rsxFree(target.colorAddress);
        target = {};
    }

    bool RsxRenderDevice::initializeShaders()
    {
        mVertexProgram = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(solid_color_vpo));
        mFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(solid_color_fpo));
        mTexturedVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(textured_lod_vpo));
        mTexturedFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(textured_lod_fpo));

        std::uint32_t vertexMicrocodeBytes = 0;
        std::uint32_t fragmentMicrocodeBytes = 0;
        void* fragmentSource = nullptr;
        rsxVertexProgramGetUCode(mVertexProgram, &mVertexMicrocode, &vertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mFragmentProgram, &fragmentSource, &fragmentMicrocodeBytes);
        if (mVertexMicrocode == nullptr || fragmentSource == nullptr || vertexMicrocodeBytes == 0
            || fragmentMicrocodeBytes == 0)
            return false;

        mPositionAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "position");
        mColorAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "color");
        if (mPositionAttribute == nullptr || mColorAttribute == nullptr)
            return false;

        mFragmentMicrocode = static_cast<std::uint32_t*>(rsxMemalign(64, fragmentMicrocodeBytes));
        if (mFragmentMicrocode == nullptr)
            return false;
        std::memcpy(mFragmentMicrocode, fragmentSource, fragmentMicrocodeBytes);
        if (rsxAddressToOffset(mFragmentMicrocode, &mFragmentMicrocodeOffset) != 0)
            return false;

        std::uint32_t texturedVertexMicrocodeBytes = 0;
        std::uint32_t texturedFragmentMicrocodeBytes = 0;
        void* texturedFragmentSource = nullptr;
        rsxVertexProgramGetUCode(
            mTexturedVertexProgram, &mTexturedVertexMicrocode, &texturedVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(
            mTexturedFragmentProgram, &texturedFragmentSource, &texturedFragmentMicrocodeBytes);
        if (mTexturedVertexMicrocode == nullptr || texturedFragmentSource == nullptr
            || texturedVertexMicrocodeBytes == 0 || texturedFragmentMicrocodeBytes == 0)
            return false;

        mTexturedPositionAttribute = rsxVertexProgramGetAttrib(mTexturedVertexProgram, "position");
        mTexturedTexcoordAttribute = rsxVertexProgramGetAttrib(mTexturedVertexProgram, "texcoord");
        mTexturedColorAttribute = rsxVertexProgramGetAttrib(mTexturedVertexProgram, "color");
        mTextureSamplerAttribute = rsxFragmentProgramGetAttrib(mTexturedFragmentProgram, "texture");
        mTextureLodConstant = rsxFragmentProgramGetConst(mTexturedFragmentProgram, "lod");
        if (mTexturedPositionAttribute == nullptr || mTexturedTexcoordAttribute == nullptr
            || mTexturedColorAttribute == nullptr || mTextureSamplerAttribute == nullptr
            || mTextureLodConstant == nullptr)
            return false;

        mTexturedFragmentMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(64, texturedFragmentMicrocodeBytes));
        if (mTexturedFragmentMicrocode == nullptr)
            return false;
        std::memcpy(mTexturedFragmentMicrocode, texturedFragmentSource, texturedFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mTexturedFragmentMicrocode, &mTexturedFragmentMicrocodeOffset) != 0)
            return false;
        return true;
    }

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
    bool RsxRenderDevice::initializeWorldShader()
    {
        mWorldVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(world_lit_branch_free_primary_vpo));
        mWorldFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(world_lit_fpo));

        std::uint32_t vertexMicrocodeBytes = 0;
        std::uint32_t fragmentMicrocodeBytes = 0;
        void* fragmentSource = nullptr;
        rsxVertexProgramGetUCode(
            mWorldVertexProgram, &mWorldVertexMicrocode, &vertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(
            mWorldFragmentProgram, &fragmentSource, &fragmentMicrocodeBytes);
        if (mWorldVertexMicrocode == nullptr || fragmentSource == nullptr
            || vertexMicrocodeBytes == 0 || fragmentMicrocodeBytes == 0)
            return false;

        mWorldPositionAttribute = rsxVertexProgramGetAttrib(mWorldVertexProgram, "position");
        mWorldNormalAttribute = rsxVertexProgramGetAttrib(mWorldVertexProgram, "normal");
        mWorldTexcoordAttribute = rsxVertexProgramGetAttrib(mWorldVertexProgram, "texcoord");
        mWorldColorAttribute = rsxVertexProgramGetAttrib(mWorldVertexProgram, "vertexColor");
        mWorldDiffuseSampler = rsxFragmentProgramGetAttrib(mWorldFragmentProgram, "diffuseMap");
        for (std::size_t index = 0; index < mWorldShadowSamplers.size(); ++index)
        {
            char name[32] {};
            ::snprintf(name, sizeof(name), "shadowTexture%u", static_cast<unsigned int>(index));
            mWorldShadowSamplers[index] = rsxFragmentProgramGetAttrib(mWorldFragmentProgram, name);
        }

        mWorldModelViewProjection
            = rsxVertexProgramGetConst(mWorldVertexProgram, "modelViewProjection");
        mWorldModelView = rsxVertexProgramGetConst(mWorldVertexProgram, "modelView");
        mWorldTextureMatrix = rsxVertexProgramGetConst(mWorldVertexProgram, "textureMatrix");
        for (std::size_t index = 0; index < mWorldShadowMatrices.size(); ++index)
        {
            char name[32] {};
            ::snprintf(name, sizeof(name), "shadowMatrix%u", static_cast<unsigned int>(index));
            mWorldShadowMatrices[index] = rsxVertexProgramGetConst(mWorldVertexProgram, name);
        }
        const auto loadArray = [this](std::array<rsxProgramConst*, 8>& constants, const char* base)
        {
            for (std::size_t index = 0; index < constants.size(); ++index)
            {
                char name[40] {};
                ::snprintf(name, sizeof(name), "%s[%u]", base, static_cast<unsigned int>(index));
                constants[index] = rsxVertexProgramGetConst(mWorldVertexProgram, name);
            }
        };
        loadArray(mWorldLightPosition, "lightPosition");
        loadArray(mWorldLightAmbient, "lightAmbient");
        loadArray(mWorldLightDiffuse, "lightDiffuse");
        loadArray(mWorldLightSpecular, "lightSpecular");
        loadArray(mWorldLightAttenuation, "lightAttenuation");
        mWorldPointLightCount = rsxVertexProgramGetConst(mWorldVertexProgram, "pointLightCount");
        mWorldMaterialAmbient = rsxVertexProgramGetConst(mWorldVertexProgram, "materialAmbient");
        mWorldMaterialDiffuse = rsxVertexProgramGetConst(mWorldVertexProgram, "materialDiffuse");
        mWorldMaterialEmission = rsxVertexProgramGetConst(mWorldVertexProgram, "materialEmission");
        mWorldMaterialSpecular = rsxVertexProgramGetConst(mWorldVertexProgram, "materialSpecular");
        mWorldMaterialShininess
            = rsxVertexProgramGetConst(mWorldVertexProgram, "materialShininess");
        mWorldGlobalAmbient = rsxVertexProgramGetConst(mWorldVertexProgram, "globalAmbient");
        mWorldEmissiveMult = rsxVertexProgramGetConst(mWorldVertexProgram, "emissiveMult");
        mWorldSpecularStrength
            = rsxVertexProgramGetConst(mWorldVertexProgram, "specularStrength");

        mWorldFogColor = rsxFragmentProgramGetConst(mWorldFragmentProgram, "fogColor");
        mWorldFogStart = rsxFragmentProgramGetConst(mWorldFragmentProgram, "fogStart");
        mWorldFogScale = rsxFragmentProgramGetConst(mWorldFragmentProgram, "fogScale");
        mWorldMaximumShadowDistance
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "maximumShadowMapDistance");
        mWorldShadowFadeStart
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "shadowFadeStart");
        mWorldShadowDepthBias
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "shadowDepthBias");
        mWorldShadowCompareSign
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "shadowCompareSign");
        mWorldAlphaRef = rsxFragmentProgramGetConst(mWorldFragmentProgram, "alphaRef");
        mWorldAlphaTestEnabled
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "alphaTestEnabled");
        mWorldAmbientFloor
            = rsxFragmentProgramGetConst(mWorldFragmentProgram, "ambientFloor");

        const bool reflectionComplete = mWorldPositionAttribute != nullptr
            && mWorldNormalAttribute != nullptr && mWorldTexcoordAttribute != nullptr
            && mWorldColorAttribute != nullptr && mWorldDiffuseSampler != nullptr
            && std::all_of(mWorldShadowSamplers.begin(), mWorldShadowSamplers.end(),
                [](const auto* value) { return value != nullptr; })
            && mWorldModelViewProjection != nullptr && mWorldModelView != nullptr
            && mWorldTextureMatrix != nullptr
            && std::all_of(mWorldShadowMatrices.begin(), mWorldShadowMatrices.end(),
                [](const auto* value) { return value != nullptr; })
            && allPresent(mWorldLightPosition)
            && allPresentAfterFirst(mWorldLightAmbient)
            && allPresent(mWorldLightDiffuse)
            && mWorldLightSpecular[0] != nullptr
            && allPresentAfterFirst(mWorldLightAttenuation)
            && mWorldPointLightCount != nullptr
            && mWorldMaterialAmbient != nullptr && mWorldMaterialDiffuse != nullptr
            && mWorldMaterialEmission != nullptr && mWorldMaterialSpecular != nullptr
            && mWorldMaterialShininess != nullptr && mWorldGlobalAmbient != nullptr
            && mWorldEmissiveMult != nullptr && mWorldSpecularStrength != nullptr
            && mWorldFogColor != nullptr && mWorldFogStart != nullptr
            && mWorldFogScale != nullptr && mWorldMaximumShadowDistance != nullptr
            && mWorldShadowFadeStart != nullptr && mWorldShadowDepthBias != nullptr
            && mWorldShadowCompareSign != nullptr && mWorldAlphaRef != nullptr
            && mWorldAlphaTestEnabled != nullptr && mWorldAmbientFloor != nullptr;
        if (!reflectionComplete)
            return false;

        mWorldFragmentMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(64, fragmentMicrocodeBytes));
        if (mWorldFragmentMicrocode == nullptr)
            return false;
        std::memcpy(mWorldFragmentMicrocode, fragmentSource, fragmentMicrocodeBytes);
        return rsxAddressToOffset(mWorldFragmentMicrocode, &mWorldFragmentMicrocodeOffset) == 0;
    }

    bool RsxRenderDevice::initializeNifSceneProbe()
    {
        using namespace Content::Generated;
        if (Summary.vertexCount != Vertices.size() || Summary.indexCount != Indices.size()
            || Summary.textureCount != Textures.size() || Summary.texturePixels != TexturePixels.size()
            || Summary.renderedShapes != Shapes.size() || Summary.batchCount != Batches.size()
            || Summary.objectInstances == 0 || Shapes.empty() || Batches.empty()
            || Lights.empty() || Lights.size() > 8 || Scene.nearPlane <= 0.0F
            || Scene.farPlane <= Scene.nearPlane || Scene.fieldOfViewDegrees <= 0.0F
            || Scene.fieldOfViewDegrees >= 180.0F)
            return false;
        if (!initializeWorldShader())
            return false;

        mNifVertices = rsxMemalign(128, sizeof(Vertices));
        mNifIndices = static_cast<std::uint16_t*>(rsxMemalign(128, sizeof(Indices)));
        mNifTexturePixels
            = static_cast<std::uint32_t*>(rsxMemalign(128, sizeof(TexturePixels)));
        if (mNifVertices == nullptr || mNifIndices == nullptr || mNifTexturePixels == nullptr)
            return false;
        std::memcpy(mNifVertices, Vertices.data(), sizeof(Vertices));
        std::memcpy(mNifIndices, Indices.data(), sizeof(Indices));
        std::memcpy(mNifTexturePixels, TexturePixels.data(), sizeof(TexturePixels));
        return rsxAddressToOffset(mNifVertices, &mNifVertexOffset) == 0
            && rsxAddressToOffset(mNifIndices, &mNifIndexOffset) == 0
            && rsxAddressToOffset(mNifTexturePixels, &mNifTextureOffset) == 0;
    }
#endif

    bool RsxRenderDevice::initializeUploadArena()
    {
        return mUploadArena.initialize(mContext, UploadSegmentBytes, UploadFirstLabel);
    }

    bool RsxRenderDevice::initializeGeometry()
    {
        static constexpr std::array<Vertex, 3> Triangle = {
            Vertex { { 0.0F, 0.82F, 0.0F, 1.0F }, { 1.0F, 0.08F, 0.05F, 1.0F } },
            Vertex { { -0.82F, -0.72F, 0.0F, 1.0F }, { 0.05F, 1.0F, 0.08F, 1.0F } },
            Vertex { { 0.82F, -0.72F, 0.0F, 1.0F }, { 0.08F, 0.05F, 1.0F, 1.0F } },
        };

        mVertices = static_cast<Vertex*>(rsxMemalign(128, sizeof(Triangle)));
        if (mVertices == nullptr)
            return false;
        std::memcpy(mVertices, Triangle.data(), sizeof(Triangle));
        return rsxAddressToOffset(mVertices, &mVertexOffset) == 0;
    }

    bool RsxRenderDevice::initializePresentationFilterGeometry()
    {
        if (mPresentationFilterMode
            == Renderer::PresentationFilterMode::Off)
            return true;

        const bool crt = mPresentationFilterMode
            == Renderer::PresentationFilterMode::Crt;
        const std::uint32_t quadCount = PresentationFilterLineCount
            + (crt ? PresentationFilterBorderQuadCount : 0U);
        mPresentationFilterVertexCount = quadCount * VerticesPerQuad;
        const std::size_t bytes = static_cast<std::size_t>(
            mPresentationFilterVertexCount) * sizeof(Vertex);
        mPresentationFilterVertices
            = static_cast<Vertex*>(rsxMemalign(128, bytes));
        if (mPresentationFilterVertices == nullptr)
            return false;

        std::uint32_t vertex = 0;
        const auto addQuad = [this, &vertex](float left, float right,
                                 float bottom, float top,
                                 const std::array<float, 4>& color)
        {
            const std::array<std::array<float, 2>, VerticesPerQuad> points {
                std::array<float, 2> { left, bottom },
                std::array<float, 2> { right, bottom },
                std::array<float, 2> { right, top },
                std::array<float, 2> { left, bottom },
                std::array<float, 2> { right, top },
                std::array<float, 2> { left, top },
            };
            for (const auto& point : points)
            {
                Vertex& output = mPresentationFilterVertices[vertex++];
                output = Vertex {
                    { point[0], point[1], 0.0F, 1.0F },
                    { color[0], color[1], color[2], color[3] },
                };
            }
        };

        const std::array<float, 4> lineColor = crt
            ? std::array<float, 4> { 0.02F, 0.04F, 0.02F, 0.08F }
            : std::array<float, 4> { 0.0F, 0.0F, 0.0F, 0.08F };
        const float rowHeight
            = 2.0F / static_cast<float>(PresentationFilterLineCount);
        for (std::uint32_t line = 0;
             line < PresentationFilterLineCount; ++line)
        {
            const float bottom = -1.0F
                + static_cast<float>(line) * rowHeight;
            const float top = bottom + rowHeight * 0.16F;
            addQuad(-1.0F, 1.0F, bottom, top, lineColor);
        }

        if (crt)
        {
            constexpr std::array<float, 4> EdgeColor {
                0.0F, 0.0F, 0.0F, 0.08F
            };
            addQuad(-1.0F, -0.94F, -1.0F, 1.0F, EdgeColor);
            addQuad(0.94F, 1.0F, -1.0F, 1.0F, EdgeColor);
            addQuad(-1.0F, 1.0F, 0.92F, 1.0F, EdgeColor);
            addQuad(-1.0F, 1.0F, -1.0F, -0.92F, EdgeColor);
        }

        if (vertex != mPresentationFilterVertexCount)
            return false;
        return rsxAddressToOffset(mPresentationFilterVertices,
            &mPresentationFilterVertexOffset) == 0;
    }

    bool RsxRenderDevice::initializeTextureProbe()
    {
        std::array<TexturedVertex, 12> vertices {};
        const auto setQuad = [&vertices](std::size_t base, float left, float right)
        {
            constexpr float Bottom = 0.2F;
            constexpr float Top = 0.85F;
            constexpr float White[4] = { 1.0F, 1.0F, 1.0F, 1.0F };
            vertices[base + 0] = TexturedVertex {
                { left, Bottom, 0.0F, 1.0F }, { 0.0F, 1.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 1] = TexturedVertex {
                { right, Bottom, 0.0F, 1.0F }, { 1.0F, 1.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 2] = TexturedVertex {
                { right, Top, 0.0F, 1.0F }, { 1.0F, 0.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 3] = TexturedVertex {
                { left, Top, 0.0F, 1.0F }, { 0.0F, 0.0F }, { White[0], White[1], White[2], White[3] }
            };
        };
        setQuad(0, -0.9F, -0.35F);
        setQuad(4, -0.275F, 0.275F);
        setQuad(8, 0.35F, 0.9F);

        static constexpr std::array<std::uint16_t, 18> Indices = {
            0, 1, 2, 0, 2, 3,
            4, 5, 6, 4, 6, 7,
            8, 9, 10, 8, 10, 11,
        };

        mTexturedVertices = static_cast<TexturedVertex*>(rsxMemalign(128, sizeof(vertices)));
        mTexturedIndices = static_cast<std::uint16_t*>(rsxMemalign(128, sizeof(Indices)));
        if (mTexturedVertices == nullptr || mTexturedIndices == nullptr)
            return false;
        std::memcpy(mTexturedVertices, vertices.data(), sizeof(vertices));
        std::memcpy(mTexturedIndices, Indices.data(), sizeof(Indices));
        if (rsxAddressToOffset(mTexturedVertices, &mTexturedVertexOffset) != 0
            || rsxAddressToOffset(mTexturedIndices, &mTexturedIndexOffset) != 0)
            return false;

        std::size_t textureBytes = 0;
        for (std::uint32_t level = 0; level < TextureMipLevels; ++level)
            textureBytes += static_cast<std::size_t>(TexturePitch) * (TextureHeight >> level);
        mTexturePixels = static_cast<std::uint32_t*>(rsxMemalign(128, textureBytes));
        if (mTexturePixels == nullptr)
            return false;

        static constexpr std::array<std::uint32_t, TextureMipLevels> MipColors = {
            0xffff2020U,
            0xff20ff20U,
            0xff2020ffU,
            0xffffffffU,
        };
        auto* textureBytesAddress = reinterpret_cast<unsigned char*>(mTexturePixels);
        std::size_t levelOffset = 0;
        for (std::uint32_t level = 0; level < TextureMipLevels; ++level)
        {
            const std::size_t levelBytes
                = static_cast<std::size_t>(TexturePitch) * (TextureHeight >> level);
            std::fill_n(reinterpret_cast<std::uint32_t*>(textureBytesAddress + levelOffset),
                levelBytes / sizeof(std::uint32_t), MipColors[level]);
            levelOffset += levelBytes;
        }
        return rsxAddressToOffset(mTexturePixels, &mTextureOffset) == 0;
    }

    bool RsxRenderDevice::initializeStateGeometry()
    {
        std::array<Vertex, StateVertexCount> vertices {};
        std::size_t cursor = 0;
        const auto appendQuad = [&vertices, &cursor](float left, float right, float bottom, float top,
                                    float z, const std::array<float, 4>& color)
        {
            const auto vertex = [&color, z](float x, float y)
            {
                return Vertex { { x, y, z, 1.0F }, { color[0], color[1], color[2], color[3] } };
            };
            vertices[cursor++] = vertex(left, bottom);
            vertices[cursor++] = vertex(right, bottom);
            vertices[cursor++] = vertex(right, top);
            vertices[cursor++] = vertex(left, bottom);
            vertices[cursor++] = vertex(right, top);
            vertices[cursor++] = vertex(left, top);
        };

        constexpr std::array<float, 4> Red = { 1.0F, 0.0F, 0.0F, 1.0F };
        constexpr std::array<float, 4> HalfRed = { 1.0F, 0.0F, 0.0F, 0.5F };
        constexpr std::array<float, 4> HalfGreen = { 0.0F, 1.0F, 0.0F, 0.5F };
        constexpr std::array<float, 4> Green = { 0.0F, 1.0F, 0.0F, 1.0F };
        constexpr std::array<float, 4> Blue = { 0.0F, 0.0F, 1.0F, 1.0F };
        constexpr std::array<float, 4> Yellow = { 1.0F, 1.0F, 0.0F, 1.0F };

        appendQuad(-0.95F, -0.55F, 0.25F, 0.85F, 0.0F, Red);
        appendQuad(-0.45F, -0.05F, 0.25F, 0.85F, 0.0F, Blue);
        appendQuad(-0.45F, -0.05F, 0.25F, 0.85F, 0.0F, HalfRed);
        appendQuad(0.05F, 0.45F, 0.25F, 0.85F, -0.5F, Green);
        appendQuad(0.05F, 0.45F, 0.25F, 0.85F, 0.5F, Red);

        vertices[cursor++] = Vertex { { 0.57F, 0.25F, 0.0F, 1.0F }, { 0.0F, 1.0F, 0.0F, 1.0F } };
        vertices[cursor++] = Vertex { { 0.75F, 0.25F, 0.0F, 1.0F }, { 0.0F, 1.0F, 0.0F, 1.0F } };
        vertices[cursor++] = Vertex { { 0.66F, 0.85F, 0.0F, 1.0F }, { 0.0F, 1.0F, 0.0F, 1.0F } };
        vertices[cursor++] = Vertex { { 0.86F, 0.85F, 0.0F, 1.0F }, { 1.0F, 0.0F, 0.0F, 1.0F } };
        vertices[cursor++] = Vertex { { 0.95F, 0.25F, 0.0F, 1.0F }, { 1.0F, 0.0F, 0.0F, 1.0F } };
        vertices[cursor++] = Vertex { { 0.77F, 0.25F, 0.0F, 1.0F }, { 1.0F, 0.0F, 0.0F, 1.0F } };

        appendQuad(-1.0F, 1.0F, -1.0F, 1.0F, 0.0F, Yellow);
        appendQuad(-0.9F, -0.64F, -0.8F, -0.2F, 0.0F, HalfRed);
        appendQuad(-0.64F, -0.38F, -0.8F, -0.2F, 0.0F, HalfGreen);
        if (cursor != vertices.size())
            return false;

        mStateVertices = static_cast<Vertex*>(rsxMemalign(128, sizeof(vertices)));
        if (mStateVertices == nullptr)
            return false;
        std::memcpy(mStateVertices, vertices.data(), sizeof(vertices));
        return rsxAddressToOffset(mStateVertices, &mStateVertexOffset) == 0;
    }

    bool RsxRenderDevice::initializeRenderTargets()
    {
        if (!allocateRenderTarget(mColorTarget, OffscreenSize, OffscreenSize))
            return false;
        for (RenderTarget& target : mShadowTargets)
        {
            if (!allocateRenderTarget(target, OffscreenSize, OffscreenSize))
                return false;
        }
        // Mono renders directly into the adopted display surface. Stereo eye
        // color/depth targets are allocated at their actual presentation-eye
        // size: 1280x720 for FP/FS and 960x1080 for 1080p SBS. This keeps SBS
        // at 16,588,800 bytes rather than spending 33,177,600 bytes on two
        // full 1080p intermediates before horizontal packing.
        if (!mStereoActive)
            return true;
        std::uint32_t eyeWidth = mWidth;
        std::uint32_t eyeHeight = mHeight;
        if (mStereoActive)
        {
            const Renderer::StereoLayoutPlan layout
                = Renderer::stereoLayoutPlan(mDisplayProfile);
            if (!Renderer::isValid(layout))
                return false;
            eyeWidth = layout.eyes[0].width;
            eyeHeight = layout.eyes[0].height;
        }
        for (RenderTarget& target : mEyeTargets)
        {
            if (!allocateRenderTarget(target, eyeWidth, eyeHeight))
                return false;
        }
        return true;
    }

    bool RsxRenderDevice::initializeCompositionGeometry()
    {
        std::array<TexturedVertex, 12> vertices {};
        const auto setQuad = [&vertices](std::size_t base, float left, float right)
        {
            constexpr float White[4] = { 1.0F, 1.0F, 1.0F, 1.0F };
            vertices[base + 0] = TexturedVertex {
                { left, -1.0F, 0.0F, 1.0F }, { 0.0F, 1.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 1] = TexturedVertex {
                { right, -1.0F, 0.0F, 1.0F }, { 1.0F, 1.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 2] = TexturedVertex {
                { right, 1.0F, 0.0F, 1.0F }, { 1.0F, 0.0F }, { White[0], White[1], White[2], White[3] }
            };
            vertices[base + 3] = TexturedVertex {
                { left, 1.0F, 0.0F, 1.0F }, { 0.0F, 0.0F }, { White[0], White[1], White[2], White[3] }
            };
        };
        setQuad(0, -1.0F, 1.0F);
        setQuad(4, -1.0F, 0.0F);
        setQuad(8, 0.0F, 1.0F);
        static constexpr std::array<std::uint16_t, 18> Indices = {
            0, 1, 2, 0, 2, 3,
            4, 5, 6, 4, 6, 7,
            8, 9, 10, 8, 10, 11,
        };

        std::array<Vertex, 12> shadowVertices {};
        std::size_t cursor = 0;
        const auto appendShadowQuad = [&shadowVertices, &cursor](float left, float right, float z,
                                          const std::array<float, 4>& color)
        {
            const auto vertex = [&color, z](float x, float y)
            {
                return Vertex { { x, y, z, 1.0F }, { color[0], color[1], color[2], color[3] } };
            };
            shadowVertices[cursor++] = vertex(left, -0.8F);
            shadowVertices[cursor++] = vertex(right, -0.8F);
            shadowVertices[cursor++] = vertex(right, 0.8F);
            shadowVertices[cursor++] = vertex(left, -0.8F);
            shadowVertices[cursor++] = vertex(right, 0.8F);
            shadowVertices[cursor++] = vertex(left, 0.8F);
        };
        appendShadowQuad(-0.9F, -0.1F, -0.5F, { 0.0F, 1.0F, 0.0F, 1.0F });
        appendShadowQuad(0.1F, 0.9F, 0.5F, { 1.0F, 0.0F, 0.0F, 1.0F });

        mCompositionVertices = static_cast<TexturedVertex*>(rsxMemalign(128, sizeof(vertices)));
        mCompositionIndices = static_cast<std::uint16_t*>(rsxMemalign(128, sizeof(Indices)));
        mShadowVertices = static_cast<Vertex*>(rsxMemalign(128, sizeof(shadowVertices)));
        if (mCompositionVertices == nullptr || mCompositionIndices == nullptr || mShadowVertices == nullptr)
            return false;
        std::memcpy(mCompositionVertices, vertices.data(), sizeof(vertices));
        std::memcpy(mCompositionIndices, Indices.data(), sizeof(Indices));
        std::memcpy(mShadowVertices, shadowVertices.data(), sizeof(shadowVertices));
        return rsxAddressToOffset(mCompositionVertices, &mCompositionVertexOffset) == 0
            && rsxAddressToOffset(mCompositionIndices, &mCompositionIndexOffset) == 0
            && rsxAddressToOffset(mShadowVertices, &mShadowVertexOffset) == 0;
    }

    bool RsxRenderDevice::initializeReadback()
    {
        if (mReadbackBuffer != nullptr)
            return mReadbackMapped;

        // A deliberately different destination pitch prevents librsx from
        // collapsing the 2D copy into one multi-megabyte transfer row.
        mReadbackPitch = mColorPitch + 128;
        if (mNativeWorldReadbackRequested)
        {
            // The owner-world certification streams framebuffer bands through one LV2 page. A full-frame
            // reservation starves GOTY startup; standalone renderer probes retain their original full buffer.
            mReadbackBytes = IoMappingAlignment;
            mReadbackMappedBytes = IoMappingAlignment;
        }
        else
        {
            mReadbackBytes = static_cast<std::size_t>(mReadbackPitch) * mHeight;
            mReadbackMappedBytes = (mReadbackBytes + IoMappingAlignment - 1)
                & ~(static_cast<std::size_t>(IoMappingAlignment) - 1);
        }
        sys_mem_addr_t readbackAddress = 0;
        if (sysMemoryAllocate(mReadbackMappedBytes,
                SYS_MEMORY_PAGE_SIZE_1M, &readbackAddress)
            != 0)
            return false;
        mReadbackBuffer = reinterpret_cast<std::uint32_t*>(
            static_cast<std::uintptr_t>(readbackAddress));
        mReadbackSystemAllocated = true;
        std::memset(mReadbackBuffer, 0xa5, mReadbackBytes);
        flushReadbackCache();
        if (gcmMapMainMemory(mReadbackBuffer, mReadbackMappedBytes, &mReadbackOffset) != 0)
            return false;
        mReadbackMapped = true;
        return true;
    }

    bool RsxRenderDevice::releaseReadback()
    {
        if (mReadbackBuffer == nullptr)
            return true;

        bool released = true;
        if (mReadbackMapped)
            released = gcmUnmapEaIoAddress(mReadbackBuffer) == 0;
        if (mReadbackSystemAllocated)
        {
            released = sysMemoryFree(static_cast<sys_mem_addr_t>(
                reinterpret_cast<std::uintptr_t>(mReadbackBuffer))) == 0
                && released;
        }
        else
            std::free(mReadbackBuffer);
        mReadbackBuffer = nullptr;
        mReadbackOffset = 0;
        mReadbackPitch = 0;
        mReadbackBytes = 0;
        mReadbackMappedBytes = 0;
        mReadbackMapped = false;
        mReadbackSystemAllocated = false;
        return released;
    }

    void RsxRenderDevice::setSurface(std::uint32_t index)
    {
        setSurface(mFrameBuffers[index].offset, mColorPitch, mDepthOffset, mDepthPitch, mWidth, mHeight);
    }

    void RsxRenderDevice::setSurface(const RenderTarget& target)
    {
        setSurface(target.colorOffset, target.colorPitch, target.depthOffset, target.depthPitch,
            target.width, target.height);
    }

    void RsxRenderDevice::setSurface(std::uint32_t colorOffset, std::uint32_t colorPitch,
        std::uint32_t depthOffset, std::uint32_t depthPitch,
        std::uint32_t width, std::uint32_t height)
    {
        bool wp1022MainDisplaySurface = false;
        if ((wp1022CloudProductionAlphaEnabled()
                || wp1025MainDisplayA8Enabled())
            && mDepthBuffer != nullptr && depthOffset == mDepthOffset)
        {
            for (const FrameBuffer& frameBuffer : mFrameBuffers)
            {
                if (frameBuffer.address != nullptr
                    && colorOffset == frameBuffer.offset)
                {
                    wp1022MainDisplaySurface = true;
                    break;
                }
            }
        }
        gcmSurface surface {};
        surface.colorFormat = wp1022MainDisplaySurface
            ? GCM_SURFACE_A8R8G8B8 : GCM_SURFACE_X8R8G8B8;
        surface.colorTarget = GCM_SURFACE_TARGET_0;
        surface.colorLocation[0] = GCM_LOCATION_RSX;
        surface.colorOffset[0] = colorOffset;
        surface.colorPitch[0] = colorPitch;
        for (std::uint32_t attachment = 1; attachment < 4; ++attachment)
        {
            surface.colorLocation[attachment] = GCM_LOCATION_RSX;
            surface.colorOffset[attachment] = 0;
            surface.colorPitch[attachment] = 64;
        }
        surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
        surface.depthLocation = GCM_LOCATION_RSX;
        surface.depthOffset = depthOffset;
        surface.depthPitch = depthPitch;
        surface.type = GCM_SURFACE_TYPE_LINEAR;
        surface.antiAlias = GCM_SURFACE_CENTER_1;
        surface.width = width;
        surface.height = height;
        surface.x = 0;
        surface.y = 0;
        rsxSetSurface(mContext, &surface);
        if (wp1025MainDisplayA8Enabled() && wp1022MainDisplaySurface)
        {
            static bool Reported = false;
            if (!Reported)
            {
                Reported = true;
                constexpr const char* Result
                    = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT schema=1 "
                      "enabled=1 surface_scope=main_display_only "
                      "surface_format=a8r8g8b8 same_storage=1 "
                      "ordinary_submission=1 diagnostic_draw=0 "
                      "diagnostic_clear=0 submission_readback=0\n";
                static_cast<void>(writeTextFile(
                    Wp1025MainDisplayA8MarkerPath, Result));
                std::printf(
                    "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8 schema=1 enabled=1 "
                    "surface_format=a8r8g8b8\n");
                std::fflush(stdout);
            }
        }

        ObservedRsxSurfaceKind kind = ObservedRsxSurfaceKind::Unknown;
        std::uint8_t surfaceIndex = 0xffU;
        for (std::uint8_t index = 0; index < mFrameBuffers.size(); ++index)
        {
            if (mFrameBuffers[index].address != nullptr
                && mDepthBuffer != nullptr
                && colorOffset == mFrameBuffers[index].offset
                && depthOffset == mDepthOffset)
            {
                kind = ObservedRsxSurfaceKind::MainDisplay;
                surfaceIndex = index;
                break;
            }
        }
        const auto matchTarget = [colorOffset, depthOffset](
                                     const RenderTarget& target)
        {
            return target.colorAddress != nullptr
                && target.depthAddress != nullptr
                && target.allocationBytes != 0
                && colorOffset == target.colorOffset
                && depthOffset == target.depthOffset;
        };
        for (std::uint8_t index = 0;
             kind == ObservedRsxSurfaceKind::Unknown
             && index < mShadowTargets.size(); ++index)
        {
            if (matchTarget(mShadowTargets[index]))
            {
                kind = ObservedRsxSurfaceKind::ShadowCascade;
                surfaceIndex = index;
            }
        }
        for (std::uint8_t index = 0;
             kind == ObservedRsxSurfaceKind::Unknown
             && index < mEyeTargets.size(); ++index)
        {
            if (matchTarget(mEyeTargets[index]))
            {
                kind = ObservedRsxSurfaceKind::StereoEye;
                surfaceIndex = index;
            }
        }
        if (kind == ObservedRsxSurfaceKind::Unknown
            && matchTarget(mColorTarget))
        {
            kind = ObservedRsxSurfaceKind::OffscreenColor;
            surfaceIndex = 0;
        }
        mNativeWorld.observeRsxSurface(kind, surfaceIndex, colorOffset,
            colorPitch, depthOffset, depthPitch,
            static_cast<std::uint16_t>(width),
            static_cast<std::uint16_t>(height));
    }

    void RsxRenderDevice::setDrawState()
    {
        setDrawState(mWidth, mHeight);
    }

    void RsxRenderDevice::setDrawState(std::uint32_t targetWidth, std::uint32_t targetHeight)
    {
        const auto width = static_cast<std::uint16_t>(targetWidth);
        const auto height = static_cast<std::uint16_t>(targetHeight);
        setViewport(0, 0, width, height);
        rsxSetScissor(mContext, 0, 0, width, height);
        for (std::uint32_t index = 0; index < 8; ++index)
            rsxSetViewportClip(mContext, index, width, height);
        rsxSetColorMask(mContext,
            GCM_COLOR_MASK_R | GCM_COLOR_MASK_G | GCM_COLOR_MASK_B | GCM_COLOR_MASK_A);
        rsxSetColorMaskMrt(mContext, 0);
        rsxSetBlendEnable(mContext, GCM_FALSE);
        rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
        rsxSetBlendFunc(mContext, GCM_ONE, GCM_ZERO, GCM_ONE, GCM_ZERO);
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        rsxSetDepthTestEnable(mContext, GCM_TRUE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);
        rsxSetCullFaceEnable(mContext, GCM_FALSE);
        rsxSetShadeModel(mContext, GCM_SHADE_MODEL_SMOOTH);
    }

    void RsxRenderDevice::setViewport(
        std::uint16_t x, std::uint16_t y, std::uint16_t width, std::uint16_t height)
    {
        const float scale[4] = {
            static_cast<float>(width) * 0.5F,
            static_cast<float>(height) * -0.5F,
            0.5F,
            0.0F,
        };
        const float offset[4] = {
            static_cast<float>(x) + static_cast<float>(width) * 0.5F,
            static_cast<float>(y) + static_cast<float>(height) * 0.5F,
            0.5F,
            0.0F,
        };
        rsxSetViewport(mContext, x, y, width, height, 0.0F, 1.0F, scale, offset);
    }

    void RsxRenderDevice::bindSolidPipeline(std::uint32_t vertexOffset)
    {
        rsxLoadVertexProgram(mContext, mVertexProgram, mVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mFragmentProgram, mFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mPositionAttribute->index, 0, vertexOffset,
            sizeof(Vertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mColorAttribute->index, 0,
            vertexOffset + offsetof(Vertex, color), sizeof(Vertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
    }

    void RsxRenderDevice::bindCompositionPipeline()
    {
        rsxLoadVertexProgram(mContext, mTexturedVertexProgram, mTexturedVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mTexturedFragmentProgram,
            mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedPositionAttribute->index, 0,
            mCompositionVertexOffset, sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedTexcoordAttribute->index, 0,
            mCompositionVertexOffset + offsetof(TexturedVertex, texcoord), sizeof(TexturedVertex), 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedColorAttribute->index, 0,
            mCompositionVertexOffset + offsetof(TexturedVertex, color), sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
    }

    void RsxRenderDevice::bindUploadPipeline(std::uint32_t vertexOffset, const float* lod)
    {
        rsxLoadVertexProgram(mContext, mTexturedVertexProgram, mTexturedVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mTexturedFragmentProgram,
            mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedPositionAttribute->index, 0,
            vertexOffset, sizeof(TexturedVertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedTexcoordAttribute->index, 0,
            vertexOffset + offsetof(TexturedVertex, texcoord), sizeof(TexturedVertex), 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedColorAttribute->index, 0,
            vertexOffset + offsetof(TexturedVertex, color), sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);

        gcmTexture texture {};
        texture.format = GCM_TEXTURE_FORMAT_A8R8G8B8 | GCM_TEXTURE_FORMAT_LIN;
        texture.mipmap = TextureMipLevels;
        texture.dimension = GCM_TEXTURE_DIMS_2D;
        texture.cubemap = GCM_FALSE;
        texture.remap =
            (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        texture.width = TextureWidth;
        texture.height = TextureHeight;
        texture.depth = 1;
        texture.location = GCM_LOCATION_RSX;
        texture.pitch = TexturePitch;
        texture.offset = mTextureOffset;

        const auto textureUnit = static_cast<std::uint8_t>(mTextureSamplerAttribute->index);
        const auto fixedLod = static_cast<std::uint16_t>(static_cast<std::uint32_t>(lod[0]) << 8);
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        rsxLoadTexture(mContext, textureUnit, &texture);
        rsxTextureControl(mContext, textureUnit, GCM_TRUE, fixedLod, fixedLod,
            GCM_TEXTURE_MAX_ANISO_1);
        rsxTextureFilter(mContext, textureUnit, 0,
            GCM_TEXTURE_NEAREST_MIPMAP_NEAREST, GCM_TEXTURE_NEAREST,
            GCM_TEXTURE_CONVOLUTION_QUINCUNX);
        rsxTextureWrapMode(mContext, textureUnit,
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE,
            GCM_TEXTURE_UNSIGNED_REMAP_NORMAL, GCM_TEXTURE_ZFUNC_LESS, 0);
        rsxSetFragmentProgramParameter(mContext, mTexturedFragmentProgram, mTextureLodConstant,
            lod, mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
    }

    void RsxRenderDevice::bindTexture(const RenderTarget& target, bool depthTexture)
    {
        gcmTexture texture {};
        texture.format = static_cast<std::uint8_t>(
            (depthTexture ? GCM_TEXTURE_FORMAT_DEPTH24_D8 : GCM_TEXTURE_FORMAT_A8R8G8B8)
            | GCM_TEXTURE_FORMAT_LIN);
        texture.mipmap = 1;
        texture.dimension = GCM_TEXTURE_DIMS_2D;
        texture.cubemap = GCM_FALSE;
        if (depthTexture)
        {
            texture.remap =
                (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_ONE << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        }
        else
        {
            texture.remap =
                (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        }
        texture.width = static_cast<std::uint16_t>(target.width);
        texture.height = static_cast<std::uint16_t>(target.height);
        texture.depth = 1;
        texture.location = GCM_LOCATION_RSX;
        texture.pitch = depthTexture ? target.depthPitch : target.colorPitch;
        texture.offset = depthTexture ? target.depthOffset : target.colorOffset;

        const auto textureUnit = static_cast<std::uint8_t>(mTextureSamplerAttribute->index);
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        rsxLoadTexture(mContext, textureUnit, &texture);
        rsxTextureControl(mContext, textureUnit, GCM_TRUE, 0, 0, GCM_TEXTURE_MAX_ANISO_1);
        rsxTextureFilter(mContext, textureUnit, 0, GCM_TEXTURE_NEAREST, GCM_TEXTURE_NEAREST,
            GCM_TEXTURE_CONVOLUTION_QUINCUNX);
        rsxTextureWrapMode(mContext, textureUnit,
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE,
            GCM_TEXTURE_UNSIGNED_REMAP_NORMAL, GCM_TEXTURE_ZFUNC_LESS, 0);
        const float lod[4] = { 0.0F, 0.0F, 0.0F, 0.0F };
        rsxSetFragmentProgramParameter(mContext, mTexturedFragmentProgram, mTextureLodConstant,
            lod, mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
    }

    void RsxRenderDevice::drawTriangle()
    {
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        rsxLoadVertexProgram(mContext, mVertexProgram, mVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mFragmentProgram, mFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mPositionAttribute->index, 0, mVertexOffset,
            sizeof(Vertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mColorAttribute->index, 0,
            mVertexOffset + offsetof(Vertex, color), sizeof(Vertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 3);
    }

    void RsxRenderDevice::drawTextureMipFrame()
    {
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        rsxLoadVertexProgram(mContext, mTexturedVertexProgram, mTexturedVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mTexturedFragmentProgram,
            mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedPositionAttribute->index, 0, mTexturedVertexOffset,
            sizeof(TexturedVertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedTexcoordAttribute->index, 0,
            mTexturedVertexOffset + offsetof(TexturedVertex, texcoord), sizeof(TexturedVertex), 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedColorAttribute->index, 0,
            mTexturedVertexOffset + offsetof(TexturedVertex, color), sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);

        gcmTexture texture {};
        texture.format = GCM_TEXTURE_FORMAT_A8R8G8B8 | GCM_TEXTURE_FORMAT_LIN;
        texture.mipmap = TextureMipLevels;
        texture.dimension = GCM_TEXTURE_DIMS_2D;
        texture.cubemap = GCM_FALSE;
        texture.remap =
            (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        texture.width = TextureWidth;
        texture.height = TextureHeight;
        texture.depth = 1;
        texture.location = GCM_LOCATION_RSX;
        texture.pitch = TexturePitch;
        texture.offset = mTextureOffset;

        const auto textureUnit = static_cast<std::uint8_t>(mTextureSamplerAttribute->index);
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        rsxLoadTexture(mContext, textureUnit, &texture);
        rsxTextureControl(mContext, textureUnit, GCM_TRUE, 0,
            static_cast<std::uint16_t>((TextureMipLevels - 1) << 8), GCM_TEXTURE_MAX_ANISO_1);
        rsxTextureFilter(mContext, textureUnit, 0,
            GCM_TEXTURE_NEAREST_MIPMAP_NEAREST, GCM_TEXTURE_NEAREST,
            GCM_TEXTURE_CONVOLUTION_QUINCUNX);
        rsxTextureWrapMode(mContext, textureUnit,
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE,
            GCM_TEXTURE_UNSIGNED_REMAP_NORMAL, GCM_TEXTURE_ZFUNC_LESS, 0);

        for (std::uint32_t level = 0; level < TextureMipLevels; ++level)
        {
            const float lod[4] = { static_cast<float>(level), 0.0F, 0.0F, 0.0F };
            const auto fixedLod = static_cast<std::uint16_t>(level << 8);
            rsxTextureControl(mContext, textureUnit, GCM_TRUE, fixedLod, fixedLod,
                GCM_TEXTURE_MAX_ANISO_1);
            rsxSetFragmentProgramParameter(mContext, mTexturedFragmentProgram, mTextureLodConstant,
                lod, mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                mTexturedIndexOffset + level * 6 * sizeof(std::uint16_t), 6,
                GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
    }

    void RsxRenderDevice::drawCompressedTextureMipFrame(const std::uint32_t textureOffset,
        const std::uint8_t textureFormat, const std::uint32_t texturePitch)
    {
        constexpr std::uint8_t MipLevels = 3;
        constexpr std::uint16_t TextureWidth = 16;
        constexpr std::uint16_t TextureHeight = 16;

        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        rsxLoadVertexProgram(mContext, mTexturedVertexProgram, mTexturedVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mTexturedFragmentProgram,
            mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedPositionAttribute->index, 0,
            mTexturedVertexOffset, sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedTexcoordAttribute->index, 0,
            mTexturedVertexOffset + offsetof(TexturedVertex, texcoord), sizeof(TexturedVertex), 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexturedColorAttribute->index, 0,
            mTexturedVertexOffset + offsetof(TexturedVertex, color), sizeof(TexturedVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);

        gcmTexture texture {};
        texture.format = textureFormat | GCM_TEXTURE_FORMAT_LIN;
        texture.mipmap = MipLevels;
        texture.dimension = GCM_TEXTURE_DIMS_2D;
        texture.cubemap = GCM_FALSE;
        texture.remap =
            (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
            | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
            | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        texture.width = TextureWidth;
        texture.height = TextureHeight;
        texture.depth = 1;
        texture.location = GCM_LOCATION_RSX;
        texture.pitch = texturePitch;
        texture.offset = textureOffset;

        const auto textureUnit = static_cast<std::uint8_t>(mTextureSamplerAttribute->index);
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        rsxLoadTexture(mContext, textureUnit, &texture);
        rsxTextureFilter(mContext, textureUnit, 0,
            GCM_TEXTURE_NEAREST_MIPMAP_NEAREST, GCM_TEXTURE_NEAREST,
            GCM_TEXTURE_CONVOLUTION_QUINCUNX);
        rsxTextureWrapMode(mContext, textureUnit,
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_CLAMP_TO_EDGE,
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_UNSIGNED_REMAP_NORMAL,
            GCM_TEXTURE_ZFUNC_LESS, 0);

        for (std::uint32_t level = 0; level < MipLevels; ++level)
        {
            const float lod[4] = { static_cast<float>(level), 0.0F, 0.0F, 0.0F };
            const auto fixedLod = static_cast<std::uint16_t>(level << 8);
            rsxTextureControl(mContext, textureUnit, GCM_TRUE, fixedLod, fixedLod,
                GCM_TEXTURE_MAX_ANISO_1);
            rsxSetFragmentProgramParameter(mContext, mTexturedFragmentProgram,
                mTextureLodConstant, lod, mTexturedFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                mTexturedIndexOffset + level * 6 * sizeof(std::uint16_t), 6,
                GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
    }

    void RsxRenderDevice::drawStateMatrixFrame()
    {
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        rsxLoadVertexProgram(mContext, mVertexProgram, mVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mFragmentProgram, mFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mPositionAttribute->index, 0, mStateVertexOffset,
            sizeof(Vertex), 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mColorAttribute->index, 0,
            mStateVertexOffset + offsetof(Vertex, color), sizeof(Vertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);

        const auto width = static_cast<std::uint16_t>(mWidth);
        const auto height = static_cast<std::uint16_t>(mHeight);
        rsxSetScissor(mContext,
            static_cast<std::uint16_t>(mWidth * 5 / 100),
            static_cast<std::uint16_t>(mHeight * 75 / 1000),
            static_cast<std::uint16_t>(mWidth * 9 / 100),
            static_cast<std::uint16_t>(mHeight * 300 / 1000));
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 6);
        rsxSetScissor(mContext, 0, 0, width, height);

        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 6, 6);
        rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
        rsxSetBlendFunc(mContext, GCM_SRC_ALPHA, GCM_ONE_MINUS_SRC_ALPHA,
            GCM_SRC_ALPHA, GCM_ONE_MINUS_SRC_ALPHA);
        rsxSetBlendEnable(mContext, GCM_TRUE);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 12, 6);
        rsxSetBlendEnable(mContext, GCM_FALSE);

        // Morrowind meshes can layer a textured top directly over coplanar
        // base geometry (this chair's seat is the gate case).
        rsxSetDepthFunc(mContext, GCM_LEQUAL);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetDepthTestEnable(mContext, GCM_TRUE);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 18, 6);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 24, 6);
        rsxSetDepthTestEnable(mContext, GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);

        rsxSetCullFace(mContext, GCM_CULL_BACK);
        rsxSetFrontFace(mContext, GCM_FRONTFACE_CW);
        rsxSetCullFaceEnable(mContext, GCM_TRUE);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 30, 3);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 33, 3);
        rsxSetCullFaceEnable(mContext, GCM_FALSE);

        setViewport(
            static_cast<std::uint16_t>(mWidth * 35 / 100),
            static_cast<std::uint16_t>(mHeight * 60 / 100),
            static_cast<std::uint16_t>(mWidth * 30 / 100),
            static_cast<std::uint16_t>(mHeight * 25 / 100));
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 36, 6);
        setViewport(0, 0, width, height);

        rsxSetAlphaTestEnable(mContext, GCM_TRUE);
        rsxSetAlphaFunc(mContext, GCM_GREATER, 200);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 42, 6);
        rsxSetAlphaFunc(mContext, GCM_GREATER, 64);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 48, 6);
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
    }

    void RsxRenderDevice::drawCompositionQuad(
        const RenderTarget& target, std::uint32_t quadIndex, bool depthTexture)
    {
        bindTexture(target, depthTexture);
        rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
            mCompositionIndexOffset + quadIndex * 6 * sizeof(std::uint16_t), 6,
            GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
    }

    void RsxRenderDevice::drawColorTargetFrame()
    {
        setSurface(mColorTarget);
        setDrawState(mColorTarget.width, mColorTarget.height);
        rsxSetClearColor(mContext, OffscreenClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindSolidPipeline(mVertexOffset);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 3);
        waitForIdle();

        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        drawCompositionQuad(mColorTarget, 0, false);
    }

    void RsxRenderDevice::drawShadowTarget(RenderTargetProbeResult& result)
    {
        const RenderTarget& shadowTarget = mShadowTargets[0];
        setSurface(shadowTarget);
        setDrawState(shadowTarget.width, shadowTarget.height);
        rsxSetClearColor(mContext, 0x10101010U);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindSolidPipeline(mShadowVertexOffset);
        rsxSetDepthFunc(mContext, GCM_LESS);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetDepthTestEnable(mContext, GCM_TRUE);
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 12);
        rsxSetDepthTestEnable(mContext, GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);
        waitForIdle();

        transferDepthSurfaceToReadback(shadowTarget.depthOffset, shadowTarget.depthPitch,
            shadowTarget.width, shadowTarget.height);
        waitForIdle();
        flushReadbackCache();
        result.shadowDepthRaw = {
            readRawPixel(shadowTarget.width / 4, shadowTarget.height / 2),
            readRawPixel((shadowTarget.width * 3) / 4, shadowTarget.height / 2),
            readRawPixel(shadowTarget.width / 2, shadowTarget.height / 2),
        };
        result.shadowDepthWritePassed
            = result.shadowDepthRaw[0] < result.shadowDepthRaw[1]
            && result.shadowDepthRaw[1] < result.shadowDepthRaw[2];

        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        drawCompositionQuad(shadowTarget, 0, true);
    }

    void RsxRenderDevice::drawEyeCompositeFrame()
    {
        for (std::size_t eye = 0; eye < mEyeTargets.size(); ++eye)
        {
            const RenderTarget& target = mEyeTargets[eye];
            setSurface(target);
            setDrawState(target.width, target.height);
            rsxSetClearColor(mContext, eye == 0 ? LeftEyeClearColor : RightEyeClearColor);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
            bindSolidPipeline(mVertexOffset);
            rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 3);
        }
        waitForIdle();

        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        drawCompositionQuad(mEyeTargets[0], 1, false);
        drawCompositionQuad(mEyeTargets[1], 2, false);
    }

    void RsxRenderDevice::drawFramePackedStereoFrame()
    {
        constexpr Stereo::FramePackedLayout Layout = Stereo::framePacked720Layout();
        static_assert(Stereo::isValid(Layout));

        for (std::size_t eye = 0; eye < mEyeTargets.size(); ++eye)
        {
            const RenderTarget& target = mEyeTargets[eye];
            setSurface(target);
            setDrawState(target.width, target.height);
            rsxSetClearColor(mContext,
                eye == 0 ? LeftEyeClearColor : RightEyeClearColor);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
            bindSolidPipeline(mVertexOffset);
            rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0, 3);
        }
        waitForIdle();
        compositeFramePackedEyeTargets();
    }

    void RsxRenderDevice::clearStereoEyeTargets()
    {
        for (const RenderTarget& target : mEyeTargets)
        {
            setSurface(target);
            setDrawState(target.width, target.height);
            rsxSetClearColor(mContext, ClearColor);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
        }
        mNativeWorld.invalidateDrawSurfaceBinding();
    }

    void RsxRenderDevice::compositeFramePackedEyeTargets()
    {
        constexpr Stereo::FramePackedLayout Layout
            = Stereo::framePacked720Layout();
        static_assert(Stereo::isValid(Layout));
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, FramePackedBlankingColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        for (std::size_t eye = 0; eye < Layout.eyes.size(); ++eye)
        {
            const Stereo::EyeRegion& region = Layout.eyes[eye];
            setViewport(region.x, region.y, region.width, region.height);
            rsxSetScissor(mContext,
                region.x, region.y, region.width, region.height);
            drawCompositionQuad(mEyeTargets[eye], 0, false);
        }
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
    }

    void RsxRenderDevice::compositeSideBySideEyeTargets()
    {
        const Renderer::StereoLayoutPlan layout
            = Renderer::stereoLayoutPlan(
                Renderer::DisplayProfile::SideBySide1080p30);
        if (!Renderer::isValid(layout))
            return;
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        for (std::size_t eye = 0; eye < layout.eyes.size(); ++eye)
        {
            const Renderer::StereoEyePresentation& region
                = layout.eyes[eye];
            setViewport(region.x, region.y, region.width, region.height);
            rsxSetScissor(mContext,
                region.x, region.y, region.width, region.height);
            drawCompositionQuad(mEyeTargets[eye], 0, false);
        }
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
    }

    void RsxRenderDevice::compositeSequentialEyeTarget(
        std::uint8_t eyeIndex)
    {
        if (eyeIndex >= mEyeTargets.size())
            return;
        for (eyeIndex = 0; eyeIndex < mEyeTargets.size(); ++eyeIndex)
        {
            setSurface(mFrameBuffers[mRenderIndex].offset + eyeIndex * 750U * mColorPitch,
                mColorPitch, mDepthOffset, mDepthPitch, mWidth, mHeight);
            setDrawState();
            rsxSetClearColor(mContext, ClearColor);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
            bindCompositionPipeline();
            drawCompositionQuad(mEyeTargets[eyeIndex], 0, false);
            setDrawState();
        }
        mNativeWorld.invalidateDrawSurfaceBinding();
    }

    bool RsxRenderDevice::drawUploadEpochFrame()
    {
        struct alignas(16) ConstantBlock
        {
            float lod[4] {};
            float transform[16] {};
            float material[4] {};
        };
        static_assert(sizeof(ConstantBlock) == 96);

        static constexpr std::array<std::array<float, 2>, 4> Centers = {
            std::array<float, 2> { -0.5F, 0.5F },
            std::array<float, 2> { 0.5F, 0.5F },
            std::array<float, 2> { -0.5F, -0.5F },
            std::array<float, 2> { 0.5F, -0.5F },
        };
        static constexpr std::array<std::array<float, 4>, 4> Colors = {
            std::array<float, 4> { 1.0F, 1.0F, 1.0F, 1.0F },
            std::array<float, 4> { 1.0F, 1.0F, 1.0F, 1.0F },
            std::array<float, 4> { 1.0F, 1.0F, 1.0F, 1.0F },
            std::array<float, 4> { 1.0F, 1.0F, 0.0F, 1.0F },
        };

        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        for (std::size_t index = 0; index < Centers.size(); ++index)
        {
            const float x = Centers[index][0];
            const float y = Centers[index][1];
            const auto& color = Colors[index];
            const std::array<TexturedVertex, 4> vertices = {
                TexturedVertex { { x - 0.28F, y - 0.24F, 0.0F, 1.0F }, { 0.0F, 1.0F },
                    { color[0], color[1], color[2], color[3] } },
                TexturedVertex { { x + 0.28F, y - 0.24F, 0.0F, 1.0F }, { 1.0F, 1.0F },
                    { color[0], color[1], color[2], color[3] } },
                TexturedVertex { { x + 0.28F, y + 0.24F, 0.0F, 1.0F }, { 1.0F, 0.0F },
                    { color[0], color[1], color[2], color[3] } },
                TexturedVertex { { x - 0.28F, y + 0.24F, 0.0F, 1.0F }, { 0.0F, 0.0F },
                    { color[0], color[1], color[2], color[3] } },
            };
            std::array<std::uint16_t, 48> indices {};
            for (std::size_t repeat = 0; repeat < indices.size() / 6; ++repeat)
            {
                const std::array<std::uint16_t, 6> quad = { 0, 1, 2, 0, 2, 3 };
                std::copy(quad.begin(), quad.end(), indices.begin() + repeat * quad.size());
            }
            ConstantBlock constants;
            constants.lod[0] = static_cast<float>(index);
            constants.transform[0] = 1.0F;
            constants.transform[5] = 1.0F;
            constants.transform[10] = 1.0F;
            constants.transform[15] = 1.0F;
            constants.material[0] = color[0];
            constants.material[1] = color[1];
            constants.material[2] = color[2];
            constants.material[3] = color[3];

            UploadAllocation vertexAllocation;
            UploadAllocation indexAllocation;
            UploadAllocation constantAllocation;
            if (!mUploadArena.allocate(UploadKind::Vertex,
                    sizeof(vertices), alignof(TexturedVertex), vertexAllocation)
                || !mUploadArena.allocate(UploadKind::Index,
                    sizeof(indices), alignof(std::uint16_t), indexAllocation)
                || !mUploadArena.allocate(UploadKind::Constant,
                    sizeof(constants), alignof(ConstantBlock), constantAllocation))
                return false;
            std::memcpy(vertexAllocation.address, vertices.data(), sizeof(vertices));
            std::memcpy(indexAllocation.address, indices.data(), sizeof(indices));
            std::memcpy(constantAllocation.address, &constants, sizeof(constants));
            __asm__ volatile("sync" : : : "memory");
            rsxInvalidateVertexCache(mContext);
            bindUploadPipeline(vertexAllocation.rsxOffset,
                static_cast<const ConstantBlock*>(constantAllocation.address)->lod);
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                indexAllocation.rsxOffset, static_cast<std::uint32_t>(indices.size()),
                GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
        return mUploadArena.seal();
    }

    bool RsxRenderDevice::applyPresentationFilter()
    {
        ++mPresentationFilterStats.frameRequests;
        const Renderer::CombinedLoadQualityDirectives performance
            = Renderer::combinedLoadQualityDirectives();
        const bool performanceProtected
            = mPresentationFilterMode
                != Renderer::PresentationFilterMode::Off
            && !performance.presentationFilterAllowed;
        if (mPresentationFilterMode
                == Renderer::PresentationFilterMode::Off
            || performanceProtected)
        {
            // This return precedes every RSX state call and is the contractual
            // zero-draw, zero-copy disabled path.
            ++mPresentationFilterStats.disabledFrames;
            if (performanceProtected)
                ++mPresentationFilterStats.performanceProtectedFrames;
            return true;
        }

        Renderer::PresentationFilterPlan plan;
        if (mPresentationFilterVertices == nullptr
            || mPresentationFilterVertexCount == 0
            || !Renderer::makePresentationFilterPlan(
                mPresentationFilterMode,
                static_cast<std::uint16_t>(mWidth),
                static_cast<std::uint16_t>(mHeight),
                mDisplayProfile, plan)
            || plan.passCount == 0 || plan.drawCount != plan.passCount
            || plan.intermediateCopyCount != 0
            || plan.samplesPresentedImage || !plan.preservesFixedUi)
        {
            ++mPresentationFilterStats.rejectedFrames;
            return false;
        }

        const bool sequential = mStereoMode == Renderer::StereoPresentationMode::FrameSequential;
        const unsigned eyeCount = sequential ? 2U : 1U;
        for (unsigned eye = 0; eye < eyeCount; ++eye)
        {
            if (sequential)
                setSurface(mFrameBuffers[mRenderIndex].offset + eye * 750U * mColorPitch,
                    mColorPitch, mDepthOffset, mDepthPitch, mWidth, mHeight);
            else
                setSurface(mRenderIndex);
            setDrawState();
            rsxSetDepthTestEnable(mContext, GCM_FALSE);
            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            rsxSetBlendFunc(mContext, GCM_SRC_ALPHA,
                GCM_ONE_MINUS_SRC_ALPHA, GCM_ONE, GCM_ONE_MINUS_SRC_ALPHA);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            bindSolidPipeline(mPresentationFilterVertexOffset);
            for (std::uint8_t index = 0; index < plan.passCount; ++index)
            {
                const Renderer::PresentationFilterRegion& region
                    = plan.regions[index];
                setViewport(region.x, region.y, region.width, region.height);
                rsxSetScissor(mContext,
                    region.x, region.y, region.width, region.height);
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, 0,
                    mPresentationFilterVertexCount);
            }
            setDrawState();

        }

        ++mPresentationFilterStats.filteredFrames;
        mPresentationFilterStats.drawsSubmitted += plan.drawCount * eyeCount;
        mPresentationFilterStats.eyePasses += plan.passCount * eyeCount;
        mPresentationFilterStats.intermediateCopies
            += plan.intermediateCopyCount;
        if (mPresentationFilterStats.filteredFrames == 1)
        {
            constexpr const char* MarkerPath
                = "/dev_hdd0/tmp/openmw_ps3_wp615_filter.txt";
            const auto writeStatus = [this, &plan](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_PRESENTATION_FILTER_ACTIVE schema=1 "
                    "mode=%u stereo_mode=%u frame_packed=%u passes=%u "
                    "draws=%u copies=%u "
                    "samples_scene=%u fixed_ui=%u\n",
                    static_cast<unsigned int>(mPresentationFilterMode),
                    static_cast<unsigned int>(plan.stereoMode),
                    plan.framePacked ? 1U : 0U,
                    static_cast<unsigned int>(plan.passCount),
                    static_cast<unsigned int>(plan.drawCount),
                    static_cast<unsigned int>(plan.intermediateCopyCount),
                    plan.samplesPresentedImage ? 1U : 0U,
                    plan.preservesFixedUi ? 1U : 0U) > 0;
            };
            if (std::FILE* output = std::fopen(MarkerPath, "wb"))
            {
                static_cast<void>(writeStatus(output));
                static_cast<void>(std::fclose(output));
            }
            static_cast<void>(writeStatus(stdout));
            std::fflush(stdout);
        }
        return true;
    }

    bool RsxRenderDevice::present()
    {
        if (mStereoMode == Renderer::StereoPresentationMode::FrameSequential)
        {
            // Complete both images before a VBlank can acquire the pair.
            // Keep all backend fences and texture retirement in force.
            waitForIdle();
            return SequentialStereo::present(mRenderIndex);
        }

        if (!pacePresentation()
            || gcmSetFlip(mContext, mRenderIndex) != 0)
            return false;
        rsxFlushBuffer(mContext);
        gcmSetWaitFlip(mContext);
        mFlipPending = true;
        mRenderIndex ^= 1;
        return true;
    }

    bool RsxRenderDevice::pacePresentation()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::Cadence);
        ++mPresentationCadenceStats.planRequests;
        const std::int64_t systemTime = sysGetSystemTime();
        if (systemTime < 0)
        {
            ++mPresentationCadenceStats.rejectedRequests;
            return false;
        }
        const Renderer::PresentationCadenceDecision decision
            = Renderer::planPresentationCadence(mPresentationCadenceState,
                mTargetPresentationsPerSecond,
                static_cast<std::uint64_t>(systemTime));
        if (!decision.valid)
        {
            ++mPresentationCadenceStats.rejectedRequests;
            return false;
        }
        if (decision.clockReset)
            ++mPresentationCadenceStats.clockResets;
        if (decision.missedSlots != 0)
        {
            ++mPresentationCadenceStats.overrunEvents;
            mPresentationCadenceStats.missedSlots
                += decision.missedSlots;
        }
        if (decision.waitUsecs != 0)
        {
            ++mPresentationCadenceStats.waitRequests;
            if (sysUsleep(decision.waitUsecs) != 0)
            {
                ++mPresentationCadenceStats.rejectedRequests;
                return false;
            }
            mPresentationCadenceStats.sleptUsecs += decision.waitUsecs;
        }
        return true;
    }

    void RsxRenderDevice::waitForFlip()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::FlipWait);
        if (!mFlipPending)
            return;
        while (gcmGetFlipStatus() != 0)
            usleep(200);
        gcmResetFlipStatus();
        mFlipPending = false;
    }

    void RsxRenderDevice::waitForIdle()
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::IdleWait);
        if (mContext == nullptr)
            return;
        const std::uint32_t value = mCompletionValue++;
        rsxSetWriteBackendLabel(mContext, CompletionLabel, value);
        rsxFlushBuffer(mContext);
        volatile std::uint32_t* const label
            = reinterpret_cast<volatile std::uint32_t*>(gcmGetLabelAddress(CompletionLabel));
        while (*label != value)
            usleep(30);
    }

    void RsxRenderDevice::transferFrameToReadback(std::uint32_t index)
    {
        transferSurfaceToReadback(
            mFrameBuffers[index].offset, mColorPitch, mWidth, mHeight);
    }

    void RsxRenderDevice::transferSurfaceToReadback(std::uint32_t sourceOffset,
        std::uint32_t sourcePitch, std::uint32_t width, std::uint32_t height,
        std::uint32_t sourceY)
    {
        openmw_ps3_copy_readback_surface(mContext, mReadbackOffset, mReadbackPitch,
            sourceOffset, sourcePitch, width, height, sourceY);
    }

    void RsxRenderDevice::transferDepthSurfaceToReadback(std::uint32_t sourceOffset,
        std::uint32_t sourcePitch, std::uint32_t width, std::uint32_t height,
        std::uint32_t sourceY)
    {
        // WP1309: raw color copies avoid stale capture bands, but raw copies of
        // the live Z24S8 attachment returned only zeros in the coast fixture.
        // Preserve the prior image-transfer path for depth diagnostics.
        rsxSetTransferImage(mContext, GCM_TRANSFER_LOCAL_TO_MAIN,
            mReadbackOffset, mReadbackPitch, 0, 0,
            sourceOffset, sourcePitch, 0, sourceY,
            width, height, sizeof(std::uint32_t));
    }

    void RsxRenderDevice::flushReadbackCache() const
    {
        constexpr std::size_t CacheLineBytes = 128;
        auto* const bytes = reinterpret_cast<unsigned char*>(mReadbackBuffer);
        for (std::size_t offset = 0; offset < mReadbackBytes; offset += CacheLineBytes)
            __asm__ volatile("dcbf 0,%0" : : "r"(bytes + offset) : "memory");
        __asm__ volatile("sync" : : : "memory");
    }

    ProbeResult RsxRenderDevice::readback() const
    {
        ProbeResult result;
        result.width = mWidth;
        result.height = mHeight;
        result.shaderLoaded = mVertexProgram != nullptr && mFragmentProgram != nullptr;
        result.triangleSubmitted = true;

        result.observedClearPixel = mReadbackBuffer[0];
        constexpr std::uint32_t SamplesX = 64;
        constexpr std::uint32_t SamplesY = 36;
        std::uint64_t hash = 1469598103934665603ULL;
        for (std::uint32_t yIndex = 0; yIndex < SamplesY; ++yIndex)
        {
            const std::uint32_t y = std::min(mHeight - 1, (yIndex * mHeight + mHeight / 2) / SamplesY);
            for (std::uint32_t xIndex = 0; xIndex < SamplesX; ++xIndex)
            {
                const std::uint32_t x = std::min(mWidth - 1, (xIndex * mWidth + mWidth / 2) / SamplesX);
                const std::size_t readbackStride = mReadbackPitch / sizeof(std::uint32_t);
                const std::uint32_t pixel = mReadbackBuffer[static_cast<std::size_t>(y) * readbackStride + x];
                hash ^= pixel;
                hash *= 1099511628211ULL;
                ++result.sampledPixels;
                if (pixel != result.observedClearPixel)
                    ++result.nonClearSamples;
            }
        }
        result.sampleHash = hash;
        result.readbackPassed = result.nonClearSamples > result.sampledPixels / 10
            && result.nonClearSamples < (result.sampledPixels * 3) / 4;
        return result;
    }

    std::uint32_t RsxRenderDevice::readPixel(float normalizedX, float normalizedY) const
    {
        const auto x = std::min(mWidth - 1,
            static_cast<std::uint32_t>(normalizedX * static_cast<float>(mWidth)));
        const auto y = std::min(mHeight - 1,
            static_cast<std::uint32_t>(normalizedY * static_cast<float>(mHeight)));
        const std::size_t readbackStride = mReadbackPitch / sizeof(std::uint32_t);
        return mReadbackBuffer[static_cast<std::size_t>(y) * readbackStride + x];
    }

    std::uint64_t RsxRenderDevice::sampleGridHash() const
    {
        constexpr std::uint32_t SamplesX = 64;
        constexpr std::uint32_t SamplesY = 36;
        std::uint64_t hash = 1469598103934665603ULL;
        const std::size_t readbackStride = mReadbackPitch / sizeof(std::uint32_t);
        for (std::uint32_t yIndex = 0; yIndex < SamplesY; ++yIndex)
        {
            const std::uint32_t y = std::min(mHeight - 1, (yIndex * mHeight + mHeight / 2) / SamplesY);
            for (std::uint32_t xIndex = 0; xIndex < SamplesX; ++xIndex)
            {
                const std::uint32_t x = std::min(mWidth - 1, (xIndex * mWidth + mWidth / 2) / SamplesX);
                hash ^= mReadbackBuffer[static_cast<std::size_t>(y) * readbackStride + x];
                hash *= 1099511628211ULL;
            }
        }
        return hash;
    }

    TextureStateProbeResult RsxRenderDevice::readTextureResult() const
    {
        TextureStateProbeResult result;
        result.width = mWidth;
        result.height = mHeight;
        result.texturedShadersLoaded = mTexturedVertexProgram != nullptr
            && mTexturedFragmentProgram != nullptr && mTextureSamplerAttribute != nullptr
            && mTextureLodConstant != nullptr;
        result.indexedDrawSubmitted = true;
        result.mipPixels = {
            readPixel(0.1875F, 0.2375F),
            readPixel(0.5F, 0.2375F),
            readPixel(0.8125F, 0.2375F),
        };
        result.textureSampleHash = sampleGridHash();
        result.mipSamplingPassed
            = isRed(result.mipPixels[0]) && isGreen(result.mipPixels[1]) && isBlue(result.mipPixels[2]);
        return result;
    }

    CompressedTextureProbeResult RsxRenderDevice::readCompressedTextureResult() const
    {
        CompressedTextureProbeResult result;
        result.width = mWidth;
        result.height = mHeight;
        result.texturedShadersLoaded = mTexturedVertexProgram != nullptr
            && mTexturedFragmentProgram != nullptr && mTextureSamplerAttribute != nullptr
            && mTextureLodConstant != nullptr;
        result.indexedDrawSubmitted = true;
        result.mipPixels = {
            readPixel(0.1875F, 0.2375F),
            readPixel(0.5F, 0.2375F),
            readPixel(0.8125F, 0.2375F),
        };
        result.textureSampleHash = sampleGridHash();
        result.dxt1ByteOrderPassed = isRed(result.mipPixels[0]);
        result.mipSamplingPassed
            = result.dxt1ByteOrderPassed && isGreen(result.mipPixels[1])
            && isBlue(result.mipPixels[2]);
        return result;
    }

    void RsxRenderDevice::readStateResult(TextureStateProbeResult& result) const
    {
        result.scissorInsidePixel = readPixel(0.10F, 0.20F);
        result.scissorOutsidePixel = readPixel(0.18F, 0.20F);
        result.blendPixel = readPixel(0.375F, 0.225F);
        result.depthPixel = readPixel(0.625F, 0.225F);
        result.cullVisiblePixel = readPixel(0.93F, 0.275F);
        result.cullRejectedPixel = readPixel(0.83F, 0.275F);
        result.viewportInsidePixel = readPixel(0.50F, 0.725F);
        result.viewportOutsidePixel = readPixel(0.75F, 0.725F);
        result.alphaRejectedPixel = readPixel(0.115F, 0.75F);
        result.alphaPassedPixel = readPixel(0.245F, 0.75F);
        result.stateSampleHash = sampleGridHash();

        result.scissorPassed = isRed(result.scissorInsidePixel)
            && result.scissorOutsidePixel == ClearColor;
        result.blendPassed = isAlphaBlend(result.blendPixel);
        result.depthPassed = isGreen(result.depthPixel);
        result.cullPassed = isRed(result.cullVisiblePixel)
            && result.cullRejectedPixel == ClearColor;
        result.viewportPassed = isYellow(result.viewportInsidePixel)
            && result.viewportOutsidePixel == ClearColor;
        result.alphaTestPassed = result.alphaRejectedPixel == ClearColor
            && isGreen(result.alphaPassedPixel);
    }

    std::uint32_t RsxRenderDevice::readRawPixel(std::uint32_t x, std::uint32_t y) const
    {
        const std::size_t readbackStride = mReadbackPitch / sizeof(std::uint32_t);
        return mReadbackBuffer[static_cast<std::size_t>(y) * readbackStride + x];
    }

    void RsxRenderDevice::readColorTargetResult(RenderTargetProbeResult& result) const
    {
        result.colorTargetClearPixel = readPixel(0.05F, 0.05F);
        result.colorTargetDrawPixel = readPixel(0.5F, 0.5F);
        result.colorTargetHash = sampleGridHash();
        result.colorRenderToTexturePassed = result.colorTargetClearPixel == OffscreenClearColor
            && result.colorTargetDrawPixel != OffscreenClearColor
            && result.colorTargetDrawPixel != ClearColor;
    }

    void RsxRenderDevice::readShadowTargetResult(RenderTargetProbeResult& result) const
    {
        result.shadowNearPixel = readPixel(0.25F, 0.5F);
        result.shadowFarPixel = readPixel(0.75F, 0.5F);
        result.shadowTargetHash = sampleGridHash();
        result.shadowDepthSamplePassed = isGrayscale(result.shadowNearPixel)
            && isGrayscale(result.shadowFarPixel)
            && red(result.shadowNearPixel) + 32 < red(result.shadowFarPixel);
    }

    void RsxRenderDevice::readEyeTargetResult(RenderTargetProbeResult& result) const
    {
        result.leftEyeClearPixel = readPixel(0.05F, 0.05F);
        result.leftEyeDrawPixel = readPixel(0.25F, 0.5F);
        result.rightEyeClearPixel = readPixel(0.55F, 0.05F);
        result.rightEyeDrawPixel = readPixel(0.75F, 0.5F);
        result.eyeCompositeHash = sampleGridHash();
        result.eyeTargetsPassed = result.leftEyeClearPixel == LeftEyeClearColor
            && result.rightEyeClearPixel == RightEyeClearColor
            && result.leftEyeDrawPixel != LeftEyeClearColor
            && result.rightEyeDrawPixel != RightEyeClearColor
            && result.leftEyeClearPixel != result.rightEyeClearPixel;
    }

    void RsxRenderDevice::readUploadMonoResult(UploadEpochProbeResult& result) const
    {
        result.monoPixels = {
            readPixel(0.25F, 0.25F),
            readPixel(0.75F, 0.25F),
            readPixel(0.25F, 0.75F),
            readPixel(0.75F, 0.75F),
        };
        result.monoSampleHash = sampleGridHash();
        result.monoPressurePassed = isRed(result.monoPixels[0])
            && isGreen(result.monoPixels[1])
            && isBlue(result.monoPixels[2])
            && isYellow(result.monoPixels[3]);
    }

    void RsxRenderDevice::readUploadStereoResult(UploadEpochProbeResult& result) const
    {
        result.stereoPixels = {
            readPixel(0.125F, 0.25F), readPixel(0.375F, 0.25F),
            readPixel(0.125F, 0.75F), readPixel(0.375F, 0.75F),
            readPixel(0.625F, 0.25F), readPixel(0.875F, 0.25F),
            readPixel(0.625F, 0.75F), readPixel(0.875F, 0.75F),
        };
        result.stereoSampleHash = sampleGridHash();
        const auto eyePassed = [&result](std::size_t base)
        {
            return isRed(result.stereoPixels[base])
                && isGreen(result.stereoPixels[base + 1])
                && isBlue(result.stereoPixels[base + 2])
                && isYellow(result.stereoPixels[base + 3]);
        };
        result.stereoPressurePassed = eyePassed(0) && eyePassed(4);
    }

    bool RsxRenderDevice::runClearTriangleProbe(std::uint32_t frameCount, ProbeResult& result)
    {
        if (!mInitialized || frameCount == 0 || !initializeReadback())
            return false;

        std::uint32_t framesPresented = 0;
        for (std::uint32_t frame = 0; frame < frameCount; ++frame)
        {
            waitForFlip();
            setSurface(mRenderIndex);
            drawTriangle();
            if (frame + 1 == frameCount)
            {
                waitForIdle();
                transferFrameToReadback(mRenderIndex);
                waitForIdle();
                flushReadbackCache();
                result = readback();
            }
            if (!present())
                return false;
            ++framesPresented;
        }
        waitForFlip();
        result.framesPresented = framesPresented;
        return result.readbackPassed;
    }

    bool RsxRenderDevice::runTextureStateProbe(TextureStateProbeResult& result)
    {
        if (!mInitialized || !initializeReadback())
            return false;

        std::uint32_t framesPresented = 0;
        waitForFlip();
        setSurface(mRenderIndex);
        drawTextureMipFrame();
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        result = readTextureResult();
        if (!present())
            return false;
        ++framesPresented;

        waitForFlip();
        setSurface(mRenderIndex);
        drawStateMatrixFrame();
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readStateResult(result);
        if (!present())
            return false;
        ++framesPresented;
        waitForFlip();

        result.framesPresented = framesPresented;
        return result.texturedShadersLoaded && result.indexedDrawSubmitted
            && result.mipSamplingPassed && result.scissorPassed && result.blendPassed
            && result.depthPassed && result.cullPassed && result.viewportPassed
            && result.alphaTestPassed;
    }

    bool RsxRenderDevice::runCompressedTextureProbe(CompressedTextureProbeResult& result)
    {
        if (!mInitialized || !initializeReadback())
            return false;

        // Linear RSX mip levels use the base-level pitch. The 16x16 base
        // occupies four block rows, the 8x8 level occupies two, and the 4x4
        // level occupies one. RSX only exposes complete compressed block
        // levels, so dimensions below 4x4 are intentionally excluded.
        constexpr std::array<std::uint8_t, 8> RedBlock
            = { 0x00, 0xf8, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 8> GreenBlock
            = { 0xe0, 0x07, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 8> BlueBlock
            = { 0x1f, 0x00, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt23RedBlock
            = { 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
                0x00, 0xf8, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt23GreenBlock
            = { 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
                0xe0, 0x07, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt23BlueBlock
            = { 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
                0x1f, 0x00, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt45RedBlock
            = { 0xff, 0x00, 0, 0, 0, 0, 0, 0,
                0x00, 0xf8, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt45GreenBlock
            = { 0xff, 0x00, 0, 0, 0, 0, 0, 0,
                0xe0, 0x07, 0x00, 0x00, 0, 0, 0, 0 };
        constexpr std::array<std::uint8_t, 16> Dxt45BlueBlock
            = { 0xff, 0x00, 0, 0, 0, 0, 0, 0,
                0x1f, 0x00, 0x00, 0x00, 0, 0, 0, 0 };

        std::array<std::uint8_t, 224> dxt1Source {};
        for (std::size_t block = 0; block < 16; ++block)
            std::copy(RedBlock.begin(), RedBlock.end(), dxt1Source.begin() + block * 8);
        for (std::size_t block = 16; block < 24; ++block)
            std::copy(GreenBlock.begin(), GreenBlock.end(), dxt1Source.begin() + block * 8);
        for (std::size_t block = 24; block < 28; ++block)
            std::copy(BlueBlock.begin(), BlueBlock.end(), dxt1Source.begin() + block * 8);

        const auto make16ByteSource = [](const auto& redBlock, const auto& greenBlock,
                                          const auto& blueBlock)
        {
            std::array<std::uint8_t, 448> source {};
            for (std::size_t block = 0; block < 16; ++block)
                std::copy(redBlock.begin(), redBlock.end(), source.begin() + block * 16);
            for (std::size_t block = 16; block < 24; ++block)
                std::copy(greenBlock.begin(), greenBlock.end(), source.begin() + block * 16);
            for (std::size_t block = 24; block < 28; ++block)
                std::copy(blueBlock.begin(), blueBlock.end(), source.begin() + block * 16);
            return source;
        };
        const auto dxt23Source
            = make16ByteSource(Dxt23RedBlock, Dxt23GreenBlock, Dxt23BlueBlock);
        const auto dxt45Source
            = make16ByteSource(Dxt45RedBlock, Dxt45GreenBlock, Dxt45BlueBlock);

        std::uint32_t framesPresented = 0;
        const auto runFormat = [this, &framesPresented](const auto& source,
                                   const std::uint8_t format, const std::uint32_t pitch,
                                   std::array<std::uint32_t, 3>& pixels,
                                   std::uint64_t& sampleHash)
        {
            void* const texturePixels = rsxMemalign(128, source.size());
            std::uint32_t textureOffset = 0;
            if (texturePixels == nullptr || rsxAddressToOffset(texturePixels, &textureOffset) != 0)
            {
                if (texturePixels != nullptr)
                    rsxFree(texturePixels);
                return false;
            }
            std::memcpy(texturePixels, source.data(), source.size());

            waitForFlip();
            setSurface(mRenderIndex);
            drawCompressedTextureMipFrame(textureOffset, format, pitch);
            waitForIdle();
            transferFrameToReadback(mRenderIndex);
            waitForIdle();
            flushReadbackCache();
            const auto frameResult = readCompressedTextureResult();
            pixels = frameResult.mipPixels;
            sampleHash = frameResult.textureSampleHash;
            const bool presented = present();
            waitForFlip();
            rsxFree(texturePixels);
            if (presented)
                ++framesPresented;
            return presented;
        };

        std::uint64_t dxt1Hash = 0;
        std::uint64_t dxt23Hash = 0;
        std::uint64_t dxt45Hash = 0;
        if (!runFormat(dxt1Source, GCM_TEXTURE_FORMAT_DXT1, 32,
                result.mipPixels, dxt1Hash)
            || !runFormat(dxt23Source, GCM_TEXTURE_FORMAT_DXT23, 64,
                result.dxt23MipPixels, dxt23Hash)
            || !runFormat(dxt45Source, GCM_TEXTURE_FORMAT_DXT45, 64,
                result.dxt45MipPixels, dxt45Hash))
            return false;

        result.width = mWidth;
        result.height = mHeight;
        result.framesPresented = framesPresented;
        result.textureSampleHash = dxt1Hash ^ (dxt23Hash << 1) ^ (dxt45Hash << 2);
        result.texturedShadersLoaded = mTexturedVertexProgram != nullptr
            && mTexturedFragmentProgram != nullptr && mTextureSamplerAttribute != nullptr
            && mTextureLodConstant != nullptr;
        result.indexedDrawSubmitted = true;
        const auto colorsPassed = [](const std::array<std::uint32_t, 3>& pixels)
        {
            return isRed(pixels[0]) && isGreen(pixels[1]) && isBlue(pixels[2]);
        };
        result.dxt1ByteOrderPassed = colorsPassed(result.mipPixels);
        result.dxt23ByteOrderPassed = colorsPassed(result.dxt23MipPixels);
        result.dxt45ByteOrderPassed = colorsPassed(result.dxt45MipPixels);
        result.mipSamplingPassed = result.dxt1ByteOrderPassed
            && result.dxt23ByteOrderPassed && result.dxt45ByteOrderPassed;
        return result.texturedShadersLoaded && result.indexedDrawSubmitted
            && result.mipSamplingPassed;
    }

    bool RsxRenderDevice::runRenderTargetProbe(RenderTargetProbeResult& result)
    {
        if (!mInitialized || !initializeReadback())
            return false;

        result.width = mWidth;
        result.height = mHeight;
        result.offscreenWidth = mColorTarget.width;
        result.offscreenHeight = mColorTarget.height;
        result.eyeTargetBytes = mEyeTargets[0].allocationBytes + mEyeTargets[1].allocationBytes;
        result.targetsAllocated = mColorTarget.colorAddress != nullptr && mColorTarget.depthAddress != nullptr
            && std::all_of(mShadowTargets.begin(), mShadowTargets.end(), [](const auto& target)
                { return target.colorAddress != nullptr && target.depthAddress != nullptr; })
            && mEyeTargets[0].colorAddress != nullptr && mEyeTargets[0].depthAddress != nullptr
            && mEyeTargets[1].colorAddress != nullptr && mEyeTargets[1].depthAddress != nullptr;

        std::uint32_t framesPresented = 0;
        waitForFlip();
        drawColorTargetFrame();
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readColorTargetResult(result);
        if (!present())
            return false;
        ++framesPresented;

        waitForFlip();
        drawShadowTarget(result);
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readShadowTargetResult(result);
        if (!present())
            return false;
        ++framesPresented;

        waitForFlip();
        drawEyeCompositeFrame();
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readEyeTargetResult(result);
        if (!present())
            return false;
        ++framesPresented;
        waitForFlip();

        result.framesPresented = framesPresented;
        return result.targetsAllocated && result.colorRenderToTexturePassed
            && result.shadowDepthWritePassed && result.shadowDepthSamplePassed
            && result.eyeTargetsPassed;
    }

    bool RsxRenderDevice::runFramePackedStereoProbe(
        FramePackedStereoProbeResult& result)
    {
        result = {};
        if (!mInitialized || !initializeReadback())
            return false;
        constexpr Stereo::FramePackedLayout Layout = Stereo::framePacked720Layout();
        static_assert(Stereo::isValid(Layout));

        result.requested = mFramePackedRequested;
        result.availabilityCode = mFramePackedAvailability;
        result.configureResult = mFramePackedConfigureResult;
        result.baselineResolution = mOriginalVideoResolution;
        result.configuredResolution = mConfiguredVideoResolution;
        result.surfaceWidth = mWidth;
        result.surfaceHeight = mHeight;
        result.eyeWidth = Layout.eyes[0].width;
        result.eyeHeight = Layout.eyes[0].height;
        result.blankingY = Layout.blankingY;
        result.blankingHeight = Layout.blankingHeight;
        result.leftEyeY = Layout.eyes[0].y;
        result.rightEyeY = Layout.eyes[1].y;
        result.baseline720 = mFramePackedBaseline720;
        result.modeAvailable = mFramePackedAvailability > 0;
        result.modeConfigured = mFramePackedActive
            && mConfiguredVideoResolution == VIDEO_RESOLUTION_720_3D_FRAME_PACKING;
        result.layoutMatched = mWidth == Layout.surfaceWidth
            && mHeight == Layout.surfaceHeight
            && mEyeTargets[0].width == Layout.eyes[0].width
            && mEyeTargets[0].height == Layout.eyes[0].height
            && mEyeTargets[1].width == Layout.eyes[1].width
            && mEyeTargets[1].height == Layout.eyes[1].height;

        // Probe-only engineering limits exercise all clamp paths. They are not
        // the final comfort certification reserved by ADR-0004 for hardware.
        const Stereo::ComfortLimits limits { 0.0F, 1.0F, 2.0F, 0.03F };
        const Stereo::StereoViewParameters view { 0.064F, 3.0F, 0.05F };
        Stereo::StereoPairProjection zero;
        Stereo::StereoPairProjection defaults;
        Stereo::StereoPairProjection maximum;
        const bool projectionsBuilt
            = Stereo::makeStereoPairProjection(view, limits, 0.0F, zero)
            && Stereo::makeStereoPairProjection(
                view, limits, limits.defaultDepthScale, defaults)
            && Stereo::makeStereoPairProjection(
                view, limits, limits.maximumDepthScale, maximum);
        if (projectionsBuilt)
        {
            result.zeroDepthLeftOffset = zero.eyes[0].cameraOffsetMetres;
            result.zeroDepthRightOffset = zero.eyes[1].cameraOffsetMetres;
            result.defaultDepthScale = defaults.appliedDepthScale;
            result.maximumDepthScale = maximum.appliedDepthScale;
            result.depthPolicyPassed
                = zero.eyes[0].eye == Stereo::Eye::Left
                && zero.eyes[1].eye == Stereo::Eye::Right
                && zero.eyes[0].cameraOffsetMetres == 0.0F
                && zero.eyes[1].cameraOffsetMetres == 0.0F
                && defaults.eyes[0].cameraOffsetMetres < 0.0F
                && defaults.eyes[1].cameraOffsetMetres > 0.0F
                && maximum.parallaxClamped;
        }

        if (!mInitialized || !mFramePackedActive || !result.modeConfigured
            || !result.layoutMatched)
        {
            constexpr const char* PreflightResultPath
                = "/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.txt";
            if (std::FILE* output = std::fopen(PreflightResultPath, "wb"))
            {
                const int written = std::fprintf(output,
                    "schema=1\npassed=0\navailability_code=%d\n"
                    "baseline_resolution=0x%02x\nconfigured_resolution=0x%02x\n"
                    "surface=%ux%u\nmode_configured=%u\nlayout_matched=%u\n",
                    static_cast<int>(result.availabilityCode),
                    result.baselineResolution,
                    result.configuredResolution,
                    result.surfaceWidth,
                    result.surfaceHeight,
                    result.modeConfigured ? 1U : 0U,
                    result.layoutMatched ? 1U : 0U);
                result.textResultWritten
                    = std::fclose(output) == 0 && written > 0;
            }
            return false;
        }

        waitForFlip();
        drawFramePackedStereoFrame();
        result.eyePasses = 2;
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();

        result.leftEyeClearPixel = readRawPixel(64, Layout.eyes[0].y + 64);
        result.leftEyeDrawPixel = readRawPixel(Layout.surfaceWidth / 2,
            Layout.eyes[0].y + Layout.eyes[0].height / 2);
        result.rightEyeClearPixel = readRawPixel(64, Layout.eyes[1].y + 64);
        result.rightEyeDrawPixel = readRawPixel(Layout.surfaceWidth / 2,
            Layout.eyes[1].y + Layout.eyes[1].height / 2);
        result.blankingPixels = {
            readRawPixel(Layout.surfaceWidth / 2, Layout.blankingY),
            readRawPixel(Layout.surfaceWidth / 2,
                Layout.blankingY + Layout.blankingHeight / 2),
            readRawPixel(Layout.surfaceWidth / 2,
                Layout.blankingY + Layout.blankingHeight - 1),
        };
        result.sampleHash = sampleGridHash();
        result.eyeIdentityPassed
            = result.leftEyeClearPixel == LeftEyeClearColor
            && result.rightEyeClearPixel == RightEyeClearColor
            && result.leftEyeDrawPixel != LeftEyeClearColor
            && result.rightEyeDrawPixel != RightEyeClearColor
            && result.leftEyeClearPixel != result.rightEyeClearPixel;
        result.viewportScissorIsolationPassed
            = std::all_of(result.blankingPixels.begin(),
                result.blankingPixels.end(), [](std::uint32_t pixel)
                { return pixel == FramePackedBlankingColor; });
        result.passOrderCorrect = Layout.eyes[0].eye == Stereo::Eye::Left
            && Layout.eyes[1].eye == Stereo::Eye::Right
            && result.eyeIdentityPassed;
        result.zeroDepthKeepsTwoPasses = result.eyePasses == 2
            && result.zeroDepthLeftOffset == 0.0F
            && result.zeroDepthRightOffset == 0.0F;

        constexpr const char* ImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.ppm";
        if (std::FILE* dump = std::fopen(ImagePath, "wb"))
        {
            const int headerBytes = std::fprintf(dump, "P6\n%u %u\n255\n",
                static_cast<unsigned int>(Layout.surfaceWidth),
                static_cast<unsigned int>(Layout.surfaceHeight));
            bool writePassed = headerBytes > 0;
            std::array<unsigned char, Layout.surfaceWidth * 3> row {};
            const std::size_t readbackStride
                = mReadbackPitch / sizeof(std::uint32_t);
            for (std::uint32_t y = 0; writePassed && y < Layout.surfaceHeight; ++y)
            {
                for (std::uint32_t x = 0; x < Layout.surfaceWidth; ++x)
                {
                    const std::uint32_t pixel
                        = mReadbackBuffer[static_cast<std::size_t>(y)
                            * readbackStride + x];
                    row[x * 3] = red(pixel);
                    row[x * 3 + 1] = green(pixel);
                    row[x * 3 + 2] = blue(pixel);
                }
                writePassed = std::fwrite(row.data(), row.size(), 1, dump) == 1;
            }
            result.imageDumped = std::fclose(dump) == 0 && writePassed;
            if (result.imageDumped)
            {
                result.dumpBytes = static_cast<std::uint64_t>(headerBytes)
                    + static_cast<std::uint64_t>(Layout.surfaceWidth)
                        * Layout.surfaceHeight * 3;
            }
        }

        if (!present())
            return false;
        result.flipsSubmitted = 1;
        result.stereoPairsPresented = 1;
        result.oneFlipPerPair
            = result.flipsSubmitted == result.stereoPairsPresented;
        waitForFlip();

        const bool passed = result.requested && result.baseline720
            && result.modeAvailable
            && result.modeConfigured && result.layoutMatched
            && result.passOrderCorrect && result.zeroDepthKeepsTwoPasses
            && result.depthPolicyPassed && result.eyeIdentityPassed
            && result.viewportScissorIsolationPassed && result.oneFlipPerPair
            && result.imageDumped;

        constexpr const char* ResultPath
            = "/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.txt";
        if (std::FILE* output = std::fopen(ResultPath, "wb"))
        {
            const int written = std::fprintf(output,
                "schema=1\npassed=%u\navailability_code=%d\n"
                "baseline_resolution=0x%02x\nconfigured_resolution=0x%02x\n"
                "surface=%ux%u\neye=%ux%u\nblanking=%u+%u\n"
                "eye_y=%u,%u\neye_passes=%u\nstereo_pairs=%u\nflips=%u\n"
                "pass_order=%u\nzero_depth_two_passes=%u\ndepth_policy=%u\n"
                "eye_identity=%u\nviewport_scissor_isolation=%u\n"
                "one_flip_per_pair=%u\nimage_dumped=%u\n"
                "sample_hash=0x%016llx\n",
                passed ? 1U : 0U,
                static_cast<int>(result.availabilityCode),
                result.baselineResolution,
                result.configuredResolution,
                result.surfaceWidth,
                result.surfaceHeight,
                result.eyeWidth,
                result.eyeHeight,
                result.blankingY,
                result.blankingHeight,
                result.leftEyeY,
                result.rightEyeY,
                result.eyePasses,
                result.stereoPairsPresented,
                result.flipsSubmitted,
                result.passOrderCorrect ? 1U : 0U,
                result.zeroDepthKeepsTwoPasses ? 1U : 0U,
                result.depthPolicyPassed ? 1U : 0U,
                result.eyeIdentityPassed ? 1U : 0U,
                result.viewportScissorIsolationPassed ? 1U : 0U,
                result.oneFlipPerPair ? 1U : 0U,
                result.imageDumped ? 1U : 0U,
                static_cast<unsigned long long>(result.sampleHash));
            result.textResultWritten = std::fclose(output) == 0 && written > 0;
        }

#ifdef OPENMW_PS3_FRAME_PACKED_PROBE
        // Leave the single submitted pair visible long enough for the display
        // to complete its HDMI mode transition and for a tester to inspect it.
        sleep(12);
#endif
        return passed && result.textResultWritten;
    }

    bool RsxRenderDevice::runUploadEpochProbe(UploadEpochProbeResult& result)
    {
        if (!mInitialized || !initializeReadback())
            return false;

        result.width = mWidth;
        result.height = mHeight;
        result.segmentCount = RsxUploadArena::SegmentCount;
        result.segmentBytes = static_cast<std::uint32_t>(mUploadArena.segmentBytes());
        result.arenaBytes = static_cast<std::uint32_t>(mUploadArena.totalBytes());

        waitForFlip();
        setSurface(mRenderIndex);
        if (!drawUploadEpochFrame())
            return false;
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readUploadMonoResult(result);
        if (!present())
            return false;
        ++result.framesPresented;
        waitForFlip();

        for (RenderTarget& target : mEyeTargets)
        {
            setSurface(target);
            if (!drawUploadEpochFrame())
                return false;
        }
        waitForIdle();
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        bindCompositionPipeline();
        drawCompositionQuad(mEyeTargets[0], 1, false);
        drawCompositionQuad(mEyeTargets[1], 2, false);
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        readUploadStereoResult(result);
        if (!present())
            return false;
        ++result.framesPresented;
        waitForFlip();

        const UploadArenaStats& stats = mUploadArena.stats();
        result.allocations = stats.allocations;
        result.bytesUploaded = static_cast<std::uint32_t>(stats.bytesUploaded);
        result.highWaterBytes = static_cast<std::uint32_t>(stats.highWaterBytes);
        for (std::size_t index = 0; index < static_cast<std::size_t>(UploadKind::Count); ++index)
        {
            result.allocationsByKind[index] = stats.allocationsByKind[index];
            result.bytesByKind[index] = static_cast<std::uint32_t>(stats.bytesByKind[index]);
        }
        result.segmentTransitions = stats.segmentTransitions;
        result.wraps = stats.wraps;
        result.fencesSubmitted = stats.fencesSubmitted;
        result.cpuStalls = stats.cpuStalls;
        result.explicitFinishes = stats.explicitFinishes;
        result.preventedUnretiredReuses = stats.preventedUnretiredReuses;
        result.unretiredReuseViolations = stats.unretiredReuseViolations;
        result.pendingFenceObservedBeforeFinish = stats.pendingFenceObservedBeforeFinish;
        for (std::uint32_t index = 0; index < RsxUploadArena::SegmentCount; ++index)
        {
            result.expectedLabels[index] = mUploadArena.expectedLabel(index);
            result.observedLabels[index] = mUploadArena.observedLabel(index);
        }
        result.allFencesRetired = mUploadArena.allFencesRetired();

        result.policyPassed = result.segmentCount == 3 && result.segmentBytes == 384
            && result.allocations == 36 && result.bytesUploaded == 4224
            && result.highWaterBytes == 352
            && result.allocationsByKind[0] == 12 && result.allocationsByKind[1] == 12
            && result.allocationsByKind[2] == 12
            && result.bytesByKind[0] == 1920 && result.bytesByKind[1] == 1152
            && result.bytesByKind[2] == 1152
            && result.segmentTransitions == 11 && result.wraps == 3
            && result.fencesSubmitted == 12 && result.cpuStalls >= 2
            && result.explicitFinishes == result.cpuStalls
            && result.preventedUnretiredReuses == result.cpuStalls
            && result.unretiredReuseViolations == 0
            && result.pendingFenceObservedBeforeFinish && result.allFencesRetired;
        return result.policyPassed && result.monoPressurePassed && result.stereoPressurePassed;
    }

    bool RsxRenderDevice::runColorVisibilityProbe()
    {
        if (!mInitialized || mGameFrameActive || !initializeReadback())
            return false;
        constexpr std::array<float, 16> Identity { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
        constexpr std::array<std::uint16_t, 6> Indices { 0,1,2,0,2,3 };
        constexpr std::array<float, 7> Depths { 0.f, 0.5f, -0.5f, -0.2f, -0.4f, -0.3f, -0.8f };
        constexpr std::array<std::uint32_t, 3> Colors { 0xff994433U, 0xff33cc55U, 0xff334499U };
        std::array<Renderer::NativeResourceHandle, 7> geometries {};
        std::array<Renderer::NativeResourceHandle, 3> textures {};
        RenderTarget witness;
        unsigned checks = 0, rawFailures = 0, witnessFailures = 0, recoveredAfterWitness = 0, negativeControls = 0;
        const auto cleanup = [&]() {
            static_cast<void>(endFirstPersonPasses());
            for (auto handle : geometries) if (handle != 0) mNativeWorld.releaseGeometry(handle);
            for (auto handle : textures) if (handle != 0) mNativeWorld.releaseTexture(handle);
            if (mGameFrameActive) { mNativeWorld.endWorldFrame(); mGameFrameActive = false; }
            waitForIdle();
            freeRenderTarget(witness);
            std::printf("OPENMW_PS3_WP1328_COLOR_AUDIT checks=%u raw_failures=%u gpu_failures=%u "
                "recovered_after_witness=%u negative_controls=%u production_waits_added=0\n",
                checks, rawFailures, witnessFailures, recoveredAfterWitness, negativeControls);
        };
        const auto fail = [&](const char* stage) {
            std::printf("OPENMW_PS3_WP1328_COLOR_FAIL stage=%s\n", stage);
            cleanup(); return false;
        };
        if (!allocateRenderTarget(witness, 64, 64)) return fail("witness_allocate");
        for (unsigned shape = 0; shape < geometries.size(); ++shape)
        {
            const float z = Depths[shape];
            const float right = shape == 3 ? 0.f : .8f;
            const std::array<Renderer::NativeWorldVertex, 4> vertices {{
                {{-.8f,-.8f,z,1}, {0,0,1}, {0,0}, {1,1,1,1}},
                {{right,-.8f,z,1}, {0,0,1}, {1,0}, {1,1,1,1}},
                {{right, .8f,z,1}, {0,0,1}, {1,1}, {1,1,1,1}},
                {{-.8f, .8f,z,1}, {0,0,1}, {0,1}, {1,1,1,1}}
            }};
            Renderer::GeometryLoweringPlan plan;
            plan.identity = 0x13280010U + shape; plan.primitiveIdentity = 0x13280020U + shape;
            plan.vertexCount = 4; plan.indexCount = 6; plan.vertexBytes = sizeof(vertices);
            plan.indexBytes = sizeof(Indices); plan.indices = Indices.data(); plan.indexed = true;
            if (!mNativeWorld.uploadGeometry(plan, vertices, Indices, geometries[shape])) return fail("geometry");
        }
        for (unsigned index = 0; index < textures.size(); ++index)
        {
            Renderer::TextureLoweringPlan plan;
            plan.imageIdentity = 0x13280030U + index; plan.textureIdentity = 0x13280040U + index;
            plan.width = plan.height = 1; plan.pitch = 4; plan.sourceMipLevels = plan.nativeMipLevels = 1;
            plan.sourceBaseBytes = plan.nativeBytes = 4;
            if (!mNativeWorld.uploadTexture(plan, std::span(&Colors[index], 1), textures[index])) return fail("texture");
        }
        const auto sample = [&](const RenderTarget& source) {
            waitForIdle();
            transferSurfaceToReadback(source.colorOffset, source.colorPitch, source.width, source.height);
            waitForIdle(); flushReadbackCache();
            return std::array<std::uint32_t, 2> {
                readRawPixel(source.width * 3U / 10U, source.height / 2U),
                readRawPixel(source.width * 7U / 10U, source.height / 2U) };
        };
        const auto matches = [](const auto& pixels, const auto& expected, unsigned tolerance) {
            for (unsigned point = 0; point < 2; ++point)
                for (unsigned shift = 0; shift < 24; shift += 8)
                    if (std::abs(int((pixels[point] >> shift) & 255U) - int((expected[point] >> shift) & 255U)) > int(tolerance))
                        return false;
            return true;
        };
        // Cases 0-11 isolate ordinary draws; 12-35 exercise the actual hand
        // target API; 36 deliberately clears the restored scene depth. Each
        // eye/case starts a fresh frame. The consumer runs after its last draw.
        // This prevents the consumer's shader state from affecting the producer.
        const unsigned views = mStereoActive ? 2U : 1U;
        for (unsigned caseIndex = 0; caseIndex < 37; ++caseIndex)
        {
            const bool firstPerson = caseIndex >= 12;
            const bool negative = caseIndex == 36;
            const unsigned local = firstPerson ? caseIndex - 12 : caseIndex;
            const unsigned steps = negative ? 2 : local % 3U + 1U;
            const unsigned scenario = firstPerson && !negative ? (local % 12U) / 3U : 0;
            const bool writeDepth = !firstPerson && (local / 3U) % 2U != 0;
            const bool interleaved = !negative && (firstPerson ? local >= 12 : local >= 6);
            for (unsigned eye = 0; eye < views; ++eye)
            {
                if (!beginFrame()) return fail("begin_frame");
                Renderer::NativeWorldFrameState state;
                state.globalAmbient = {1,1,1,1}; state.fogScale = 0;
                if (!mNativeWorld.updateWorldFrameState(state)) return fail("frame_state");
                RenderTarget scene;
                if (mStereoActive) scene = mEyeTargets[eye];
                else
                {
                    scene.colorOffset = mFrameBuffers[mRenderIndex].offset; scene.colorPitch = mColorPitch;
                    scene.depthOffset = mDepthOffset; scene.depthPitch = mDepthPitch;
                    scene.width = mWidth; scene.height = mHeight;
                }
                setSurface(scene); setDrawState(scene.width, scene.height);
                rsxSetClearColor(mContext, 0xff020406U);
                rsxSetDepthWriteEnable(mContext, GCM_TRUE);
                rsxSetClearDepthStencil(mContext, 0xffffffffU);
                rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_Z | GCM_CLEAR_S);
                mNativeWorld.invalidateDrawSurfaceBinding();
                Renderer::NativeDrawPacket draw;
                draw.program = ShaderPack::ProgramId::WorldLit; draw.count = 6; draw.indexed = true;
                draw.depthTest = true; draw.depthCompare = Renderer::DepthCompare::Less;
                draw.material.ambient = draw.material.diffuse = {1,1,1,1}; draw.material.emission = {0,0,0,1};
                draw.projection = draw.modelView = draw.textureMatrix = Identity;
                const auto sourceEyeWidth = static_cast<std::uint16_t>(mStereoActive
                    ? Renderer::stereoLayoutPlan(mDisplayProfile).logicalWidth / 2U : scene.width);
                draw.viewport = { static_cast<std::uint16_t>(eye * sourceEyeWidth), 0,
                    sourceEyeWidth, static_cast<std::uint16_t>(scene.height), true };
                if (firstPerson)
                {
                    Renderer::FirstPersonViewRequest request;
                    request.view = !mStereoActive ? Renderer::FirstPersonView::Mono
                        : eye == 0 ? Renderer::FirstPersonView::LeftEye : Renderer::FirstPersonView::RightEye;
                    request.width = static_cast<std::uint16_t>(scene.width);
                    request.height = static_cast<std::uint16_t>(scene.height);
                    request.cameraIdentity = 0x13280050U + eye; request.frameNumber = caseIndex;
                    draw.geometry = geometries[0]; draw.texture = textures[0]; draw.depthWrite = true;
                    if (!mNativeWorld.submit(draw) || !captureOpaqueDepth(request)) return fail("opaque_snapshot");
                    draw.geometry = geometries[4]; draw.texture = textures[2];
                    draw.blendMode = Renderer::NativeBlendMode::Alpha; draw.material.diffuse[3] = .5f;
                    if (!mNativeWorld.submit(draw) || !beginFirstPersonColor(request, 0xffffffffU)) return fail("transparent");
                    draw.geometry = geometries[3]; draw.texture = textures[1];
                    draw.alphaTest = scenario == 1; draw.alphaRef = .5f;
                    draw.material.diffuse[3] = scenario == 1 ? .25f : scenario == 2 ? .5f : 1.f;
                    draw.blendMode = scenario == 2 ? Renderer::NativeBlendMode::Alpha : Renderer::NativeBlendMode::Disabled;
                    if (!mNativeWorld.submit(draw)) return fail("hand_color");
                    if (scenario != 3)
                    {
                        if (!beginFirstPersonDepth()) return fail("hand_depth_begin");
                        draw.texture = textures[0]; draw.colorWriteMask = 0;
                        if (!mNativeWorld.submit(draw)) return fail("hand_depth");
                    }
                    if (!endFirstPersonPasses()) return fail("hand_restore");
                    if (negative)
                    {
                        setSurface(scene); mNativeWorld.invalidateDrawSurfaceBinding();
                        rsxSetScissor(mContext, 0, 0, scene.width, scene.height);
                        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
                        rsxSetClearDepthStencil(mContext, 0xffffffffU);
                        rsxClearSurface(mContext, GCM_CLEAR_Z);
                    }
                    draw.colorWriteMask = Renderer::ColorWriteAll; draw.alphaTest = false;
                    draw.material.diffuse[3] = 1.f; draw.blendMode = Renderer::NativeBlendMode::Disabled;
                }
                for (unsigned step = 0; step < steps; ++step)
                {
                    if (!firstPerson || step != 0)
                    {
                        draw.geometry = geometries[firstPerson ? (step == 1 ? 5 : 6) : step];
                        draw.texture = textures[firstPerson || step == 0 ? 0 : 1];
                        draw.depthWrite = !firstPerson && (step == 0 || writeDepth);
                        if (!mNativeWorld.submit(draw)) return fail("ordinary_draw");
                    }
                    if (interleaved)
                    {
                        const auto pixels = sample(scene);
                        std::printf("OPENMW_PS3_WP1328_INTERLEAVED case=%u eye=%u step=%u color=%08x,%08x\n",
                            caseIndex, eye, step, pixels[0], pixels[1]);
                    }
                }
                const auto before = sample(scene);
                // A GPU texture consumer sees scene color without copying the
                // source into CPU memory. Its distinct small target is then
                // read through the same raw helper as a calibrated witness.
                setSurface(witness); setDrawState(witness.width, witness.height);
                rsxSetDepthTestEnable(mContext, GCM_FALSE);
                rsxSetClearColor(mContext, 0xffff00ffU);
                rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A);
                bindCompositionPipeline();
                drawCompositionQuad(scene, 0, false);
                const auto copied = sample(witness);
                const auto after = sample(scene);
                const std::array<std::uint32_t, 2> handColor {
                    scenario == 1 ? 0xff664466U : scenario == 2 ? 0xff4c885dU : Colors[1], 0xff664466U };
                const std::array<std::uint32_t, 2> ordinaryColor {Colors[0], Colors[0]};
                const auto expected = firstPerson ? (steps == 3 || negative ? ordinaryColor : handColor)
                    : std::array<std::uint32_t, 2> { Colors[steps == 3 ? 1 : 0], Colors[steps == 3 ? 1 : 0] };
                const unsigned tolerance = firstPerson && steps != 3 && !negative ? 1U : 0U;
                const bool rawPassed = matches(before, expected, tolerance);
                const bool gpuPassed = matches(copied, expected, tolerance);
                const bool afterPassed = matches(after, expected, tolerance);
                const bool detected = negative && gpuPassed && !matches(copied, handColor, 1);
                negativeControls += detected ? 1U : 0U;
                ++checks; rawFailures += rawPassed && afterPassed ? 0U : 1U; witnessFailures += gpuPassed ? 0U : 1U;
                recoveredAfterWitness += !rawPassed && afterPassed ? 1U : 0U;
                std::printf("OPENMW_PS3_WP1328_COLOR_RESULT case=%u eye=%u steps=%u depth_write=%u interleaved=%u "
                    "size=%ux%u witness_size=64x64 expected=%08x,%08x raw=%08x,%08x gpu=%08x,%08x after=%08x,%08x "
                    "raw_passed=%u gpu_passed=%u after_passed=%u first_person_passes=%u scenario=%u tolerance=%u negative=%u detected=%u\n",
                    caseIndex, eye, steps, writeDepth ? 1U : 0U, interleaved ? 1U : 0U,
                    unsigned(scene.width), unsigned(scene.height), expected[0], expected[1],
                    before[0], before[1], copied[0], copied[1], after[0], after[1],
                    rawPassed ? 1U : 0U, gpuPassed ? 1U : 0U, afterPassed ? 1U : 0U,
                    firstPerson ? (scenario == 3 ? 1U : 2U) : 0U, scenario, tolerance,
                    negative ? 1U : 0U, detected ? 1U : 0U);
                std::fflush(stdout);
                setSurface(mRenderIndex); setDrawState(); mNativeWorld.invalidateDrawSurfaceBinding();
                if (!presentFrame()) return fail("present");
                waitForFlip();
            }
        }
        cleanup();
        return rawFailures == 0 && witnessFailures == 0 && negativeControls == views;
    }

    bool RsxRenderDevice::runFirstPersonDepthProbe()
    {
        if (!mInitialized || mGameFrameActive || !initializeReadback())
            return false;
        constexpr std::array<float, 16> Identity { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
        constexpr std::array<std::uint16_t, 6> Indices { 0,1,2,0,2,3 };
        std::array<Renderer::NativeResourceHandle, 16> geometries {};
        std::array<Renderer::NativeResourceHandle, 3> textures {};
        unsigned readbackSamples = 0, changedAfterReference = 0, stableCopies = 0, stableMismatches = 0;
        unsigned gpuDepthChecks = 0;
        unsigned negativeControls = 0;
        bool rawPixelsPassed = true, gpuDepthPassed = true;
        // The diagnostic overrides replace depth only, like the production
        // first-person route. Do not introduce an A8/X8 reinterpretation when
        // the primary scene uses alpha storage.
        const bool oracleColorHasAlpha = !mStereoActive
            && (wp1022CloudProductionAlphaEnabled() || wp1025MainDisplayA8Enabled());
        const auto cleanup = [&]() {
            static_cast<void>(endFirstPersonPasses());
            mNativeWorld.endDepthSurfaceOverride();
            for (auto handle : geometries) if (handle != 0) mNativeWorld.releaseGeometry(handle);
            for (auto handle : textures) if (handle != 0) mNativeWorld.releaseTexture(handle);
            if (mGameFrameActive) { mNativeWorld.endWorldFrame(); mGameFrameActive = false; }
            waitForIdle();
            std::printf("OPENMW_PS3_WP1327_READBACK_AUDIT samples=%u changed=%u production_waits_added=0\n",
                readbackSamples, changedAfterReference);
            std::printf("OPENMW_PS3_WP1327_STABLE_COPY_AUDIT copies=%u mismatches=%u source_draws=0\n",
                stableCopies, stableMismatches);
            std::printf("OPENMW_PS3_WP1327_GPU_DEPTH_AUDIT checks=%u passed=%u raw_pixel_checks_passed=%u negative_controls=%u\n",
                gpuDepthChecks, gpuDepthPassed ? 1U : 0U, rawPixelsPassed ? 1U : 0U, negativeControls);
        };
        const auto fail = [&](const char* stage) {
            std::printf("OPENMW_PS3_WP1326_DEPTH_FAIL stage=%s\n", stage);
            cleanup(); return false;
        };
        for (unsigned shape = 0; shape < geometries.size(); ++shape)
        {
            const bool depthOracle = shape >= 8U;
            const unsigned kind = depthOracle ? (shape - 8U) % 3U : shape % 4U;
            const float baseZ = shape >= 14U ? -0.6f : depthOracle ? (kind == 0 ? -0.3f : kind == 1 ? -0.1f : 0.5f)
                : kind == 0 ? 0.f : kind == 1 ? -0.4f : kind == 2 ? -0.2f : -0.8f;
            const bool rightEye = shape >= 14U ? shape == 15U : depthOracle ? shape >= 11U : shape >= 4U;
            const float z = baseZ + (rightEye ? 0.1f : 0.f);
            const float right = !depthOracle && kind == 2 ? 0.f : 0.8f;
            const std::array<Renderer::NativeWorldVertex, 4> vertices {{
                {{-0.8f,-0.8f,z,1}, {0,0,1}, {0,0}, {1,1,1,1}},
                {{right,-0.8f,z,1}, {0,0,1}, {1,0}, {1,1,1,1}},
                {{right,0.8f,z,1}, {0,0,1}, {1,1}, {1,1,1,1}},
                {{-0.8f,0.8f,z,1}, {0,0,1}, {0,1}, {1,1,1,1}}
            }};
            Renderer::GeometryLoweringPlan plan;
            plan.identity = 0x13260010U + shape; plan.primitiveIdentity = 0x13260020U + shape;
            plan.vertexCount = 4; plan.indexCount = 6; plan.vertexBytes = sizeof(vertices);
            plan.indexBytes = sizeof(Indices); plan.indices = Indices.data(); plan.indexed = true;
            if (!mNativeWorld.uploadGeometry(plan, vertices, Indices, geometries[shape])) return fail("geometry");
        }
        constexpr std::array<std::uint32_t, 3> Colors { 0xff994433U, 0xff334499U, 0xff33cc55U };
        for (unsigned i = 0; i < textures.size(); ++i)
        {
            Renderer::TextureLoweringPlan plan;
            plan.imageIdentity = 0x13260030U + i; plan.textureIdentity = 0x13260040U + i;
            plan.width = plan.height = 1; plan.pitch = 4; plan.sourceMipLevels = plan.nativeMipLevels = 1;
            plan.sourceBaseBytes = plan.nativeBytes = 4;
            if (!mNativeWorld.uploadTexture(plan, std::span(&Colors[i], 1), textures[i])) return fail("texture");
        }
        // Opaque hands, alpha-discarded hands, alpha-blended hands, and restoration
        // after aborting the color pass. These exercise the production target API.
        for (unsigned scenario = 0; scenario < 4; ++scenario)
        {
            if (!beginFrame()) return fail("begin_frame");
            Renderer::NativeWorldFrameState state;
            state.globalAmbient = {1,1,1,1}; state.fogScale = 0;
            if (!mNativeWorld.updateWorldFrameState(state)) return fail("frame_state");
            const unsigned views = mStereoActive ? 2U : 1U;
            std::array<std::array<std::uint32_t, 2>, 2> retainedOpaque {};
            for (unsigned eye = 0; eye < views; ++eye)
            {
                Renderer::FirstPersonViewRequest request;
                request.view = !mStereoActive ? Renderer::FirstPersonView::Mono
                    : eye == 0 ? Renderer::FirstPersonView::LeftEye : Renderer::FirstPersonView::RightEye;
                request.width = static_cast<std::uint16_t>(mStereoActive ? mEyeTargets[eye].width : mWidth);
                request.height = static_cast<std::uint16_t>(mStereoActive ? mEyeTargets[eye].height : mHeight);
                request.cameraIdentity = 0x13260050U + eye; request.frameNumber = scenario;
                RsxDrawSurface scene; std::size_t sceneIndex = 0;
                if (!firstPersonSceneSurface(request, scene, sceneIndex)) return fail("scene_view");
                const auto collectAfterReference = [&](bool depth) {
                    const auto readPair = [&]() {
                        return std::array<std::uint32_t, 2> {
                            readRawPixel(request.width * 3U / 10U, request.height / 2U),
                            readRawPixel(request.width * 7U / 10U, request.height / 2U) };
                    };
                    const auto afterBackendLabel = readPair();
                    // Diagnostic only: queue no recopy or draw between these
                    // observations. A changed pair isolates readback completion.
                    rsxFinish(mContext, mCompletionValue++);
                    flushReadbackCache();
                    const auto afterReference = readPair();
                    ++readbackSamples;
                    if (afterBackendLabel != afterReference)
                    {
                        ++changedAfterReference;
                        std::printf("OPENMW_PS3_WP1327_READBACK_CHANGED sample=%u scenario=%u eye=%u depth=%u "
                            "label=%08x,%08x reference=%08x,%08x no_recopy=1 no_draw=1\n",
                            readbackSamples, scenario, eye, depth ? 1U : 0U,
                            afterBackendLabel[0], afterBackendLabel[1], afterReference[0], afterReference[1]);
                    }
                    return afterReference;
                };
                const auto sample = [&](std::uint32_t offset, std::uint32_t pitch, bool depth) {
                    waitForIdle();
                    if (depth) transferDepthSurfaceToReadback(offset, pitch, request.width, request.height);
                    else transferSurfaceToReadback(offset, pitch, request.width, request.height);
                    waitForIdle(); flushReadbackCache();
                    return collectAfterReference(depth);
                };
                Renderer::NativeDrawPacket draw;
                draw.program = ShaderPack::ProgramId::WorldLit; draw.count = 6; draw.indexed = true;
                draw.depthTest = draw.depthWrite = true; draw.depthCompare = Renderer::DepthCompare::Less;
                draw.material.ambient = draw.material.diffuse = {1,1,1,1}; draw.material.emission = {0,0,0,1};
                draw.projection = draw.modelView = draw.textureMatrix = Identity;
                // Match the engine's logical half-width eye viewports. The
                // router expands frame-packed eyes to their full target width.
                const auto sourceEyeWidth = static_cast<std::uint16_t>(mStereoActive
                    ? Renderer::stereoLayoutPlan(mDisplayProfile).logicalWidth / 2U : request.width);
                draw.viewport = { static_cast<std::uint16_t>(eye * sourceEyeWidth), 0,
                    sourceEyeWidth, request.height, true };
                draw.geometry = geometries[eye * 4U + 0]; draw.texture = textures[0];
                if (beginFirstPersonColor(request, 0xffffffffU) || beginFirstPersonDepth()) return fail("missing_snapshot_accepted");
                if (!mNativeWorld.submit(draw)) return fail("opaque_draw");
                if (!captureOpaqueDepth(request)) return fail("opaque_snapshot");
                if (captureOpaqueDepth(request)) return fail("duplicate_snapshot_accepted");
                // Deliberately write nearer transparent depth AFTER the snapshot.
                draw.geometry = geometries[eye * 4U + 1]; draw.texture = textures[1];
                draw.blendMode = Renderer::NativeBlendMode::Alpha; draw.material.diffuse[3] = 0.5f;
                if (!mNativeWorld.submit(draw)) return fail("transparent");
                auto wrong = request; ++wrong.cameraIdentity;
                if (beginFirstPersonColor(wrong, 0xffffffffU)) return fail("wrong_camera_accepted");
                if (!beginFirstPersonColor(request, 0xffffffffU)) return fail("hand_color_begin");
                draw.geometry = geometries[eye * 4U + 2]; draw.texture = textures[2];
                draw.alphaTest = scenario == 1; draw.alphaRef = 0.5f;
                draw.material.diffuse[3] = scenario == 1 ? 0.25f : scenario == 2 ? 0.5f : 1.f;
                draw.blendMode = scenario == 2 ? Renderer::NativeBlendMode::Alpha : Renderer::NativeBlendMode::Disabled;
                if (mStereoActive)
                {
                    auto wrongEye = draw; wrongEye.viewport.x = static_cast<std::uint16_t>((1U-eye) * sourceEyeWidth);
                    if (mNativeWorld.submit(wrongEye)) return fail("wrong_eye_accepted");
                }
                if (!mNativeWorld.submit(draw)) return fail("hand_color");
                // Queue the color control copy, then the depth traversal without
                // a CPU wait between target switches. Inspect only after restore.
                transferSurfaceToReadback(scene.colorOffset, scene.colorPitch, request.width, request.height);
                if (scenario != 3)
                {
                    if (!beginFirstPersonDepth()) return fail("hand_depth_begin");
                    draw.texture = textures[0]; // Would visibly corrupt color without the zero mask.
                    draw.colorWriteMask = 0;
                    if (!mNativeWorld.submit(draw)) return fail("hand_depth");
                }
                if (!endFirstPersonPasses() || beginFirstPersonDepth()) return fail("restore");
                waitForIdle(); flushReadbackCache();
                const auto colorBeforeDepth = collectAfterReference(false);
                const auto colorAfterDepth = sample(scene.colorOffset, scene.colorPitch, false);
                const auto main = sample(scene.depthOffset, scene.depthPitch, true);
                const auto hand = sample(mFirstPersonDepthTargets[0].offset, mFirstPersonDepthLayout.pitch, true);
                const auto opaque = sample(mFirstPersonDepthTargets[eye+1].offset, mFirstPersonDepthLayout.pitch, true);
                // Fixed-source control: alternate three distinct depth planes
                // without any draws, clears, source writes or target changes.
                // Do not insert reference fences unless a mismatch is observed.
                const std::array<std::array<std::uint32_t, 2>, 3> stableExpected {main, hand, opaque};
                const std::array<std::uint32_t, 3> stableOffsets {
                    scene.depthOffset, mFirstPersonDepthTargets[0].offset, mFirstPersonDepthTargets[eye+1].offset};
                for (unsigned repeat = 0; repeat < 32 && stableMismatches == 0; ++repeat)
                {
                    for (unsigned plane = 0; plane < stableOffsets.size() && stableMismatches == 0; ++plane)
                    {
                        transferDepthSurfaceToReadback(stableOffsets[plane],
                            plane == 0 ? scene.depthPitch : mFirstPersonDepthLayout.pitch,
                            request.width, request.height);
                        waitForIdle(); flushReadbackCache();
                        ++stableCopies;
                        const std::array<std::uint32_t, 2> observed {
                            readRawPixel(request.width * 3U / 10U, request.height / 2U),
                            readRawPixel(request.width * 7U / 10U, request.height / 2U) };
                        if (observed != stableExpected[plane])
                        {
                            ++stableMismatches;
                            const auto afterReference = collectAfterReference(true);
                            std::printf("OPENMW_PS3_WP1327_STABLE_COPY_MISMATCH copy=%u scenario=%u eye=%u plane=%u "
                                "expected=%08x,%08x observed=%08x,%08x reference=%08x,%08x "
                                "no_source_write=1 no_recopy=1\n", stableCopies, scenario, eye, plane,
                                stableExpected[plane][0], stableExpected[plane][1], observed[0], observed[1],
                                afterReference[0], afterReference[1]);
                        }
                    }
                }
                retainedOpaque[eye] = opaque;
                const bool discarded = scenario == 1;
                const bool accumulated = scenario != 1 && scenario != 3;
                const bool depthPassed = main[0] == main[1] && main[0] > 0 && main[0] < opaque[1]
                    && opaque[1] < hand[1] && hand[1] == 0xffffffffU
                    && (discarded ? hand[0] == hand[1] : main[0] < hand[0] && hand[0] < opaque[1])
                    && (accumulated ? opaque[0] == hand[0] : opaque[0] == opaque[1]);
                const bool colorPassed = colorBeforeDepth == colorAfterDepth
                    && (discarded ? colorAfterDepth[0] == colorAfterDepth[1] : colorAfterDepth[0] != colorAfterDepth[1]);
                // A subsequent ordinary draw must restore all channels and use
                // the scene depth, not either private depth attachment.
                draw.geometry = geometries[eye * 4U + 3]; draw.texture = textures[0]; draw.colorWriteMask = Renderer::ColorWriteAll;
                draw.alphaTest = false; draw.material.diffuse[3] = 1.f; draw.blendMode = Renderer::NativeBlendMode::Disabled;
                // Test the restored binding BEFORE an oracle can bind the
                // correct scene explicitly. Depth .35/.4 must fail everywhere
                // against scene .3/.35, but would pass against the private hand
                // or opaque attachment. Leave every depth value unchanged.
                auto restoredBinding = draw;
                restoredBinding.geometry = geometries[8U + eye * 3U];
                restoredBinding.depthWrite = false;
                if (!mNativeWorld.submit(restoredBinding)) return fail("restored_binding_draw");
                const auto bindingColor = sample(scene.colorOffset, scene.colorPitch, false);
                // Also require a nearer ordinary draw to write both colors on
                // this restored attachment, still without changing scene depth.
                // Do this before any diagnostic surface bind or color clear.
                restoredBinding.geometry = geometries[eye * 4U + 3];
                if (!mNativeWorld.submit(restoredBinding)) return fail("restored_binding_color_draw");
                const auto bindingOrdinary = sample(scene.colorOffset, scene.colorPitch, false);
                const bool bindingPassed = bindingColor == colorAfterDepth
                    && (bindingOrdinary[0] & 0xffffffU) == (Colors[0] & 0xffffffU)
                    && (bindingOrdinary[1] & 0xffffffU) == (Colors[0] & 0xffffffU);
                gpuDepthPassed = gpuDepthPassed && bindingPassed;
                rawPixelsPassed = rawPixelsPassed && bindingPassed;
                std::printf("OPENMW_PS3_WP1327_RESTORED_BINDING scenario=%u eye=%u "
                    "passed=%u before=%08x,%08x after=%08x,%08x ordinary=%08x,%08x depth_write=0 explicit_rebind=0\n",
                    scenario, eye, bindingPassed ? 1U : 0U,
                    colorAfterDepth[0], colorAfterDepth[1], bindingColor[0], bindingColor[1],
                    bindingOrdinary[0], bindingOrdinary[1]);
                // Verify scene depth BEFORE the later ordinary draw can replace
                // it: .2 must pass against .3, while .35 must fail (right +.05).
                const auto currentView = !mStereoActive ? Renderer::NativeDrawTarget::Current
                    : eye == 0 ? Renderer::NativeDrawTarget::LeftEye : Renderer::NativeDrawTarget::RightEye;
                if (!mNativeWorld.beginDepthSurfaceOverride(currentView, scene, oracleColorHasAlpha)) return fail("gpu_main_before_bind");
                for (unsigned step = 0; step < 2; ++step)
                {
                    rsxSetScissor(mContext, 0, 0, request.width, request.height);
                    rsxSetClearColor(mContext, 0xff020406U);
                    rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A);
                    auto oracle = draw;
                    oracle.geometry = geometries[step == 0 ? 14U + eye : 8U + eye * 3U];
                    oracle.texture = textures[2]; oracle.depthWrite = false;
                    if (!mNativeWorld.submit(oracle)) return fail("gpu_main_before_draw");
                    const auto pixels = sample(scene.colorOffset, scene.colorPitch, false);
                    const unsigned expected = step == 0 ? 3U : 0U;
                    unsigned observed = 0; bool knownColors = true;
                    for (unsigned point = 0; point < pixels.size(); ++point)
                    {
                        const auto rgb = pixels[point] & 0xffffffU;
                        if (rgb == (Colors[2] & 0xffffffU)) observed |= 1U << point;
                        else if (rgb != 0x020406U) knownColors = false;
                    }
                    const bool passed = knownColors && observed == expected;
                    ++gpuDepthChecks; gpuDepthPassed = gpuDepthPassed && passed;
                    std::printf("OPENMW_PS3_WP1327_GPU_DEPTH_RESULT scenario=%u eye=%u retained=0 stage=before_ordinary "
                        "plane=0 step=%u expected=%u observed=%u known_colors=%u passed=%u color=%08x,%08x depth_write=0\n",
                        scenario, eye, step, expected, observed, knownColors ? 1U : 0U, passed ? 1U : 0U, pixels[0], pixels[1]);
                }
                mNativeWorld.endDepthSurfaceOverride();
                // This oracle already owns the ordinary scene attachment.
                // Ending its override leaves that surface bound. The actual
                // first-person restoration was checked before this oracle.
                setDrawState(); mNativeWorld.invalidateDrawSurfaceBinding();
                if (!mNativeWorld.submit(draw)) return fail("ordinary_after_hand");
                const auto restoredColor = sample(scene.colorOffset, scene.colorPitch, false);
                const auto restoredDepth = sample(scene.depthOffset, scene.depthPitch, true);
                const auto opaqueAfterOrdinary = sample(
                    mFirstPersonDepthTargets[eye+1].offset, mFirstPersonDepthLayout.pitch, true);
                const bool restored = (restoredColor[0] & 0xffffffU) == (Colors[0] & 0xffffffU)
                    && (restoredColor[1] & 0xffffffU) == (Colors[0] & 0xffffffU)
                    && restoredDepth[0] > 0 && restoredDepth[0] < main[0]
                    && opaqueAfterOrdinary == opaque;
                std::printf("OPENMW_PS3_WP1326_DEPTH_RESULT scenario=%u eye=%u size=%ux%u bytes=%llu "
                    "color=%u depth=%u restored=%u main=%08x,%08x hand=%08x,%08x opaque=%08x,%08x "
                    "before=%08x,%08x after=%08x,%08x ordinary=%08x,%08x "
                    "ordinary_depth=%08x,%08x retained_opaque=%08x,%08x\n",
                    scenario, eye, unsigned(request.width), unsigned(request.height),
                    static_cast<unsigned long long>(mFirstPersonDepthBytes), colorPassed ? 1U : 0U,
                    depthPassed ? 1U : 0U, restored ? 1U : 0U, main[0], main[1], hand[0], hand[1], opaque[0], opaque[1],
                    colorBeforeDepth[0], colorBeforeDepth[1], colorAfterDepth[0], colorAfterDepth[1], restoredColor[0], restoredColor[1],
                    restoredDepth[0], restoredDepth[1], opaqueAfterOrdinary[0], opaqueAfterOrdinary[1]);
                std::fflush(stdout);
                rawPixelsPassed = rawPixelsPassed && colorPassed && depthPassed && restored;
                if (eye == 1 && (opaque == retainedOpaque[0]
                    || sample(mFirstPersonDepthTargets[1].offset, mFirstPersonDepthLayout.pitch, true) != retainedOpaque[0]))
                    rawPixelsPassed = false;

                // Independent depth oracle: keep every depth plane read-only,
                // draw at three known intervening depths, and inspect COLOR via
                // the raw transfer path. This never uses a depth readback value.
                // After the right eye, also recheck the retained left opaque plane.
                for (unsigned proofEye = 0; proofEye <= eye; ++proofEye)
                {
                    auto proofRequest = request;
                    proofRequest.view = !mStereoActive ? Renderer::FirstPersonView::Mono
                        : proofEye == 0 ? Renderer::FirstPersonView::LeftEye : Renderer::FirstPersonView::RightEye;
                    proofRequest.cameraIdentity = 0x13260050U + proofEye;
                    RsxDrawSurface proofScene; std::size_t proofIndex = 0;
                    if (!firstPersonSceneSurface(proofRequest, proofScene, proofIndex)) return fail("gpu_oracle_view");
                    const std::array<std::uint32_t, 3> depthOffsets {proofScene.depthOffset,
                        mFirstPersonDepthTargets[0].offset, mFirstPersonDepthTargets[proofEye+1].offset};
                    for (unsigned plane = proofEye < eye ? 2U : 0U; plane < 3; ++plane)
                    {
                        auto target = proofScene;
                        target.depthOffset = depthOffsets[plane];
                        target.depthPitch = plane == 0 ? proofScene.depthPitch : mFirstPersonDepthLayout.pitch;
                        const auto view = !mStereoActive ? Renderer::NativeDrawTarget::Current
                            : proofEye == 0 ? Renderer::NativeDrawTarget::LeftEye : Renderer::NativeDrawTarget::RightEye;
                        if (!mNativeWorld.beginDepthSurfaceOverride(view, target, oracleColorHasAlpha)) return fail("gpu_oracle_bind");
                        for (unsigned step = 0; step < 3; ++step)
                        {
                            constexpr std::uint32_t OracleBackground = 0xff020406U;
                            rsxSetScissor(mContext, 0, 0, request.width, request.height);
                            rsxSetClearColor(mContext, OracleBackground);
                            rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A);
                            auto oracle = draw;
                            oracle.geometry = geometries[plane == 0
                                ? (step == 0 ? 14U + proofEye : 8U + proofEye * 3U + step - 1U)
                                : 8U + proofEye * 3U + step];
                            oracle.texture = textures[2];
                            oracle.viewport.x = static_cast<std::uint16_t>(proofEye * sourceEyeWidth);
                            oracle.depthWrite = false;
                            if (!mNativeWorld.submit(oracle)) return fail("gpu_oracle_draw");
                            const auto pixels = sample(proofScene.colorOffset, proofScene.colorPitch, false);
                            unsigned observed = 0; bool knownColors = true;
                            for (unsigned point = 0; point < pixels.size(); ++point)
                            {
                                const auto rgb = pixels[point] & 0xffffffU;
                                if (rgb == (Colors[2] & 0xffffffU)) observed |= 1U << point;
                                else if (rgb != (OracleBackground & 0xffffffU)) knownColors = false;
                            }
                            // Main has the later ordinary draw at depth .1/.15.
                            // Hand depth is .4/.45 on the left, far on the right,
                            // or far everywhere after alpha discard. Opaque depth
                            // is .5/.55 with the optional hand contribution.
                            const unsigned expected = plane == 0 ? 0U
                                : plane == 1 ? (discarded || step == 0 ? 3U : 2U)
                                : step == 0 ? 3U : step == 1 ? (accumulated ? 2U : 3U) : 0U;
                            const bool passed = knownColors && observed == expected;
                            ++gpuDepthChecks;
                            gpuDepthPassed = gpuDepthPassed && passed;
                            std::printf("OPENMW_PS3_WP1327_GPU_DEPTH_RESULT scenario=%u eye=%u retained=%u stage=after_ordinary "
                                "plane=%u step=%u expected=%u observed=%u known_colors=%u passed=%u color=%08x,%08x depth_write=0\n",
                                scenario, proofEye, proofEye < eye ? 1U : 0U, plane, step, expected, observed,
                                knownColors ? 1U : 0U, passed ? 1U : 0U, pixels[0], pixels[1]);
                        }
                        mNativeWorld.endDepthSurfaceOverride();
                    }
                }
                setSurface(mRenderIndex); setDrawState(); mNativeWorld.invalidateDrawSurfaceBinding();
                if (scenario == 3)
                {
                    // Deliberate bad-state control, AFTER this eye's positive
                    // checks. Clearing scene depth must break the .2 rejection.
                    if (!mNativeWorld.beginDepthSurfaceOverride(currentView, scene, oracleColorHasAlpha)) return fail("negative_bind");
                    rsxSetScissor(mContext, 0, 0, request.width, request.height);
                    rsxSetDepthWriteEnable(mContext, GCM_TRUE);
                    rsxSetClearDepthStencil(mContext, 0xffffffffU);
                    rsxSetClearColor(mContext, 0xff020406U);
                    rsxClearSurface(mContext, GCM_CLEAR_Z | GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A);
                    auto corrupt = draw; corrupt.geometry = geometries[14U + eye];
                    corrupt.texture = textures[2]; corrupt.depthWrite = false;
                    if (!mNativeWorld.submit(corrupt)) return fail("negative_draw");
                    const auto pixels = sample(scene.colorOffset, scene.colorPitch, false);
                    const bool detected = (pixels[0] & 0xffffffU) == (Colors[2] & 0xffffffU)
                        && (pixels[1] & 0xffffffU) == (Colors[2] & 0xffffffU);
                    negativeControls += detected ? 1U : 0U;
                    gpuDepthPassed = gpuDepthPassed && detected;
                    std::printf("OPENMW_PS3_WP1327_GPU_DEPTH_NEGATIVE eye=%u injected_main_clear=1 expected_good_mask=0 "
                        "bad_mask=%u detected=%u color=%08x,%08x\n", eye, detected ? 3U : 0U,
                        detected ? 1U : 0U, pixels[0], pixels[1]);
                    mNativeWorld.endDepthSurfaceOverride();
                    setSurface(mRenderIndex); setDrawState(); mNativeWorld.invalidateDrawSurfaceBinding();
                }
            }
            if (!presentFrame()) return fail("present");
            waitForFlip();
        }
        cleanup();
        return rawPixelsPassed && gpuDepthPassed && stableMismatches == 0;
    }

    bool RsxRenderDevice::runNativeWorldBackendProbe(NativeWorldBackendProbeResult& result)
    {
        result = {};
        if (!mInitialized || !mNativeWorld.initialized() || !initializeReadback())
            return false;

        constexpr std::array<Renderer::NativeWorldVertex, 3> Vertices = { {
            { { 0.f, 0.78f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.5f, 0.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { -0.78f, -0.72f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { 0.78f, -0.72f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
        } };
        constexpr std::array<std::uint16_t, 3> Indices = { 0, 1, 2 };
        constexpr std::array<std::uint32_t, 16> Pixels = {
            0xff20e040U, 0xff20e040U, 0xff20e040U, 0xff20e040U,
            0xff20e040U, 0xff20e040U, 0xff20e040U, 0xff20e040U,
            0xff20e040U, 0xff20e040U, 0xff20e040U, 0xff20e040U,
            0xff20e040U, 0xff20e040U, 0xff20e040U, 0xff20e040U,
        };
        constexpr std::array<float, 16> Identity = {
            1.f, 0.f, 0.f, 0.f,
            0.f, 1.f, 0.f, 0.f,
            0.f, 0.f, 1.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };
        constexpr std::array<float, 16> DisabledShadow = {
            0.f, 0.f, 0.f, 2.f,
            0.f, 0.f, 0.f, 2.f,
            0.f, 0.f, 0.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };

        Renderer::GeometryLoweringPlan geometryPlan;
        geometryPlan.identity = 0x13080001U;
        geometryPlan.primitiveIdentity = 0x13080002U;
        geometryPlan.vertexCount = Vertices.size();
        geometryPlan.indexCount = Indices.size();
        geometryPlan.vertexBytes = sizeof(Vertices);
        geometryPlan.indexBytes = sizeof(Indices);
        geometryPlan.indices = Indices.data();
        geometryPlan.indexed = true;
        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        result.geometryUploaded = mNativeWorld.uploadGeometry(
            geometryPlan, Vertices, Indices, geometry);

        Renderer::TextureLoweringPlan texturePlan;
        texturePlan.imageIdentity = 0x13080003U;
        texturePlan.textureIdentity = 0x13080004U;
        texturePlan.width = 4;
        texturePlan.height = 4;
        texturePlan.pitch = 4 * sizeof(std::uint32_t);
        texturePlan.sourceMipLevels = 1;
        texturePlan.nativeMipLevels = 1;
        texturePlan.sourceBaseBytes = sizeof(Pixels);
        texturePlan.nativeBytes = sizeof(Pixels);
        Renderer::NativeResourceHandle texture = Renderer::InvalidNativeResource;
        result.textureUploaded = mNativeWorld.uploadTexture(texturePlan, Pixels, texture);
        if (!result.geometryUploaded || !result.textureUploaded)
            return false;

        std::array<Renderer::NativeResourceHandle, 3> shadowTextures {};
        bool registered = true;
        for (std::size_t index = 0; index < shadowTextures.size(); ++index)
        {
            const Renderer::NativeFrameTextureRequest request {
                Renderer::NativeFrameTextureRole::ShadowCascade,
                0x13081000U + index,
                static_cast<std::uint32_t>(29U + index),
                static_cast<std::uint8_t>(index),
            };
            registered = mNativeWorld.registerFrameTexture(request, {
                mShadowTargets[index].colorOffset,
                mShadowTargets[index].colorPitch,
                static_cast<std::uint16_t>(mShadowTargets[index].width),
                static_cast<std::uint16_t>(mShadowTargets[index].height),
                false,
            }) && registered;
            shadowTextures[index] = mNativeWorld.resolveFrameTexture(request);
        }
        const Renderer::NativeResourceHandle missingFrameTexture
            = mNativeWorld.resolveFrameTexture({
                Renderer::NativeFrameTextureRole::ShadowCascade,
                0x1308ffffU,
                28,
                0,
            });
        result.frameTexturesResolved = registered
            && std::all_of(shadowTextures.begin(), shadowTextures.end(), [](auto handle)
                { return handle != Renderer::InvalidNativeResource; })
            && shadowTextures[0] != shadowTextures[1]
            && shadowTextures[1] != shadowTextures[2]
            && missingFrameTexture == Renderer::InvalidNativeResource;
        if (!result.frameTexturesResolved)
            return false;

        Renderer::NativeWorldFrameState frame;
        frame.globalAmbient = { 1.f, 1.f, 1.f, 1.f };
        frame.fogStart = 10000.f;
        frame.fogScale = 0.f;
        frame.maximumShadowDistance = 1.f;
        frame.shadowFadeStart = 0.f;
        frame.shadowDepthBias = 1.f;

        waitForFlip();
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        if (!mNativeWorld.beginWorldFrame(
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight), frame))
            return false;
        Renderer::NativeWorldFrameState extractedFrame = frame;
        extractedFrame.globalAmbient = { 0.75f, 0.75f, 0.75f, 1.f };
        extractedFrame.fogStart = 8192.f;
        result.frameStateUpdated
            = mNativeWorld.updateWorldFrameState(extractedFrame);
        if (!result.frameStateUpdated)
            return false;

        Renderer::NativeDrawPacket packet;
        packet.program = ShaderPack::ProgramId::WorldLit;
        packet.geometry = geometry;
        packet.texture = texture;
        packet.shadowTextures = shadowTextures;
        packet.shadowTextureCount = shadowTextures.size();
        packet.first = 0;
        packet.count = Indices.size();
        packet.indexed = true;
        packet.depthTest = true;
        packet.depthWrite = true;
        packet.depthCompare = Renderer::DepthCompare::LessOrEqual;
        packet.cullMode = Renderer::CullMode::None;
        packet.frontWinding = Renderer::FrontWinding::CounterClockwise;
        packet.depthNear = 0.f;
        packet.depthFar = 1.f;
        packet.wrapS = Renderer::NativeWrapMode::Repeat;
        packet.wrapT = Renderer::NativeWrapMode::Repeat;
        packet.minFilter = Renderer::NativeFilterMode::Linear;
        packet.magFilter = Renderer::NativeFilterMode::Linear;
        packet.lightCount = 1;
        packet.lights[0].position = { 0.f, 0.f, 1.f, 0.f };
        packet.lights[0].diffuse = { 1.f, 1.f, 1.f, 1.f };
        packet.material.ambient = { 1.f, 1.f, 1.f, 1.f };
        packet.material.diffuse = { 1.f, 1.f, 1.f, 1.f };
        packet.projection = Identity;
        packet.modelView = Identity;
        packet.textureMatrix = Identity;
        for (auto& matrix : packet.shadowMatrices)
            matrix = DisabledShadow;

        Renderer::NativeDrawPacket invalidPacket = packet;
        invalidPacket.program = ShaderPack::ProgramId::Unknown;
        result.invalidPacketRejected = !mNativeWorld.submit(invalidPacket);
        result.validPacketSubmitted = mNativeWorld.submit(packet);
        Renderer::NativeWorldFrameState lateFrame = extractedFrame;
        lateFrame.fogStart = 4096.f;
        result.lateFrameStateRejected
            = !mNativeWorld.updateWorldFrameState(lateFrame);
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        result.clearPixel = readRawPixel(0, 0);
        result.centerPixel = readRawPixel(mWidth / 2, mHeight / 2);
        result.imagePassed = result.clearPixel == ClearColor
            && result.centerPixel != result.clearPixel;

        const RsxNativeWorldStats beforeRelease = mNativeWorld.stats();
        result.residentGeometryBytesBeforeRelease = beforeRelease.residentGeometryBytes;
        result.residentTextureBytesBeforeRelease = beforeRelease.residentTextureBytes;
        mNativeWorld.releaseGeometry(geometry);
        mNativeWorld.releaseTexture(texture);
        result.staleHandlesRejected = !mNativeWorld.submit(packet);
        const RsxNativeWorldStats queued = mNativeWorld.stats();
        result.allocatedGeometryBytesBeforeReclaim = queued.allocatedGeometryBytes;
        result.allocatedTextureBytesBeforeReclaim = queued.allocatedTextureBytes;
        mNativeWorld.endWorldFrame();
        waitForIdle();
        if (!mNativeWorld.beginWorldFrame(
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight), frame))
            return false;
        mNativeWorld.endWorldFrame();
        const RsxNativeWorldStats& stats = mNativeWorld.stats();
        result.width = mWidth;
        result.height = mHeight;
        result.backendInitialized = mNativeWorld.initialized();
        result.geometryUploads = stats.geometryUploads;
        result.textureUploads = stats.textureUploads;
        result.frameTextureRegistrations = stats.frameTextureRegistrations;
        result.frameTextureLookups = stats.frameTextureLookups;
        result.frameTextureHits = stats.frameTextureHits;
        result.frameTextureMisses = stats.frameTextureMisses;
        result.drawsSubmitted = stats.drawsSubmitted;
        result.drawsRejected = stats.drawsRejected;
        result.resourceRetirements = stats.resourceRetirements;
        result.retirementFences = stats.retirementFences;
        result.retirementReclaims = stats.retirementReclaims;
        result.retirementStalls = stats.retirementStalls;
        result.residentGeometryBytesAfterRelease = stats.residentGeometryBytes;
        result.residentTextureBytesAfterRelease = stats.residentTextureBytes;
        result.allocatedGeometryBytesAfterReclaim = stats.allocatedGeometryBytes;
        result.allocatedTextureBytesAfterReclaim = stats.allocatedTextureBytes;

        if (!present())
            return false;
        waitForFlip();
        return result.backendInitialized && result.geometryUploaded && result.textureUploaded
            && result.frameTexturesResolved && result.frameStateUpdated
            && result.lateFrameStateRejected && result.validPacketSubmitted
            && result.invalidPacketRejected && result.staleHandlesRejected && result.imagePassed
            && result.geometryUploads == 1 && result.textureUploads == 1
            && result.frameTextureRegistrations == 3 && result.frameTextureLookups == 4
            && result.frameTextureHits == 3 && result.frameTextureMisses == 1
            && result.drawsSubmitted == 1 && result.drawsRejected == 2
            && result.resourceRetirements == 2 && result.retirementFences == 2
            && result.retirementReclaims == 2 && result.retirementStalls == 0
            && result.residentGeometryBytesBeforeRelease == sizeof(Vertices) + sizeof(Indices)
            && result.residentTextureBytesBeforeRelease == sizeof(Pixels)
            && result.residentGeometryBytesAfterRelease == 0
            && result.residentTextureBytesAfterRelease == 0
            && result.allocatedGeometryBytesBeforeReclaim == sizeof(Vertices) + sizeof(Indices)
            && result.allocatedTextureBytesBeforeReclaim == sizeof(Pixels)
            && result.allocatedGeometryBytesAfterReclaim == 0
            && result.allocatedTextureBytesAfterReclaim == 0;
    }

    bool RsxRenderDevice::runNativeUiBackendProbe(NativeUiBackendProbeResult& result)
    {
        result = {};
        if (!mInitialized || !mNativeWorld.initialized() || !initializeReadback())
            return false;

        constexpr std::array<Renderer::NativeWorldVertex, 6> Vertices = { {
            { { -0.9f, 0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 0.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { -0.9f, -0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { 0.9f, -0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { -0.9f, 0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 0.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { 0.9f, -0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { 0.9f, 0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 0.f },
                { 1.f, 1.f, 1.f, 1.f } },
        } };
        constexpr std::array<std::uint32_t, 4> Pixels = {
            0xff30d0f0U, 0xff30d0f0U,
            0xff30d0f0U, 0xff30d0f0U,
        };

        const Renderer::NativeUiBackendBinding binding
            = Renderer::nativeUiBackendBinding();
        result.bindingInstalled = binding.backend == &mNativeWorld
            && binding.generation != 0;
        const Renderer::NativeFrameLifecycleBinding frameBinding
            = Renderer::nativeFrameLifecycleBinding();
        result.frameLifecycleInstalled = frameBinding.lifecycle == this
            && frameBinding.generation != 0;
        const NativeFrameLifecycleStats lifecycleBefore = frameLifecycleStats();
        const RsxNativeWorldStats before = mNativeWorld.stats();

        Renderer::GeometryLoweringPlan geometryPlan;
        geometryPlan.identity = 0x13090001U;
        geometryPlan.primitiveIdentity = 0x13090002U;
        geometryPlan.vertexCount = Vertices.size();
        geometryPlan.indexCount = Vertices.size();
        geometryPlan.vertexBytes = sizeof(Vertices);
        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        result.geometryUploaded = mNativeWorld.uploadGeometry(
            geometryPlan, Vertices, {}, geometry);

        Renderer::TextureLoweringPlan texturePlan;
        texturePlan.imageIdentity = 0x13090003U;
        texturePlan.textureIdentity = 0x13090004U;
        texturePlan.wrapS = Renderer::NativeWrapMode::ClampToEdge;
        texturePlan.wrapT = Renderer::NativeWrapMode::ClampToEdge;
        texturePlan.width = 2;
        texturePlan.height = 2;
        texturePlan.pitch = 2 * sizeof(std::uint32_t);
        texturePlan.sourceMipLevels = 1;
        texturePlan.nativeMipLevels = 1;
        texturePlan.sourceBaseBytes = sizeof(Pixels);
        texturePlan.nativeBytes = sizeof(Pixels);
        Renderer::NativeResourceHandle texture = Renderer::InvalidNativeResource;
        result.textureUploaded = mNativeWorld.uploadTexture(texturePlan, Pixels, texture);
        if (!result.geometryUploaded || !result.textureUploaded)
        {
            if (geometry != Renderer::InvalidNativeResource)
                mNativeWorld.releaseGeometry(geometry);
            if (texture != Renderer::InvalidNativeResource)
                mNativeWorld.releaseTexture(texture);
            return false;
        }

        const std::uint32_t renderIndexBefore = mRenderIndex;
        result.frameBegun = result.frameLifecycleInstalled
            && frameBinding.lifecycle->beginFrame();
        result.duplicateBeginIdempotent = result.frameBegun
            && frameBinding.lifecycle->beginFrame()
            && frameBinding.lifecycle->frameActive();
        if (!result.frameBegun || !result.duplicateBeginIdempotent)
        {
            mNativeWorld.releaseGeometry(geometry);
            mNativeWorld.releaseTexture(texture);
            return false;
        }
        rsxSetClearColor(mContext, ClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                | GCM_CLEAR_S | GCM_CLEAR_Z);

        Renderer::NativeDrawPacket packet;
        packet.program = ShaderPack::ProgramId::UiTextured;
        packet.geometry = geometry;
        packet.texture = texture;
        packet.count = Vertices.size();
        packet.depthTest = false;
        packet.depthWrite = false;
        packet.wrapS = texturePlan.wrapS;
        packet.wrapT = texturePlan.wrapT;
        packet.minFilter = Renderer::NativeFilterMode::Linear;
        packet.magFilter = Renderer::NativeFilterMode::Linear;
        packet.blendMode = Renderer::NativeBlendMode::Alpha;
        packet.viewport = {
            0, 0,
            static_cast<std::uint16_t>(mWidth),
            static_cast<std::uint16_t>(mHeight),
            true,
        };
        packet.scissor = {
            static_cast<std::uint16_t>(mWidth / 4),
            static_cast<std::uint16_t>(mHeight / 4),
            static_cast<std::uint16_t>(mWidth / 2),
            static_cast<std::uint16_t>(mHeight / 2),
            true,
        };

        Renderer::NativeDrawPacket invalidPacket = packet;
        invalidPacket.blendMode = Renderer::NativeBlendMode::Disabled;
        result.invalidPacketRejected = !mNativeWorld.submit(invalidPacket);
        result.validPacketSubmitted = mNativeWorld.submit(packet);
        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        result.width = mWidth;
        result.height = mHeight;
        result.clearPixel = readRawPixel(0, 0);
        result.centerPixel = readRawPixel(mWidth / 2, mHeight / 2);
        result.outsidePixel = readRawPixel(mWidth / 8, mHeight / 8);
        result.scissorPassed = result.centerPixel != ClearColor
            && result.outsidePixel == ClearColor;
        result.imagePassed = result.clearPixel == ClearColor
            && result.scissorPassed;

        mNativeWorld.releaseGeometry(geometry);
        mNativeWorld.releaseTexture(texture);
        result.framePresented = frameBinding.lifecycle->presentFrame();
        result.exactlyOneFlip = result.framePresented
            && mRenderIndex == (renderIndexBefore ^ 1U)
            && mFlipPending;
        waitForFlip();
        result.inactivePresentRejected
            = !frameBinding.lifecycle->presentFrame();
        waitForIdle();
        const RsxNativeWorldStats after = mNativeWorld.stats();
        const NativeFrameLifecycleStats lifecycleAfter = frameLifecycleStats();
        result.geometryUploads = after.geometryUploads - before.geometryUploads;
        result.textureUploads = after.textureUploads - before.textureUploads;
        result.uiDrawsSubmitted
            = after.uiDrawsSubmitted - before.uiDrawsSubmitted;
        result.drawsRejected = after.drawsRejected - before.drawsRejected;

        const bool lifecyclePassed
            = lifecycleAfter.beginRequests - lifecycleBefore.beginRequests == 2
            && lifecycleAfter.framesBegun - lifecycleBefore.framesBegun == 1
            && lifecycleAfter.duplicateBegins - lifecycleBefore.duplicateBegins == 1
            && lifecycleAfter.presentRequests - lifecycleBefore.presentRequests == 2
            && lifecycleAfter.framesPresented - lifecycleBefore.framesPresented == 1
            && lifecycleAfter.rejectedRequests - lifecycleBefore.rejectedRequests == 1;
        return result.bindingInstalled && result.frameLifecycleInstalled
            && result.frameBegun && result.duplicateBeginIdempotent
            && result.framePresented && result.inactivePresentRejected
            && result.exactlyOneFlip && lifecyclePassed && result.geometryUploaded
            && result.textureUploaded && result.invalidPacketRejected
            && result.validPacketSubmitted && result.imagePassed
            && result.geometryUploads == 1 && result.textureUploads == 1
            && result.uiDrawsSubmitted == 1 && result.drawsRejected == 1;
    }

    bool RsxRenderDevice::runNativeShadowCascadeProbe(
        NativeShadowCascadeProbeResult& result)
    {
        result = {};
        if (!mInitialized || !mNativeWorld.initialized() || !initializeReadback())
            return false;

        constexpr std::array<Renderer::NativeWorldVertex, 4> Vertices = { {
            { { -0.9f, 0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 0.f },
                { 1.f, 1.f, 1.f, 0.f } },
            { { -0.9f, -0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 0.f, 1.f },
                { 1.f, 1.f, 1.f, 0.f } },
            { { 0.9f, -0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 1.f },
                { 1.f, 1.f, 1.f, 1.f } },
            { { 0.9f, 0.9f, 0.f, 1.f }, { 0.f, 0.f, 1.f }, { 1.f, 0.f },
                { 1.f, 1.f, 1.f, 1.f } },
        } };
        constexpr std::array<std::uint16_t, 6> Indices = { 0, 1, 2, 0, 2, 3 };
        constexpr std::array<std::uint32_t, 4> Pixels = {
            0x00ffffffU, 0x00ffffffU, 0xffffffffU, 0xffffffffU,
        };
        constexpr std::array<float, 16> Identity = {
            1.f, 0.f, 0.f, 0.f,
            0.f, 1.f, 0.f, 0.f,
            0.f, 0.f, 1.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };
        constexpr std::array<float, 3> CascadeNdcDepth = { -0.6f, 0.f, 0.6f };

        Renderer::GeometryLoweringPlan geometryPlan;
        geometryPlan.identity = 0x130a0001U;
        geometryPlan.primitiveIdentity = 0x130a0002U;
        geometryPlan.vertexCount = Vertices.size();
        geometryPlan.indexCount = Indices.size();
        geometryPlan.vertexBytes = sizeof(Vertices);
        geometryPlan.indexBytes = sizeof(Indices);
        geometryPlan.indices = Indices.data();
        geometryPlan.indexed = true;
        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        if (!mNativeWorld.uploadGeometry(geometryPlan, Vertices, Indices, geometry))
            return false;

        Renderer::TextureLoweringPlan texturePlan;
        texturePlan.imageIdentity = 0x130a0003U;
        texturePlan.textureIdentity = 0x130a0004U;
        texturePlan.width = 4;
        texturePlan.height = 1;
        texturePlan.pitch = 4 * sizeof(std::uint32_t);
        texturePlan.sourceMipLevels = 1;
        texturePlan.nativeMipLevels = 1;
        texturePlan.sourceBaseBytes = sizeof(Pixels);
        texturePlan.nativeBytes = sizeof(Pixels);
        Renderer::NativeResourceHandle texture = Renderer::InvalidNativeResource;
        if (!mNativeWorld.uploadTexture(texturePlan, Pixels, texture))
        {
            mNativeWorld.releaseGeometry(geometry);
            return false;
        }

        const RsxNativeWorldStats before = mNativeWorld.stats();
        const NativeFrameLifecycleStats lifecycleBefore = frameLifecycleStats();
        if (!beginFrame())
        {
            mNativeWorld.releaseGeometry(geometry);
            mNativeWorld.releaseTexture(texture);
            return false;
        }

        Renderer::NativeDrawPacket packet;
        packet.program = ShaderPack::ProgramId::ShadowAlpha;
        packet.geometry = geometry;
        packet.texture = texture;
        packet.first = 0;
        packet.count = Indices.size();
        packet.indexed = true;
        packet.depthTest = true;
        packet.depthWrite = true;
        packet.depthCompare = Renderer::DepthCompare::Less;
        packet.cullMode = Renderer::CullMode::None;
        packet.frontWinding = Renderer::FrontWinding::CounterClockwise;
        packet.depthNear = 0.f;
        packet.depthFar = 1.f;
        packet.wrapS = Renderer::NativeWrapMode::ClampToEdge;
        packet.wrapT = Renderer::NativeWrapMode::ClampToEdge;
        packet.minFilter = Renderer::NativeFilterMode::Nearest;
        packet.magFilter = Renderer::NativeFilterMode::Nearest;
        packet.alphaRef = 0.5f;
        packet.alphaTest = true;
        packet.material.diffuse = { 1.f, 1.f, 1.f, 1.f };
        packet.modelView = Identity;
        packet.textureMatrix = Identity;

        std::array<Renderer::NativeFrameTextureRequest, 3> requests {};
        bool submitted = true;
        for (std::size_t index = 0; index < mShadowTargets.size(); ++index)
        {
            const RenderTarget& target = mShadowTargets[index];
            result.mapOffsets[index] = target.colorOffset;
            requests[index] = {
                Renderer::NativeFrameTextureRole::ShadowCascade,
                0x130a1000U + index,
                static_cast<std::uint32_t>(29U + index),
                static_cast<std::uint8_t>(index),
            };
            if (!beginShadowCascade({ requests[index],
                    static_cast<std::uint16_t>(target.width),
                    static_cast<std::uint16_t>(target.height) }))
            {
                submitted = false;
                break;
            }
            packet.projection = Identity;
            packet.projection[10] = 0.f;
            packet.projection[11] = CascadeNdcDepth[index];
            const bool passSubmitted = mNativeWorld.submit(packet);
            const bool passEnded = endShadowCascade(passSubmitted);
            submitted = passSubmitted && passEnded && submitted;
            if (!submitted)
                break;
        }
        result.shadowShaderSubmitted = submitted;
        if (!submitted)
        {
            if (mGameShadowCascadeActive)
                endShadowCascade(false);
            mNativeWorld.releaseGeometry(geometry);
            mNativeWorld.releaseTexture(texture);
            if (mGameFrameActive)
            {
                mNativeWorld.endWorldFrame();
                mGameFrameActive = false;
            }
            return false;
        }

        std::array<Renderer::NativeResourceHandle, 3> shadowTextures {};
        bool resolved = true;
        for (std::size_t index = 0; index < mShadowTargets.size(); ++index)
        {
            resolved = ensureShadowCascade(requests[index]) && resolved;
            shadowTextures[index] = mNativeWorld.resolveFrameTexture(requests[index]);
        }
        result.frameTexturesResolved = resolved
            && std::all_of(shadowTextures.begin(), shadowTextures.end(), [](auto handle)
                { return handle != Renderer::InvalidNativeResource; })
            && shadowTextures[0] != shadowTextures[1]
            && shadowTextures[0] != shadowTextures[2]
            && shadowTextures[1] != shadowTextures[2];

        waitForIdle();
        constexpr std::uint64_t FnvOffset = 1469598103934665603ULL;
        constexpr std::uint64_t FnvPrime = 1099511628211ULL;
        for (std::size_t index = 0; index < mShadowTargets.size(); ++index)
        {
            const RenderTarget& target = mShadowTargets[index];
            transferSurfaceToReadback(
                target.colorOffset, target.colorPitch, target.width, target.height);
            waitForIdle();
            flushReadbackCache();
            result.transparentSamples[index]
                = readRawPixel(target.width / 4, target.height / 2);
            result.opaqueSamples[index]
                = readRawPixel((target.width * 3) / 4, target.height / 2);
            const std::size_t stride = mReadbackPitch / sizeof(std::uint32_t);
            std::uint64_t hash = FnvOffset;
            for (std::uint32_t y = 0; y < target.height; ++y)
            {
                for (std::uint32_t x = 0; x < target.width; ++x)
                {
                    hash ^= mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                    hash *= FnvPrime;
                }
            }
            result.mapHashes[index] = hash;
        }

        result.width = mShadowTargets[0].width;
        result.height = mShadowTargets[0].height;
        result.targetsDistinct = result.mapOffsets[0] != result.mapOffsets[1]
            && result.mapOffsets[0] != result.mapOffsets[2]
            && result.mapOffsets[1] != result.mapOffsets[2];
        result.alphaCutoutPassed = std::all_of(result.transparentSamples.begin(),
                result.transparentSamples.end(), [](std::uint32_t value)
                { return value == 0xffffffffU; })
            && std::all_of(result.opaqueSamples.begin(), result.opaqueSamples.end(),
                [](std::uint32_t value) { return value != 0xffffffffU; });
        result.cascadeDepthsDistinct = result.opaqueSamples[0] != result.opaqueSamples[1]
            && result.opaqueSamples[0] != result.opaqueSamples[2]
            && result.opaqueSamples[1] != result.opaqueSamples[2]
            && result.mapHashes[0] != result.mapHashes[1]
            && result.mapHashes[0] != result.mapHashes[2]
            && result.mapHashes[1] != result.mapHashes[2];

        mNativeWorld.releaseGeometry(geometry);
        mNativeWorld.releaseTexture(texture);
        if (!presentFrame())
            return false;
        if (!beginFrame())
            return false;
        result.neutralFallbackPassed = true;
        for (std::size_t index = 0; index < mShadowTargets.size(); ++index)
        {
            const Renderer::NativeFrameTextureRequest neutralRequest {
                Renderer::NativeFrameTextureRole::ShadowCascade,
                0x130a2000U + index,
                static_cast<std::uint32_t>(29U + index),
                static_cast<std::uint8_t>(index),
            };
            result.neutralFallbackPassed
                = ensureShadowCascade(neutralRequest) && result.neutralFallbackPassed;
        }
        waitForIdle();
        for (const RenderTarget& target : mShadowTargets)
        {
            transferSurfaceToReadback(
                target.colorOffset, target.colorPitch, target.width, target.height);
            waitForIdle();
            flushReadbackCache();
            result.neutralFallbackPassed
                = readRawPixel(target.width / 2, target.height / 2) == 0xffffffffU
                && result.neutralFallbackPassed;
        }
        if (!presentFrame())
            return false;
        waitForIdle();
        const RsxNativeWorldStats after = mNativeWorld.stats();
        const NativeFrameLifecycleStats lifecycleAfter = frameLifecycleStats();
        result.cascadePasses = after.shadowCascadePasses - before.shadowCascadePasses;
        result.casterDraws = after.shadowDrawsSubmitted - before.shadowDrawsSubmitted;
        result.drawsRejected = after.drawsRejected - before.drawsRejected;
        result.frameTextureRegistrations
            = after.frameTextureRegistrations - before.frameTextureRegistrations;
        result.frameGraphHandoffPassed
            = lifecycleAfter.shadowBeginRequests - lifecycleBefore.shadowBeginRequests == 3
            && lifecycleAfter.shadowPassesBegun - lifecycleBefore.shadowPassesBegun == 3
            && lifecycleAfter.shadowEndRequests - lifecycleBefore.shadowEndRequests == 3
            && lifecycleAfter.shadowPassesPublished
                - lifecycleBefore.shadowPassesPublished == 3
            && lifecycleAfter.shadowEnsureRequests
                - lifecycleBefore.shadowEnsureRequests == 6
            && lifecycleAfter.neutralCascadesPublished
                - lifecycleBefore.neutralCascadesPublished == 3
            && lifecycleAfter.shadowRequestsRejected
                == lifecycleBefore.shadowRequestsRejected;
        return result.targetsDistinct && result.frameTexturesResolved
            && result.frameGraphHandoffPassed && result.shadowShaderSubmitted
            && result.neutralFallbackPassed && result.alphaCutoutPassed
            && result.cascadeDepthsDistinct && result.cascadePasses == 3
            && result.casterDraws == 3 && result.drawsRejected == 0
            && result.frameTextureRegistrations == 6;
    }

#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
    bool RsxRenderDevice::runLiveWorldCaptureProbe(LiveWorldCaptureProbeResult& result)
    {
        result = {};
        if (!mInitialized || !mNativeWorld.initialized() || !initializeReadback())
            return false;
        const auto fixtureSize = static_cast<std::size_t>(
            openmw_ps3_live_world_fixture_end - openmw_ps3_live_world_fixture);
        const std::span<const std::uint8_t> fixture(
            openmw_ps3_live_world_fixture, fixtureSize);
        Renderer::NativeWorldCaptureInfo info;
        Renderer::NativeWorldReplayStatus captureStatus
            = Renderer::NativeWorldReplayStatus::InputTooSmall;
        if (!Renderer::readNativeWorldCaptureInfo(fixture, info, captureStatus))
            return false;
        result.fixtureBytes = fixtureSize;
        result.geometry = info.geometryCount;
        result.textures = info.textureCount;
        result.packets = info.packetCount;
        result.triangles = info.triangleCount;
        result.fixtureValid = info.geometryCount != 0 && info.textureCount != 0
            && info.packetCount != 0 && info.triangleCount != 0
            && info.fileBytes == fixtureSize;
        if (!result.fixtureValid)
            return false;
        const Renderer::NativeWorldFrameState& probeFrame = info.frameState;

#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
        const auto shadowFixtureSize = static_cast<std::size_t>(
            openmw_ps3_live_shadow_fixture_end - openmw_ps3_live_shadow_fixture);
        const std::span<const std::uint8_t> shadowFixture(
            openmw_ps3_live_shadow_fixture, shadowFixtureSize);
        Renderer::NativeWorldCaptureInfo shadowInfo;
        Renderer::NativeWorldReplayStatus shadowCaptureStatus
            = Renderer::NativeWorldReplayStatus::InputTooSmall;
        if (!Renderer::readNativeWorldCaptureInfo(
                shadowFixture, shadowInfo, shadowCaptureStatus))
            return false;
        result.shadowFixtureBytes = shadowFixtureSize;
        result.shadowGeometry = shadowInfo.geometryCount;
        result.shadowTextures = shadowInfo.textureCount;
        result.shadowPacketsPerPass = shadowInfo.packetCount;
        result.shadowTrianglesPerPass = shadowInfo.triangleCount;
        result.shadowFixtureValid = shadowInfo.geometryCount != 0
            && shadowInfo.textureCount != 0 && shadowInfo.packetCount != 0
            && shadowInfo.triangleCount != 0 && shadowInfo.fileBytes == shadowFixtureSize;
        if (!result.shadowFixtureValid)
            return false;
#endif

        waitForFlip();
        for (const RenderTarget& target : mShadowTargets)
        {
            setSurface(target);
            setDrawState(target.width, target.height);
            // Color-encoded shadow depth uses white as the neutral far plane.
            // A live producer fills the two maps OpenMW actually traversed;
            // any unused finite slot remains neutral.
            rsxSetClearColor(mContext, 0xffffffffU);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
        }
        waitForIdle();

        const RsxNativeWorldStats before = mNativeWorld.stats();
#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
        if (!mNativeWorld.beginWorldFrame(
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight),
                probeFrame, true))
            return false;
        SharedCaptureReplayBackend sharedShadowBackend(mNativeWorld);
        result.shadowReplayPassed = true;
        constexpr std::uint64_t ShadowFnvOffset = 1469598103934665603ULL;
        constexpr std::uint64_t ShadowFnvPrime = 1099511628211ULL;
        for (std::size_t index = 0; index < 2; ++index)
        {
            sharedShadowBackend.beginPass(index != 0);
            const RenderTarget& target = mShadowTargets[index];
            setSurface(target);
            setDrawState(target.width, target.height);
            // Color-encoded depth is reduced with MIN blending, so every
            // cascade must begin at the neutral far plane in every channel.
            const std::uint32_t passClear = 0xffffffffU;
            rsxSetClearColor(mContext, passClear);
            rsxSetClearDepthStencil(mContext, 0xffffffffU);
            rsxClearSurface(mContext,
                GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A
                    | GCM_CLEAR_S | GCM_CLEAR_Z);
            waitForIdle();
            if (!mNativeWorld.beginShadowCascade(
                    static_cast<std::uint8_t>(index),
                    static_cast<std::uint16_t>(target.width),
                    static_cast<std::uint16_t>(target.height)))
            {
                result.shadowReplayPassed = false;
                break;
            }
            Renderer::NativeShadowReplayDelta delta;
            if (index == 1)
            {
                delta.enabled = true;
                delta.projection10 = OPENMW_PS3_LIVE_SHADOW_SECOND_PROJECTION_10;
                delta.modelView11Add = OPENMW_PS3_LIVE_SHADOW_SECOND_MODEL_VIEW_11_ADD;
            }
            Renderer::NativeWorldReplayStats shadowReplayStats;
            const bool replayed = Renderer::replayNativeWorldCapture(
                shadowFixture, sharedShadowBackend, {}, shadowReplayStats, delta);
            result.shadowReplayBytes += shadowReplayStats.bytesConsumed;
            result.shadowReplayPassed
                = replayed && sharedShadowBackend.finishPass() && result.shadowReplayPassed;
            mNativeWorld.endShadowCascade();
            // Keep the shared caster resources resident, but retire the full
            // command stream before changing a large live pass to another
            // color target. This is required by RPCS3's Vulkan path and is a
            // conservative ordering point for physical RSX as well.
            waitForIdle();
            transferSurfaceToReadback(
                target.colorOffset, target.colorPitch, target.width, target.height);
            waitForIdle();
            flushReadbackCache();
            const std::size_t passStride = mReadbackPitch / sizeof(std::uint32_t);
            std::uint64_t passHash = ShadowFnvOffset;
            for (std::uint32_t y = 0; y < target.height; ++y)
            {
                for (std::uint32_t x = 0; x < target.width; ++x)
                {
                    const std::uint32_t pixel
                        = mReadbackBuffer[static_cast<std::size_t>(y) * passStride + x];
                    if (pixel != passClear)
                        ++result.shadowPassChangedPixels[index];
                    passHash ^= pixel;
                    passHash *= ShadowFnvPrime;
                }
            }
            result.shadowPassHashes[index] = passHash;
            if (!result.shadowReplayPassed)
                break;
        }
        sharedShadowBackend.releaseResources();
        if (!result.shadowReplayPassed)
        {
            mNativeWorld.endShadowCascade();
            mNativeWorld.endWorldFrame();
            return false;
        }
        for (std::size_t index = 0; index < mShadowTargets.size(); ++index)
        {
            const RenderTarget& target = mShadowTargets[index];
            transferSurfaceToReadback(
                target.colorOffset, target.colorPitch, target.width, target.height);
            waitForIdle();
            flushReadbackCache();
            const std::size_t shadowStride = mReadbackPitch / sizeof(std::uint32_t);
            std::uint64_t hash = ShadowFnvOffset;
            for (std::uint32_t y = 0; y < target.height; ++y)
            {
                for (std::uint32_t x = 0; x < target.width; ++x)
                {
                    const std::uint32_t pixel
                        = mReadbackBuffer[static_cast<std::size_t>(y) * shadowStride + x];
                    if (pixel != 0xffffffffU)
                        ++result.shadowNonWhitePixels[index];
                    hash ^= pixel;
                    hash *= ShadowFnvPrime;
                }
            }
            result.shadowMapHashes[index] = hash;
        }
        result.shadowMapsPopulated = result.shadowPassChangedPixels[0] != 0
            && result.shadowPassChangedPixels[1] != 0
            && result.shadowNonWhitePixels[0] != 0
            && result.shadowNonWhitePixels[1] != 0
            && result.shadowNonWhitePixels[2] == 0;
        result.shadowMapsDistinct
            = result.shadowMapHashes[0] != result.shadowMapHashes[1];
        if (!result.shadowMapsPopulated)
        {
            mNativeWorld.endWorldFrame();
            return false;
        }
#endif

        std::array<Renderer::NativeResourceHandle, 3> shadowTextures {};
        bool registered = true;
        for (std::size_t index = 0; index < shadowTextures.size(); ++index)
        {
            const Renderer::NativeFrameTextureRequest request {
                Renderer::NativeFrameTextureRole::ShadowCascade,
                0x13090000U + index,
                static_cast<std::uint32_t>(29U + index),
                static_cast<std::uint8_t>(index),
            };
            registered = mNativeWorld.registerFrameTexture(request, {
                mShadowTargets[index].colorOffset,
                mShadowTargets[index].colorPitch,
                static_cast<std::uint16_t>(mShadowTargets[index].width),
                static_cast<std::uint16_t>(mShadowTargets[index].height),
                false,
            }) && registered;
            shadowTextures[index] = mNativeWorld.resolveFrameTexture(request);
        }
        result.frameTexturesResolved = registered
            && std::all_of(shadowTextures.begin(), shadowTextures.end(), [](auto handle)
                { return handle != Renderer::InvalidNativeResource; });
        if (!result.frameTexturesResolved)
        {
#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
            mNativeWorld.endWorldFrame();
#endif
            return false;
        }

        const auto colorByte = [](float value)
        {
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.f, 1.f) * 255.f + 0.5f);
        };
        const std::uint32_t sceneClearColor = (colorByte(info.frameState.fogColor[3]) << 24)
            | (colorByte(info.frameState.fogColor[0]) << 16)
            | (colorByte(info.frameState.fogColor[1]) << 8)
            | colorByte(info.frameState.fogColor[2]);
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetClearColor(mContext, sceneClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
#ifndef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
        // Legacy consumer-only fixtures borrow neutral shadow surfaces.
        if (!mNativeWorld.beginWorldFrame(
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight),
                probeFrame, false))
            return false;
#endif

        Renderer::NativeWorldReplayStats replayStats;
        result.replayPassed = Renderer::replayNativeWorldCapture(
            fixture, mNativeWorld, shadowTextures, replayStats);
        result.replayBytes = replayStats.bytesConsumed;
        if (!result.replayPassed)
        {
            mNativeWorld.endWorldFrame();
            return false;
        }

        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();
        result.width = mWidth;
        result.height = mHeight;
        result.clearPixel = readRawPixel(0, 0);
        result.centerPixel = readRawPixel(mWidth / 2, mHeight / 2);
        result.sampleHash = sampleGridHash();
        constexpr std::uint32_t SamplesX = 64;
        constexpr std::uint32_t SamplesY = 36;
        const std::size_t stride = mReadbackPitch / sizeof(std::uint32_t);
        std::uint64_t imageHash = 1469598103934665603ULL;
        for (std::uint32_t yIndex = 0; yIndex < SamplesY; ++yIndex)
        {
            const std::uint32_t y
                = std::min(mHeight - 1, (yIndex * mHeight + mHeight / 2) / SamplesY);
            for (std::uint32_t xIndex = 0; xIndex < SamplesX; ++xIndex)
            {
                const std::uint32_t x
                    = std::min(mWidth - 1, (xIndex * mWidth + mWidth / 2) / SamplesX);
                const std::uint32_t pixel
                    = mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                ++result.sampledPixels;
                if (pixel != sceneClearColor && (pixel & 0x00ffffffU) != 0)
                    ++result.nonClearSamples;
            }
        }
        for (std::uint32_t y = 0; y < mHeight; ++y)
        {
            for (std::uint32_t x = 0; x < mWidth; ++x)
            {
                imageHash ^= mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                imageHash *= 1099511628211ULL;
            }
        }
        result.imageHash = imageHash;
        result.imagePassed = result.nonClearSamples > 40;

        constexpr const char* DumpPath = "/dev_hdd0/tmp/openmw_ps3_wp130i.ppm";
        if (std::FILE* dump = std::fopen(DumpPath, "wb"); dump != nullptr)
        {
            const int headerBytes = std::fprintf(dump, "P6\n%u %u\n255\n", mWidth, mHeight);
            bool writePassed = headerBytes > 0;
            for (std::uint32_t y = 0; writePassed && y < mHeight; ++y)
            {
                for (std::uint32_t x = 0; x < mWidth; ++x)
                {
                    const std::uint32_t pixel
                        = mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                    const unsigned char rgb[3] = { red(pixel), green(pixel), blue(pixel) };
                    if (std::fwrite(rgb, sizeof(rgb), 1, dump) != 1)
                    {
                        writePassed = false;
                        break;
                    }
                }
            }
            result.imageDumped = std::fclose(dump) == 0 && writePassed;
            if (result.imageDumped)
            {
                result.dumpBytes = static_cast<std::uint64_t>(headerBytes)
                    + static_cast<std::uint64_t>(mWidth) * mHeight * 3;
            }
        }

        mNativeWorld.endWorldFrame();
        waitForIdle();
        if (!mNativeWorld.beginWorldFrame(
                static_cast<std::uint16_t>(mWidth), static_cast<std::uint16_t>(mHeight),
                probeFrame, false))
            return false;
        mNativeWorld.endWorldFrame();
        const RsxNativeWorldStats after = mNativeWorld.stats();
        result.geometryUploads = after.geometryUploads - before.geometryUploads;
        result.textureUploads = after.textureUploads - before.textureUploads;
        result.drawsSubmitted = after.drawsSubmitted - before.drawsSubmitted;
        result.drawsRejected = after.drawsRejected - before.drawsRejected;
        result.submissionFlushes = after.submissionFlushes - before.submissionFlushes;
        result.submissionStalls = after.submissionStalls - before.submissionStalls;
        result.packetBoundaryRotations
            = after.packetBoundaryRotations - before.packetBoundaryRotations;
        result.frameTextureRegistrations
            = after.frameTextureRegistrations - before.frameTextureRegistrations;
        result.shadowCascadePasses = after.shadowCascadePasses - before.shadowCascadePasses;
        result.shadowCasterDraws = after.shadowDrawsSubmitted - before.shadowDrawsSubmitted;
        result.worldDrawsSubmitted = after.worldDrawsSubmitted - before.worldDrawsSubmitted;
        result.resourceRetirements = after.resourceRetirements - before.resourceRetirements;
        result.retirementReclaims = after.retirementReclaims - before.retirementReclaims;
        result.retirementStalls = after.retirementStalls - before.retirementStalls;
        result.residentGeometryAfter = after.residentGeometryBytes;
        result.residentTextureAfter = after.residentTextureBytes;
        result.allocatedGeometryAfter = after.allocatedGeometryBytes;
        result.allocatedTextureAfter = after.allocatedTextureBytes;

        if (!present())
            return false;
        waitForFlip();
        std::uint32_t expectedGeometryUploads = result.geometry;
        std::uint32_t expectedTextureUploads = result.textures;
        std::uint32_t expectedDraws = result.packets;
        bool producerPassed = true;
#ifdef OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE
        expectedGeometryUploads += result.shadowGeometry;
        expectedTextureUploads += result.shadowTextures;
        expectedDraws += 2 * result.shadowPacketsPerPass;
        producerPassed = result.shadowFixtureValid && result.shadowReplayPassed
            && result.shadowMapsPopulated && result.shadowCascadePasses == 2
            && result.shadowCasterDraws == 2 * result.shadowPacketsPerPass
            && result.shadowReplayBytes == 2 * result.shadowFixtureBytes;
#endif
        return result.replayPassed && result.imagePassed && result.imageDumped
            && producerPassed
            && result.replayBytes == result.fixtureBytes
            && result.geometryUploads == expectedGeometryUploads
            && result.textureUploads == expectedTextureUploads
            && result.drawsSubmitted == expectedDraws && result.drawsRejected == 0
            && result.worldDrawsSubmitted == result.packets
            && result.submissionFlushes
                >= expectedDraws / RsxNativeWorldBackend::SubmissionFlushDraws
            && result.frameTextureRegistrations == 3
            && result.resourceRetirements == expectedGeometryUploads + expectedTextureUploads
            && result.retirementReclaims == result.resourceRetirements
            && result.retirementStalls == 0
            && result.residentGeometryAfter == 0 && result.residentTextureAfter == 0
            && result.allocatedGeometryAfter == 0 && result.allocatedTextureAfter == 0;
    }
#endif

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
    bool RsxRenderDevice::runNifSceneProbe(NifSceneProbeResult& result)
    {
        using namespace Content;
        using namespace Content::Generated;
        if (!mInitialized || mWorldVertexProgram == nullptr || mWorldFragmentProgram == nullptr
            || !initializeReadback())
            return false;

        constexpr std::uint32_t Iterations = 4096;
        std::array<Renderer::DirectRecord, Shapes.size()> records {};
        NifSceneExtractionStats extractionStats;
        const std::uint64_t extractionBegin = static_cast<std::uint64_t>(sysGetSystemTime());
        for (std::uint32_t iteration = 0; iteration < Iterations; ++iteration)
        {
            if (!extractNifSceneDirectRecords(
                    Shapes.data(), Shapes.size(), records.data(), records.size(), extractionStats))
                return false;
        }
        const std::uint64_t extractionEnd = static_cast<std::uint64_t>(sysGetSystemTime());

        Renderer::DirectRecordAdapter adapter;
        Renderer::CommandSink sink;
        Renderer::ReplayStats replayStats;
        const std::uint64_t replayBegin = static_cast<std::uint64_t>(sysGetSystemTime());
        for (std::uint32_t iteration = 0; iteration < Iterations; ++iteration)
        {
            if (!adapter.replay(records.data(), records.size(), sink, replayStats))
                return false;
        }
        const std::uint64_t replayEnd = static_cast<std::uint64_t>(sysGetSystemTime());
        if (extractionStats.recordHash != replayStats.commandHash
            || replayStats.draws != Shapes.size())
            return false;

        const Vec3 target { Scene.target[0], Scene.target[1], Scene.target[2] };
        const Vec3 eye { Scene.eye[0], Scene.eye[1], Scene.eye[2] };
        const Matrix4 modelView = lookAt(eye, target);
        constexpr float Pi = 3.14159265358979323846F;
        const Matrix4 projection = perspective(
            Scene.fieldOfViewDegrees * Pi / 180.0F,
            static_cast<float>(mWidth) / static_cast<float>(mHeight),
            Scene.nearPlane, Scene.farPlane);
        // rsxSetVertexProgramParameter consumes row-major scalar arrays. PSL1GHT's
        // Vectormath samples transpose their column-major Matrix4 storage first;
        // this local helper is row-major already.
        const Matrix4 modelViewGpu = modelView;
        const Matrix4 modelViewProjectionGpu = multiply(projection, modelView);
        const Matrix4 identityGpu = identityMatrix();
        const Matrix4 shadowGpu = disabledShadowMatrix();

        waitForFlip();
        setSurface(mRenderIndex);
        setDrawState();
        rsxSetDepthTestEnable(mContext, GCM_TRUE);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetDepthFunc(mContext, GCM_LEQUAL);
        rsxSetCullFaceEnable(mContext, GCM_FALSE);
        const auto colorByte = [](float value)
        {
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, 1.0F) * 255.0F + 0.5F);
        };
        const std::uint32_t sceneClearColor = (colorByte(Scene.fogColor[3]) << 24)
            | (colorByte(Scene.fogColor[0]) << 16) | (colorByte(Scene.fogColor[1]) << 8)
            | colorByte(Scene.fogColor[2]);
        rsxSetClearColor(mContext, sceneClearColor);
        rsxSetClearDepthStencil(mContext, 0xffffffffU);
        rsxClearSurface(mContext,
            GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);

        rsxLoadVertexProgram(mContext, mWorldVertexProgram, mWorldVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mWorldFragmentProgram,
            mWorldFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
            mWorldModelViewProjection, modelViewProjectionGpu.values.data());
        rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
            mWorldModelView, modelViewGpu.values.data());
        rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
            mWorldTextureMatrix, identityGpu.values.data());
        for (auto* parameter : mWorldShadowMatrices)
        {
            rsxSetVertexProgramParameter(
                mContext, mWorldVertexProgram, parameter, shadowGpu.values.data());
        }

        constexpr float Zero[4] = { 0.0F, 0.0F, 0.0F, 0.0F };
        for (std::size_t index = 0; index < 8; ++index)
        {
            float position[4] = {};
            if (index < Lights.size())
            {
                const NifSceneLight& light = Lights[index];
                position[0] = modelView.values[0] * light.position[0]
                    + modelView.values[1] * light.position[1]
                    + modelView.values[2] * light.position[2]
                    + modelView.values[3] * light.position[3];
                position[1] = modelView.values[4] * light.position[0]
                    + modelView.values[5] * light.position[1]
                    + modelView.values[6] * light.position[2]
                    + modelView.values[7] * light.position[3];
                position[2] = modelView.values[8] * light.position[0]
                    + modelView.values[9] * light.position[1]
                    + modelView.values[10] * light.position[2]
                    + modelView.values[11] * light.position[3];
                position[3] = light.position[3];
            }
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldLightPosition[index], index < Lights.size() ? position : Zero);
            if (mWorldLightAmbient[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                    mWorldLightAmbient[index],
                    index < Lights.size() ? Lights[index].ambient : Zero);
            }
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldLightDiffuse[index], index < Lights.size() ? Lights[index].diffuse : Zero);
            if (mWorldLightSpecular[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                    mWorldLightSpecular[index],
                    index < Lights.size() ? Lights[index].specular : Zero);
            }
            if (mWorldLightAttenuation[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                    mWorldLightAttenuation[index],
                    index < Lights.size() ? Lights[index].attenuation : Zero);
            }
        }
        constexpr float One[4] = { 1.0F, 0.0F, 0.0F, 0.0F };
        const float pointLightCount[4] = {
            static_cast<float>(Lights.size()), 0.0F, 0.0F, 0.0F
        };
        rsxSetVertexProgramParameter(
            mContext, mWorldVertexProgram, mWorldPointLightCount, pointLightCount);
        rsxSetVertexProgramParameter(
            mContext, mWorldVertexProgram, mWorldGlobalAmbient, Scene.globalAmbient);
        rsxSetVertexProgramParameter(
            mContext, mWorldVertexProgram, mWorldEmissiveMult, One);
        rsxSetVertexProgramParameter(
            mContext, mWorldVertexProgram, mWorldSpecularStrength, Zero);

        const auto setFragment = [this](rsxProgramConst* parameter, const float* value)
        {
            rsxSetFragmentProgramParameter(mContext, mWorldFragmentProgram, parameter,
                value, mWorldFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        };
        constexpr float FogStart[4] = { 10000.0F, 0.0F, 0.0F, 0.0F };
        // WP130 exercises the certified lit-world path but not scene shadow
        // production. Fade shadow sampling out unconditionally; WP105 already
        // validates depth-write and depth-sample behavior independently.
        constexpr float ShadowDistance[4] = { 1.0F, 0.0F, 0.0F, 0.0F };
        constexpr float ShadowFade[4] = { 0.0F, 0.0F, 0.0F, 0.0F };
        constexpr float ShadowBias[4] = { 1.0F, 0.0F, 0.0F, 0.0F };
        setFragment(mWorldFogColor, Scene.fogColor);
        setFragment(mWorldFogStart, FogStart);
        setFragment(mWorldFogScale, Zero);
        setFragment(mWorldMaximumShadowDistance, ShadowDistance);
        setFragment(mWorldShadowFadeStart, ShadowFade);
        setFragment(mWorldShadowDepthBias, ShadowBias);
        setFragment(mWorldShadowCompareSign, One);
        setFragment(mWorldAmbientFloor, Scene.globalAmbient);

        const auto bindTexture = [this](rsxProgramAttrib* sampler, const NifSceneTexture& source,
                                     bool repeat)
        {
            gcmTexture texture {};
            texture.format = GCM_TEXTURE_FORMAT_A8R8G8B8 | GCM_TEXTURE_FORMAT_LIN;
            texture.mipmap = 1;
            texture.dimension = GCM_TEXTURE_DIMS_2D;
            texture.cubemap = GCM_FALSE;
            texture.remap =
                (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
            texture.width = static_cast<std::uint16_t>(source.width);
            texture.height = static_cast<std::uint16_t>(source.height);
            texture.depth = 1;
            texture.location = GCM_LOCATION_RSX;
            texture.pitch = source.pitch;
            texture.offset = mNifTextureOffset + source.pixelOffset * sizeof(std::uint32_t);
            const auto unit = static_cast<std::uint8_t>(sampler->index);
            rsxLoadTexture(mContext, unit, &texture);
            rsxTextureControl(mContext, unit, GCM_TRUE, 0, 0, GCM_TEXTURE_MAX_ANISO_1);
            rsxTextureFilter(mContext, unit, 0, GCM_TEXTURE_LINEAR, GCM_TEXTURE_LINEAR,
                GCM_TEXTURE_CONVOLUTION_QUINCUNX);
            const std::uint8_t wrap = repeat ? GCM_TEXTURE_REPEAT : GCM_TEXTURE_CLAMP_TO_EDGE;
            rsxTextureWrapMode(mContext, unit, wrap, wrap, wrap,
                GCM_TEXTURE_UNSIGNED_REMAP_NORMAL, GCM_TEXTURE_ZFUNC_LESS, 0);
        };
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        for (std::size_t index = 0; index < mWorldShadowSamplers.size(); ++index)
            bindTexture(mWorldShadowSamplers[index], Textures.front(), false);
        setFragment(mWorldAlphaRef, Zero);
        setFragment(mWorldAlphaTestEnabled, Zero);
        const std::uint32_t vertexOffset = mNifVertexOffset;
        rsxBindVertexArrayAttrib(mContext, mWorldPositionAttribute->index, 0,
            vertexOffset + offsetof(NifSceneVertex, position), sizeof(NifSceneVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mWorldNormalAttribute->index, 0,
            vertexOffset + offsetof(NifSceneVertex, normal), sizeof(NifSceneVertex), 3,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mWorldTexcoordAttribute->index, 0,
            vertexOffset + offsetof(NifSceneVertex, texcoord), sizeof(NifSceneVertex), 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mWorldColorAttribute->index, 0,
            vertexOffset + offsetof(NifSceneVertex, color), sizeof(NifSceneVertex), 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);

        std::uint32_t logicalIndexCount = 0;
        for (std::size_t index = 0; index < Shapes.size(); ++index)
        {
            const NifSceneShape& shape = Shapes[index];
            const Renderer::DirectRecord& record = records[index];
            if (record.meshKey != shape.meshKey || record.count != shape.indexCount
                || shape.textureIndex >= Textures.size() || shape.depthCompare != 1
                || shape.firstIndex != logicalIndexCount)
                return false;
            if (shape.alphaTest || shape.alphaThreshold != 0)
                return false;
            logicalIndexCount += shape.indexCount;
        }
        if (logicalIndexCount != Indices.size())
            return false;
        for (const NifSceneBatch& batch : Batches)
        {
            if (batch.vertexCount == 0 || batch.indexCount == 0
                || batch.textureIndex >= Textures.size()
                || batch.firstVertex + batch.vertexCount > Vertices.size()
                || batch.firstIndex + batch.indexCount > Indices.size())
                return false;
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldMaterialAmbient, batch.materialAmbient);
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldMaterialDiffuse, batch.materialDiffuse);
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldMaterialEmission, batch.materialEmission);
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldMaterialSpecular, batch.materialSpecular);
            const float shininess[4] = { batch.materialShininess, 0.0F, 0.0F, 0.0F };
            rsxSetVertexProgramParameter(mContext, mWorldVertexProgram,
                mWorldMaterialShininess, shininess);
            bindTexture(mWorldDiffuseSampler, Textures[batch.textureIndex], true);
            if (batch.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    mNifIndexOffset + batch.firstIndex * sizeof(std::uint16_t),
                    batch.indexCount, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    batch.firstVertex, batch.vertexCount);
            }
        }

        waitForIdle();
        transferFrameToReadback(mRenderIndex);
        waitForIdle();
        flushReadbackCache();

        result = {};
        result.width = mWidth;
        result.height = mHeight;
        result.sourceShapes = Summary.sourceShapes;
        result.renderedShapes = Summary.renderedShapes;
        result.excludedShapes = Summary.excludedShapes;
        result.vertices = Summary.vertexCount;
        result.indices = Summary.indexCount;
        result.triangles = extractionStats.triangles;
        result.textures = Summary.textureCount;
        result.draws = replayStats.draws;
        result.rsxBatches = Batches.size();
        result.extractionIterations = Iterations;
        result.replayIterations = Iterations;
        result.extractionMicroseconds = extractionEnd - extractionBegin;
        result.replayMicroseconds = replayEnd - replayBegin;
        result.recordHash = extractionStats.recordHash;
        result.replayHash = replayStats.commandHash;
        result.vertexBytes = Summary.vertexBytes;
        result.indexBytes = Summary.indexBytes;
        result.textureBytes = Summary.textureBytes;
        result.fixtureValid = Summary.sourceShapes
                == Summary.renderedShapes + Summary.excludedShapes
            && Summary.renderedShapes == Shapes.size()
            && Summary.vertexCount == Vertices.size()
            && Summary.indexCount == Indices.size()
            && Summary.textureCount == Textures.size()
            && Summary.batchCount == Batches.size()
            && Summary.objectInstances > 0;
        result.shaderLoaded = mWorldVertexMicrocode != nullptr
            && mWorldFragmentMicrocode != nullptr;
        result.recordsExtracted = extractionStats.passed
            && extractionStats.emittedRecords == Shapes.size();
        result.recordsReplayed = replayStats.passed && replayStats.draws == Shapes.size()
            && result.recordHash == result.replayHash;
        result.clearPixel = readRawPixel(0, 0);
        result.centerPixel = readRawPixel(mWidth / 2, mHeight / 2);
        result.sampleHash = sampleGridHash();
        std::uint64_t imageHash = Renderer::FnvOffset;
        const std::size_t stride = mReadbackPitch / sizeof(std::uint32_t);
        constexpr std::uint32_t SamplesX = 64;
        constexpr std::uint32_t SamplesY = 36;
        for (std::uint32_t yIndex = 0; yIndex < SamplesY; ++yIndex)
        {
            const std::uint32_t y
                = std::min(mHeight - 1, (yIndex * mHeight + mHeight / 2) / SamplesY);
            for (std::uint32_t xIndex = 0; xIndex < SamplesX; ++xIndex)
            {
                const std::uint32_t x
                    = std::min(mWidth - 1, (xIndex * mWidth + mWidth / 2) / SamplesX);
                const std::uint32_t pixel = mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                ++result.sampledPixels;
                if (pixel != result.clearPixel)
                    ++result.nonClearSamples;
            }
        }
        for (std::uint32_t y = 0; y < mHeight; ++y)
        {
            for (std::uint32_t x = 0; x < mWidth; ++x)
            {
                imageHash ^= mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                imageHash *= Renderer::FnvPrime;
            }
        }
        result.imageHash = imageHash;
        result.imagePassed = result.clearPixel == sceneClearColor
            && result.centerPixel != result.clearPixel && result.nonClearSamples > 40
            && result.nonClearSamples < result.sampledPixels;

        if (std::FILE* dump = std::fopen(NifSceneDumpPath, "wb"); dump != nullptr)
        {
            const int headerBytes = std::fprintf(dump, "P6\n%u %u\n255\n", mWidth, mHeight);
            bool writePassed = headerBytes > 0;
            for (std::uint32_t y = 0; writePassed && y < mHeight; ++y)
            {
                for (std::uint32_t x = 0; x < mWidth; ++x)
                {
                    const std::uint32_t pixel
                        = mReadbackBuffer[static_cast<std::size_t>(y) * stride + x];
                    const unsigned char rgb[3] = { red(pixel), green(pixel), blue(pixel) };
                    if (std::fwrite(rgb, sizeof(rgb), 1, dump) != 1)
                    {
                        writePassed = false;
                        break;
                    }
                }
            }
            result.imageDumped = std::fclose(dump) == 0 && writePassed;
            if (result.imageDumped)
            {
                result.dumpBytes = static_cast<std::uint64_t>(headerBytes)
                    + static_cast<std::uint64_t>(mWidth) * mHeight * 3;
            }
        }

        if (!present())
            return false;
        waitForFlip();
        return result.fixtureValid && result.shaderLoaded && result.recordsExtracted
            && result.recordsReplayed && result.imagePassed && result.imageDumped;
    }
#endif

    void RsxRenderDevice::shutdown()
    {
        SequentialStereo::stop();

        if (Renderer::nativeFrameLifecycleBinding().lifecycle == this)
            Renderer::installNativeFrameLifecycle(nullptr);
        if (mGameFrameActive && mNativeWorld.initialized())
        {
            static_cast<void>(endFirstPersonPasses());
            if (mGameShadowCascadeActive)
                endShadowCascade(false);
            mNativeWorld.endWorldFrame();
            mGameFrameActive = false;
        }
        if (mContext != nullptr)
        {
            waitForFlip();
            rsxFinish(mContext, mCompletionValue++);
        }
        if (mPresentationCadenceStats.planRequests != 0)
        {
            std::printf(
                "OPENMW_PS3_PRESENTATION_CADENCE_RESULT schema=1 "
                "target_fps=%u plans=%u waits=%u slept_us=%llu "
                "overruns=%u missed_slots=%llu clock_resets=%u rejected=%u\n",
                static_cast<unsigned int>(
                    mPresentationCadenceStats.targetPresentationsPerSecond),
                static_cast<unsigned int>(
                    mPresentationCadenceStats.planRequests),
                static_cast<unsigned int>(
                    mPresentationCadenceStats.waitRequests),
                static_cast<unsigned long long>(
                    mPresentationCadenceStats.sleptUsecs),
                static_cast<unsigned int>(
                    mPresentationCadenceStats.overrunEvents),
                static_cast<unsigned long long>(
                    mPresentationCadenceStats.missedSlots),
                static_cast<unsigned int>(
                    mPresentationCadenceStats.clockResets),
                static_cast<unsigned int>(
                    mPresentationCadenceStats.rejectedRequests));
        }
        static_cast<void>(restoreVideoMode());
        mUploadArena.shutdown();
        if (Renderer::nativeUiBackendBinding().backend == &mNativeWorld)
            Renderer::installNativeUiBackend(nullptr);
        if (Renderer::nativeWorldBackendBinding().backend == &mNativeWorld)
            Renderer::installNativeWorldBackend(nullptr);
        mNativeWorld.shutdown();
#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        if (mNifTexturePixels != nullptr)
            rsxFree(mNifTexturePixels);
        if (mNifIndices != nullptr)
            rsxFree(mNifIndices);
        if (mNifVertices != nullptr)
            rsxFree(mNifVertices);
        if (mWorldFragmentMicrocode != nullptr)
            rsxFree(mWorldFragmentMicrocode);
#endif
        if (mVertices != nullptr)
            rsxFree(mVertices);
        if (mPresentationFilterVertices != nullptr)
            rsxFree(mPresentationFilterVertices);
        if (mCompositionIndices != nullptr)
            rsxFree(mCompositionIndices);
        if (mCompositionVertices != nullptr)
            rsxFree(mCompositionVertices);
        if (mShadowVertices != nullptr)
            rsxFree(mShadowVertices);
        if (mStateVertices != nullptr)
            rsxFree(mStateVertices);
        if (mTexturePixels != nullptr)
            rsxFree(mTexturePixels);
        if (mTexturedIndices != nullptr)
            rsxFree(mTexturedIndices);
        if (mTexturedVertices != nullptr)
            rsxFree(mTexturedVertices);
        if (mTexturedFragmentMicrocode != nullptr)
            rsxFree(mTexturedFragmentMicrocode);
        if (mFragmentMicrocode != nullptr)
            rsxFree(mFragmentMicrocode);
        if (mDepthBuffer != nullptr)
            rsxFree(mDepthBuffer);
        freeFirstPersonDepthTargets();
        for (RenderTarget& target : mEyeTargets)
            freeRenderTarget(target);
        for (RenderTarget& target : mShadowTargets)
            freeRenderTarget(target);
        freeRenderTarget(mColorTarget);
        for (FrameBuffer& frameBuffer : mFrameBuffers)
        {
            if (frameBuffer.address != nullptr)
                rsxFree(frameBuffer.address);
            frameBuffer = {};
        }
        // Normally empty: adopted buffers either became mFrameBuffers or were
        // freed only after both display slots were replaced.
        for (RsxDisplayBufferHandle& buffer : mAdoptedDisplayBuffers)
        {
            if (buffer.address != nullptr)
                rsxFree(buffer.address);
            buffer = {};
        }
        static_cast<void>(releaseReadback());
        releaseContextHostMemory(mHostMemory);

        mContext = nullptr;
        mHostMemory = nullptr;
#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
        mNifTexturePixels = nullptr;
        mNifIndices = nullptr;
        mNifVertices = nullptr;
        mWorldFragmentMicrocode = nullptr;
        mWorldFragmentProgram = nullptr;
        mWorldVertexProgram = nullptr;
#endif
        mDepthBuffer = nullptr;
        mVertices = nullptr;
        mPresentationFilterVertices = nullptr;
        mPresentationFilterVertexOffset = 0;
        mPresentationFilterVertexCount = 0;
        mCompositionIndices = nullptr;
        mCompositionVertices = nullptr;
        mShadowVertices = nullptr;
        mStateVertices = nullptr;
        mTexturePixels = nullptr;
        mTexturedIndices = nullptr;
        mTexturedVertices = nullptr;
        mTexturedFragmentMicrocode = nullptr;
        mFragmentMicrocode = nullptr;
        mReadbackBuffer = nullptr;
        mReadbackOffset = 0;
        mReadbackPitch = 0;
        mReadbackBytes = 0;
        mReadbackMappedBytes = 0;
        mReadbackMapped = false;
        mReadbackSystemAllocated = false;
        mInitialized = false;
        mReusedPreGameDisplayBuffers = false;
        mFlipPending = false;
        mGameFrameActive = false;
        mGameShadowCascadeActive = false;
        mGameShadowReadyMask = 0;
        mActiveGameShadow = {};
        mGameShadowTextures = {};
        mNativeWorldPresentationReported = false;
        mNativeWorldReadbackRequested = false;
        mNativeWorldReadbackReported = false;
        mCanonicalNewGameReadbackRequested = false;
        mCanonicalNewGameWorldObserved = false;
        mCanonicalNewGameFirstWorldFrame = 0;
        mCanonicalNewGameReadbackCaptureAttempted = false;
        mCanonicalNewGameReadbackCaptured = false;
        mTes3mpRemoteActorAbRequested = false;
        mTes3mpRemoteActorPresentCaptureAttempted = false;
        mTes3mpRemoteActorPresentCaptured = false;
        mTes3mpRemoteActorAbsentCaptureAttempted = false;
        mTes3mpRemoteActorAbsentCaptured = false;
        mTes3mpSustainedActorRequested = false;
        mTes3mpSustainedActorPresentCaptured = false;
        mTes3mpSustainedActorCaptureFailed = false;
        mTes3mpSustainedActorCapturedEpochs = 0;
        mSinglePlayerWorldAbRequested = false;
        mSinglePlayerWorldPresentCaptureAttempted = false;
        mSinglePlayerWorldPresentCaptured = false;
        mSinglePlayerWorldAbsentCaptureAttempted = false;
        mSinglePlayerWorldAbsentCaptured = false;
        mFramePackedAvailability = 0;
        mFramePackedBaselineConfigureResult = -1;
        mFramePackedConfigureResult = -1;
        mOriginalVideoResolution = 0;
        mOriginalVideoAspect = 0;
        mOriginalVideoWidth = 0;
        mOriginalVideoHeight = 0;
        mRequestedVideoResolution = 0;
        mRequestedVideoAspect = 0;
        mConfiguredVideoResolution = 0;
        mDisplayBufferCapacityHeight = 0;
        mVideoTransitionPlan = {};
        mFramePackedRequested = false;
        mFramePackedBaseline720 = false;
        mFramePackedActive = false;
        mStereoRequested = false;
        mStereoActive = false;
        mStereoMode = Renderer::StereoPresentationMode::Mono;
        mVideoModeChanged = false;
        mPresentationFilterMode = Renderer::PresentationFilterMode::Off;
        mPresentationFilterStats = {};
        mPresentationCadenceState = {};
        mPresentationCadenceStats = {};
        mTargetPresentationsPerSecond = 60;
    }
}
