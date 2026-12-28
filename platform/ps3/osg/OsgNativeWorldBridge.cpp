#include "OsgNativeWorldBridge.hpp"
#include "../renderer/RenderWorkTiming.hpp"
#include "OsgFirstPersonCallback.hpp"
#include "OsgPrimitiveValidationCache.hpp"
#include "OsgLeafPhaseTiming.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <limits>
#include <memory>
#include <mutex>
#include <new>
#include <optional>

#if defined(__PSL1GHT__)
#include <sys/systime.h>
#include "OsgNearbyRenderCensus.hpp"
#endif

#include <osg/Node>
#include <osg/RenderInfo>
#include <osg/State>
#include <osg/StateSet>
#include <osgUtil/RenderBin>
#include <osgUtil/StateGraph>

#include "OsgFiniteShaderSink.hpp"
#include "OsgNativeResourceSink.hpp"
#include "OsgNativeShadowHandoff.hpp"
#include "OsgRenderLeafBridge.hpp"
#include "../renderer/NativeFrameLifecycle.hpp"
#include "../renderer/NativeWorldBackendBinding.hpp"

namespace OpenMWPS3::OSG
{
    namespace
    {
        constexpr const char* SinglePlayerWorldDiagnosticFogFragmentSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp929-single-player-world-diagnostic-fog-fragment.enabled";
        constexpr const char*
            SinglePlayerWorldDiagnosticAmbientFloorFragmentSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp930-single-player-world-diagnostic-ambient-floor-fragment.enabled";
        constexpr const char*
            SinglePlayerWorldDiagnosticHardcodedGreenFragmentSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp931-single-player-world-diagnostic-hardcoded-green-fragment.enabled";
        constexpr const char*
            SinglePlayerWorldDiagnosticCpuPatchedAmbientFloorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp932-single-player-world-diagnostic-cpu-patched-ambient-floor.enabled";

        bool singlePlayerWorldDiagnosticFogFragmentEnabled() noexcept
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticFogFragmentSentinelPath, "rb");
            if (file == nullptr)
                return false;
            return std::fclose(file) == 0;
        }

#if defined(__PSL1GHT__)
        constexpr unsigned int Wp1128TargetTreeTraceLimit = 512;

        void traceWp1128TargetTreeSubmission(const char* const stage,
            const ResolvedDraw& draw, const ShaderPack::ProgramId program,
            const bool prepared, const bool emitted, const bool submitted,
            const unsigned int reason)
        {
            if (!draw.wp1128TargetTree)
                return;
            static unsigned int event = 0;
            if (event >= Wp1128TargetTreeTraceLimit)
                return;
            std::printf(
                "OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION schema=1 "
                "event=%u stage=%s sequence=%llu mesh=%016llx traversal=%u "
                "primitive=%u program=%u prepared=%u emitted=%u submitted=%u "
                "reason=%u modelview_t=%.6f,%.6f,%.6f matrix_hash=%016llx\n",
                event++, stage,
                static_cast<unsigned long long>(draw.sequence),
                static_cast<unsigned long long>(draw.meshIdentity),
                draw.traversalOrder, draw.primitiveSet,
                static_cast<unsigned int>(program), prepared ? 1U : 0U,
                emitted ? 1U : 0U, submitted ? 1U : 0U, reason,
                static_cast<double>(draw.modelView[12]),
                static_cast<double>(draw.modelView[13]),
                static_cast<double>(draw.modelView[14]),
                static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)));
            std::fflush(stdout);
        }

        void traceWp1128TargetTreeRejection(const Rejection& rejection)
        {
            if (!rejection.wp1128TargetTree)
                return;
            static unsigned int event = 0;
            if (event >= Wp1128TargetTreeTraceLimit)
                return;
            std::printf(
                "OPENMW_PS3_WP1128_TARGET_TREE_REJECTION schema=1 "
                "event=%u reason=%u primitive=%u leaf=%p bin=%p\n",
                event++, static_cast<unsigned int>(rejection.reason),
                rejection.primitiveSet,
                static_cast<const void*>(rejection.leaf),
                static_cast<const void*>(rejection.bin));
            std::fflush(stdout);
        }

        constexpr const char* Wp997RenderBinInvocationsSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp997-render-bin-invocations.enabled";
        constexpr const char* Wp997RenderBinInvocationsTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp997_render_bin_invocations.txt";
        constexpr unsigned int Wp997RenderBinInvocationsLimit = 16384;

        bool wp997RenderBinInvocationsEnabled()
        {
            static const bool enabled = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp997RenderBinInvocationsSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP997_RENDER_BIN_INVOCATIONS schema=1 "
                    "enabled=1 limit=%u\n",
                    Wp997RenderBinInvocationsLimit);
                std::fflush(stdout);
                return true;
            }();
            return enabled;
        }

        void traceWp997RenderBinInvocation(osgUtil::RenderBin& bin,
            const osgUtil::RenderBin::DrawCallback* callback,
            const ExtractionStats& extraction)
        {
            if (!wp997RenderBinInvocationsEnabled())
                return;

            static unsigned int sequence = 0;
            static bool firstWrite = true;
            if (sequence >= Wp997RenderBinInvocationsLimit)
                return;

            unsigned int directStateGraphLeaves = 0;
            for (const osgUtil::StateGraph* graph : bin.getStateGraphList())
            {
                if (graph != nullptr)
                    directStateGraphLeaves += graph->_leaves.size();
            }

            unsigned int childNegative = 0;
            unsigned int childZero = 0;
            unsigned int childPositive = 0;
            unsigned int childCallbackSelf = 0;
            unsigned int childCallbackNull = 0;
            unsigned int childCallbackForeign = 0;
            unsigned int childSkyBin = 0;
            unsigned int childSkyState = 0;
            int childMinimum = 0;
            int childMaximum = 0;
            bool firstChild = true;
            for (const auto& child : bin.getRenderBinList())
            {
                const int number = child.first;
                if (firstChild)
                {
                    childMinimum = number;
                    childMaximum = number;
                    firstChild = false;
                }
                else
                {
                    childMinimum = std::min(childMinimum, number);
                    childMaximum = std::max(childMaximum, number);
                }
                if (number < 0)
                    ++childNegative;
                else if (number == 0)
                    ++childZero;
                else
                    ++childPositive;
                if (number == -1)
                    ++childSkyBin;

                const osgUtil::RenderBin* const childBin = child.second.get();
                if (childBin == nullptr || childBin->getDrawCallback() == nullptr)
                    ++childCallbackNull;
                else if (childBin->getDrawCallback() == callback)
                    ++childCallbackSelf;
                else
                    ++childCallbackForeign;
                if (childBin != nullptr && childBin->getStateSet() != nullptr
                    && childBin->getStateSet()->getName()
                        == SkyEnvironmentStateSetName)
                {
                    ++childSkyState;
                }
            }

            const osg::StateSet* const binState = bin.getStateSet();
            std::FILE* const stream = std::fopen(Wp997RenderBinInvocationsTracePath,
                firstWrite ? "wb" : "ab");
            if (stream == nullptr)
                return;
            ++sequence;
            std::fprintf(stream,
                "OPENMW_PS3_WP997_RENDER_BIN_INVOCATION schema=1 sequence=%u "
                "bin=%d callback_self=%u direct_leaves=%u state_graphs=%u "
                "state_graph_leaves=%u children=%u child_negative=%u "
                "child_zero=%u child_positive=%u child_min=%d child_max=%d "
                "child_callback_self=%u child_callback_null=%u "
                "child_callback_foreign=%u child_sky_bin=%u "
                "bin_sky_state=%u child_sky_state=%u extracted_bins=%u "
                "extracted_unsupported=%u extracted_leaves=%u "
                "extracted_rejected=%u extracted_draws=%u sky_leaves=%u "
                "sky_rejected=%u sky_draws=%u terrain_base_leaves=%u "
                "terrain_blend_leaves=%u passed=%u aborted=%u\n",
                sequence, bin.getBinNum(),
                bin.getDrawCallback() == callback ? 1U : 0U,
                static_cast<unsigned>(bin.getRenderLeafList().size()),
                static_cast<unsigned>(bin.getStateGraphList().size()),
                directStateGraphLeaves,
                static_cast<unsigned>(bin.getRenderBinList().size()),
                childNegative, childZero, childPositive,
                childMinimum, childMaximum, childCallbackSelf,
                childCallbackNull, childCallbackForeign, childSkyBin,
                binState != nullptr
                        && binState->getName() == SkyEnvironmentStateSetName
                    ? 1U
                    : 0U,
                childSkyState, extraction.binsVisited,
                extraction.unsupportedBins, extraction.leavesVisited,
                extraction.leavesRejected, extraction.drawsEmitted,
                extraction.skyLeavesVisited, extraction.skyLeavesRejected,
                extraction.skyDrawsEmitted,
                extraction.terrainBaseLeavesVisited,
                extraction.terrainBlendLeavesVisited,
                extraction.passed ? 1U : 0U,
                extraction.aborted ? 1U : 0U);
            static_cast<void>(std::fclose(stream));
            firstWrite = false;
        }

        constexpr const char* Wp998SkyRejectionsSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp998-sky-rejections.enabled";
        constexpr const char* Wp998SkyRejectionsTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp998_sky_rejections.txt";

        bool wp998SkyRejectionsEnabled()
        {
            static const bool enabled = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp998SkyRejectionsSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP998_SKY_REJECTIONS schema=1 enabled=1 "
                    "retained=8\n");
                std::fflush(stdout);
                return true;
            }();
            return enabled;
        }

        void traceWp998SkyRejections(const ExtractionStats& extraction)
        {
            static unsigned int invocation = 0;
            ++invocation;
            if (!wp998SkyRejectionsEnabled()
                || extraction.skyLeavesVisited == 0)
            {
                return;
            }

            static unsigned int sequence = 0;
            static bool firstWrite = true;
            std::FILE* const stream = std::fopen(Wp998SkyRejectionsTracePath,
                firstWrite ? "wb" : "ab");
            if (stream == nullptr)
                return;
            ++sequence;
            std::fprintf(stream,
                "OPENMW_PS3_WP998_SKY_REJECTION schema=1 sequence=%u "
                "invocation=%u leaves=%u rejected=%u draws=%u "
                "reason_count=%u reason0=%u reason1=%u reason2=%u "
                "reason3=%u reason4=%u reason5=%u reason6=%u reason7=%u "
                "last=%u passed=%u aborted=%u\n",
                sequence, invocation, extraction.skyLeavesVisited,
                extraction.skyLeavesRejected, extraction.skyDrawsEmitted,
                extraction.skyRejectReasonCount,
                static_cast<unsigned>(extraction.skyRejectReasons[0]),
                static_cast<unsigned>(extraction.skyRejectReasons[1]),
                static_cast<unsigned>(extraction.skyRejectReasons[2]),
                static_cast<unsigned>(extraction.skyRejectReasons[3]),
                static_cast<unsigned>(extraction.skyRejectReasons[4]),
                static_cast<unsigned>(extraction.skyRejectReasons[5]),
                static_cast<unsigned>(extraction.skyRejectReasons[6]),
                static_cast<unsigned>(extraction.skyRejectReasons[7]),
                static_cast<unsigned>(extraction.skyLastReject),
                extraction.passed ? 1U : 0U,
                extraction.aborted ? 1U : 0U);
            static_cast<void>(std::fclose(stream));
            firstWrite = false;
        }
#endif
    }

    bool applySinglePlayerWorldDiagnosticBounds(ResolvedDraw& draw) noexcept
    {
        if (draw.positions == nullptr || draw.positions->empty())
            return false;

        std::array<float, 3> minimum {
            std::numeric_limits<float>::infinity(),
            std::numeric_limits<float>::infinity(),
            std::numeric_limits<float>::infinity(),
        };
        std::array<float, 3> maximum {
            -std::numeric_limits<float>::infinity(),
            -std::numeric_limits<float>::infinity(),
            -std::numeric_limits<float>::infinity(),
        };
        for (const osg::Vec3& position : *draw.positions)
        {
            for (std::size_t axis = 0; axis < 3; ++axis)
            {
                const float value = position[axis];
                if (!std::isfinite(value))
                    return false;
                minimum[axis] = std::min(minimum[axis], value);
                maximum[axis] = std::max(maximum[axis], value);
            }
        }

        std::array<float, 3> extent {};
        std::array<float, 3> center {};
        for (std::size_t axis = 0; axis < 3; ++axis)
        {
            extent[axis] = maximum[axis] - minimum[axis];
            center[axis] = minimum[axis] + extent[axis] * 0.5f;
            if (!std::isfinite(extent[axis]) || !std::isfinite(center[axis]))
                return false;
        }
        std::array<std::size_t, 3> axes { 0, 1, 2 };
        std::stable_sort(axes.begin(), axes.end(), [&extent](
            const std::size_t left, const std::size_t right) {
            return extent[left] > extent[right];
        });
        constexpr float MinimumExtent = 0.000001f;
        if (extent[axes[1]] <= MinimumExtent)
            return false;

        const float scaleX = 0.64f / extent[axes[0]];
        const float scaleY = 0.64f / extent[axes[1]];
        const float scaleZ = 0.20f / std::max(extent[axes[2]], extent[axes[0]]);
        draw.modelView.fill(0.f);
        draw.modelView[axes[0]] = scaleX;
        draw.modelView[4 + axes[1]] = scaleY;
        draw.modelView[8 + axes[2]] = scaleZ;
        draw.modelView[3] = -center[axes[0]] * scaleX;
        draw.modelView[7] = -center[axes[1]] * scaleY;
        draw.modelView[11] = -center[axes[2]] * scaleZ;
        draw.modelView[15] = 1.f;
        if (!std::all_of(draw.modelView.begin(), draw.modelView.end(),
                [](const float value) { return std::isfinite(value); }))
            return false;

        draw.projection = {
            1.f, 0.f, 0.f, 0.f,
            0.f, 1.f, 0.f, 0.f,
            0.f, 0.f, 1.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };
        draw.viewport = {};
        draw.scissor = {};
        draw.depthNear = 0.f;
        draw.depthFar = 1.f;
        draw.frameState.globalAmbient = { 1.f, 0.f, 1.f, 1.f };
        draw.frameState.fogStart = 0.f;
        draw.frameState.fogScale = 0.f;
        if (singlePlayerWorldDiagnosticFogFragmentEnabled())
        {
            draw.frameState.fogColor = { 0.f, 1.f, 0.f, 1.f };
            draw.frameState.fogStart = -1.f;
            draw.frameState.fogScale = 1.f;
        }
        constexpr std::array<float, 16> UnshadowedMatrix {
            0.f, 0.f, 0.f, 2.f,
            0.f, 0.f, 0.f, 2.f,
            0.f, 0.f, 0.f, 2.f,
            0.f, 0.f, 0.f, 1.f,
        };
        for (ResolvedShadowBinding& binding : draw.shadowBindings)
            binding.matrix = UnshadowedMatrix;
        draw.singlePlayerWorldDiagnosticBoundsTransform = true;
        return true;
    }

    namespace
    {
        constexpr const char* NativeWorldActiveMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt";
        constexpr const char* Tes3mpRemoteActorRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp896_remote_actor_render.txt";
        constexpr const char* Tes3mpRemoteActorUpdatedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp897_remote_actor_update_render.txt";
        constexpr const char* Tes3mpRemoteActorAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp898-remote-actor-ab.enabled";
        constexpr const char* Tes3mpRemoteActorPreserveRasterSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp900-remote-actor-preserve-raster.enabled";
        constexpr const char* Tes3mpRemoteActorPreserveSourceTextureSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp901-remote-actor-preserve-source-texture.enabled";
        constexpr const char* Tes3mpRemoteActorPreserveMaterialSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp902-remote-actor-preserve-material.enabled";
        constexpr const char* Tes3mpRemoteActorSuppressRequestPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_suppress.request";
        constexpr const char* Tes3mpRemoteActorSuppressedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp898_remote_actor_suppressed_render.txt";
        constexpr const char* SinglePlayerWorldAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp903-single-player-world-ab.enabled";
        constexpr const char* SinglePlayerWorldReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_ready.txt";
        constexpr const char* SinglePlayerWorldSuppressRequestPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_suppress.request";
        constexpr const char* SinglePlayerWorldSuppressedRenderMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp903_single_player_world_suppressed.txt";
        constexpr const char* Wp983CameraToggleCompleteMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp983_camera_toggle_complete.txt";
        constexpr std::uint32_t SinglePlayerWorldStableFramesRequired = 8;
        constexpr const char* SinglePlayerWorldDiagnosticMaterialSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp904-single-player-world-diagnostic-material.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticMaterialMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp904_single_player_world_diagnostic_material.txt";
        constexpr const char* SinglePlayerWorldDiagnosticRasterSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp905-single-player-world-diagnostic-raster.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticBoundsSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp906-single-player-world-diagnostic-bounds.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticBoundsMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp906_single_player_world_diagnostic_bounds.txt";
        constexpr const char* SinglePlayerWorldDiagnosticTriangleSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp907-single-player-world-diagnostic-triangle.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticTriangleMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp907_single_player_world_diagnostic_triangle.txt";
        constexpr const char* SinglePlayerWorldDiagnosticUnlitSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp908-single-player-world-diagnostic-unlit.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticUnlitMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp908_single_player_world_diagnostic_unlit.txt";
        constexpr const char* SinglePlayerWorldDiagnosticWorldVertexSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp909-single-player-world-diagnostic-world-vertex.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticWorldVertexMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp909_single_player_world_diagnostic_world_vertex.txt";
        constexpr const char* SinglePlayerWorldDiagnosticLightingSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp910-single-player-world-diagnostic-lighting.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticLightingMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp910_single_player_world_diagnostic_lighting.txt";
        constexpr const char* SinglePlayerWorldDiagnosticColor0SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp911-single-player-world-diagnostic-color0.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticColor0MarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp911_single_player_world_diagnostic_color0.txt";
        constexpr const char* SinglePlayerWorldDiagnosticVertexColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp912-single-player-world-diagnostic-vertex-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticVertexColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp912_single_player_world_diagnostic_vertex_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticSignatureColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp913-single-player-world-diagnostic-signature-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticSignatureColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp913_single_player_world_diagnostic_signature_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticInputColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp914-single-player-world-diagnostic-input-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticInputColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp914_single_player_world_diagnostic_input_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticViewPositionColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp915-single-player-world-diagnostic-view-position-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticViewPositionColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp915_single_player_world_diagnostic_view_position_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticShadow0ColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp916-single-player-world-diagnostic-shadow0-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticShadow0ColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp916_single_player_world_diagnostic_shadow0_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticShadow1ColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp917-single-player-world-diagnostic-shadow1-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticShadow1ColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp917_single_player_world_diagnostic_shadow1_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticShadow2ColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp918-single-player-world-diagnostic-shadow2-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticShadow2ColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp918_single_player_world_diagnostic_shadow2_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticSecondaryColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp919-single-player-world-diagnostic-secondary-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticSecondaryColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp919_single_player_world_diagnostic_secondary_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticViewShadowsColorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp920-single-player-world-diagnostic-view-shadows-color.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticViewShadowsColorMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp920_single_player_world_diagnostic_view_shadows_color.txt";
        constexpr const char* SinglePlayerWorldDiagnosticNormalFactorRemovedSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp921-single-player-world-diagnostic-normal-factor-removed.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticNormalFactorRemovedMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp921_single_player_world_diagnostic_normal_factor_removed.txt";
        constexpr const char* SinglePlayerWorldDiagnosticGlobalAmbientSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp922-single-player-world-diagnostic-global-ambient.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticGlobalAmbientMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp922_single_player_world_diagnostic_global_ambient.txt";
        constexpr const char* SinglePlayerWorldDiagnosticMaterialAmbientSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp923-single-player-world-diagnostic-material-ambient.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticMaterialAmbientMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp923_single_player_world_diagnostic_material_ambient.txt";
        constexpr const char* SinglePlayerWorldDiagnosticAmbientEmissionSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp924-single-player-world-diagnostic-ambient-emission.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticAmbientEmissionMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp924_single_player_world_diagnostic_ambient_emission.txt";
        constexpr const char* SinglePlayerWorldDiagnosticDirectionalDiffuseSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp925-single-player-world-diagnostic-directional-diffuse.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticDirectionalDiffuseMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp925_single_player_world_diagnostic_directional_diffuse.txt";
        constexpr const char* SinglePlayerWorldDiagnosticPointLightPrimarySentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp926-single-player-world-diagnostic-point-light-primary.enabled";
        constexpr const char* SinglePlayerWorldDiagnosticPointLightPrimaryMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp926_single_player_world_diagnostic_point_light_primary.txt";
        constexpr const char* Wp972CameraPassSurfaceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp972-camera-pass-surface.enabled";
        constexpr const char* Wp973UnmatchedOrthographicGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp973-unmatched-orthographic-worldlit-guard.enabled";

        bool fileExists(const char* const path)
        {
            std::FILE* const file = std::fopen(path, "rb");
            if (file == nullptr)
                return false;
            static_cast<void>(std::fclose(file));
            return true;
        }

        struct NativeWorldStartupSentinels
        {
            bool tes3mpRemoteActorAb = false;
            bool tes3mpRemoteActorPreserveRaster = false;
            bool tes3mpRemoteActorPreserveSourceTexture = false;
            bool tes3mpRemoteActorPreserveMaterial = false;
            bool singlePlayerWorldAb = false;
            bool singlePlayerWorldDiagnosticMaterial = false;
            bool replaceSinglePlayerWorldDiagnosticRaster = false;
            bool singlePlayerWorldDiagnosticBounds = false;
            bool replaceSinglePlayerWorldDiagnosticFragment = false;
            bool singlePlayerWorldDiagnosticUnlit = false;
            bool singlePlayerWorldDiagnosticWorldVertex = false;
            bool singlePlayerWorldDiagnosticLighting = false;
            bool singlePlayerWorldDiagnosticColor0 = false;
            bool singlePlayerWorldDiagnosticVertexColor = false;
            bool singlePlayerWorldDiagnosticSignatureColor = false;
            bool singlePlayerWorldDiagnosticInputColor = false;
            bool singlePlayerWorldDiagnosticViewPositionColor = false;
            bool singlePlayerWorldDiagnosticShadow0Color = false;
            bool singlePlayerWorldDiagnosticShadow1Color = false;
            bool singlePlayerWorldDiagnosticShadow2Color = false;
            bool singlePlayerWorldDiagnosticSecondaryColor = false;
            bool singlePlayerWorldDiagnosticViewShadowsColor = false;
            bool singlePlayerWorldDiagnosticNormalFactorRemoved = false;
            bool singlePlayerWorldDiagnosticGlobalAmbient = false;
            bool singlePlayerWorldDiagnosticMaterialAmbient = false;
            bool singlePlayerWorldDiagnosticAmbientEmission = false;
            bool singlePlayerWorldDiagnosticDirectionalDiffuse = false;
            bool singlePlayerWorldDiagnosticPointLightPrimary = false;
        };

        const NativeWorldStartupSentinels& nativeWorldStartupSentinels()
        {
            static const NativeWorldStartupSentinels Sentinels = []
            {
                NativeWorldStartupSentinels result;
                result.tes3mpRemoteActorAb
                    = fileExists(Tes3mpRemoteActorAbSentinelPath);
                result.tes3mpRemoteActorPreserveRaster
                    = fileExists(Tes3mpRemoteActorPreserveRasterSentinelPath);
                result.tes3mpRemoteActorPreserveSourceTexture = fileExists(
                    Tes3mpRemoteActorPreserveSourceTextureSentinelPath);
                result.tes3mpRemoteActorPreserveMaterial
                    = fileExists(Tes3mpRemoteActorPreserveMaterialSentinelPath);
                result.singlePlayerWorldAb
                    = fileExists(SinglePlayerWorldAbSentinelPath);
                result.singlePlayerWorldDiagnosticMaterial
                    = fileExists(SinglePlayerWorldDiagnosticMaterialSentinelPath);
                result.replaceSinglePlayerWorldDiagnosticRaster
                    = !fileExists(SinglePlayerWorldDiagnosticRasterSentinelPath);
                result.singlePlayerWorldDiagnosticBounds
                    = fileExists(SinglePlayerWorldDiagnosticBoundsSentinelPath);
                result.replaceSinglePlayerWorldDiagnosticFragment
                    = fileExists(SinglePlayerWorldDiagnosticTriangleSentinelPath)
                    || fileExists(SinglePlayerWorldDiagnosticFogFragmentSentinelPath)
                    || fileExists(
                        SinglePlayerWorldDiagnosticAmbientFloorFragmentSentinelPath)
                    || fileExists(
                        SinglePlayerWorldDiagnosticHardcodedGreenFragmentSentinelPath)
                    || fileExists(
                        SinglePlayerWorldDiagnosticCpuPatchedAmbientFloorSentinelPath);
                result.singlePlayerWorldDiagnosticUnlit
                    = fileExists(SinglePlayerWorldDiagnosticUnlitSentinelPath);
                result.singlePlayerWorldDiagnosticWorldVertex
                    = fileExists(SinglePlayerWorldDiagnosticWorldVertexSentinelPath);
                result.singlePlayerWorldDiagnosticLighting
                    = fileExists(SinglePlayerWorldDiagnosticLightingSentinelPath);
                result.singlePlayerWorldDiagnosticColor0
                    = fileExists(SinglePlayerWorldDiagnosticColor0SentinelPath);
                result.singlePlayerWorldDiagnosticVertexColor
                    = fileExists(SinglePlayerWorldDiagnosticVertexColorSentinelPath);
                result.singlePlayerWorldDiagnosticSignatureColor
                    = fileExists(SinglePlayerWorldDiagnosticSignatureColorSentinelPath);
                result.singlePlayerWorldDiagnosticInputColor
                    = fileExists(SinglePlayerWorldDiagnosticInputColorSentinelPath);
                result.singlePlayerWorldDiagnosticViewPositionColor
                    = fileExists(SinglePlayerWorldDiagnosticViewPositionColorSentinelPath);
                result.singlePlayerWorldDiagnosticShadow0Color
                    = fileExists(SinglePlayerWorldDiagnosticShadow0ColorSentinelPath);
                result.singlePlayerWorldDiagnosticShadow1Color
                    = fileExists(SinglePlayerWorldDiagnosticShadow1ColorSentinelPath);
                result.singlePlayerWorldDiagnosticShadow2Color
                    = fileExists(SinglePlayerWorldDiagnosticShadow2ColorSentinelPath);
                result.singlePlayerWorldDiagnosticSecondaryColor
                    = fileExists(SinglePlayerWorldDiagnosticSecondaryColorSentinelPath);
                result.singlePlayerWorldDiagnosticViewShadowsColor
                    = fileExists(SinglePlayerWorldDiagnosticViewShadowsColorSentinelPath);
                result.singlePlayerWorldDiagnosticNormalFactorRemoved = fileExists(
                    SinglePlayerWorldDiagnosticNormalFactorRemovedSentinelPath);
                result.singlePlayerWorldDiagnosticGlobalAmbient
                    = fileExists(SinglePlayerWorldDiagnosticGlobalAmbientSentinelPath);
                result.singlePlayerWorldDiagnosticMaterialAmbient
                    = fileExists(SinglePlayerWorldDiagnosticMaterialAmbientSentinelPath);
                result.singlePlayerWorldDiagnosticAmbientEmission
                    = fileExists(SinglePlayerWorldDiagnosticAmbientEmissionSentinelPath);
                result.singlePlayerWorldDiagnosticDirectionalDiffuse = fileExists(
                    SinglePlayerWorldDiagnosticDirectionalDiffuseSentinelPath);
                result.singlePlayerWorldDiagnosticPointLightPrimary = fileExists(
                    SinglePlayerWorldDiagnosticPointLightPrimarySentinelPath);
                return result;
            }();
            return Sentinels;
        }

        bool wp972CameraPassSurfaceEnabled() noexcept
        {
            static const bool Enabled
                = fileExists(Wp972CameraPassSurfaceSentinelPath);
            return Enabled;
        }

        bool wp973UnmatchedOrthographicGuardEnabled() noexcept
        {
            static const bool Enabled
                = fileExists(Wp973UnmatchedOrthographicGuardSentinelPath);
            return Enabled;
        }

        bool writeNativeWorldActiveMarker(unsigned leaves, unsigned draws,
            unsigned mapped, unsigned submitted, unsigned geometryUploads)
        {
            std::FILE* const file = std::fopen(NativeWorldActiveMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=%u draws=%u "
                "mapped=%u submitted=%u geometry_uploads=%u\n",
                leaves, draws, mapped, submitted, geometryUploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeTes3mpRemoteActorRenderMarker(
            const NativeResourceSinkStats& stats)
        {
            std::FILE* const file
                = std::fopen(Tes3mpRemoteActorRenderMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER schema=1 "
                "visited=%u submitted=%u geometry_uploads=%u passed=1\n",
                stats.tes3mpRemoteActorDrawsVisited,
                stats.tes3mpRemoteActorDrawsSubmitted,
                stats.geometryUploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeTes3mpRemoteActorUpdatedRenderMarker(
            const NativeResourceSinkStats& stats)
        {
            std::FILE* const file
                = std::fopen(Tes3mpRemoteActorUpdatedRenderMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1 "
                "visited=%u submitted=%u geometry_uploads=%u passed=1 "
                "first_sequence=%llu first_matrix_hash=%016llx "
                "first_projection_hash=%016llx diagnostic_draws=%u "
                "diagnostic_texture_uploads=%u "
                "diagnostic_raster_preserved_draws=%u "
                "diagnostic_source_texture_draws=%u "
                "diagnostic_material_preserved_draws=%u\n",
                stats.tes3mpRemoteActorUpdatedDrawsVisited,
                stats.tes3mpRemoteActorUpdatedDrawsSubmitted,
                stats.geometryUploads,
                static_cast<unsigned long long>(
                    stats.tes3mpRemoteActorUpdatedFirstSequence),
                static_cast<unsigned long long>(
                    stats.tes3mpRemoteActorUpdatedFirstMatrixHash),
                static_cast<unsigned long long>(
                    stats.tes3mpRemoteActorUpdatedFirstProjectionHash),
                stats.tes3mpRemoteActorDiagnosticDrawsSubmitted,
                stats.tes3mpRemoteActorDiagnosticTextureUploads,
                stats
                    .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted,
                stats
                    .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted,
                stats
                    .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeTes3mpRemoteActorSuppressedRenderMarker(
            const ResolvedDraw& draw)
        {
            std::FILE* const file = std::fopen(
                Tes3mpRemoteActorSuppressedRenderMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUPPRESSED_RENDER schema=1 "
                "suppressed=1 first_sequence=%llu first_matrix_hash=%016llx "
                "first_projection_hash=%016llx passed=1\n",
                static_cast<unsigned long long>(draw.sequence),
                static_cast<unsigned long long>(
                    resolvedDrawMatrixHash(draw)),
                static_cast<unsigned long long>(
                    resolvedDrawProjectionHash(draw))) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldMarker(const char* const path,
            const char* const phase, const std::uint32_t draws,
            const std::uint64_t sequence, const std::uint64_t projectionHash)
        {
            std::FILE* const file = std::fopen(path, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_RENDER schema=1 "
                "phase=%s draws=%u first_sequence=%llu "
                "first_projection_hash=%016llx passed=1\n",
                phase, draws, static_cast<unsigned long long>(sequence),
                static_cast<unsigned long long>(projectionHash)) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticMaterialMarker(const std::uint32_t draws,
            const std::uint32_t rasterPreserved,
            const std::uint32_t sourceTexturePreserved,
            const std::uint32_t materialPreserved,
            const std::uint32_t textureUploads)
        {
            std::FILE* const file
                = std::fopen(SinglePlayerWorldDiagnosticMaterialMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_MATERIAL schema=1 "
                "draws=%u raster_preserved=%u source_texture_preserved=%u "
                "material_preserved=%u texture_uploads=%u passed=1\n",
                draws, rasterPreserved, sourceTexturePreserved,
                materialPreserved, textureUploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticBoundsMarker(
            const std::uint32_t draws, const std::uint32_t transformed,
            const std::uint32_t indexed, const std::uint64_t vertices,
            const std::uint64_t elements)
        {
            std::FILE* const file
                = std::fopen(SinglePlayerWorldDiagnosticBoundsMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_BOUNDS schema=1 "
                "draws=%u transformed=%u indexed=%u vertices=%llu "
                "elements=%llu passed=1\n",
                draws, transformed, indexed,
                static_cast<unsigned long long>(vertices),
                static_cast<unsigned long long>(elements)) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticTriangleMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file
                = std::fopen(SinglePlayerWorldDiagnosticTriangleMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_TRIANGLE schema=1 "
                "draws=%u submitted=%u uploads=%u vertices=3 elements=3 "
                "indexed=1 passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticUnlitMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file
                = std::fopen(SinglePlayerWorldDiagnosticUnlitMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_UNLIT schema=1 "
                "draws=%u submitted=%u uploads=%u vertices=3 elements=3 "
                "indexed=1 program=ui_textured passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticWorldVertexMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticWorldVertexMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_WORLD_VERTEX "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 vertex_program=world_lit "
                "fragment_program=constant_magenta passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticLightingMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticLightingMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_LIGHTING "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 vertex_program=world_lit "
                "fragment_program=ui_textured varying=COLOR0 "
                "texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticColor0Marker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticColor0MarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_COLOR0 "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_position_constant_color "
                "fragment_program=ui_textured varying=COLOR0 "
                "color=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticVertexColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticVertexColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VERTEX_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_position_vertex_color "
                "fragment_program=ui_textured input_color=white "
                "varying=COLOR0 output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticSignatureColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticSignatureColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SIGNATURE_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_signature_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 input_color=white varying=COLOR0 "
                "output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticInputColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticInputColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_INPUT_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_input_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 normal_factor=1 input_color=white "
                "varying=COLOR0 output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticViewPositionColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticViewPositionColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VIEW_POSITION_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_view_position_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 outputs=POSITION,TEXCOORD0,TEXCOORD1,COLOR0 "
                "normal_factor=1 input_color=white varying=COLOR0 "
                "output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticShadow0ColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticShadow0ColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW0_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_shadow0_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,COLOR0 "
                "shadow_outputs=1 normal_factor=1 input_color=white "
                "varying=COLOR0 output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticShadow1ColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticShadow1ColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW1_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_shadow1_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,COLOR0 "
                "shadow_outputs=2 normal_factor=1 input_color=white "
                "varying=COLOR0 output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticShadow2ColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticShadow2ColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW2_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_shadow2_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0 "
                "shadow_outputs=3 normal_factor=1 input_color=white "
                "varying=COLOR0 output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticSecondaryColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticSecondaryColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SECONDARY_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_secondary_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "shadow_outputs=3 secondary_color=normal normal_factor=1 "
                "input_color=white varying=COLOR0 output_mask=magenta "
                "texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticViewShadowsColorMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticViewShadowsColorMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VIEW_SHADOWS_COLOR "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_view_shadows_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "shadow_outputs=3 shadow_space=view secondary_color=normal "
                "normal_factor=1 input_color=white varying=COLOR0 "
                "output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticNormalFactorRemovedMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticNormalFactorRemovedMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_NORMAL_FACTOR_REMOVED "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_signature_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "shadow_outputs=3 shadow_space=view secondary_color=normal "
                "normal_factor=removed input_color=white varying=COLOR0 "
                "output_mask=magenta texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticGlobalAmbientMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticGlobalAmbientMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_GLOBAL_AMBIENT "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_global_ambient_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "global_ambient=1,0,1 source=frame_state varying=COLOR0 "
                "input_color=white texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticMaterialAmbientMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticMaterialAmbientMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_MATERIAL_AMBIENT "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_material_ambient_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "global_ambient=1,0,1 material_ambient=1,0,1 "
                "expression=materialAmbient*globalAmbient varying=COLOR0 "
                "input_color=white texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticAmbientEmissionMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticAmbientEmissionMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_AMBIENT_EMISSION "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_ambient_emission_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "global_ambient=0,0,1 material_ambient=1,1,1 "
                "material_emission=1,0,0 emissive_mult=1 "
                "expression=saturate(materialAmbient*globalAmbient+materialEmission*emissiveMult) "
                "expected=magenta varying=COLOR0 input_color=white "
                "texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticDirectionalDiffuseMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticDirectionalDiffuseMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_DIRECTIONAL_DIFFUSE "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_directional_diffuse_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "global_ambient=0,0,1 material_ambient=1,1,1 "
                "material_emission=0,1,0 emissive_mult=1 "
                "material_diffuse=1,1,1 light_position0=0,0,1 "
                "light_diffuse0=1,0,0 view_normal=0,0,1 directional_dot=1 "
                "expression=saturate(materialDiffuse*lightDiffuse0*saturate(dot(viewNormal,normalize(lightPosition0)))+materialAmbient*globalAmbient+materialEmission*emissiveMult) "
                "expected=white varying=COLOR0 input_color=white "
                "texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        bool writeSinglePlayerWorldDiagnosticPointLightPrimaryMarker(
            const std::uint32_t draws, const std::uint32_t submitted,
            const std::uint32_t uploads)
        {
            std::FILE* const file = std::fopen(
                SinglePlayerWorldDiagnosticPointLightPrimaryMarkerPath, "wb");
            if (file == nullptr)
                return false;
            const bool written = std::fprintf(file,
                "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_POINT_LIGHT_PRIMARY "
                "schema=1 draws=%u submitted=%u uploads=%u vertices=3 "
                "elements=3 indexed=1 "
                "vertex_program=diagnostic_world_point_light_primary_vertex_color "
                "fragment_program=ui_textured input_indices=0,1,2,3 "
                "signature_match=1 "
                "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                "global_ambient=0,0,0 material_ambient=1,1,1 "
                "material_emission=0,0,1 emissive_mult=1 "
                "material_diffuse=1,1,1 point_light_count=2 "
                "light_diffuse0=0,0,0 light_position1=0,0,1 "
                "light_ambient1=0,1,0 light_diffuse1=1,0,0 "
                "light_attenuation1=1,0,0,100 index1_active=1 "
                "indices2_7_active=0 loop=literal_indices_1_7 "
                "active=saturate(pointLightCount-index) "
                "point_dot_min_gt=0.94 influence=1 "
                "expression=pointDiffuse+pointAmbient+materialEmission*emissiveMult "
                "expected=white varying=COLOR0 input_color=white "
                "texture=white passed=1\n",
                draws, submitted, uploads) > 0;
            return std::fclose(file) == 0 && written;
        }

        class NativeWorldDrawSink final : public FiniteShaderDownstream
        {
        public:
            NativeWorldDrawSink(OsgNativeResourceSink& resourceSink,
                Renderer::NativeWorldFrameGraph& frameGraph,
                NativeShadowHandoffRegistry& shadowHandoff,
                const bool suppressTes3mpRemoteActor,
                const bool highlightTes3mpRemoteActor,
                const bool preserveDiagnosticRasterState,
                const bool preserveDiagnosticSourceTexture,
                const bool preserveDiagnosticMaterial,
                bool& tes3mpRemoteActorSuppressionReported,
                const bool singlePlayerWorldAbEnabled,
                const bool suppressSinglePlayerWorld,
                const bool highlightSinglePlayerWorld,
                const bool preserveSinglePlayerWorldDiagnosticRaster,
                const bool transformSinglePlayerWorldDiagnosticBounds,
                const bool replaceSinglePlayerWorldDiagnosticTriangle,
                const bool replaceSinglePlayerWorldDiagnosticUnlit,
                const bool replaceSinglePlayerWorldDiagnosticWorldVertex,
                const bool replaceSinglePlayerWorldDiagnosticLighting,
                const bool replaceSinglePlayerWorldDiagnosticColor0,
                const bool replaceSinglePlayerWorldDiagnosticVertexColor,
                const bool replaceSinglePlayerWorldDiagnosticSignatureColor,
                const bool replaceSinglePlayerWorldDiagnosticInputColor,
                const bool replaceSinglePlayerWorldDiagnosticViewPositionColor,
                const bool replaceSinglePlayerWorldDiagnosticShadow0Color,
                const bool replaceSinglePlayerWorldDiagnosticShadow1Color,
                const bool replaceSinglePlayerWorldDiagnosticShadow2Color,
                const bool replaceSinglePlayerWorldDiagnosticSecondaryColor,
                const bool replaceSinglePlayerWorldDiagnosticViewShadowsColor,
                const bool replaceSinglePlayerWorldDiagnosticNormalFactorRemoved,
                const bool replaceSinglePlayerWorldDiagnosticGlobalAmbient,
                const bool replaceSinglePlayerWorldDiagnosticMaterialAmbient,
                const bool replaceSinglePlayerWorldDiagnosticAmbientEmission,
                const bool replaceSinglePlayerWorldDiagnosticDirectionalDiffuse,
                const bool replaceSinglePlayerWorldDiagnosticPointLightPrimary)
                : mResourceSink(resourceSink)
                , mFrameGraph(frameGraph)
                , mShadowHandoff(shadowHandoff)
                , mSuppressTes3mpRemoteActor(suppressTes3mpRemoteActor)
                , mHighlightTes3mpRemoteActor(highlightTes3mpRemoteActor)
                , mPreserveDiagnosticRasterState(preserveDiagnosticRasterState)
                , mPreserveDiagnosticSourceTexture(
                      preserveDiagnosticSourceTexture)
                , mPreserveDiagnosticMaterial(preserveDiagnosticMaterial)
                , mTes3mpRemoteActorSuppressionReported(
                      tes3mpRemoteActorSuppressionReported)
                , mSinglePlayerWorldAbEnabled(singlePlayerWorldAbEnabled)
                , mSuppressSinglePlayerWorld(suppressSinglePlayerWorld)
                , mHighlightSinglePlayerWorld(highlightSinglePlayerWorld)
                , mPreserveSinglePlayerWorldDiagnosticRaster(
                      preserveSinglePlayerWorldDiagnosticRaster)
                , mTransformSinglePlayerWorldDiagnosticBounds(
                      transformSinglePlayerWorldDiagnosticBounds)
                , mReplaceSinglePlayerWorldDiagnosticTriangle(
                      replaceSinglePlayerWorldDiagnosticTriangle)
                , mReplaceSinglePlayerWorldDiagnosticUnlit(
                      replaceSinglePlayerWorldDiagnosticUnlit)
                , mReplaceSinglePlayerWorldDiagnosticWorldVertex(
                      replaceSinglePlayerWorldDiagnosticWorldVertex)
                , mReplaceSinglePlayerWorldDiagnosticLighting(
                      replaceSinglePlayerWorldDiagnosticLighting)
                , mReplaceSinglePlayerWorldDiagnosticColor0(
                      replaceSinglePlayerWorldDiagnosticColor0)
                , mReplaceSinglePlayerWorldDiagnosticVertexColor(
                      replaceSinglePlayerWorldDiagnosticVertexColor)
                , mReplaceSinglePlayerWorldDiagnosticSignatureColor(
                      replaceSinglePlayerWorldDiagnosticSignatureColor)
                , mReplaceSinglePlayerWorldDiagnosticInputColor(
                      replaceSinglePlayerWorldDiagnosticInputColor)
                , mReplaceSinglePlayerWorldDiagnosticViewPositionColor(
                      replaceSinglePlayerWorldDiagnosticViewPositionColor)
                , mReplaceSinglePlayerWorldDiagnosticShadow0Color(
                      replaceSinglePlayerWorldDiagnosticShadow0Color)
                , mReplaceSinglePlayerWorldDiagnosticShadow1Color(
                      replaceSinglePlayerWorldDiagnosticShadow1Color)
                , mReplaceSinglePlayerWorldDiagnosticShadow2Color(
                      replaceSinglePlayerWorldDiagnosticShadow2Color)
                , mReplaceSinglePlayerWorldDiagnosticSecondaryColor(
                      replaceSinglePlayerWorldDiagnosticSecondaryColor)
                , mReplaceSinglePlayerWorldDiagnosticViewShadowsColor(
                      replaceSinglePlayerWorldDiagnosticViewShadowsColor)
                , mReplaceSinglePlayerWorldDiagnosticNormalFactorRemoved(
                      replaceSinglePlayerWorldDiagnosticNormalFactorRemoved)
                , mReplaceSinglePlayerWorldDiagnosticGlobalAmbient(
                      replaceSinglePlayerWorldDiagnosticGlobalAmbient)
                , mReplaceSinglePlayerWorldDiagnosticMaterialAmbient(
                      replaceSinglePlayerWorldDiagnosticMaterialAmbient)
                , mReplaceSinglePlayerWorldDiagnosticAmbientEmission(
                      replaceSinglePlayerWorldDiagnosticAmbientEmission)
                , mReplaceSinglePlayerWorldDiagnosticDirectionalDiffuse(
                      replaceSinglePlayerWorldDiagnosticDirectionalDiffuse)
                , mReplaceSinglePlayerWorldDiagnosticPointLightPrimary(
                      replaceSinglePlayerWorldDiagnosticPointLightPrimary)
                , mBefore(resourceSink.stats())
            {
            }

            bool emit(const ResolvedDraw& draw,
                const ShaderPack::Permutation& permutation) override
            {
                if (mSuppressTes3mpRemoteActor
                    && draw.tes3mpRemoteActorUpdated)
                {
                    if (permutation.id == ShaderPack::ProgramId::WorldLit
                        && !mTes3mpRemoteActorSuppressionReported)
                    {
                        static_cast<void>(
                            writeTes3mpRemoteActorSuppressedRenderMarker(draw));
                        std::printf(
                            "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUPPRESSED_RENDER "
                            "schema=1 suppressed=1 first_sequence=%llu "
                            "first_matrix_hash=%016llx "
                            "first_projection_hash=%016llx passed=1\n",
                            static_cast<unsigned long long>(draw.sequence),
                            static_cast<unsigned long long>(
                                resolvedDrawMatrixHash(draw)),
                            static_cast<unsigned long long>(
                                resolvedDrawProjectionHash(draw)));
                        std::fflush(stdout);
                        mTes3mpRemoteActorSuppressionReported = true;
                    }
                    return true;
                }
                if (mSinglePlayerWorldAbEnabled
                    && permutation.id == ShaderPack::ProgramId::WorldLit)
                {
                    if (mSinglePlayerWorldDrawsVisited == 0)
                    {
                        mSinglePlayerWorldFirstSequence = draw.sequence;
                        mSinglePlayerWorldFirstProjectionHash
                            = resolvedDrawProjectionHash(draw);
                    }
                    ++mSinglePlayerWorldDrawsVisited;
                    if (mSuppressSinglePlayerWorld)
                    {
                        ++mSinglePlayerWorldDrawsSuppressed;
                        return true;
                    }
                }
                if (permutation.id == ShaderPack::ProgramId::ShadowAlpha)
                {
                    Renderer::NativeShadowCascadeRequest request;
                    if (!mShadowHandoff.matchCascade(draw.projection, request))
                    {
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("shadow_unmatched", draw,
                            permutation.id, false, false, false, 1U);
#endif
                        return false;
                    }
                    if (!mShadowActive)
                    {
                        mShadowRequest = request;
                        mShadowActive = true;
                        mShadowSuppressed = false;
                        if (!mFrameGraph.shouldRenderShadowCascade(request))
                        {
                            mShadowSuppressed = true;
#if defined(__PSL1GHT__)
                            traceWp1128TargetTreeSubmission("shadow_suppressed", draw,
                                permutation.id, true, true, false, 0U);
#endif
                            return true;
                        }
                        if (!mFrameGraph.beginShadowCascade(request))
                        {
                            mShadowActive = false;
                            mShadowRequest = {};
#if defined(__PSL1GHT__)
                            traceWp1128TargetTreeSubmission("shadow_begin_failed", draw,
                                permutation.id, false, false, false, 2U);
#endif
                            return false;
                        }
                    }
                    else if (!(request.texture == mShadowRequest.texture))
                    {
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("shadow_texture_mismatch", draw,
                            permutation.id, false, false, false, 3U);
#endif
                        return false;
                    }
                    if (mShadowSuppressed)
                    {
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("shadow_suppressed_active", draw,
                            permutation.id, true, true, false, 0U);
#endif
                        return true;
                    }
#if defined(__PSL1GHT__)
                    const std::uint32_t submittedBefore
                        = mResourceSink.stats().drawsSubmitted;
#endif
                    const bool emitted = mResourceSink.emit(draw, permutation);
#if defined(__PSL1GHT__)
                    const bool submitted
                        = mResourceSink.stats().drawsSubmitted > submittedBefore;
                    traceWp1128TargetTreeSubmission("shadow_resource", draw,
                        permutation.id, true, emitted, submitted, 0U);
#endif
                    return emitted;
                }

                if (permutation.id == ShaderPack::ProgramId::WorldLit)
                {
                    const bool shadowActiveBefore = mShadowActive;
                    const bool wp972Enabled = wp972CameraPassSurfaceEnabled();
                    const bool wp973Enabled
                        = wp973UnmatchedOrthographicGuardEnabled();
                    Renderer::NativeShadowCascadeRequest diagnosticRequest;
                    const bool cascadeMatched = (wp972Enabled || wp973Enabled)
                        && mShadowHandoff.matchCascade(
                            draw.projection, diagnosticRequest, false);
                    if (shadowActiveBefore)
                    {
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("world_lit_shadow_active", draw,
                            permutation.id, false, false, false, 4U);
#endif
                        return false;
                    }
                    const bool perspective
                        = std::fabs(draw.projection[15]) < 0.00001f;
                    if (wp973Enabled && !perspective && !cascadeMatched
                        && draw.shadowBindingCount == 0)
                    {
                        traceWp973Guard(draw, diagnosticRequest,
                            cascadeMatched, false, false, false, true);
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("world_lit_orthographic_guard", draw,
                            permutation.id, false, true, false, 5U);
#endif
                        return true;
                    }
                    ResolvedDraw augmented = draw;
                    const bool prepared
                        = mShadowHandoff.prepareWorldDraw(augmented, mFrameGraph);
                    if (!prepared)
                    {
#if defined(__PSL1GHT__)
                        traceWp1128TargetTreeSubmission("world_lit_prepare_failed", draw,
                            permutation.id, false, false, false, 6U);
#endif
                        return false;
                    }
                    const bool highlightTes3mpRemoteActor
                        = mHighlightTes3mpRemoteActor
                        && augmented.tes3mpRemoteActorUpdated;
                    augmented.tes3mpRemoteActorDiagnosticHighlight
                        = highlightTes3mpRemoteActor
                        || mHighlightSinglePlayerWorld;
                    const bool preserveSinglePlayerWorldRaster
                        = mHighlightSinglePlayerWorld
                        && mPreserveSinglePlayerWorldDiagnosticRaster;
                    augmented.tes3mpRemoteActorDiagnosticPreserveRasterState
                        = preserveSinglePlayerWorldRaster
                        || (highlightTes3mpRemoteActor
                            && mPreserveDiagnosticRasterState);
                    augmented.tes3mpRemoteActorDiagnosticPreserveSourceTexture
                        = highlightTes3mpRemoteActor
                        && mPreserveDiagnosticSourceTexture;
                    augmented.tes3mpRemoteActorDiagnosticPreserveMaterial
                        = highlightTes3mpRemoteActor
                        && mPreserveDiagnosticMaterial;
                    if (mTransformSinglePlayerWorldDiagnosticBounds
                        && mHighlightSinglePlayerWorld)
                    {
                        static_cast<void>(
                            applySinglePlayerWorldDiagnosticBounds(augmented));
                    }
                    if (mReplaceSinglePlayerWorldDiagnosticTriangle
                        && augmented.singlePlayerWorldDiagnosticBoundsTransform)
                    {
                        augmented.modelView = {
                            1.f, 0.f, 0.f, 0.f,
                            0.f, 1.f, 0.f, 0.f,
                            0.f, 0.f, 1.f, 0.f,
                            0.f, 0.f, 0.f, 1.f,
                        };
                        if (mReplaceSinglePlayerWorldDiagnosticPointLightPrimary)
                        {
                            augmented.frameState.globalAmbient
                                = { 0.f, 0.f, 0.f, 1.f };
                            augmented
                                .singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticDirectionalDiffuse)
                        {
                            augmented.frameState.globalAmbient
                                = { 0.f, 0.f, 1.f, 1.f };
                            augmented
                                .singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticAmbientEmission)
                        {
                            augmented.frameState.globalAmbient
                                = { 0.f, 0.f, 1.f, 1.f };
                            augmented
                                .singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticMaterialAmbient)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticGlobalAmbient)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticNormalFactorRemoved)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldSignatureVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticViewShadowsColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldViewShadowsVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticSecondaryColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldSecondaryVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticShadow2Color)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldShadow2VertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticShadow1Color)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldShadow1VertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticShadow0Color)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldShadow0VertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticViewPositionColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldViewPositionVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticInputColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldInputVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticSignatureColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldSignatureVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticVertexColor)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldPositionVertexColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticColor0)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldPositionConstantColor
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticLighting)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldVertexLightingFragment
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticWorldVertex)
                        {
                            augmented
                                .singlePlayerWorldDiagnosticWorldVertexConstantFragment
                                = true;
                        }
                        else if (mReplaceSinglePlayerWorldDiagnosticUnlit)
                            augmented.singlePlayerWorldDiagnosticUnlitColor = true;
                        else
                            augmented.singlePlayerWorldDiagnosticTriangle = true;
                    }
                    const std::uint32_t submittedBefore
                        = mResourceSink.stats().drawsSubmitted;
                    const bool emitted = mResourceSink.emit(augmented, permutation);
                    const bool submitted
                        = mResourceSink.stats().drawsSubmitted > submittedBefore;
#if defined(__PSL1GHT__)
                    traceWp1128TargetTreeSubmission("world_lit_resource", augmented,
                        permutation.id, true, emitted, submitted, 0U);
#endif
                    traceWp972WorldLit(draw, augmented, diagnosticRequest,
                        cascadeMatched, shadowActiveBefore, true, emitted, submitted);
                    if (wp973Enabled && submitted)
                    {
                        traceWp973Guard(draw, diagnosticRequest,
                            cascadeMatched, true, emitted, submitted, false);
                    }
                    if (mSinglePlayerWorldAbEnabled && emitted
                        && submitted)
                    {
                        ++mSinglePlayerWorldDrawsSubmitted;
                    }
                    return emitted;
                }
#if defined(__PSL1GHT__)
                const std::uint32_t submittedBefore
                    = mResourceSink.stats().drawsSubmitted;
#endif
                const bool emitted = mResourceSink.emit(draw, permutation);
#if defined(__PSL1GHT__)
                const bool submitted
                    = mResourceSink.stats().drawsSubmitted > submittedBefore;
                traceWp1128TargetTreeSubmission("other_resource", draw,
                    permutation.id, true, emitted, submitted, 0U);
#endif
                return emitted;
            }

            void reject(const Rejection& rejection) override
            {
#if defined(__PSL1GHT__)
                traceWp1128TargetTreeRejection(rejection);
#endif
                mLastBridgeReason = rejection.reason;
                mResourceSink.reject(rejection);
            }

            void rejectProgram(
                const ResolvedDraw& draw, const ProgramMapping& mapping) override
            {
#if defined(__PSL1GHT__)
                traceWp1128TargetTreeSubmission("program_rejected", draw,
                    static_cast<ShaderPack::ProgramId>(0xffU),
                    false, false, false,
                    static_cast<unsigned int>(mapping.status));
#endif
                mResourceSink.rejectProgram(draw, mapping);
            }

            [[nodiscard]] RejectReason lastBridgeReason() const
            {
                return mLastBridgeReason;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDrawsSubmitted() const
            {
                return mSinglePlayerWorldDrawsSubmitted;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDrawsSuppressed() const
            {
                return mSinglePlayerWorldDrawsSuppressed;
            }

            [[nodiscard]] std::uint64_t singlePlayerWorldFirstSequence() const
            {
                return mSinglePlayerWorldFirstSequence;
            }

            [[nodiscard]] std::uint64_t singlePlayerWorldFirstProjectionHash() const
            {
                return mSinglePlayerWorldFirstProjectionHash;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticDraws() const
            {
                return mHighlightSinglePlayerWorld
                    ? mResourceSink.stats().tes3mpRemoteActorDiagnosticDrawsSubmitted
                        - mBefore.tes3mpRemoteActorDiagnosticDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticRasterDraws() const
            {
                return mHighlightSinglePlayerWorld
                    ? mResourceSink.stats()
                              .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted
                        - mBefore
                              .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticSourceTextureDraws() const
            {
                return mHighlightSinglePlayerWorld
                    ? mResourceSink.stats()
                              .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted
                        - mBefore
                              .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticMaterialDraws() const
            {
                return mHighlightSinglePlayerWorld
                    ? mResourceSink.stats()
                              .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted
                        - mBefore
                              .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticBoundsDraws() const
            {
                return mTransformSinglePlayerWorldDiagnosticBounds
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticBoundsDrawsSubmitted
                        - mBefore.singlePlayerWorldDiagnosticBoundsDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticBoundsIndexedDraws() const
            {
                return mTransformSinglePlayerWorldDiagnosticBounds
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticBoundsIndexedDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticBoundsIndexedDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint64_t singlePlayerWorldDiagnosticBoundsVertices() const
            {
                return mTransformSinglePlayerWorldDiagnosticBounds
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticBoundsVerticesSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticBoundsVerticesSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint64_t singlePlayerWorldDiagnosticBoundsElements() const
            {
                return mTransformSinglePlayerWorldDiagnosticBounds
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticBoundsElementsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticBoundsElementsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticTriangleDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticTriangle
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticTriangleDrawsSubmitted
                        - mBefore.singlePlayerWorldDiagnosticTriangleDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticTriangleUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticTriangle
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticUnlitDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticUnlit
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticUnlitDrawsSubmitted
                        - mBefore.singlePlayerWorldDiagnosticUnlitDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t singlePlayerWorldDiagnosticUnlitUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticUnlit
                    ? mResourceSink.stats().singlePlayerWorldDiagnosticUnlitUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticWorldVertexDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticWorldVertex
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldVertexConstantFragmentDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldVertexConstantFragmentDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticWorldVertexUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticWorldVertex
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticLightingDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticLighting
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldVertexLightingFragmentDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldVertexLightingFragmentDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticLightingUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticLighting
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticColor0Draws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticColor0
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldPositionConstantColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldPositionConstantColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticColor0Uploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticColor0
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticVertexColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticVertexColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldPositionVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldPositionVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticVertexColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticVertexColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticSignatureColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticSignatureColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticSignatureColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticSignatureColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticInputColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticInputColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldInputVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldInputVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticInputColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticInputColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticViewPositionColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticViewPositionColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldViewPositionVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldViewPositionVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticViewPositionColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticViewPositionColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow0ColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow0Color
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldShadow0VertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldShadow0VertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow0ColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow0Color
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow1ColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow1Color
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldShadow1VertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldShadow1VertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow1ColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow1Color
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow2ColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow2Color
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldShadow2VertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldShadow2VertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticShadow2ColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticShadow2Color
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticSecondaryColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticSecondaryColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldSecondaryVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldSecondaryVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticSecondaryColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticSecondaryColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticViewShadowsColorDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticViewShadowsColor
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldViewShadowsVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldViewShadowsVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticViewShadowsColorUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticViewShadowsColor
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticNormalFactorRemovedDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticNormalFactorRemoved
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticNormalFactorRemovedUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticNormalFactorRemoved
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticGlobalAmbientDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticGlobalAmbient
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticGlobalAmbientUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticGlobalAmbient
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticMaterialAmbientDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticMaterialAmbient
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticMaterialAmbientUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticMaterialAmbient
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticAmbientEmissionDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticAmbientEmission
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticAmbientEmissionUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticAmbientEmission
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticDirectionalDiffuseDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticDirectionalDiffuse
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticDirectionalDiffuseUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticDirectionalDiffuse
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticPointLightPrimaryDraws() const
            {
                return mReplaceSinglePlayerWorldDiagnosticPointLightPrimary
                    ? mResourceSink.stats()
                              .singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted
                        - mBefore
                              .singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted
                    : 0;
            }

            [[nodiscard]] std::uint32_t
            singlePlayerWorldDiagnosticPointLightPrimaryUploads() const
            {
                return mReplaceSinglePlayerWorldDiagnosticPointLightPrimary
                    ? mResourceSink.stats()
                          .singlePlayerWorldDiagnosticTriangleUploads
                    : 0;
            }

            bool finish(
                const ExtractionStats& extraction, const FiniteShaderSinkStats& finite)
            {
                if (!mResourceSink.finishWp985ContributionAtlas())
                    return false;
                if (!mResourceSink.finishWp986IdentityOverlay())
                    return false;
                if (!mResourceSink.finishWp987DominantShapeSuppression())
                    return false;
                if (!mShadowActive)
                    return true;
                if (mShadowSuppressed)
                {
                    mShadowActive = false;
                    mShadowSuppressed = false;
                    mShadowRequest = {};
                    return true;
                }
                const NativeResourceSinkStats after = mResourceSink.stats();
                const bool complete = extraction.passed && !extraction.aborted
                    && extraction.leavesRejected == 0 && finite.drawsSkipped == 0
                    && finite.downstreamRejected == 0
                    && after.drawsSkipped == mBefore.drawsSkipped
                    && after.drawsSubmitted > mBefore.drawsSubmitted;
                mShadowActive = false;
                mShadowRequest = {};
                return mFrameGraph.endShadowCascade(complete);
            }

        private:
            struct Wp972BridgeDrawKey
            {
                std::uint64_t meshIdentity = 0;
                std::uint32_t primitiveSet = 0;
                std::uint32_t traversalOrder = 0;
            };

            void traceWp973Guard(const ResolvedDraw& draw,
                const Renderer::NativeShadowCascadeRequest& request,
                const bool cascadeMatched, const bool prepared,
                const bool emitted, const bool submitted, const bool suppressed)
            {
                if (!wp973UnmatchedOrthographicGuardEnabled())
                    return;
                const Wp972BridgeDrawKey key {
                    draw.meshIdentity,
                    draw.primitiveSet,
                    draw.traversalOrder,
                };
                constexpr std::size_t MaximumUniqueDecisions = 128;
                static std::array<Wp972BridgeDrawKey, MaximumUniqueDecisions>
                    observedDraws {};
                static std::size_t observedDrawCount = 0;
                const auto duplicate = std::find_if(observedDraws.begin(),
                    observedDraws.begin() + observedDrawCount,
                    [&key](const Wp972BridgeDrawKey& observed)
                    {
                        return observed.meshIdentity == key.meshIdentity
                            && observed.primitiveSet == key.primitiveSet
                            && observed.traversalOrder == key.traversalOrder;
                    });
                if (duplicate != observedDraws.begin() + observedDrawCount
                    || observedDrawCount == observedDraws.size())
                {
                    return;
                }
                observedDraws[observedDrawCount++] = key;
                const bool perspective
                    = std::fabs(draw.projection[15]) < 0.00001f;
                std::printf(
                    "OPENMW_PS3_WP973_ORTHOGRAPHIC_GUARD schema=1 ordinal=%u "
                    "sequence=%llu traversal=%u mesh=%llu primitive=%u "
                    "projection=%s original_program=world_lit "
                    "selected_program=world_lit cascade_matched=%u "
                    "cascade=%u shadow_binding_count=%u decision=%s "
                    "prepare=%u emitted=%u submitted=%u\n",
                    static_cast<unsigned int>(observedDrawCount),
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    draw.primitiveSet,
                    perspective ? "perspective" : "orthographic",
                    cascadeMatched ? 1U : 0U,
                    cascadeMatched
                        ? static_cast<unsigned int>(request.texture.roleIndex) : 255U,
                    static_cast<unsigned int>(draw.shadowBindingCount),
                    suppressed ? "suppressed" : "retained",
                    prepared ? 1U : 0U, emitted ? 1U : 0U,
                    submitted ? 1U : 0U);
                std::fflush(stdout);
            }

            void traceWp972WorldLit(const ResolvedDraw& original,
                const ResolvedDraw& selected,
                const Renderer::NativeShadowCascadeRequest& request,
                const bool cascadeMatched, const bool shadowActiveBefore,
                const bool prepared, const bool emitted, const bool submitted)
            {
                if (!wp972CameraPassSurfaceEnabled()
                    || !prepared || !emitted || !submitted)
                    return;
                const Wp972BridgeDrawKey key {
                    original.meshIdentity,
                    original.primitiveSet,
                    original.traversalOrder,
                };
                constexpr std::size_t MaximumUniqueDraws = 128;
                static std::array<Wp972BridgeDrawKey, MaximumUniqueDraws>
                    observedDraws {};
                static std::size_t observedDrawCount = 0;
                const auto duplicate = std::find_if(observedDraws.begin(),
                    observedDraws.begin() + observedDrawCount,
                    [&key](const Wp972BridgeDrawKey& observed)
                    {
                        return observed.meshIdentity == key.meshIdentity
                            && observed.primitiveSet == key.primitiveSet
                            && observed.traversalOrder == key.traversalOrder;
                    });
                if (duplicate != observedDraws.begin() + observedDrawCount
                    || observedDrawCount == observedDraws.size())
                {
                    return;
                }
                observedDraws[observedDrawCount++] = key;
                const bool perspective
                    = std::fabs(original.projection[15]) < 0.00001f;
                std::printf(
                    "OPENMW_PS3_WP972_BRIDGE_DRAW schema=1 ordinal=%u "
                    "sequence=%llu traversal=%u mesh=%llu primitive=%u "
                    "projection=%s original_program=world_lit "
                    "selected_program=world_lit cascade_matched=%u "
                    "cascade=%u texture=%llu unit=%u source_width=%u "
                    "source_height=%u shadow_active_before=%u "
                    "shadow_binding_count=%u sampler_uniform_mask=%u "
                    "sampler_value_mask=%u texture_mask=%u "
                    "matrix_uniform_mask=%u matrix_value_mask=%u "
                    "published_matrix_mask=%u prepare=%u emitted=%u "
                    "submitted=%u\n",
                    static_cast<unsigned int>(observedDrawCount),
                    static_cast<unsigned long long>(original.sequence),
                    original.traversalOrder,
                    static_cast<unsigned long long>(original.meshIdentity),
                    original.primitiveSet,
                    perspective ? "perspective" : "orthographic",
                    cascadeMatched ? 1U : 0U,
                    cascadeMatched
                        ? static_cast<unsigned int>(request.texture.roleIndex) : 255U,
                    static_cast<unsigned long long>(
                        cascadeMatched ? request.texture.textureIdentity : 0U),
                    cascadeMatched ? request.texture.sourceTextureUnit : 0U,
                    cascadeMatched
                        ? static_cast<unsigned int>(request.sourceWidth) : 0U,
                    cascadeMatched
                        ? static_cast<unsigned int>(request.sourceHeight) : 0U,
                    shadowActiveBefore ? 1U : 0U,
                    static_cast<unsigned int>(selected.shadowBindingCount),
                    static_cast<unsigned int>(selected.shadowSamplerUniformMask),
                    static_cast<unsigned int>(selected.shadowSamplerValueMask),
                    static_cast<unsigned int>(selected.shadowTextureMask),
                    static_cast<unsigned int>(selected.shadowMatrixUniformMask),
                    static_cast<unsigned int>(selected.shadowMatrixValueMask),
                    static_cast<unsigned int>(selected.shadowPublishedMatrixMask),
                    prepared ? 1U : 0U, emitted ? 1U : 0U,
                    submitted ? 1U : 0U);
                std::fflush(stdout);
            }

            OsgNativeResourceSink& mResourceSink;
            Renderer::NativeWorldFrameGraph& mFrameGraph;
            NativeShadowHandoffRegistry& mShadowHandoff;
            bool mSuppressTes3mpRemoteActor = false;
            bool mHighlightTes3mpRemoteActor = false;
            bool mPreserveDiagnosticRasterState = false;
            bool mPreserveDiagnosticSourceTexture = false;
            bool mPreserveDiagnosticMaterial = false;
            bool& mTes3mpRemoteActorSuppressionReported;
            bool mSinglePlayerWorldAbEnabled = false;
            bool mSuppressSinglePlayerWorld = false;
            bool mHighlightSinglePlayerWorld = false;
            bool mPreserveSinglePlayerWorldDiagnosticRaster = true;
            bool mTransformSinglePlayerWorldDiagnosticBounds = false;
            bool mReplaceSinglePlayerWorldDiagnosticTriangle = false;
            bool mReplaceSinglePlayerWorldDiagnosticUnlit = false;
            bool mReplaceSinglePlayerWorldDiagnosticWorldVertex = false;
            bool mReplaceSinglePlayerWorldDiagnosticLighting = false;
            bool mReplaceSinglePlayerWorldDiagnosticColor0 = false;
            bool mReplaceSinglePlayerWorldDiagnosticVertexColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticSignatureColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticInputColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticViewPositionColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticShadow0Color = false;
            bool mReplaceSinglePlayerWorldDiagnosticShadow1Color = false;
            bool mReplaceSinglePlayerWorldDiagnosticShadow2Color = false;
            bool mReplaceSinglePlayerWorldDiagnosticSecondaryColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticViewShadowsColor = false;
            bool mReplaceSinglePlayerWorldDiagnosticNormalFactorRemoved = false;
            bool mReplaceSinglePlayerWorldDiagnosticGlobalAmbient = false;
            bool mReplaceSinglePlayerWorldDiagnosticMaterialAmbient = false;
            bool mReplaceSinglePlayerWorldDiagnosticAmbientEmission = false;
            bool mReplaceSinglePlayerWorldDiagnosticDirectionalDiffuse = false;
            bool mReplaceSinglePlayerWorldDiagnosticPointLightPrimary = false;
            std::uint32_t mSinglePlayerWorldDrawsVisited = 0;
            std::uint32_t mSinglePlayerWorldDrawsSubmitted = 0;
            std::uint32_t mSinglePlayerWorldDrawsSuppressed = 0;
            std::uint64_t mSinglePlayerWorldFirstSequence = 0;
            std::uint64_t mSinglePlayerWorldFirstProjectionHash = 0;
            NativeResourceSinkStats mBefore {};
            Renderer::NativeShadowCascadeRequest mShadowRequest {};
            RejectReason mLastBridgeReason = RejectReason::None;
            bool mShadowActive = false;
            bool mShadowSuppressed = false;
        };

        class NativeWorldDrawCallback final : public osgUtil::RenderBin::DrawCallback
        {
        public:
            void drawImplementation(osgUtil::RenderBin* bin, osg::RenderInfo& renderInfo,
                osgUtil::RenderLeaf*& previous) override
            {
                Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::WorldCallback);
                std::lock_guard lock(mMutex);
#if defined(__PSL1GHT__)
                static const bool wp1211PhaseTimingEnabled = fileExists(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                    "wp1211-world-phase-timing.enabled");
                const std::int64_t callbackBeginUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
                if (bin == nullptr || renderInfo.getState() == nullptr)
                    return;
                const bool synchronized = synchronizeBackend();
#if defined(__PSL1GHT__)
                const std::int64_t synchronizedUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
                const NativeWorldStartupSentinels& startup
                    = nativeWorldStartupSentinels();
                if (!mReportedCallback)
                {
                    std::printf(
                        "OPENMW_PS3_NATIVE_WORLD_CALLBACK schema=1 synchronized=%u\n",
                        synchronized ? 1U : 0U);
                    std::printf(
                        "OPENMW_PS3_STARTUP_SENTINEL_CACHE schema=1 "
                        "immutable_paths=32 cached_flags=28 dynamic_paths=3\n");
                    std::fflush(stdout);
                    mReportedCallback = true;
                }
                if (!synchronized)
                    return;

                const bool suppressTes3mpRemoteActor
                    = startup.tes3mpRemoteActorAb
                    && fileExists(Tes3mpRemoteActorSuppressRequestPath);
                if (!suppressTes3mpRemoteActor)
                    mReportedTes3mpRemoteActorSuppressed = false;
                NativeWorldDrawSink downstream(*mResourceSink, *mFrameGraph,
                    nativeShadowHandoffRegistry(),
                    suppressTes3mpRemoteActor,
                    startup.tes3mpRemoteActorAb,
                    startup.tes3mpRemoteActorPreserveRaster,
                    startup.tes3mpRemoteActorPreserveSourceTexture,
                    startup.tes3mpRemoteActorPreserveMaterial,
                    mReportedTes3mpRemoteActorSuppressed,
                    startup.singlePlayerWorldAb,
                    startup.singlePlayerWorldAb
                        && fileExists(SinglePlayerWorldSuppressRequestPath),
                    startup.singlePlayerWorldDiagnosticMaterial,
                    startup.replaceSinglePlayerWorldDiagnosticRaster,
                    startup.singlePlayerWorldDiagnosticBounds,
                    startup.replaceSinglePlayerWorldDiagnosticFragment,
                    startup.singlePlayerWorldDiagnosticUnlit,
                    startup.singlePlayerWorldDiagnosticWorldVertex,
                    startup.singlePlayerWorldDiagnosticLighting,
                    startup.singlePlayerWorldDiagnosticColor0,
                    startup.singlePlayerWorldDiagnosticVertexColor,
                    startup.singlePlayerWorldDiagnosticSignatureColor,
                    startup.singlePlayerWorldDiagnosticInputColor,
                    startup.singlePlayerWorldDiagnosticViewPositionColor,
                    startup.singlePlayerWorldDiagnosticShadow0Color,
                    startup.singlePlayerWorldDiagnosticShadow1Color,
                    startup.singlePlayerWorldDiagnosticShadow2Color,
                    startup.singlePlayerWorldDiagnosticSecondaryColor,
                    startup.singlePlayerWorldDiagnosticViewShadowsColor,
                    startup.singlePlayerWorldDiagnosticNormalFactorRemoved,
                    startup.singlePlayerWorldDiagnosticGlobalAmbient,
                    startup.singlePlayerWorldDiagnosticMaterialAmbient,
                    startup.singlePlayerWorldDiagnosticAmbientEmission,
                    startup.singlePlayerWorldDiagnosticDirectionalDiffuse,
                    startup.singlePlayerWorldDiagnosticPointLightPrimary);
                FiniteShaderDrawSink shaderSink(
                    *renderInfo.getState(), mProgramCache, downstream);
#if defined(__PSL1GHT__)
                const NativeResourceSinkStats phaseBefore
                    = wp1211PhaseTimingEnabled
                    ? mResourceSink->stats() : NativeResourceSinkStats {};
                const ProgramCacheStats programPhaseBefore
                    = wp1211PhaseTimingEnabled
                    ? mProgramCache.stats() : ProgramCacheStats {};
                const std::int64_t extractionBeginUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
#if defined(__PSL1GHT__)
                std::optional<NearbyRenderCensus> nearbyCensus;
                if (Renderer::nearbyRenderDiagnostic.beginObservation())
                    nearbyCensus.emplace(shaderSink, *mResourceSink, *bin, renderInfo);
                else if (Renderer::laterSceneDiagnostic.enabled.load())
                {
                    auto& early = Renderer::nearbyRenderDiagnostic;
                    const auto ordinal = Renderer::laterSceneDiagnostic.beginPass(early.frame.load(),
                        early.active.load(), NearbyRenderCensus::isMainScene(*bin, renderInfo),
                        early.mainTerrainFrames.load(), early.lastMainTerrainFrame.load());
                    if (ordinal != 0)
                        nearbyCensus.emplace(shaderSink, *mResourceSink, *bin, renderInfo, ordinal);
                }
                ResolvedDrawSink& extractionSink = nearbyCensus
                    ? static_cast<ResolvedDrawSink&>(*nearbyCensus) : static_cast<ResolvedDrawSink&>(shaderSink);
#else
                ResolvedDrawSink& extractionSink = shaderSink;
#endif
                const FirstPersonExtractionContext firstPerson { &renderInfo,
                    dynamic_cast<Renderer::NativeFirstPersonTargets*>(mFrameGraph) };
                LeafPhaseTotals* timedLeaves = nullptr;
#if defined(__PSL1GHT__)
                LeafPhaseTotals leafPhases;
                if (Renderer::RenderWorkTiming::enabled.load()) timedLeaves = &leafPhases;
                const auto validationBefore = mPrimitiveValidation.stats();
#endif
                mLastExtraction = extractRenderBinCached(
                    *bin, *renderInfo.getState(), previous, extractionSink, mPrimitiveValidation, this, &firstPerson, timedLeaves);
#if defined(__PSL1GHT__)
                if (nearbyCensus)
                {
                    const auto& after = mPrimitiveValidation.stats();
                    std::printf("OPENMW_PS3_WP1337_INDEX_VALIDATION schema=1 osg_frame=%u "
                        "requests=%llu hits=%llu scans=%llu requested_indices=%llu scanned_indices=%llu "
                        "rejected=%llu replacements=%llu capacity=%u cache_bytes=%u\n",
                        renderInfo.getState()->getFrameStamp() != nullptr
                            ? renderInfo.getState()->getFrameStamp()->getFrameNumber() : 0U,
                        static_cast<unsigned long long>(after.requests - validationBefore.requests),
                        static_cast<unsigned long long>(after.hits - validationBefore.hits),
                        static_cast<unsigned long long>(after.scans - validationBefore.scans),
                        static_cast<unsigned long long>(after.requestedIndices - validationBefore.requestedIndices),
                        static_cast<unsigned long long>(after.scannedIndices - validationBefore.scannedIndices),
                        static_cast<unsigned long long>(after.rejected - validationBefore.rejected),
                        static_cast<unsigned long long>(after.replacements - validationBefore.replacements),
                        static_cast<unsigned>(PrimitiveValidationCache::Capacity),
                        static_cast<unsigned>(sizeof(mPrimitiveValidation)));
                }
#endif
#if defined(__PSL1GHT__)
                static unsigned int opaqueTrace = 0;
                static unsigned int handTrace = 0;
                const bool hasHands = mLastExtraction.firstPersonBins != 0;
                unsigned int& firstPersonTrace = hasHands ? handTrace : opaqueTrace;
                if ((hasHands || mLastExtraction.opaqueDepthSnapshots)
                    && firstPersonTrace < (hasHands ? 32U : 8U))
                {
                    // Early world snapshots must not exhaust later equipped-hand evidence.
                    std::printf("OPENMW_PS3_FIRST_PERSON_EXTRACTION schema=1 kind=%s ordinal=%u snapshots=%u "
                        "hand_bins=%u color_leaves=%u depth_leaves=%u rejected=%u unsupported=%u aborted=%u\n",
                        hasHands ? "hands" : "opaque", ++firstPersonTrace, mLastExtraction.opaqueDepthSnapshots, mLastExtraction.firstPersonBins,
                        mLastExtraction.firstPersonColorLeaves, mLastExtraction.firstPersonDepthLeaves,
                        mLastExtraction.leavesRejected, mLastExtraction.unsupportedBins, mLastExtraction.aborted ? 1U : 0U);
                    std::fflush(stdout);
                }
#endif
#if defined(__PSL1GHT__)
                const std::int64_t extractionCompleteUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
#if defined(__PSL1GHT__)
                traceWp997RenderBinInvocation(*bin, this, mLastExtraction);
                traceWp998SkyRejections(mLastExtraction);
#endif
                const FiniteShaderSinkStats finiteStats = shaderSink.stats();
#if defined(__PSL1GHT__)
                const std::int64_t finishBeginUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
                const bool finishSucceeded
                    = downstream.finish(mLastExtraction, finiteStats);
#if defined(__PSL1GHT__)
                if (nearbyCensus)
                    nearbyCensus->finish(*bin, renderInfo, mLastExtraction, finishSucceeded);
                if (timedLeaves != nullptr && Renderer::nearbyRenderDiagnostic.mainTerrainFrames.load() != 0)
                    timedLeaves->report(renderInfo.getState()->getFrameStamp() != nullptr
                        ? renderInfo.getState()->getFrameStamp()->getFrameNumber() : 0U);
#endif
#if defined(__PSL1GHT__)
                const std::int64_t finishCompleteUsecs
                    = wp1211PhaseTimingEnabled ? sysGetSystemTime() : 0;
#endif
                if (!finishSucceeded)
                {
                    mLastExtraction.passed = false;
                    mLastExtraction.aborted = true;
                }
                const NativeResourceSinkStats resources = mResourceSink->stats();
#if defined(__PSL1GHT__)
                const ProgramCacheStats programs = mProgramCache.stats();
                static std::uint32_t wp1211TimingInvocation = 0;
                if (wp1211PhaseTimingEnabled
                    && wp1211TimingInvocation < 32U)
                {
                    const auto elapsed = [](const std::int64_t begin,
                                             const std::int64_t end)
                    {
                        return begin >= 0 && end >= begin
                            ? static_cast<std::uint64_t>(end - begin) : 0ULL;
                    };
                    std::uint32_t eye = 255U;
                    if (mLastExtraction.stereoLeftDrawsEmitted != 0
                        && mLastExtraction.stereoRightDrawsEmitted == 0)
                        eye = 0U;
                    else if (mLastExtraction.stereoRightDrawsEmitted != 0
                        && mLastExtraction.stereoLeftDrawsEmitted == 0)
                        eye = 1U;
                    ++wp1211TimingInvocation;
                    std::printf(
                        "OPENMW_PS3_WP1211_WORLD_PHASE_TIMING schema=1 "
                        "invocation=%u eye=%u bins=%u leaves=%u draws=%u "
                        "left_draws=%u right_draws=%u untagged_draws=%u "
                        "geometry_uploads=%u geometry_hits=%u "
                        "texture_uploads=%u texture_hits=%u "
                        "program_lookups=%llu program_hits=%llu "
                        "program_lookup_slots=%llu "
                        "program_front_lookups=%llu program_front_hits=%llu "
                        "geometry_lookup_slots=%llu "
                        "geometry_front_lookups=%u geometry_front_hits=%u "
                        "geometry_describe_bypasses=%u "
                        "texture_lookup_slots=%llu "
                        "texture_front_lookups=%u texture_front_hits=%u "
                        "sync_us=%llu extract_submit_us=%llu "
                        "finish_us=%llu total_us=%llu finish_ok=%u\n",
                        wp1211TimingInvocation, eye,
                        mLastExtraction.binsVisited,
                        mLastExtraction.leavesVisited,
                        mLastExtraction.drawsEmitted,
                        mLastExtraction.stereoLeftDrawsEmitted,
                        mLastExtraction.stereoRightDrawsEmitted,
                        mLastExtraction.untaggedDrawsEmitted,
                        resources.geometryUploads - phaseBefore.geometryUploads,
                        resources.geometryHits - phaseBefore.geometryHits,
                        resources.textureUploads - phaseBefore.textureUploads,
                        resources.textureHits - phaseBefore.textureHits,
                        static_cast<unsigned long long>(
                            programs.lookups - programPhaseBefore.lookups),
                        static_cast<unsigned long long>(
                            programs.hits - programPhaseBefore.hits),
                        static_cast<unsigned long long>(
                            programs.lookupSlots - programPhaseBefore.lookupSlots),
                        static_cast<unsigned long long>(
                            programs.frontLookups - programPhaseBefore.frontLookups),
                        static_cast<unsigned long long>(
                            programs.frontHits - programPhaseBefore.frontHits),
                        static_cast<unsigned long long>(
                            resources.geometryLookupSlots
                            - phaseBefore.geometryLookupSlots),
                        resources.geometryFrontLookups
                            - phaseBefore.geometryFrontLookups,
                        resources.geometryFrontHits
                            - phaseBefore.geometryFrontHits,
                        resources.geometryDescriptionBypasses
                            - phaseBefore.geometryDescriptionBypasses,
                        static_cast<unsigned long long>(
                            resources.textureLookupSlots
                            - phaseBefore.textureLookupSlots),
                        resources.textureFrontLookups
                            - phaseBefore.textureFrontLookups,
                        resources.textureFrontHits
                            - phaseBefore.textureFrontHits,
                        static_cast<unsigned long long>(elapsed(
                            callbackBeginUsecs, synchronizedUsecs)),
                        static_cast<unsigned long long>(elapsed(
                            extractionBeginUsecs, extractionCompleteUsecs)),
                        static_cast<unsigned long long>(elapsed(
                            finishBeginUsecs, finishCompleteUsecs)),
                        static_cast<unsigned long long>(elapsed(
                            callbackBeginUsecs, finishCompleteUsecs)),
                        finishSucceeded ? 1U : 0U);
                    std::fflush(stdout);
                }
#endif
                if (!mReportedSinglePlayerWorldSuppressed
                    && downstream.singlePlayerWorldDrawsSuppressed() != 0)
                {
                    static_cast<void>(writeSinglePlayerWorldMarker(
                        SinglePlayerWorldSuppressedRenderMarkerPath,
                        "suppressed",
                        downstream.singlePlayerWorldDrawsSuppressed(),
                        downstream.singlePlayerWorldFirstSequence(),
                        downstream.singlePlayerWorldFirstProjectionHash()));
                    std::printf(
                        "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_RENDER schema=1 "
                        "phase=suppressed draws=%u first_sequence=%llu "
                        "first_projection_hash=%016llx passed=1\n",
                        downstream.singlePlayerWorldDrawsSuppressed(),
                        static_cast<unsigned long long>(
                            downstream.singlePlayerWorldFirstSequence()),
                        static_cast<unsigned long long>(
                            downstream.singlePlayerWorldFirstProjectionHash()));
                    std::fflush(stdout);
                    mReportedSinglePlayerWorldSuppressed = true;
                }
                const std::uint32_t singlePlayerWorldDraws
                    = downstream.singlePlayerWorldDrawsSubmitted();
                if (singlePlayerWorldDraws == 0)
                {
                    mSinglePlayerWorldStableFrames = 0;
                    mSinglePlayerWorldLastDraws = 0;
                }
                else if (singlePlayerWorldDraws == mSinglePlayerWorldLastDraws)
                    ++mSinglePlayerWorldStableFrames;
                else
                {
                    mSinglePlayerWorldStableFrames = 1;
                    mSinglePlayerWorldLastDraws = singlePlayerWorldDraws;
                }
                if (!mReportedSinglePlayerWorldReady
                    && mSinglePlayerWorldStableFrames
                        >= SinglePlayerWorldStableFramesRequired)
                {
                    const std::uint32_t diagnosticDraws
                        = downstream.singlePlayerWorldDiagnosticDraws();
                    const std::uint32_t diagnosticRasterDraws
                        = downstream.singlePlayerWorldDiagnosticRasterDraws();
                    const std::uint32_t diagnosticSourceTextureDraws
                        = downstream.singlePlayerWorldDiagnosticSourceTextureDraws();
                    const std::uint32_t diagnosticMaterialDraws
                        = downstream.singlePlayerWorldDiagnosticMaterialDraws();
                    const std::uint32_t diagnosticBoundsDraws
                        = downstream.singlePlayerWorldDiagnosticBoundsDraws();
                    const std::uint32_t diagnosticTriangleDraws
                        = downstream.singlePlayerWorldDiagnosticTriangleDraws();
                    const std::uint32_t diagnosticUnlitDraws
                        = downstream.singlePlayerWorldDiagnosticUnlitDraws();
                    const std::uint32_t diagnosticWorldVertexDraws
                        = downstream
                              .singlePlayerWorldDiagnosticWorldVertexDraws();
                    const std::uint32_t diagnosticLightingDraws
                        = downstream.singlePlayerWorldDiagnosticLightingDraws();
                    const std::uint32_t diagnosticColor0Draws
                        = downstream.singlePlayerWorldDiagnosticColor0Draws();
                    const std::uint32_t diagnosticVertexColorDraws
                        = downstream.singlePlayerWorldDiagnosticVertexColorDraws();
                    const std::uint32_t diagnosticSignatureColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticSignatureColorDraws();
                    const std::uint32_t diagnosticInputColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticInputColorDraws();
                    const std::uint32_t diagnosticViewPositionColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticViewPositionColorDraws();
                    const std::uint32_t diagnosticShadow0ColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticShadow0ColorDraws();
                    const std::uint32_t diagnosticShadow1ColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticShadow1ColorDraws();
                    const std::uint32_t diagnosticShadow2ColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticShadow2ColorDraws();
                    const std::uint32_t diagnosticSecondaryColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticSecondaryColorDraws();
                    const std::uint32_t diagnosticViewShadowsColorDraws
                        = downstream
                              .singlePlayerWorldDiagnosticViewShadowsColorDraws();
                    const std::uint32_t diagnosticNormalFactorRemovedDraws
                        = downstream
                              .singlePlayerWorldDiagnosticNormalFactorRemovedDraws();
                    const std::uint32_t diagnosticGlobalAmbientDraws
                        = downstream
                              .singlePlayerWorldDiagnosticGlobalAmbientDraws();
                    const std::uint32_t diagnosticMaterialAmbientDraws
                        = downstream
                              .singlePlayerWorldDiagnosticMaterialAmbientDraws();
                    const std::uint32_t diagnosticAmbientEmissionDraws
                        = downstream
                              .singlePlayerWorldDiagnosticAmbientEmissionDraws();
                    const std::uint32_t diagnosticDirectionalDiffuseDraws
                        = downstream
                              .singlePlayerWorldDiagnosticDirectionalDiffuseDraws();
                    const std::uint32_t diagnosticPointLightPrimaryDraws
                        = downstream
                              .singlePlayerWorldDiagnosticPointLightPrimaryDraws();
                    if (!mReportedSinglePlayerWorldDiagnostic
                        && diagnosticDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticMaterialMarker(
                                diagnosticDraws, diagnosticRasterDraws,
                                diagnosticSourceTextureDraws,
                                diagnosticMaterialDraws,
                                resources.tes3mpRemoteActorDiagnosticTextureUploads));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_MATERIAL "
                            "schema=1 draws=%u raster_preserved=%u "
                            "source_texture_preserved=%u material_preserved=%u "
                            "texture_uploads=%u passed=1\n",
                            diagnosticDraws, diagnosticRasterDraws,
                            diagnosticSourceTextureDraws,
                            diagnosticMaterialDraws,
                            resources.tes3mpRemoteActorDiagnosticTextureUploads);
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnostic = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticBounds
                        && diagnosticBoundsDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticBoundsMarker(
                                singlePlayerWorldDraws, diagnosticBoundsDraws,
                                downstream.singlePlayerWorldDiagnosticBoundsIndexedDraws(),
                                downstream.singlePlayerWorldDiagnosticBoundsVertices(),
                                downstream.singlePlayerWorldDiagnosticBoundsElements()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_BOUNDS "
                            "schema=1 draws=%u transformed=%u indexed=%u "
                            "vertices=%llu elements=%llu passed=1\n",
                            singlePlayerWorldDraws, diagnosticBoundsDraws,
                            downstream.singlePlayerWorldDiagnosticBoundsIndexedDraws(),
                            static_cast<unsigned long long>(
                                downstream.singlePlayerWorldDiagnosticBoundsVertices()),
                            static_cast<unsigned long long>(
                                downstream.singlePlayerWorldDiagnosticBoundsElements()));
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticBounds = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticTriangle
                        && diagnosticTriangleDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticTriangleMarker(
                                singlePlayerWorldDraws, diagnosticTriangleDraws,
                                downstream.singlePlayerWorldDiagnosticTriangleUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_TRIANGLE "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 passed=1\n",
                            singlePlayerWorldDraws, diagnosticTriangleDraws,
                            downstream.singlePlayerWorldDiagnosticTriangleUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticTriangle = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticUnlit
                        && diagnosticUnlitDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticUnlitMarker(
                                singlePlayerWorldDraws, diagnosticUnlitDraws,
                                downstream.singlePlayerWorldDiagnosticUnlitUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_UNLIT "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "program=ui_textured passed=1\n",
                            singlePlayerWorldDraws, diagnosticUnlitDraws,
                            downstream.singlePlayerWorldDiagnosticUnlitUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticUnlit = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticWorldVertex
                        && diagnosticWorldVertexDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticWorldVertexMarker(
                                singlePlayerWorldDraws,
                                diagnosticWorldVertexDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticWorldVertexUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_WORLD_VERTEX "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=world_lit "
                            "fragment_program=constant_magenta passed=1\n",
                            singlePlayerWorldDraws, diagnosticWorldVertexDraws,
                            downstream
                                .singlePlayerWorldDiagnosticWorldVertexUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticWorldVertex = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticLighting
                        && diagnosticLightingDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticLightingMarker(
                                singlePlayerWorldDraws, diagnosticLightingDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticLightingUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_LIGHTING "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=world_lit "
                            "fragment_program=ui_textured varying=COLOR0 "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws, diagnosticLightingDraws,
                            downstream
                                .singlePlayerWorldDiagnosticLightingUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticLighting = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticColor0
                        && diagnosticColor0Draws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticColor0Marker(
                                singlePlayerWorldDraws, diagnosticColor0Draws,
                                downstream
                                    .singlePlayerWorldDiagnosticColor0Uploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_COLOR0 "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program="
                            "diagnostic_world_position_constant_color "
                            "fragment_program=ui_textured varying=COLOR0 "
                            "color=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws, diagnosticColor0Draws,
                            downstream
                                .singlePlayerWorldDiagnosticColor0Uploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticColor0 = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticVertexColor
                        && diagnosticVertexColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticVertexColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticVertexColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticVertexColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VERTEX_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program="
                            "diagnostic_world_position_vertex_color "
                            "fragment_program=ui_textured input_color=white "
                            "varying=COLOR0 output_mask=magenta "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticVertexColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticVertexColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticVertexColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticSignatureColor
                        && diagnosticSignatureColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticSignatureColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticSignatureColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticSignatureColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SIGNATURE_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program="
                            "diagnostic_world_signature_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "input_color=white varying=COLOR0 "
                            "output_mask=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticSignatureColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticSignatureColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticSignatureColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticInputColor
                        && diagnosticInputColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticInputColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticInputColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticInputColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_INPUT_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program="
                            "diagnostic_world_input_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "normal_factor=1 input_color=white varying=COLOR0 "
                            "output_mask=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticInputColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticInputColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticInputColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticViewPositionColor
                        && diagnosticViewPositionColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticViewPositionColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticViewPositionColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticViewPositionColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VIEW_POSITION_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program="
                            "diagnostic_world_view_position_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,COLOR0 "
                            "normal_factor=1 input_color=white varying=COLOR0 "
                            "output_mask=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticViewPositionColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticViewPositionColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticViewPositionColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticShadow0Color
                        && diagnosticShadow0ColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticShadow0ColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticShadow0ColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticShadow0ColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW0_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_shadow0_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,COLOR0 "
                            "shadow_outputs=1 normal_factor=1 input_color=white "
                            "varying=COLOR0 output_mask=magenta texture=white "
                            "passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticShadow0ColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticShadow0ColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticShadow0Color = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticShadow1Color
                        && diagnosticShadow1ColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticShadow1ColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticShadow1ColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticShadow1ColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW1_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_shadow1_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,COLOR0 "
                            "shadow_outputs=2 normal_factor=1 input_color=white "
                            "varying=COLOR0 output_mask=magenta texture=white "
                            "passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticShadow1ColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticShadow1ColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticShadow1Color = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticShadow2Color
                        && diagnosticShadow2ColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticShadow2ColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticShadow2ColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticShadow2ColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW2_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_shadow2_vertex_color "
                            "fragment_program=ui_textured "
                            "input_indices=0,1,2,3 signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0 "
                            "shadow_outputs=3 normal_factor=1 input_color=white "
                            "varying=COLOR0 output_mask=magenta texture=white "
                            "passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticShadow2ColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticShadow2ColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticShadow2Color = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticSecondaryColor
                        && diagnosticSecondaryColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticSecondaryColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticSecondaryColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticSecondaryColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SECONDARY_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_secondary_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "shadow_outputs=3 secondary_color=normal normal_factor=1 "
                            "input_color=white varying=COLOR0 output_mask=magenta "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticSecondaryColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticSecondaryColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticSecondaryColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticViewShadowsColor
                        && diagnosticViewShadowsColorDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticViewShadowsColorMarker(
                                singlePlayerWorldDraws,
                                diagnosticViewShadowsColorDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticViewShadowsColorUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_VIEW_SHADOWS_COLOR "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_view_shadows_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "shadow_outputs=3 shadow_space=view secondary_color=normal "
                            "normal_factor=1 input_color=white varying=COLOR0 "
                            "output_mask=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticViewShadowsColorDraws,
                            downstream
                                .singlePlayerWorldDiagnosticViewShadowsColorUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticViewShadowsColor = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticNormalFactorRemoved
                        && diagnosticNormalFactorRemovedDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticNormalFactorRemovedMarker(
                                singlePlayerWorldDraws,
                                diagnosticNormalFactorRemovedDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticNormalFactorRemovedUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_NORMAL_FACTOR_REMOVED "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_signature_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "shadow_outputs=3 shadow_space=view secondary_color=normal "
                            "normal_factor=removed input_color=white varying=COLOR0 "
                            "output_mask=magenta texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticNormalFactorRemovedDraws,
                            downstream
                                .singlePlayerWorldDiagnosticNormalFactorRemovedUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticNormalFactorRemoved = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticGlobalAmbient
                        && diagnosticGlobalAmbientDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticGlobalAmbientMarker(
                                singlePlayerWorldDraws,
                                diagnosticGlobalAmbientDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticGlobalAmbientUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_GLOBAL_AMBIENT "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_global_ambient_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "global_ambient=1,0,1 source=frame_state varying=COLOR0 "
                            "input_color=white texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticGlobalAmbientDraws,
                            downstream
                                .singlePlayerWorldDiagnosticGlobalAmbientUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticGlobalAmbient = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticMaterialAmbient
                        && diagnosticMaterialAmbientDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticMaterialAmbientMarker(
                                singlePlayerWorldDraws,
                                diagnosticMaterialAmbientDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticMaterialAmbientUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_MATERIAL_AMBIENT "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_material_ambient_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "global_ambient=1,0,1 material_ambient=1,0,1 "
                            "expression=materialAmbient*globalAmbient varying=COLOR0 "
                            "input_color=white texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticMaterialAmbientDraws,
                            downstream
                                .singlePlayerWorldDiagnosticMaterialAmbientUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticMaterialAmbient = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticAmbientEmission
                        && diagnosticAmbientEmissionDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticAmbientEmissionMarker(
                                singlePlayerWorldDraws,
                                diagnosticAmbientEmissionDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticAmbientEmissionUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_AMBIENT_EMISSION "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_ambient_emission_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "global_ambient=0,0,1 material_ambient=1,1,1 "
                            "material_emission=1,0,0 emissive_mult=1 "
                            "expression=saturate(materialAmbient*globalAmbient+materialEmission*emissiveMult) "
                            "expected=magenta varying=COLOR0 input_color=white "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticAmbientEmissionDraws,
                            downstream
                                .singlePlayerWorldDiagnosticAmbientEmissionUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticAmbientEmission = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticDirectionalDiffuse
                        && diagnosticDirectionalDiffuseDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticDirectionalDiffuseMarker(
                                singlePlayerWorldDraws,
                                diagnosticDirectionalDiffuseDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticDirectionalDiffuseUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_DIRECTIONAL_DIFFUSE "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_directional_diffuse_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "global_ambient=0,0,1 material_ambient=1,1,1 "
                            "material_emission=0,1,0 emissive_mult=1 "
                            "material_diffuse=1,1,1 light_position0=0,0,1 "
                            "light_diffuse0=1,0,0 view_normal=0,0,1 directional_dot=1 "
                            "expression=saturate(materialDiffuse*lightDiffuse0*saturate(dot(viewNormal,normalize(lightPosition0)))+materialAmbient*globalAmbient+materialEmission*emissiveMult) "
                            "expected=white varying=COLOR0 input_color=white "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticDirectionalDiffuseDraws,
                            downstream
                                .singlePlayerWorldDiagnosticDirectionalDiffuseUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticDirectionalDiffuse = true;
                    }
                    if (!mReportedSinglePlayerWorldDiagnosticPointLightPrimary
                        && diagnosticPointLightPrimaryDraws != 0)
                    {
                        static_cast<void>(
                            writeSinglePlayerWorldDiagnosticPointLightPrimaryMarker(
                                singlePlayerWorldDraws,
                                diagnosticPointLightPrimaryDraws,
                                downstream
                                    .singlePlayerWorldDiagnosticPointLightPrimaryUploads()));
                        std::printf(
                            "OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_POINT_LIGHT_PRIMARY "
                            "schema=1 draws=%u submitted=%u uploads=%u "
                            "vertices=3 elements=3 indexed=1 "
                            "vertex_program=diagnostic_world_point_light_primary_vertex_color "
                            "fragment_program=ui_textured input_indices=0,1,2,3 "
                            "signature_match=1 "
                            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
                            "global_ambient=0,0,0 material_ambient=1,1,1 "
                            "material_emission=0,0,1 emissive_mult=1 "
                            "material_diffuse=1,1,1 point_light_count=2 "
                            "light_diffuse0=0,0,0 light_position1=0,0,1 "
                            "light_ambient1=0,1,0 light_diffuse1=1,0,0 "
                            "light_attenuation1=1,0,0,100 index1_active=1 "
                            "indices2_7_active=0 loop=literal_indices_1_7 "
                            "active=saturate(pointLightCount-index) "
                            "point_dot_min_gt=0.94 influence=1 "
                            "expression=pointDiffuse+pointAmbient+materialEmission*emissiveMult "
                            "expected=white varying=COLOR0 input_color=white "
                            "texture=white passed=1\n",
                            singlePlayerWorldDraws,
                            diagnosticPointLightPrimaryDraws,
                            downstream
                                .singlePlayerWorldDiagnosticPointLightPrimaryUploads());
                        std::fflush(stdout);
                        mReportedSinglePlayerWorldDiagnosticPointLightPrimary = true;
                    }
                    static_cast<void>(writeSinglePlayerWorldMarker(
                        SinglePlayerWorldReadyMarkerPath, "present",
                        singlePlayerWorldDraws,
                        downstream.singlePlayerWorldFirstSequence(),
                        downstream.singlePlayerWorldFirstProjectionHash()));
                    std::printf(
                        "OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_RENDER schema=1 "
                        "phase=present draws=%u first_sequence=%llu "
                        "first_projection_hash=%016llx passed=1\n",
                        singlePlayerWorldDraws,
                        static_cast<unsigned long long>(
                            downstream.singlePlayerWorldFirstSequence()),
                        static_cast<unsigned long long>(
                            downstream.singlePlayerWorldFirstProjectionHash()));
                    std::fflush(stdout);
                    mReportedSinglePlayerWorldReady = true;
                }
                if (!mReportedObservation
                    && (mLastExtraction.leavesVisited != 0
                        || mLastExtraction.leavesRejected != 0
                        || resources.drawsVisited != 0
                        || resources.bridgeRejections != 0
                        || resources.shaderRejections != 0))
                {
                    std::printf(
                        "OPENMW_PS3_NATIVE_WORLD_OBSERVATION schema=1 bins=%u "
                        "unsupported_bins=%u leaves=%u rejected=%u draws=%u "
                        "finite_visited=%u mapped=%u skipped=%u downstream=%u "
                        "resource_visited=%u submitted=%u resource_skipped=%u "
                        "bridge_rejections=%u shader_rejections=%u "
                        "last_bridge=%u last_program=%u last_resource=%u "
                        "program_sha=%.64s\n",
                        mLastExtraction.binsVisited, mLastExtraction.unsupportedBins,
                        mLastExtraction.leavesVisited, mLastExtraction.leavesRejected,
                        mLastExtraction.drawsEmitted, finiteStats.drawsVisited,
                        finiteStats.drawsMapped, finiteStats.drawsSkipped,
                        finiteStats.downstreamRejected, resources.drawsVisited,
                        resources.drawsSubmitted, resources.drawsSkipped,
                        resources.bridgeRejections, resources.shaderRejections,
                        static_cast<unsigned>(downstream.lastBridgeReason()),
                        static_cast<unsigned>(shaderSink.lastProgramMapping().status),
                        static_cast<unsigned>(mResourceSink->lastResourceStatus()),
                        shaderSink.lastProgramMapping()
                            .openmwPermutationSha256.data());
                    std::fflush(stdout);
                    mReportedObservation = true;
                }
                if (!mReportedWp967EnvironmentCensus
                    && (mLastExtraction.skyLeavesVisited != 0
                        || mLastExtraction.terrainBaseLeavesVisited != 0
                        || mLastExtraction.terrainBlendLeavesVisited != 0))
                {
                    std::printf(
                        "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS schema=1 "
                        "sky_leaves=%u sky_rejected=%u sky_emitted=%u "
                        "sky_resource_visited=%u sky_submitted=%u sky_last=%u "
                        "terrain_base_leaves=%u terrain_base_rejected=%u "
                        "terrain_base_emitted=%u terrain_base_resource_visited=%u "
                        "terrain_base_submitted=%u terrain_base_last=%u "
                        "terrain_blend_leaves=%u terrain_blend_rejected=%u "
                        "terrain_blend_emitted=%u terrain_blend_resource_visited=%u "
                        "terrain_blend_submitted=%u terrain_blend_last=%u\n",
                        mLastExtraction.skyLeavesVisited,
                        mLastExtraction.skyLeavesRejected,
                        mLastExtraction.skyDrawsEmitted,
                        resources.skyDrawsVisited,
                        resources.skyDrawsSubmitted,
                        static_cast<unsigned>(mLastExtraction.skyLastReject),
                        mLastExtraction.terrainBaseLeavesVisited,
                        mLastExtraction.terrainBaseLeavesRejected,
                        mLastExtraction.terrainBaseDrawsEmitted,
                        resources.terrainBaseDrawsVisited,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mLastExtraction.terrainBaseLastReject),
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        static_cast<unsigned>(
                            mLastExtraction.terrainBlendLastReject));
                    std::fflush(stdout);
                    mReportedWp967EnvironmentCensus = true;
                }
#if defined(__PSL1GHT__)
                static const bool wp968TerrainBaseDiagnostic = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp968-terrain-base-opaque.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp968TerrainBaseDiagnostic
                    && !mReportedWp968TerrainBaseCensus
                    && mLastExtraction.terrainBaseLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP968_TERRAIN_BASE_CENSUS schema=1 "
                        "leaves=%u rejected=%u emitted=%u last_bridge=%u "
                        "program_rejected=%u last_program=%u "
                        "program_sha=%.64s resource_visited=%u "
                        "resource_submitted=%u last_resource=%u "
                        "blend_leaves=%u blend_rejected=%u "
                        "blend_submitted=%u\n",
                        mLastExtraction.terrainBaseLeavesVisited,
                        mLastExtraction.terrainBaseLeavesRejected,
                        mLastExtraction.terrainBaseDrawsEmitted,
                        static_cast<unsigned>(
                            mLastExtraction.terrainBaseLastReject),
                        resources.terrainBaseProgramRejections,
                        static_cast<unsigned>(
                            resources.terrainBaseLastProgramStatus),
                        resources.terrainBaseLastProgramSha256.data(),
                        resources.terrainBaseDrawsVisited,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()),
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        resources.terrainBlendDrawsSubmitted);
                    std::fflush(stdout);
                    mReportedWp968TerrainBaseCensus = true;
                }
                static const bool wp969TerrainBlendDiagnostic = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp969-terrain-blend-contract.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp969TerrainBlendDiagnostic
                    && !mReportedWp969TerrainBlendContract
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP969_TERRAIN_BLEND_CONTRACT schema=1 "
                        "leaves=%u rejected=%u emitted=%u last_bridge=%u "
                        "program_rejected=%u last_program=%u "
                        "program_sha=%.64s active_units=0x%016llx "
                        "blend_mode=%u depth_compare=%u "
                        "resource_visited=%u resource_submitted=%u "
                        "base_submitted=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        static_cast<unsigned>(
                            mLastExtraction.terrainBlendLastReject),
                        resources.terrainBlendProgramRejections,
                        static_cast<unsigned>(
                            resources.terrainBlendLastProgramStatus),
                        resources.terrainBlendLastProgramSha256.data(),
                        static_cast<unsigned long long>(
                            resources.terrainBlendLastActiveTextureUnitMask),
                        static_cast<unsigned>(
                            resources.terrainBlendLastBlendMode),
                        static_cast<unsigned>(
                            resources.terrainBlendLastDepthCompare),
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted);
                    std::fflush(stdout);
                    mReportedWp969TerrainBlendContract = true;
                }
                static const bool wp970TerrainBlendNative = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp970-terrain-blend-native.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp970TerrainBlendNative
                    && !mReportedWp970TerrainBlendNative
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE schema=1 "
                        "leaves=%u bridge_rejected=%u emitted=%u "
                        "program=terrain_blend "
                        "program_sha=a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8 "
                        "active_units=0x0000000000000003 "
                        "diffuse_unit=0 blendmap_unit=1 "
                        "blend_mode=additive src=src_alpha dst=one "
                        "depth=equal resource_visited=%u resource_submitted=%u "
                        "base_submitted=%u last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp970TerrainBlendNative = true;
                }
                static const bool wp975TerrainBlendWriteNormals = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp975-terrain-blend-write-normals.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp975TerrainBlendWriteNormals
                    && !mReportedWp975TerrainBlendWriteNormals
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP975_TERRAIN_BLEND_WRITE_NORMALS schema=1 "
                        "program=terrain_blend "
                        "alias_sha=8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7 "
                        "write_normals=1 color_path_equivalent=1 "
                        "normal_mrt_published=0 leaves=%u bridge_rejected=%u "
                        "emitted=%u program_rejected=%u resource_visited=%u "
                        "resource_submitted=%u base_submitted=%u "
                        "last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendProgramRejections,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp975TerrainBlendWriteNormals = true;
                }
                static const bool wp976TerrainBlendSecondLayer = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp976-terrain-blend-second-layer.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp976TerrainBlendSecondLayer
                    && !mReportedWp976TerrainBlendSecondLayer
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER schema=1 "
                        "selected_layer=2 deeper_layers_fail_closed=1 "
                        "leaves=%u bridge_rejected=%u emitted=%u "
                        "program_rejected=%u resource_visited=%u "
                        "resource_submitted=%u base_submitted=%u "
                        "last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendProgramRejections,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp976TerrainBlendSecondLayer = true;
                }
                static const bool wp977TerrainBlendDeepCensus = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp977-terrain-blend-deep-census.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp977TerrainBlendDeepCensus
                    && !mReportedWp977TerrainBlendDeepCensus
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_CENSUS schema=1 "
                        "expected_records=2 diagnostic_submissions=0 "
                        "leaves=%u bridge_rejected=%u emitted=%u "
                        "program_rejected=%u resource_visited=%u "
                        "resource_submitted=%u base_submitted=%u "
                        "last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendProgramRejections,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp977TerrainBlendDeepCensus = true;
                }
                static const bool wp978TerrainBlendThirdLayer = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp978-terrain-blend-third-layer.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp978TerrainBlendThirdLayer
                    && !mReportedWp978TerrainBlendThirdLayer
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER schema=1 "
                        "selected_layer=3 ordinal_four_selected=0 "
                        "leaves=%u bridge_rejected=%u emitted=%u "
                        "program_rejected=%u resource_visited=%u "
                        "resource_submitted=%u base_submitted=%u "
                        "last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendProgramRejections,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp978TerrainBlendThirdLayer = true;
                }
                static const bool wp979EnvironmentTransformCensus = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp979-environment-transform-census.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp979EnvironmentTransformCensus
                    && !mReportedWp979EnvironmentTransformCensus
                    && mLastExtraction.terrainBlendLeavesVisited != 0)
                {
                    std::printf(
                        "OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM_CENSUS "
                        "schema=1 expected_records=104 record_limit=256 "
                        "diagnostic_submissions=0 leaves=%u "
                        "bridge_rejected=%u emitted=%u program_rejected=%u "
                        "resource_visited=%u resource_submitted=%u "
                        "base_submitted=%u last_resource=%u\n",
                        mLastExtraction.terrainBlendLeavesVisited,
                        mLastExtraction.terrainBlendLeavesRejected,
                        mLastExtraction.terrainBlendDrawsEmitted,
                        resources.terrainBlendProgramRejections,
                        resources.terrainBlendDrawsVisited,
                        resources.terrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp979EnvironmentTransformCensus = true;
                }
                static const bool wp980OrthographicTerrainGuard = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp980-orthographic-terrain-guard.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp980OrthographicTerrainGuard
                    && !mReportedWp980OrthographicTerrainGuard
                    && resources.wp980OrthographicTerrainDrawsSuppressed >= 98
                    && resources.wp980PerspectiveTerrainDrawsSubmitted >= 6)
                {
                    std::printf(
                        "OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD_SUMMARY "
                        "schema=1 expected_unique=104 expected_suppressed=98 "
                        "expected_retained=6 diagnostic_submissions=0 "
                        "suppressed=%u suppressed_base=%u "
                        "suppressed_blend=%u retained=%u retained_base=%u "
                        "retained_blend=%u terrain_base_submitted=%u "
                        "terrain_blend_submitted=%u last_resource=%u\n",
                        resources.wp980OrthographicTerrainDrawsSuppressed,
                        resources.wp980OrthographicTerrainBaseDrawsSuppressed,
                        resources.wp980OrthographicTerrainBlendDrawsSuppressed,
                        resources.wp980PerspectiveTerrainDrawsSubmitted,
                        resources.wp980PerspectiveTerrainBaseDrawsSubmitted,
                        resources.wp980PerspectiveTerrainBlendDrawsSubmitted,
                        resources.terrainBaseDrawsSubmitted,
                        resources.terrainBlendDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp980OrthographicTerrainGuard = true;
                }
                static const bool wp982PostDoorMixedWGuard = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp982-post-door-mixed-w-guard.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                if (wp982PostDoorMixedWGuard
                    && !mReportedWp982PostDoorMixedWGuard
                    && resources.wp982PostDoorMixedWUniqueCandidates >= 16
                    && resources.wp982PostDoorMixedWDrawsSuppressed != 0)
                {
                    if (std::FILE* const marker = std::fopen(
                            "/dev_hdd0/tmp/"
                            "openmw_ps3_wp982_post_door_mixed_w_guard_armed.txt",
                            "wb"))
                    {
                        std::fprintf(marker,
                            "schema=1 unique=%u unique_candidates=%u "
                            "total_suppressed=%u armed=1\n",
                            resources.wp982UniqueDrawDecisions,
                            resources.wp982PostDoorMixedWUniqueCandidates,
                            resources.wp982PostDoorMixedWDrawsSuppressed);
                        static_cast<void>(std::fclose(marker));
                    }
                    std::printf(
                        "OPENMW_PS3_WP982_POST_DOOR_MIXED_W_GUARD_SUMMARY "
                        "schema=1 expected_initial=7 "
                        "expected_unique_candidates=16 "
                        "diagnostic_submissions=0 unique=%u initial_retained=%u "
                        "exterior=%u unique_candidates=%u total_suppressed=%u "
                        "retained=%u terrain_base_submitted=%u "
                        "terrain_blend_submitted=%u last_resource=%u\n",
                        resources.wp982UniqueDrawDecisions,
                        resources.wp982InitialCabinUniqueRetained,
                        resources.wp982PostDoorExteriorUniqueDecisions,
                        resources.wp982PostDoorMixedWUniqueCandidates,
                        resources.wp982PostDoorMixedWDrawsSuppressed,
                        resources.wp982PerspectiveWorldLitDrawsRetained,
                        resources.terrainBaseDrawsSubmitted,
                        resources.terrainBlendDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp982PostDoorMixedWGuard = true;
                }
                static const bool wp983PostDoorAllNegativeWGuard = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp983-post-door-all-negative-w-guard.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                static const bool wp983PostDoorAllNegativeWControl = [] {
                    std::FILE* const file = std::fopen(
                        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                        "wp983-post-door-all-negative-w-control.enabled",
                        "rb");
                    if (file == nullptr)
                        return false;
                    std::fclose(file);
                    return true;
                }();
                const bool wp983PostDoorAllNegativeWReady
                    = wp983PostDoorAllNegativeWGuard
                        ? resources.wp983PostDoorAllNegativeWDrawsSuppressed != 0
                        : (wp983PostDoorAllNegativeWControl
                            && resources.wp983PostDoorAllNegativeWCandidateRepeats
                                != 0
                            && resources.wp983PostDoorAllNegativeWDrawsSuppressed
                                == 0);
                const bool wp983CameraToggleComplete
                    = (wp983PostDoorAllNegativeWGuard
                        || wp983PostDoorAllNegativeWControl)
                    && fileExists(Wp983CameraToggleCompleteMarkerPath);
                if ((wp983PostDoorAllNegativeWGuard
                        || wp983PostDoorAllNegativeWControl)
                    && !mReportedWp983PostDoorAllNegativeWGuard
                    && resources.wp983PostDoorAllNegativeWUniqueCandidates == 1
                    && wp983CameraToggleComplete
                    && wp983PostDoorAllNegativeWReady)
                {
                    if (std::FILE* const marker = std::fopen(
                            "/dev_hdd0/tmp/"
                            "openmw_ps3_wp983_post_door_all_negative_w_guard_armed.txt",
                            "wb"))
                    {
                        std::fprintf(marker,
                            "schema=1 mode=%s unique=%u unique_candidates=%u "
                            "candidate_repeats=%u total_suppressed=%u armed=1\n",
                            wp983PostDoorAllNegativeWControl
                                ? "control" : "guard",
                            resources.wp983UniqueDrawDecisions,
                            resources.wp983PostDoorAllNegativeWUniqueCandidates,
                            resources.wp983PostDoorAllNegativeWCandidateRepeats,
                            resources.wp983PostDoorAllNegativeWDrawsSuppressed);
                        static_cast<void>(std::fclose(marker));
                    }
                    std::printf(
                        "OPENMW_PS3_WP983_POST_DOOR_ALL_NEGATIVE_W_GUARD_SUMMARY "
                        "schema=1 expected_initial=7 "
                        "expected_unique_candidates=1 "
                        "diagnostic_submissions=0 mode=%s unique=%u "
                        "initial_retained=%u "
                        "exterior=%u unique_candidates=%u total_suppressed=%u "
                        "candidate_repeats=%u "
                        "retained=%u terrain_base_submitted=%u "
                        "terrain_blend_submitted=%u last_resource=%u\n",
                        wp983PostDoorAllNegativeWControl
                            ? "control" : "guard",
                        resources.wp983UniqueDrawDecisions,
                        resources.wp983InitialCabinUniqueRetained,
                        resources.wp983PostDoorExteriorUniqueDecisions,
                        resources.wp983PostDoorAllNegativeWUniqueCandidates,
                        resources.wp983PostDoorAllNegativeWDrawsSuppressed,
                        resources.wp983PostDoorAllNegativeWCandidateRepeats,
                        resources.wp983PerspectiveWorldLitDrawsRetained,
                        resources.terrainBaseDrawsSubmitted,
                        resources.terrainBlendDrawsSubmitted,
                        static_cast<unsigned>(
                            mResourceSink->lastResourceStatus()));
                    std::fflush(stdout);
                    mReportedWp983PostDoorAllNegativeWGuard = true;
                }
#endif
                if (!mReportedActive && mLastExtraction.passed
                    && !mLastExtraction.aborted && resources.drawsSubmitted != 0
                    && resources.geometryUploads != 0)
                {
                    static_cast<void>(writeNativeWorldActiveMarker(
                        mLastExtraction.leavesVisited, mLastExtraction.drawsEmitted,
                        finiteStats.drawsMapped, resources.drawsSubmitted,
                        resources.geometryUploads));
                    std::printf(
                        "OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=%u draws=%u "
                        "mapped=%u submitted=%u geometry_uploads=%u\n",
                        mLastExtraction.leavesVisited, mLastExtraction.drawsEmitted,
                        finiteStats.drawsMapped, resources.drawsSubmitted,
                        resources.geometryUploads);
                    std::printf(
                        "OPENMW_PS3_NATIVE_RESOURCE_CACHE schema=1 "
                        "geometry_capacity=%u geometry_span=%u "
                        "geometry_lookup_slots=%llu geometry_residents=%u "
                        "geometry_front_slots=%u geometry_front_lookups=%u "
                        "geometry_front_hits=%u "
                        "texture_capacity=%u texture_span=%u "
                        "texture_lookup_slots=%llu texture_residents=%u "
                        "texture_front_slots=%u texture_front_lookups=%u "
                        "texture_front_hits=%u bounded_prefix=1 "
                        "validated_front_cache=1\n",
                        static_cast<unsigned>(
                            OsgNativeResourceSink::MaxGeometryResidents),
                        resources.geometryLookupMaximumSpan,
                        static_cast<unsigned long long>(
                            resources.geometryLookupSlots),
                        resources.geometryResidents,
                        static_cast<unsigned>(
                            OsgNativeResourceSink::GeometryFrontSlots),
                        resources.geometryFrontLookups,
                        resources.geometryFrontHits,
                        static_cast<unsigned>(
                            OsgNativeResourceSink::MaxTextureResidents),
                        resources.textureLookupMaximumSpan,
                        static_cast<unsigned long long>(
                            resources.textureLookupSlots),
                        resources.textureResidents,
                        static_cast<unsigned>(
                            OsgNativeResourceSink::TextureFrontSlots),
                        resources.textureFrontLookups,
                        resources.textureFrontHits);
                    std::fflush(stdout);
                    mReportedActive = true;
                }
                if (!mReportedTes3mpRemoteActor
                    && resources.tes3mpRemoteActorDrawsSubmitted != 0)
                {
                    static_cast<void>(
                        writeTes3mpRemoteActorRenderMarker(resources));
                    std::printf(
                        "OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER schema=1 "
                        "visited=%u submitted=%u geometry_uploads=%u passed=1\n",
                        resources.tes3mpRemoteActorDrawsVisited,
                        resources.tes3mpRemoteActorDrawsSubmitted,
                        resources.geometryUploads);
                    std::fflush(stdout);
                    mReportedTes3mpRemoteActor = true;
                }
                if (!mReportedTes3mpRemoteActorUpdated
                    && resources.tes3mpRemoteActorUpdatedWorldDrawsSubmitted
                        != 0
                    && (!startup.tes3mpRemoteActorAb
                        || resources.tes3mpRemoteActorDiagnosticDrawsSubmitted
                            != 0))
                {
                    static_cast<void>(
                        writeTes3mpRemoteActorUpdatedRenderMarker(resources));
                    std::printf(
                        "OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1 "
                        "visited=%u submitted=%u geometry_uploads=%u passed=1 "
                        "first_sequence=%llu first_matrix_hash=%016llx "
                        "first_projection_hash=%016llx diagnostic_draws=%u "
                        "diagnostic_texture_uploads=%u "
                        "diagnostic_raster_preserved_draws=%u "
                        "diagnostic_source_texture_draws=%u "
                        "diagnostic_material_preserved_draws=%u\n",
                        resources.tes3mpRemoteActorUpdatedDrawsVisited,
                        resources.tes3mpRemoteActorUpdatedDrawsSubmitted,
                        resources.geometryUploads,
                        static_cast<unsigned long long>(
                            resources.tes3mpRemoteActorUpdatedFirstSequence),
                        static_cast<unsigned long long>(
                            resources.tes3mpRemoteActorUpdatedFirstMatrixHash),
                        static_cast<unsigned long long>(
                            resources.tes3mpRemoteActorUpdatedFirstProjectionHash),
                        resources.tes3mpRemoteActorDiagnosticDrawsSubmitted,
                        resources.tes3mpRemoteActorDiagnosticTextureUploads,
                        resources
                            .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted,
                        resources
                            .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted,
                        resources
                            .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted);
                    std::fflush(stdout);
                    mReportedTes3mpRemoteActorUpdated = true;
                }
            }

            void releaseResources()
            {
                std::lock_guard lock(mMutex);
                mResourceSink.reset();
                mBackend = nullptr;
                mFrameGraph = nullptr;
                mBindingGeneration = 0;
                mProgramCache.clear();
                nativeShadowHandoffRegistry().clear();
                mLastExtraction = {};
                mReportedActive = false;
                mReportedCallback = false;
                mReportedObservation = false;
                mReportedWp967EnvironmentCensus = false;
                mReportedWp968TerrainBaseCensus = false;
                mReportedWp969TerrainBlendContract = false;
                mReportedWp970TerrainBlendNative = false;
                mReportedWp975TerrainBlendWriteNormals = false;
                mReportedWp976TerrainBlendSecondLayer = false;
                mReportedWp977TerrainBlendDeepCensus = false;
                mReportedWp978TerrainBlendThirdLayer = false;
                mReportedWp979EnvironmentTransformCensus = false;
                mReportedWp980OrthographicTerrainGuard = false;
                mReportedWp982PostDoorMixedWGuard = false;
                mReportedWp983PostDoorAllNegativeWGuard = false;
                mReportedTes3mpRemoteActor = false;
                mReportedTes3mpRemoteActorUpdated = false;
                mReportedTes3mpRemoteActorSuppressed = false;
                mReportedSinglePlayerWorldReady = false;
                mReportedSinglePlayerWorldSuppressed = false;
                mReportedSinglePlayerWorldDiagnostic = false;
                mReportedSinglePlayerWorldDiagnosticBounds = false;
                mReportedSinglePlayerWorldDiagnosticTriangle = false;
                mReportedSinglePlayerWorldDiagnosticUnlit = false;
                mReportedSinglePlayerWorldDiagnosticWorldVertex = false;
                mReportedSinglePlayerWorldDiagnosticLighting = false;
                mReportedSinglePlayerWorldDiagnosticColor0 = false;
                mReportedSinglePlayerWorldDiagnosticVertexColor = false;
                mReportedSinglePlayerWorldDiagnosticSignatureColor = false;
                mReportedSinglePlayerWorldDiagnosticInputColor = false;
                mReportedSinglePlayerWorldDiagnosticViewPositionColor = false;
                mReportedSinglePlayerWorldDiagnosticShadow0Color = false;
                mReportedSinglePlayerWorldDiagnosticShadow1Color = false;
                mReportedSinglePlayerWorldDiagnosticShadow2Color = false;
                mReportedSinglePlayerWorldDiagnosticSecondaryColor = false;
                mReportedSinglePlayerWorldDiagnosticViewShadowsColor = false;
                mReportedSinglePlayerWorldDiagnosticNormalFactorRemoved = false;
                mReportedSinglePlayerWorldDiagnosticGlobalAmbient = false;
                mReportedSinglePlayerWorldDiagnosticMaterialAmbient = false;
                mReportedSinglePlayerWorldDiagnosticAmbientEmission = false;
                mReportedSinglePlayerWorldDiagnosticDirectionalDiffuse = false;
                mReportedSinglePlayerWorldDiagnosticPointLightPrimary = false;
                mSinglePlayerWorldStableFrames = 0;
                mSinglePlayerWorldLastDraws = 0;
            }

            NativeWorldResourceCacheClear clearResourceCache()
            {
                std::lock_guard lock(mMutex);
                NativeWorldResourceCacheClear result;
                if (!mResourceSink)
                    return result;
                const NativeResourceSinkStats before = mResourceSink->stats();
                result.sinkPresent = true;
                result.geometryResidents = before.geometryResidents;
                result.textureResidents = before.textureResidents;
                result.geometryNativeBytes = before.residentGeometryBytes;
                result.textureNativeBytes = before.residentTextureBytes;
                mResourceSink->clear();
                mProgramCache.clear();
                const Renderer::NativeFrameLifecycleBinding frameBinding
                    = Renderer::nativeFrameLifecycleBinding();
                if (frameBinding.lifecycle != nullptr)
                {
                    result.transientReadbackBytes
                        = frameBinding.lifecycle->releaseTransientReadback();
                    result.transientReadbackReleased
                        = result.transientReadbackBytes != 0;
                }
                return result;
            }

        protected:
            ~NativeWorldDrawCallback() override = default;

        private:
            bool synchronizeBackend()
            {
                const Renderer::NativeWorldBackendBinding binding
                    = Renderer::nativeWorldBackendBinding();
                if (binding.generation == mBindingGeneration)
                    return mResourceSink != nullptr && mFrameGraph != nullptr;

                mResourceSink.reset();
                mBackend = binding.backend;
                mFrameGraph = binding.frameGraph;
                mBindingGeneration = binding.generation;
                mProgramCache.clear();
                mReportedActive = false;
                mReportedCallback = false;
                mReportedObservation = false;
                mReportedWp970TerrainBlendNative = false;
                mReportedWp975TerrainBlendWriteNormals = false;
                mReportedWp976TerrainBlendSecondLayer = false;
                mReportedWp977TerrainBlendDeepCensus = false;
                mReportedWp978TerrainBlendThirdLayer = false;
                mReportedWp979EnvironmentTransformCensus = false;
                mReportedWp980OrthographicTerrainGuard = false;
                mReportedWp982PostDoorMixedWGuard = false;
                mReportedWp983PostDoorAllNegativeWGuard = false;
                mReportedTes3mpRemoteActor = false;
                mReportedTes3mpRemoteActorUpdated = false;
                mReportedTes3mpRemoteActorSuppressed = false;
                mReportedSinglePlayerWorldReady = false;
                mReportedSinglePlayerWorldSuppressed = false;
                mReportedSinglePlayerWorldDiagnostic = false;
                mReportedSinglePlayerWorldDiagnosticBounds = false;
                mReportedSinglePlayerWorldDiagnosticTriangle = false;
                mReportedSinglePlayerWorldDiagnosticUnlit = false;
                mReportedSinglePlayerWorldDiagnosticWorldVertex = false;
                mReportedSinglePlayerWorldDiagnosticLighting = false;
                mReportedSinglePlayerWorldDiagnosticColor0 = false;
                mReportedSinglePlayerWorldDiagnosticVertexColor = false;
                mReportedSinglePlayerWorldDiagnosticSignatureColor = false;
                mReportedSinglePlayerWorldDiagnosticInputColor = false;
                mReportedSinglePlayerWorldDiagnosticViewPositionColor = false;
                mReportedSinglePlayerWorldDiagnosticShadow0Color = false;
                mReportedSinglePlayerWorldDiagnosticShadow1Color = false;
                mReportedSinglePlayerWorldDiagnosticShadow2Color = false;
                mReportedSinglePlayerWorldDiagnosticSecondaryColor = false;
                mReportedSinglePlayerWorldDiagnosticViewShadowsColor = false;
                mReportedSinglePlayerWorldDiagnosticNormalFactorRemoved = false;
                mReportedSinglePlayerWorldDiagnosticGlobalAmbient = false;
                mReportedSinglePlayerWorldDiagnosticMaterialAmbient = false;
                mReportedSinglePlayerWorldDiagnosticAmbientEmission = false;
                mReportedSinglePlayerWorldDiagnosticDirectionalDiffuse = false;
                mReportedSinglePlayerWorldDiagnosticPointLightPrimary = false;
                mSinglePlayerWorldStableFrames = 0;
                mSinglePlayerWorldLastDraws = 0;
                if (mBackend == nullptr || mFrameGraph == nullptr)
                    return false;
                try
                {
                    mResourceSink = std::make_unique<OsgNativeResourceSink>(*mBackend,
                        Renderer::NativeResourceBudget { 64U * 1024U * 1024U,
                            64U * 1024U * 1024U }, true);
                }
                catch (const std::bad_alloc&)
                {
                    mBackend = nullptr;
                    mFrameGraph = nullptr;
                    return false;
                }
                return true;
            }

            std::mutex mMutex;
            PrimitiveValidationCache mPrimitiveValidation;
            Renderer::NativeResourceBackend* mBackend = nullptr;
            Renderer::NativeWorldFrameGraph* mFrameGraph = nullptr;
            std::uint32_t mBindingGeneration = 0;
            // WP-110 records the compatibility shader sources. The PS3 OSG
            // build has no fixed-function GL surface and defaults its desktop
            // rewrite switches on, but the native backend consumes the finite
            // corpus directly and must hash the captured source signature.
            ProgramPermutationCache mProgramCache {
                ShaderSourceMode::CapturedCompatibility
            };
            std::unique_ptr<OsgNativeResourceSink> mResourceSink;
            ExtractionStats mLastExtraction {};
            bool mReportedActive = false;
            bool mReportedCallback = false;
            bool mReportedObservation = false;
            bool mReportedWp967EnvironmentCensus = false;
            bool mReportedWp968TerrainBaseCensus = false;
            bool mReportedWp969TerrainBlendContract = false;
            bool mReportedWp970TerrainBlendNative = false;
            bool mReportedWp975TerrainBlendWriteNormals = false;
            bool mReportedWp976TerrainBlendSecondLayer = false;
            bool mReportedWp977TerrainBlendDeepCensus = false;
            bool mReportedWp978TerrainBlendThirdLayer = false;
            bool mReportedWp979EnvironmentTransformCensus = false;
            bool mReportedWp980OrthographicTerrainGuard = false;
            bool mReportedWp982PostDoorMixedWGuard = false;
            bool mReportedWp983PostDoorAllNegativeWGuard = false;
            bool mReportedTes3mpRemoteActor = false;
            bool mReportedTes3mpRemoteActorUpdated = false;
            bool mReportedTes3mpRemoteActorSuppressed = false;
            bool mReportedSinglePlayerWorldReady = false;
            bool mReportedSinglePlayerWorldSuppressed = false;
            bool mReportedSinglePlayerWorldDiagnostic = false;
            bool mReportedSinglePlayerWorldDiagnosticBounds = false;
            bool mReportedSinglePlayerWorldDiagnosticTriangle = false;
            bool mReportedSinglePlayerWorldDiagnosticUnlit = false;
            bool mReportedSinglePlayerWorldDiagnosticWorldVertex = false;
            bool mReportedSinglePlayerWorldDiagnosticLighting = false;
            bool mReportedSinglePlayerWorldDiagnosticColor0 = false;
            bool mReportedSinglePlayerWorldDiagnosticVertexColor = false;
            bool mReportedSinglePlayerWorldDiagnosticSignatureColor = false;
            bool mReportedSinglePlayerWorldDiagnosticInputColor = false;
            bool mReportedSinglePlayerWorldDiagnosticViewPositionColor = false;
            bool mReportedSinglePlayerWorldDiagnosticShadow0Color = false;
            bool mReportedSinglePlayerWorldDiagnosticShadow1Color = false;
            bool mReportedSinglePlayerWorldDiagnosticShadow2Color = false;
            bool mReportedSinglePlayerWorldDiagnosticSecondaryColor = false;
            bool mReportedSinglePlayerWorldDiagnosticViewShadowsColor = false;
            bool mReportedSinglePlayerWorldDiagnosticNormalFactorRemoved = false;
            bool mReportedSinglePlayerWorldDiagnosticGlobalAmbient = false;
            bool mReportedSinglePlayerWorldDiagnosticMaterialAmbient = false;
            bool mReportedSinglePlayerWorldDiagnosticAmbientEmission = false;
            bool mReportedSinglePlayerWorldDiagnosticDirectionalDiffuse = false;
            bool mReportedSinglePlayerWorldDiagnosticPointLightPrimary = false;
            std::uint32_t mSinglePlayerWorldStableFrames = 0;
            std::uint32_t mSinglePlayerWorldLastDraws = 0;
        };

        std::mutex sBridgeMutex;
        osg::ref_ptr<osgUtil::RenderBin> sPrototype;
        osg::ref_ptr<NativeWorldDrawCallback> sCallback;
    }

    void drawNativeFirstPersonBin(osgUtil::RenderBin* bin, osg::RenderInfo& info,
        osgUtil::RenderLeaf*& previous)
    {
        osg::ref_ptr<NativeWorldDrawCallback> callback;
        {
            std::lock_guard lock(sBridgeMutex);
            callback = sCallback;
        }
        if (callback)
            callback->drawImplementation(bin, info, previous);
        else if (bin != nullptr && info.getState() != nullptr)
        {
            std::fprintf(stderr, "OPENMW_PS3_FIRST_PERSON_BRIDGE_UNAVAILABLE\n");
            const auto count = info.getState()->getDynamicObjectCount() != 0
                ? bin->computeNumberOfDynamicRenderLeaves() : 0U;
            for (unsigned int i = 0; i < count; ++i) info.getState()->decrementDynamicObjectCount();
        }
    }

    bool installNativeWorldBridge(osg::Node& sceneRoot)
    {
        std::lock_guard lock(sBridgeMutex);
        if (!sPrototype)
        {
            sCallback = new NativeWorldDrawCallback;
            sPrototype = new osgUtil::RenderBin;
            sPrototype->setDrawCallback(sCallback);
            osgUtil::RenderBin::addRenderBinPrototype(WorldRenderBinName, sPrototype);
        }
        routeToWorldRenderBin(*sceneRoot.getOrCreateStateSet());
        std::printf(
            "OPENMW_PS3_NATIVE_WORLD_BRIDGE schema=1 installed=1 routed=1\n");
        std::fflush(stdout);
        return sPrototype.valid() && sCallback.valid();
    }

    void shutdownNativeWorldBridge()
    {
        std::lock_guard lock(sBridgeMutex);
        if (sCallback)
            sCallback->releaseResources();
        if (sPrototype)
            osgUtil::RenderBin::removeRenderBinPrototype(sPrototype);
        sPrototype = nullptr;
        sCallback = nullptr;
    }

    NativeWorldResourceCacheClear clearNativeWorldResourceCache()
    {
        std::lock_guard lock(sBridgeMutex);
        return sCallback ? sCallback->clearResourceCache()
                         : NativeWorldResourceCacheClear {};
    }

    bool nativeWorldBridgeInstalled()
    {
        std::lock_guard lock(sBridgeMutex);
        return sPrototype.valid() && sCallback.valid();
    }
}
