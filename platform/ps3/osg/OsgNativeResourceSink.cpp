#include "OsgNativeResourceSink.hpp"
#include "../renderer/RenderWorkTiming.hpp"
#include "OsgConstantDiffuse.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <new>
#include <vector>

#include <osg/Image>
#include <osg/Material>
#include <osg/Texture2D>

#if defined(__PSL1GHT__)
#include <ppu-lv2.h>
#endif

namespace OpenMWPS3::OSG
{
    namespace
    {
        constexpr std::size_t RetainedTextureStagingBytes = 256U * 1024U;
#if defined(__PSL1GHT__)
        constexpr const char* Wp1000SkyNativeSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1000-sky-native.enabled";
        constexpr const char* Wp1000SkyNativeTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1000_sky_native.txt";
        constexpr const char* Wp1002SuppressCloudsSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1002-suppress-clouds.enabled";
        constexpr std::uint32_t Ps3LowMemoryCloudFloorBytes
            = 2U * 1024U * 1024U;
        constexpr std::uint32_t Ps3CloudTextureBytes
            = 1024U * 1024U;
        struct Ps3CloudMemoryInfo
        {
            std::uint32_t total;
            std::uint32_t available;
        };

        s32 queryPs3CloudMemory(Ps3CloudMemoryInfo* memory)
        {
            lv2syscall1(352, reinterpret_cast<std::uint64_t>(memory));
            return_to_user_prog(s32);
        }
        constexpr const char* Wp1003CloudContractSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1003-cloud-contract.enabled";
        constexpr const char* Wp1003CloudContractTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1003_cloud_contract.txt";
        constexpr const char* Wp1004CloudRasterCandidatesSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1004-cloud-raster-candidates.enabled";
        constexpr const char* Wp1004CloudRasterCandidatesTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1004_cloud_raster_candidates.txt";
        constexpr const char* Wp1005CloudFrontFaceTraceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1005-cloud-front-face-trace.enabled";
        constexpr const char* Wp1005CloudFrontFaceCompensationSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1005-cloud-front-face-compensation.enabled";
        constexpr const char* Wp1005CloudFrontFaceTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1005_cloud_front_face.txt";
        constexpr const char* Wp1105AtmosphereRasterCandidatesSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1105-atmosphere-raster-candidates.enabled";
        constexpr const char* Wp1105AtmosphereRasterCandidatesTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1105_atmosphere_raster_candidates.txt";
        constexpr const char* Wp1105PanoramaReadyPath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_ready.txt";
#endif
        constexpr const char* Wp1095TerrainBaseOutputTraceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1095-terrain-base-output-trace.enabled";
        constexpr const char* Wp1095TerrainBaseOutputTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1095_terrain_base_output_trace.txt";
        constexpr std::size_t Wp1095MaximumUniqueTerrainBaseDraws = 32;
        constexpr const char* Wp1102TerrainTexturePathSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1102-terrain-texture-path.enabled";
        constexpr const char* Wp1102TerrainWhiteTextureSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1102-terrain-white-texture.enabled";
        constexpr const char* Wp1102TerrainTexturePathTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1102_terrain_texture_path.txt";
        constexpr const char* Wp1115WaterCoverageSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1115-water-coverage.enabled";
        constexpr const char* Wp1116WaterDepthBypassSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1116-water-depth-bypass.enabled";
        constexpr std::size_t Wp971MaximumUniqueOrdinaryDraws = 128;
        constexpr const char* Wp971OrdinaryGeometryBoundarySentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp971-ordinary-geometry-boundary.enabled";
        constexpr const char* Wp971OrdinaryGeometryBoundaryTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp971_ordinary_geometry_boundary.txt";
        constexpr std::size_t Wp974MaximumUniqueProgramRejections = 64;
        constexpr const char* Wp974TerrainBlendCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp974-terrain-blend-rejection-census.enabled";
        constexpr const char* Wp974TerrainBlendCensusTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp974_terrain_blend_rejection_census.txt";
        constexpr std::size_t Wp979MaximumUniqueEnvironmentDraws = 256;
        constexpr const char* Wp979EnvironmentTransformCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp979-environment-transform-census.enabled";
        constexpr const char* Wp979EnvironmentTransformCensusTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp979_environment_transform_census.txt";
        constexpr std::size_t Wp980MaximumUniqueTerrainDecisions = 256;
        constexpr const char* Wp980OrthographicTerrainGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp980-orthographic-terrain-guard.enabled";
        constexpr const char* Wp980OrthographicTerrainGuardTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp980_orthographic_terrain_guard.txt";
        constexpr std::size_t Wp981MaximumUniquePerspectiveWorldLitDraws = 256;
        constexpr const char* Wp981PerspectiveWorldLitCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp981-perspective-worldlit-census.enabled";
        constexpr const char* Wp981PerspectiveWorldLitCensusTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp981_perspective_worldlit_census.txt";
        constexpr std::size_t Wp982MaximumUniquePerspectiveWorldLitDecisions = 256;
        constexpr const char* Wp982PostDoorMixedWGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp982-post-door-mixed-w-guard.enabled";
        constexpr const char* Wp982PostDoorMixedWGuardTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp982_post_door_mixed_w_guard.txt";
        constexpr std::size_t Wp983MaximumUniquePerspectiveWorldLitDecisions = 256;
        constexpr const char* Wp983PostDoorAllNegativeWGuardSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp983-post-door-all-negative-w-guard.enabled";
        constexpr const char* Wp983PostDoorAllNegativeWControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp983-post-door-all-negative-w-control.enabled";
        constexpr const char* Wp983PostDoorAllNegativeWGuardTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp983_post_door_all_negative_w_guard.txt";
        constexpr const char* Wp984MatrixConventionAnchorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp984-matrix-convention-anchor.enabled";
        constexpr const char* Wp984MatrixConventionAnchorTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp984_matrix_convention_anchor.txt";
        constexpr const char* Wp985ContributionAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp985-contribution-atlas.enabled";
        constexpr const char* Wp985ContributionAtlasTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp985_contribution_atlas.txt";
        constexpr const char* Wp985ContributionAtlasReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp985_contribution_atlas_ready.txt";
        constexpr const char* Wp986IdentityOverlaySentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp986-identity-overlay.enabled";
        constexpr const char* Wp986IdentityOverlayTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay.txt";
        constexpr const char* Wp986IdentityOverlayReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay_ready.txt";
        constexpr const char* Wp987DominantShapeSuppressionSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp987-dominant-shape-suppression.enabled";
        constexpr const char* Wp987DominantShapeControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp987-dominant-shape-control.enabled";
        constexpr const char* Wp987DominantShapeSuppressionTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp987_dominant_shape_suppression.txt";
        constexpr const char* Wp987DominantShapeSuppressionReadyMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp987_dominant_shape_suppression_ready.txt";
        constexpr std::uint32_t Wp987TargetVertexCount = 3004;
        constexpr std::uint32_t Wp987TargetTriangleCount = 2509;
        struct Wp987DominantShapeFrameState
        {
            std::uint64_t sequence = 0;
            std::uint32_t traversal = 0;
            std::uint64_t meshIdentity = 0;
            std::uint64_t primitiveIdentity = 0;
            NativeResourceHandle geometry = InvalidNativeResource;
            std::uint32_t vertexCount = 0;
            std::uint32_t triangleCount = 0;
            std::size_t observed = 0;
            std::size_t matched = 0;
            std::size_t suppressed = 0;
            std::size_t nonTargetSubmitted = 0;
            std::size_t targetSubmitted = 0;
            std::uint16_t epoch = 0;
        };

        enum class Wp987DominantShapeMode : std::uint8_t
        {
            Disabled,
            Control,
            Suppress,
        };

        Wp987DominantShapeFrameState& wp987DominantShapeFrameState()
        {
            static Wp987DominantShapeFrameState State;
            return State;
        }
        constexpr const char* Wp983CameraToggleCompleteMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp983_camera_toggle_complete.txt";
        constexpr const char* Wp961DoorTransitionReadbackMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_readback.txt";
        constexpr std::uint16_t Wp985AtlasColumns = 8;
        constexpr std::uint16_t Wp985AtlasRows = 8;
        constexpr std::uint16_t Wp985AtlasTileWidth = 160;
        constexpr std::uint16_t Wp985AtlasTileHeight = 90;
        constexpr std::uint16_t Wp985AtlasFrameHeight = 720;
        constexpr std::size_t Wp985MinimumAtlasEntries = 10;
        struct Wp986IdentityTarget
        {
            std::uint32_t vertices;
            std::uint32_t triangles;
            std::uint8_t occurrence;
            std::uint8_t expectedOccurrences;
            const char* color;
        };
        constexpr std::array<Wp986IdentityTarget, 8> Wp986IdentityTargets {{
            { 129, 183, 0, 1, "red" },
            { 175, 296, 0, 2, "green" },
            { 32, 32, 0, 1, "blue" },
            { 134, 180, 0, 1, "yellow" },
            { 3004, 2509, 0, 1, "cyan" },
            { 8, 4, 1, 2, "magenta" },
            { 175, 296, 1, 2, "white" },
            { 932, 987, 0, 1, "orange" },
        }};
        constexpr std::array<float, 16> Wp984MatrixConventionModelView {
            0.675f, -0.781f, 0.f, 0.287f,
            0.707f, 0.440f, 0.f, -0.114f,
            0.f, 0.f, 1.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };
        constexpr std::array<float, 16> Wp984MatrixConventionProjection {
            0.965f, -0.209f, 0.f, -0.423f,
            0.030f, 0.870f, 0.f, 0.531f,
            0.f, 0.f, 0.386f, 0.068f,
            0.593f, 0.511f, 0.f, 1.f,
        };
        constexpr std::array<std::array<float, 4>, 3>
            Wp984MatrixConventionVertices {{
                { -0.25f, -0.22f, 0.f, 1.f },
                { 0.25f, -0.22f, 0.f, 1.f },
                { 0.f, 0.28f, 0.f, 1.f },
            }};

        struct Wp971OrdinaryDrawKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t primitive = 0;
            std::uint64_t camera = 0;
            std::uint32_t traversal = 0;
        };

        struct Wp979EnvironmentDrawKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t primitive = 0;
            std::uint32_t traversal = 0;
            EnvironmentRouteCategory route = EnvironmentRouteCategory::None;
        };

        struct Wp981PerspectiveWorldLitKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t primitive = 0;
            bool postDoorExterior = false;
        };

        struct Wp982PerspectiveWorldLitKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t primitive = 0;
            bool postDoorExterior = false;
            bool mixedW = false;
            std::uint32_t ordinal = 0;
            std::uint32_t phaseOrdinal = 0;
        };

        struct Wp982PostDoorMixedWDecision
        {
            bool enabled = false;
            bool unique = false;
            bool armed = false;
            bool postDoorExterior = false;
            bool mixedW = false;
            bool suppress = false;
            std::uint32_t ordinal = 0;
            std::uint32_t phaseOrdinal = 0;
            std::uint32_t referenced = 0;
            std::uint32_t positiveW = 0;
            std::uint32_t negativeW = 0;
            std::uint32_t nearZeroW = 0;
        };

        struct Wp983PerspectiveWorldLitKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t primitive = 0;
            bool postDoorExterior = false;
            bool allNegativeW = false;
            std::uint32_t ordinal = 0;
            std::uint32_t phaseOrdinal = 0;
        };

        enum class Wp983PostDoorAllNegativeWMode : std::uint8_t
        {
            Disabled,
            Control,
            Guard,
        };

        struct Wp983PostDoorAllNegativeWDecision
        {
            bool enabled = false;
            bool unique = false;
            bool armed = false;
            bool postDoorExterior = false;
            bool allNegativeW = false;
            bool control = false;
            bool candidateRepeat = false;
            bool suppress = false;
            std::uint32_t ordinal = 0;
            std::uint32_t phaseOrdinal = 0;
            std::uint32_t referenced = 0;
            std::uint32_t positiveW = 0;
            std::uint32_t negativeW = 0;
            std::uint32_t nearZeroW = 0;
        };

        bool wp971OrdinaryGeometryBoundaryEnabled()
        {
            static const bool Enabled = []
            {
                std::FILE* const sentinel
                    = std::fopen(Wp971OrdinaryGeometryBoundarySentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
        }

        bool wp974TerrainBlendCensusEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel
                    = std::fopen(Wp974TerrainBlendCensusSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp979EnvironmentTransformCensusEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp979EnvironmentTransformCensusSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp980OrthographicTerrainGuardEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp980OrthographicTerrainGuardSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp981PerspectiveWorldLitCensusEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp981PerspectiveWorldLitCensusSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1095TerrainBaseOutputTraceEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp1095TerrainBaseOutputTraceSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1102TerrainTexturePathEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp1102TerrainTexturePathSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1102TerrainWhiteTextureEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp1102TerrainWhiteTextureSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1115WaterCoverageEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp1115WaterCoverageSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1116WaterDepthBypassEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp1116WaterDepthBypassSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        void traceWp1102TerrainDecodedTexture(const ResolvedDraw& draw,
            const TextureLoweringPlan& plan,
            const std::span<const std::uint32_t> pixels)
        {
            if (!wp1102TerrainTexturePathEnabled()
                || draw.environmentRoute != EnvironmentRouteCategory::TerrainBase
                || pixels.empty())
            {
                return;
            }

            std::array<std::uint8_t, 4> minimum { 255, 255, 255, 255 };
            std::array<std::uint8_t, 4> maximum { 0, 0, 0, 0 };
            std::array<std::uint64_t, 4> sum {};
            std::uint64_t black = 0;
            std::uint64_t opaque = 0;
            std::uint64_t hash = 1469598103934665603ULL;
            for (const std::uint32_t pixel : pixels)
            {
                const std::array<std::uint8_t, 4> channels {{
                    static_cast<std::uint8_t>((pixel >> 24U) & 0xffU),
                    static_cast<std::uint8_t>((pixel >> 16U) & 0xffU),
                    static_cast<std::uint8_t>((pixel >> 8U) & 0xffU),
                    static_cast<std::uint8_t>(pixel & 0xffU),
                }};
                for (std::size_t index = 0; index < channels.size(); ++index)
                {
                    minimum[index] = std::min(minimum[index], channels[index]);
                    maximum[index] = std::max(maximum[index], channels[index]);
                    sum[index] += channels[index];
                }
                black += channels[1] == 0 && channels[2] == 0
                    && channels[3] == 0 ? 1U : 0U;
                opaque += channels[0] == 255 ? 1U : 0U;
                hash ^= pixel;
                hash *= 1099511628211ULL;
            }
            const std::uint64_t count = pixels.size();
            const auto averageMilli = [&sum, count](const std::size_t index)
            {
                return (sum[index] * 1000U + count / 2U) / count;
            };
            static std::uint32_t ordinal = 0;
            ++ordinal;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP1102_TERRAIN_DECODED_TEXTURE schema=1 "
                    "ordinal=%u image=%016llx texture=%016llx "
                    "source_encoding=%u width=%u height=%u pitch=%u pixels=%u "
                    "a_min=%u a_max=%u r_min=%u r_max=%u g_min=%u g_max=%u "
                    "b_min=%u b_max=%u a_avg_milli=%llu r_avg_milli=%llu "
                    "g_avg_milli=%llu b_avg_milli=%llu black=%llu "
                    "nonblack=%llu opaque=%llu decoded_hash=%016llx\n",
                    ordinal,
                    static_cast<unsigned long long>(plan.imageIdentity),
                    static_cast<unsigned long long>(plan.textureIdentity),
                    static_cast<unsigned int>(plan.sourceEncoding),
                    plan.width, plan.height, plan.pitch,
                    static_cast<unsigned int>(pixels.size()),
                    minimum[0], maximum[0], minimum[1], maximum[1],
                    minimum[2], maximum[2], minimum[3], maximum[3],
                    static_cast<unsigned long long>(averageMilli(0)),
                    static_cast<unsigned long long>(averageMilli(1)),
                    static_cast<unsigned long long>(averageMilli(2)),
                    static_cast<unsigned long long>(averageMilli(3)),
                    static_cast<unsigned long long>(black),
                    static_cast<unsigned long long>(count - black),
                    static_cast<unsigned long long>(opaque),
                    static_cast<unsigned long long>(hash));
            };
            const char* const mode = ordinal == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp1102TerrainTexturePathTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        bool wp982PostDoorMixedWGuardEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp982PostDoorMixedWGuardSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        Wp983PostDoorAllNegativeWMode wp983PostDoorAllNegativeWMode()
        {
#if defined(__PSL1GHT__)
            static const Wp983PostDoorAllNegativeWMode Mode = []
            {
                std::FILE* const guard = std::fopen(
                    Wp983PostDoorAllNegativeWGuardSentinelPath, "rb");
                if (guard != nullptr)
                {
                    static_cast<void>(std::fclose(guard));
                    return Wp983PostDoorAllNegativeWMode::Guard;
                }
                std::FILE* const control = std::fopen(
                    Wp983PostDoorAllNegativeWControlSentinelPath, "rb");
                if (control != nullptr)
                {
                    static_cast<void>(std::fclose(control));
                    return Wp983PostDoorAllNegativeWMode::Control;
                }
                return Wp983PostDoorAllNegativeWMode::Disabled;
            }();
            return Mode;
#else
            return Wp983PostDoorAllNegativeWMode::Disabled;
#endif
        }

        bool wp984MatrixConventionAnchorEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp984MatrixConventionAnchorSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp985ContributionAtlasEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp985ContributionAtlasSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp986IdentityOverlayEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp986IdentityOverlaySentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        Wp987DominantShapeMode wp987DominantShapeMode()
        {
#if defined(__PSL1GHT__)
            static const Wp987DominantShapeMode Mode = []
            {
                std::FILE* const suppression = std::fopen(
                    Wp987DominantShapeSuppressionSentinelPath, "rb");
                std::FILE* const control = std::fopen(
                    Wp987DominantShapeControlSentinelPath, "rb");
                if (suppression != nullptr)
                    static_cast<void>(std::fclose(suppression));
                if (control != nullptr)
                    static_cast<void>(std::fclose(control));
                if ((suppression != nullptr) == (control != nullptr))
                    return Wp987DominantShapeMode::Disabled;
                return suppression != nullptr
                    ? Wp987DominantShapeMode::Suppress
                    : Wp987DominantShapeMode::Control;
            }();
            return Mode;
#else
            return Wp987DominantShapeMode::Disabled;
#endif
        }

        bool wp985CameraToggleComplete()
        {
#if defined(__PSL1GHT__)
            std::FILE* const marker
                = std::fopen(Wp983CameraToggleCompleteMarkerPath, "rb");
            if (marker == nullptr)
                return false;
            static_cast<void>(std::fclose(marker));
            return true;
#else
            return false;
#endif
        }

        bool wp985DoorTransitionReadbackCaptured()
        {
#if defined(__PSL1GHT__)
            std::FILE* const marker
                = std::fopen(Wp961DoorTransitionReadbackMarkerPath, "rb");
            if (marker == nullptr)
                return false;
            static_cast<void>(std::fclose(marker));
            return true;
#else
            return false;
#endif
        }

        std::uint32_t wp974FloatBits(float value)
        {
            std::uint32_t bits = 0;
            static_assert(sizeof(bits) == sizeof(value));
            std::memcpy(&bits, &value, sizeof(bits));
            return bits;
        }

        void traceWp974Matrix(std::FILE* output, const char* name,
            const std::array<float, 16>& matrix)
        {
            std::fprintf(output, " %s=", name);
            for (std::size_t index = 0; index < matrix.size(); ++index)
            {
                std::fprintf(output, "%s0x%08x", index == 0 ? "" : ",",
                    wp974FloatBits(matrix[index]));
            }
        }

        void traceWp974Material(
            std::FILE* output, const osg::Material* material)
        {
            const auto writeColor = [output](const char* name, const osg::Vec4& color)
            {
                std::fprintf(output,
                    " %s=0x%08x,0x%08x,0x%08x,0x%08x", name,
                    wp974FloatBits(color[0]), wp974FloatBits(color[1]),
                    wp974FloatBits(color[2]), wp974FloatBits(color[3]));
            };
            if (material == nullptr)
            {
                std::fprintf(output, " material_present=0");
                return;
            }
            std::fprintf(output, " material_present=1");
            writeColor("material_ambient",
                material->getAmbient(osg::Material::FRONT));
            writeColor("material_diffuse",
                material->getDiffuse(osg::Material::FRONT));
            writeColor("material_emission",
                material->getEmission(osg::Material::FRONT));
            writeColor("material_specular",
                material->getSpecular(osg::Material::FRONT));
            std::fprintf(output, " material_shininess=0x%08x",
                wp974FloatBits(material->getShininess(osg::Material::FRONT)));
        }

        struct Wp974ProgramRejectionKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t baseTexture = 0;
            std::uint64_t blendTexture = 0;
            Hash::Sha256Hex programSha256 {};
        };

        void traceWp974TerrainBlendProgramRejection(
            const ResolvedDraw& draw, const ProgramMapping& mapping)
        {
            if (!wp974TerrainBlendCensusEnabled()
                || draw.environmentRoute != EnvironmentRouteCategory::TerrainBlend)
                return;

            const Wp974ProgramRejectionKey key = {
                draw.meshIdentity, draw.textureIdentity,
                draw.blendTextureIdentity, mapping.openmwPermutationSha256,
            };
            static std::array<Wp974ProgramRejectionKey,
                Wp974MaximumUniqueProgramRejections> observed {};
            static std::size_t observedCount = 0;
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.baseTexture == key.baseTexture
                        && candidate.blendTexture == key.blendTexture
                        && candidate.programSha256 == key.programSha256;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            const osg::Image* const baseImage = draw.baseTexture != nullptr
                ? draw.baseTexture->getImage() : nullptr;
            const osg::Image* const blendImage = draw.blendTexture != nullptr
                ? draw.blendTexture->getImage() : nullptr;
            const char* const selectedName = mapping.permutation != nullptr
                ? mapping.permutation->name.data() : "none";
            const unsigned int selectedId = mapping.permutation != nullptr
                ? static_cast<unsigned int>(mapping.permutation->id) : 255U;
            const auto write = [&](std::FILE* output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP974_TERRAIN_BLEND_PROGRAM_REJECTION schema=1 "
                    "ordinal=%u reason=finite_mapper submitted=0 sequence=%llu "
                    "traversal=%u mesh=0x%llx program_status=%u "
                    "program_sha256=%s shader_count=%u selected_id=%u "
                    "selected_name=%s active_units=0x%llx "
                    "texture0_role=diffuse texture0=0x%llx texture0_width=%d "
                    "texture0_height=%d texture1_role=blend_map texture1=0x%llx "
                    "texture1_width=%d texture1_height=%d blend_mode=%u "
                    "depth_test=%u depth_compare=%u depth_write=%u "
                    "material=0x%llx",
                    static_cast<unsigned int>(observedCount),
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned int>(mapping.status),
                    mapping.openmwPermutationSha256.data(),
                    mapping.attachedShaders, selectedId, selectedName,
                    static_cast<unsigned long long>(draw.activeTextureUnitMask),
                    static_cast<unsigned long long>(draw.textureIdentity),
                    baseImage != nullptr ? baseImage->s() : 0,
                    baseImage != nullptr ? baseImage->t() : 0,
                    static_cast<unsigned long long>(draw.blendTextureIdentity),
                    blendImage != nullptr ? blendImage->s() : 0,
                    blendImage != nullptr ? blendImage->t() : 0,
                    static_cast<unsigned int>(draw.blendMode),
                    draw.depthTest ? 1U : 0U,
                    static_cast<unsigned int>(draw.depthCompare),
                    draw.depthWrite ? 1U : 0U,
                    static_cast<unsigned long long>(draw.materialIdentity));
                traceWp974Material(output, draw.material);
                traceWp974Matrix(output, "texture0_matrix", draw.textureMatrix);
                traceWp974Matrix(
                    output, "texture1_matrix", draw.blendTextureMatrix);
                std::fprintf(output, "\n");
            };
            std::FILE* const trace
                = std::fopen(Wp974TerrainBlendCensusTracePath, "ab");
            write(trace);
            if (trace != nullptr)
                static_cast<void>(std::fclose(trace));
            write(stdout);
            std::fflush(stdout);
        }

        std::array<float, 16> multiplyMatrix(const std::array<float, 16>& left,
            const std::array<float, 16>& right)
        {
            std::array<float, 16> result {};
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t column = 0; column < 4; ++column)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                    {
                        result[row * 4 + column] += left[row * 4 + inner]
                            * right[inner * 4 + column];
                    }
                }
            }
            return result;
        }

#if defined(__PSL1GHT__)
        bool wp1002CloudPassSuppressed()
        {
            static const bool suppressed = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp1002SuppressCloudsSentinelPath, "rb");
                if (sentinel != nullptr)
                {
                    static_cast<void>(std::fclose(sentinel));
                    std::printf(
                        "OPENMW_PS3_WP1002_SKY_PASS_FILTER schema=1 "
                        "suppress_clouds=1\n");
                    std::fflush(stdout);
                    return true;
                }

                Ps3CloudMemoryInfo memory {};
                const s32 result = queryPs3CloudMemory(&memory);
                if (result != 0
                    || memory.available >= Ps3LowMemoryCloudFloorBytes)
                    return false;

                std::printf(
                    "OPENMW_PS3_LOW_MEMORY_CLOUD_POLICY schema=1 "
                    "result=suppress available=%u floor=%u texture_bytes=%u "
                    "repeated_allocation_attempt=0\n",
                    memory.available, Ps3LowMemoryCloudFloorBytes,
                    Ps3CloudTextureBytes);
                std::fflush(stdout);
                return true;
            }();
            return suppressed;
        }

        void traceWp1000SkyNativeSubmission(const ResolvedDraw& draw,
            const GeometryLoweringPlan& geometry,
            const TextureLoweringPlan& texture,
            const NativeDrawPacket& packet)
        {
            if (packet.program != ShaderPack::ProgramId::Sky)
                return;
            static const bool enabled = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp1000SkyNativeSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP1000_SKY_NATIVE schema=1 enabled=1 capacity=16\n");
                std::fflush(stdout);
                return true;
            }();
            if (!enabled)
                return;

            static std::array<std::uint64_t, 16> identities {};
            static unsigned int identityCount = 0;
            for (unsigned int index = 0; index < identityCount; ++index)
            {
                if (identities[index] == draw.meshIdentity)
                    return;
            }
            if (identityCount >= identities.size())
                return;
            identities[identityCount++] = draw.meshIdentity;

            std::FILE* const output = std::fopen(Wp1000SkyNativeTracePath,
                identityCount == 1 ? "wb" : "ab");
            if (output == nullptr)
                return;
            std::fprintf(output,
                "OPENMW_PS3_WP1000_SKY_DRAW schema=1 sequence=%u "
                "mesh=%016llx traversal=%u program=%u submitted=1 "
                "sky_pass=%u sky_opacity=%.9g vertices=%u indices=%u "
                "indexed=%u texcoords=%u texture_width=%u texture_height=%u "
                "texture_bytes=%u depth_test=%u depth_write=%u "
                "depth_compare=%u blend_mode=%u alpha_test=%u "
                "texture_mask=%016llx emission=%.9g,%.9g,%.9g,%.9g\n",
                identityCount,
                static_cast<unsigned long long>(draw.meshIdentity),
                draw.traversalOrder,
                static_cast<unsigned int>(packet.program),
                static_cast<unsigned int>(packet.skyPass),
                static_cast<double>(packet.skyOpacity),
                geometry.vertexCount, geometry.indexCount,
                packet.indexed ? 1U : 0U,
                draw.texCoords != nullptr ? 1U : 0U,
                texture.width, texture.height,
                static_cast<unsigned int>(texture.nativeBytes),
                packet.depthTest ? 1U : 0U,
                packet.depthWrite ? 1U : 0U,
                static_cast<unsigned int>(packet.depthCompare),
                static_cast<unsigned int>(packet.blendMode),
                packet.alphaTest ? 1U : 0U,
                static_cast<unsigned long long>(draw.activeTextureUnitMask),
                static_cast<double>(packet.material.emission[0]),
                static_cast<double>(packet.material.emission[1]),
                static_cast<double>(packet.material.emission[2]),
                static_cast<double>(packet.material.emission[3]));
            static_cast<void>(std::fclose(output));
        }
#endif

        std::array<float, 4> transformPoint(
            const std::array<float, 16>& matrix, const osg::Vec3& point)
        {
            const std::array<float, 4> source
                = { point.x(), point.y(), point.z(), 1.f };
            std::array<float, 4> result {};
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t inner = 0; inner < 4; ++inner)
                    result[row] += matrix[row * 4 + inner] * source[inner];
            }
            return result;
        }

        std::array<float, 4> transformWp984Point(
            const std::array<float, 16>& matrix,
            const std::array<float, 4>& point)
        {
            std::array<float, 4> result {};
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t inner = 0; inner < 4; ++inner)
                    result[row] += matrix[row * 4 + inner] * point[inner];
            }
            return result;
        }

        float wp985ClipDistance(
            const std::array<float, 4>& point, const std::size_t plane)
        {
            switch (plane)
            {
                case 0: return point[0] + point[3];
                case 1: return point[3] - point[0];
                case 2: return point[1] + point[3];
                case 3: return point[3] - point[1];
                case 4: return point[2] + point[3];
                default: return point[3] - point[2];
            }
        }

        bool clipWp985Triangle(
            const std::array<std::array<float, 4>, 3>& triangle,
            std::array<float, 2>& ndcMinimum,
            std::array<float, 2>& ndcMaximum)
        {
            constexpr std::size_t MaximumVertices = 12;
            std::array<std::array<float, 4>, MaximumVertices> input {};
            std::array<std::array<float, 4>, MaximumVertices> output {};
            std::copy(triangle.begin(), triangle.end(), input.begin());
            std::size_t inputCount = triangle.size();
            for (std::size_t plane = 0; plane < 6; ++plane)
            {
                std::size_t outputCount = 0;
                for (std::size_t index = 0; index < inputCount; ++index)
                {
                    const auto& first = input[index];
                    const auto& second = input[(index + 1) % inputCount];
                    const float firstDistance = wp985ClipDistance(first, plane);
                    const float secondDistance = wp985ClipDistance(second, plane);
                    const bool firstInside = firstDistance >= 0.f;
                    const bool secondInside = secondDistance >= 0.f;
                    const auto intersect = [&]
                    {
                        std::array<float, 4> result {};
                        const float denominator = firstDistance - secondDistance;
                        const float amount = std::fabs(denominator) > 0.0000001f
                            ? firstDistance / denominator : 0.f;
                        for (std::size_t component = 0; component < 4; ++component)
                        {
                            result[component] = first[component]
                                + amount * (second[component] - first[component]);
                        }
                        return result;
                    };
                    if (firstInside && secondInside)
                        output[outputCount++] = second;
                    else if (firstInside)
                        output[outputCount++] = intersect();
                    else if (secondInside)
                    {
                        output[outputCount++] = intersect();
                        output[outputCount++] = second;
                    }
                }
                if (outputCount < 3)
                    return false;
                inputCount = outputCount;
                std::copy(output.begin(), output.begin() + outputCount,
                    input.begin());
            }

            bool visible = false;
            for (std::size_t index = 0; index < inputCount; ++index)
            {
                const auto& point = input[index];
                if (!std::all_of(point.begin(), point.end(),
                        [](const float value) { return std::isfinite(value); })
                    || point[3] <= 0.000001f)
                {
                    continue;
                }
                for (std::size_t component = 0; component < 2; ++component)
                {
                    const float value = point[component] / point[3];
                    ndcMinimum[component]
                        = std::min(ndcMinimum[component], value);
                    ndcMaximum[component]
                        = std::max(ndcMaximum[component], value);
                }
                visible = true;
            }
            return visible;
        }

#if defined(__PSL1GHT__)
        void traceWp1003CloudContract(const ResolvedDraw& draw,
            const GeometryLoweringPlan& geometry,
            const TextureLoweringPlan& texture,
            const NativeDrawPacket& packet)
        {
            if (packet.program != ShaderPack::ProgramId::Sky
                || packet.skyPass != 2)
            {
                return;
            }
            static const bool enabled = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp1003CloudContractSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP1003_CLOUD_CONTRACT schema=1 enabled=1\n");
                std::fflush(stdout);
                return true;
            }();
            static bool traced = false;
            if (!enabled || traced || draw.positions == nullptr
                || draw.texCoords == nullptr || draw.colors == nullptr
                || draw.baseTexture == nullptr
                || draw.baseTexture->getImage() == nullptr)
            {
                return;
            }
            traced = true;

            const osg::Image& image = *draw.baseTexture->getImage();
            const std::size_t pixelCount
                = static_cast<std::size_t>(texture.width) * texture.height;
            std::uint8_t alphaMinimum = 255;
            std::uint8_t alphaMaximum = 0;
            std::uint64_t alphaSum = 0;
            std::uint32_t alphaZero = 0;
            std::uint32_t alphaNonzero = 0;
            std::uint32_t alphaOpaque = 0;
            std::array<std::uint32_t, 6> alphaBins {};
            const std::uint8_t* const imageData = image.data();
            const bool byteAlpha = imageData != nullptr
                && (texture.sourceEncoding == SourceTextureEncoding::Rgba8
                    || texture.sourceEncoding == SourceTextureEncoding::Bgra8)
                && texture.sourceBaseBytes >= pixelCount * 4U;
            if (byteAlpha)
            {
                for (std::size_t index = 0; index < pixelCount; ++index)
                {
                    const std::uint8_t alpha = imageData[index * 4U + 3U];
                    alphaMinimum = std::min(alphaMinimum, alpha);
                    alphaMaximum = std::max(alphaMaximum, alpha);
                    alphaSum += alpha;
                    if (alpha == 0)
                    {
                        ++alphaZero;
                        ++alphaBins[0];
                    }
                    else
                    {
                        ++alphaNonzero;
                        if (alpha == 255)
                        {
                            ++alphaOpaque;
                            ++alphaBins[5];
                        }
                        else
                            ++alphaBins[1U + (alpha - 1U) / 64U];
                    }
                }
            }

            std::array<float, 2> uvMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 2> uvMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 2> transformedUvMinimum = uvMinimum;
            std::array<float, 2> transformedUvMaximum = uvMaximum;
            for (const osg::Vec2& uv : *draw.texCoords)
            {
                uvMinimum[0] = std::min(uvMinimum[0], uv.x());
                uvMinimum[1] = std::min(uvMinimum[1], uv.y());
                uvMaximum[0] = std::max(uvMaximum[0], uv.x());
                uvMaximum[1] = std::max(uvMaximum[1], uv.y());
                const std::array<float, 4> source { uv.x(), uv.y(), 0.f, 1.f };
                const std::array<float, 4> transformed
                    = transformWp984Point(packet.textureMatrix, source);
                transformedUvMinimum[0]
                    = std::min(transformedUvMinimum[0], transformed[0]);
                transformedUvMinimum[1]
                    = std::min(transformedUvMinimum[1], transformed[1]);
                transformedUvMaximum[0]
                    = std::max(transformedUvMaximum[0], transformed[0]);
                transformedUvMaximum[1]
                    = std::max(transformedUvMaximum[1], transformed[1]);
            }

            float colorAlphaMinimum = std::numeric_limits<float>::infinity();
            float colorAlphaMaximum = -std::numeric_limits<float>::infinity();
            std::uint32_t colorAlphaNonzero = 0;
            if (const auto* colors
                = dynamic_cast<const osg::Vec4Array*>(draw.colors))
            {
                for (const osg::Vec4& color : *colors)
                {
                    colorAlphaMinimum
                        = std::min(colorAlphaMinimum, color.a());
                    colorAlphaMaximum
                        = std::max(colorAlphaMaximum, color.a());
                    if (color.a() > 0.f)
                        ++colorAlphaNonzero;
                }
            }

            const std::array<float, 16> modelViewProjection
                = multiplyMatrix(packet.projection, packet.modelView);
            std::array<float, 3> ndcMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> ndcMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::uint32_t clipFinite = 0;
            std::uint32_t clipPositiveW = 0;
            std::uint32_t clipInside = 0;
            for (const osg::Vec3& position : *draw.positions)
            {
                const std::array<float, 4> clip
                    = transformPoint(modelViewProjection, position);
                const bool finite = std::all_of(clip.begin(), clip.end(),
                    [](const float value) { return std::isfinite(value); });
                if (!finite)
                    continue;
                ++clipFinite;
                if (clip[3] > 0.000001f)
                {
                    ++clipPositiveW;
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        const float ndc = clip[component] / clip[3];
                        ndcMinimum[component]
                            = std::min(ndcMinimum[component], ndc);
                        ndcMaximum[component]
                            = std::max(ndcMaximum[component], ndc);
                    }
                    if (clip[0] >= -clip[3] && clip[0] <= clip[3]
                        && clip[1] >= -clip[3] && clip[1] <= clip[3]
                        && clip[2] >= -clip[3] && clip[2] <= clip[3])
                    {
                        ++clipInside;
                    }
                }
            }

            std::uint32_t visibleTriangles = 0;
            std::array<float, 2> clippedNdcMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 2> clippedNdcMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            const std::uint32_t triangleCount = geometry.indexCount / 3U;
            for (std::uint32_t triangle = 0; triangle < triangleCount; ++triangle)
            {
                std::array<std::array<float, 4>, 3> clip {};
                bool valid = true;
                for (std::uint32_t vertex = 0; vertex < 3; ++vertex)
                {
                    const std::uint32_t element = triangle * 3U + vertex;
                    const std::uint32_t index = geometry.indexed
                        ? geometry.indices[element]
                        : geometry.first + element;
                    if (index >= draw.positions->size())
                    {
                        valid = false;
                        break;
                    }
                    clip[vertex] = transformPoint(
                        modelViewProjection, (*draw.positions)[index]);
                }
                if (valid && clipWp985Triangle(
                        clip, clippedNdcMinimum, clippedNdcMaximum))
                {
                    ++visibleTriangles;
                }
            }

            std::FILE* const output
                = std::fopen(Wp1003CloudContractTracePath, "wb");
            if (output == nullptr)
                return;
            std::fprintf(output,
                "OPENMW_PS3_WP1003_CLOUD_DRAW schema=1 submitted=1 "
                "vertices=%u triangles=%u visible_triangles=%u "
                "texture_encoding=%u texture_width=%u texture_height=%u "
                "texture_bytes=%u alpha_valid=%u alpha_min=%u alpha_max=%u "
                "alpha_sum=%llu alpha_zero=%u alpha_nonzero=%u "
                "alpha_opaque=%u alpha_bins=%u,%u,%u,%u,%u,%u "
                "uv_min=%.9g,%.9g uv_max=%.9g,%.9g "
                "transformed_uv_min=%.9g,%.9g "
                "transformed_uv_max=%.9g,%.9g "
                "color_alpha_min=%.9g color_alpha_max=%.9g "
                "color_alpha_nonzero=%u clip_finite=%u clip_positive_w=%u "
                "clip_inside=%u ndc_min=%.9g,%.9g,%.9g "
                "ndc_max=%.9g,%.9g,%.9g "
                "clipped_ndc_min=%.9g,%.9g clipped_ndc_max=%.9g,%.9g\n",
                geometry.vertexCount, triangleCount, visibleTriangles,
                static_cast<unsigned int>(texture.sourceEncoding),
                texture.width, texture.height,
                static_cast<unsigned int>(texture.sourceBaseBytes),
                byteAlpha ? 1U : 0U, alphaMinimum, alphaMaximum,
                static_cast<unsigned long long>(alphaSum), alphaZero,
                alphaNonzero, alphaOpaque, alphaBins[0], alphaBins[1],
                alphaBins[2], alphaBins[3], alphaBins[4], alphaBins[5],
                static_cast<double>(uvMinimum[0]),
                static_cast<double>(uvMinimum[1]),
                static_cast<double>(uvMaximum[0]),
                static_cast<double>(uvMaximum[1]),
                static_cast<double>(transformedUvMinimum[0]),
                static_cast<double>(transformedUvMinimum[1]),
                static_cast<double>(transformedUvMaximum[0]),
                static_cast<double>(transformedUvMaximum[1]),
                static_cast<double>(colorAlphaMinimum),
                static_cast<double>(colorAlphaMaximum), colorAlphaNonzero,
                clipFinite, clipPositiveW, clipInside,
                static_cast<double>(ndcMinimum[0]),
                static_cast<double>(ndcMinimum[1]),
                static_cast<double>(ndcMinimum[2]),
                static_cast<double>(ndcMaximum[0]),
                static_cast<double>(ndcMaximum[1]),
                static_cast<double>(ndcMaximum[2]),
                static_cast<double>(clippedNdcMinimum[0]),
                static_cast<double>(clippedNdcMinimum[1]),
                static_cast<double>(clippedNdcMaximum[0]),
                static_cast<double>(clippedNdcMaximum[1]));
            static_cast<void>(std::fclose(output));
        }
#endif

#if defined(__PSL1GHT__)
        struct Wp1004ClipVertex
        {
            std::array<float, 4> clip {};
            float alpha = 0.f;
        };

        bool clipWp1004Triangle(
            const std::array<Wp1004ClipVertex, 3>& triangle,
            float& windowSignedArea, float& alphaMinimum, float& alphaMaximum)
        {
            constexpr std::size_t MaximumVertices = 12;
            std::array<Wp1004ClipVertex, MaximumVertices> input {};
            std::array<Wp1004ClipVertex, MaximumVertices> output {};
            std::copy(triangle.begin(), triangle.end(), input.begin());
            std::size_t inputCount = triangle.size();
            for (std::size_t plane = 0; plane < 6; ++plane)
            {
                std::size_t outputCount = 0;
                for (std::size_t index = 0; index < inputCount; ++index)
                {
                    const Wp1004ClipVertex& first = input[index];
                    const Wp1004ClipVertex& second
                        = input[(index + 1) % inputCount];
                    const float firstDistance
                        = wp985ClipDistance(first.clip, plane);
                    const float secondDistance
                        = wp985ClipDistance(second.clip, plane);
                    const bool firstInside = firstDistance >= 0.f;
                    const bool secondInside = secondDistance >= 0.f;
                    const auto intersect = [&]
                    {
                        Wp1004ClipVertex result;
                        const float denominator
                            = firstDistance - secondDistance;
                        const float amount = std::fabs(denominator) > 0.0000001f
                            ? firstDistance / denominator : 0.f;
                        for (std::size_t component = 0; component < 4; ++component)
                        {
                            result.clip[component] = first.clip[component]
                                + amount * (second.clip[component]
                                    - first.clip[component]);
                        }
                        result.alpha = first.alpha
                            + amount * (second.alpha - first.alpha);
                        return result;
                    };
                    if (firstInside && secondInside)
                        output[outputCount++] = second;
                    else if (firstInside)
                        output[outputCount++] = intersect();
                    else if (secondInside)
                    {
                        output[outputCount++] = intersect();
                        output[outputCount++] = second;
                    }
                }
                if (outputCount < 3)
                    return false;
                inputCount = outputCount;
                std::copy(output.begin(), output.begin() + outputCount,
                    input.begin());
            }

            float ndcSignedAreaTwice = 0.f;
            alphaMinimum = std::numeric_limits<float>::infinity();
            alphaMaximum = -std::numeric_limits<float>::infinity();
            for (std::size_t index = 0; index < inputCount; ++index)
            {
                const Wp1004ClipVertex& first = input[index];
                const Wp1004ClipVertex& second
                    = input[(index + 1) % inputCount];
                if (!std::all_of(first.clip.begin(), first.clip.end(),
                        [](const float value) { return std::isfinite(value); })
                    || !std::isfinite(first.alpha)
                    || first.clip[3] <= 0.000001f
                    || second.clip[3] <= 0.000001f)
                {
                    return false;
                }
                const float firstX = first.clip[0] / first.clip[3];
                const float firstY = first.clip[1] / first.clip[3];
                const float secondX = second.clip[0] / second.clip[3];
                const float secondY = second.clip[1] / second.clip[3];
                ndcSignedAreaTwice
                    += firstX * secondY - secondX * firstY;
                alphaMinimum = std::min(alphaMinimum, first.alpha);
                alphaMaximum = std::max(alphaMaximum, first.alpha);
            }
            // submitSky uses a negative Y viewport scale, so RSX window-space
            // front-face classification has the opposite sign to NDC area.
            windowSignedArea = -0.5f * ndcSignedAreaTwice;
            return true;
        }

        void traceWp1004Wp1105SkyRasterCandidates(const ResolvedDraw& draw,
            const GeometryLoweringPlan& geometry,
            const NativeDrawPacket& packet)
        {
            const bool cloud = packet.program == ShaderPack::ProgramId::Sky
                && packet.skyPass == 2;
            const bool atmosphere
                = packet.program == ShaderPack::ProgramId::Sky
                && packet.skyPass == 0;
            if (!cloud && !atmosphere)
            {
                return;
            }
            static const bool wp1004Enabled = [] {
                std::FILE* const sentinel = std::fopen(
                    Wp1004CloudRasterCandidatesSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP1004_CLOUD_RASTER_CANDIDATES schema=1 enabled=1\n");
                std::fflush(stdout);
                return true;
            }();
            static const bool wp1105Enabled = [] {
                std::FILE* const sentinel = std::fopen(
                    Wp1105AtmosphereRasterCandidatesSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP1105_ATMOSPHERE_RASTER_CANDIDATES "
                    "schema=1 enabled=1\n");
                std::fflush(stdout);
                return true;
            }();
            static bool wp1004Traced = false;
            static bool wp1105Traced = false;
            bool& traced = cloud ? wp1004Traced : wp1105Traced;
            const bool enabled
                = cloud ? wp1004Enabled : wp1105Enabled;
            if (!enabled || traced || draw.positions == nullptr
                || draw.colors == nullptr)
            {
                return;
            }
            if (atmosphere)
            {
                std::FILE* const ready
                    = std::fopen(Wp1105PanoramaReadyPath, "rb");
                if (ready == nullptr)
                    return;
                static_cast<void>(std::fclose(ready));
            }
            const auto* const colors
                = dynamic_cast<const osg::Vec4Array*>(draw.colors);
            if (colors == nullptr)
                return;
            traced = true;

            std::uint32_t visibleTriangles = 0;
            std::uint32_t windowClockwise = 0;
            std::uint32_t windowCounterClockwise = 0;
            std::uint32_t degenerateTriangles = 0;
            std::uint32_t frontFacingTriangles = 0;
            std::uint32_t backFacingTriangles = 0;
            std::uint32_t culledTriangles = 0;
            std::uint32_t rasterCandidateTriangles = 0;
            std::uint32_t visibleAlphaTriangles = 0;
            std::uint32_t rasterAlphaCandidateTriangles = 0;
            float areaMinimum = std::numeric_limits<float>::infinity();
            float areaMaximum = -std::numeric_limits<float>::infinity();
            float visibleAlphaMinimum = std::numeric_limits<float>::infinity();
            float visibleAlphaMaximum = -std::numeric_limits<float>::infinity();
            const std::array<float, 16> modelViewProjection
                = multiplyMatrix(packet.projection, packet.modelView);
            const std::uint32_t triangleCount = geometry.indexCount / 3U;
            for (std::uint32_t triangleIndex = 0;
                 triangleIndex < triangleCount; ++triangleIndex)
            {
                std::array<Wp1004ClipVertex, 3> triangle {};
                bool valid = true;
                for (std::uint32_t vertex = 0; vertex < 3; ++vertex)
                {
                    const std::uint32_t element
                        = triangleIndex * 3U + vertex;
                    const std::uint32_t index = geometry.indexed
                        ? geometry.indices[element]
                        : geometry.first + element;
                    if (index >= draw.positions->size()
                        || index >= colors->size())
                    {
                        valid = false;
                        break;
                    }
                    triangle[vertex].clip = transformPoint(
                        modelViewProjection, (*draw.positions)[index]);
                    triangle[vertex].alpha = (*colors)[index].a();
                }
                float windowArea = 0.f;
                float alphaMinimum = 0.f;
                float alphaMaximum = 0.f;
                if (!valid || !clipWp1004Triangle(
                        triangle, windowArea, alphaMinimum, alphaMaximum))
                {
                    continue;
                }
                ++visibleTriangles;
                visibleAlphaMinimum
                    = std::min(visibleAlphaMinimum, alphaMinimum);
                visibleAlphaMaximum
                    = std::max(visibleAlphaMaximum, alphaMaximum);
                if (alphaMaximum > 0.f)
                    ++visibleAlphaTriangles;
                if (std::fabs(windowArea) <= 0.0000001f)
                {
                    ++degenerateTriangles;
                    continue;
                }
                areaMinimum = std::min(areaMinimum, windowArea);
                areaMaximum = std::max(areaMaximum, windowArea);
                const bool clockwise = windowArea < 0.f;
                if (clockwise)
                    ++windowClockwise;
                else
                    ++windowCounterClockwise;
                const bool frontFacing = packet.frontWinding
                        == Renderer::FrontWinding::Clockwise
                    ? clockwise : !clockwise;
                if (frontFacing)
                    ++frontFacingTriangles;
                else
                    ++backFacingTriangles;
                const bool culled = packet.cullMode
                        == Renderer::CullMode::FrontAndBack
                    || (packet.cullMode == Renderer::CullMode::Front
                        && frontFacing)
                    || (packet.cullMode == Renderer::CullMode::Back
                        && !frontFacing);
                if (culled)
                    ++culledTriangles;
                else
                {
                    ++rasterCandidateTriangles;
                    if (alphaMaximum > 0.f)
                        ++rasterAlphaCandidateTriangles;
                }
            }

            std::FILE* const output = std::fopen(cloud
                    ? Wp1004CloudRasterCandidatesTracePath
                    : Wp1105AtmosphereRasterCandidatesTracePath,
                "wb");
            if (output == nullptr)
                return;
            if (cloud)
            {
                std::fprintf(output,
                    "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW schema=1 submitted=1 "
                    "triangles=%u visible_triangles=%u cull_mode=%u "
                    "front_winding=%u window_cw=%u window_ccw=%u "
                    "degenerate=%u front_facing=%u back_facing=%u culled=%u "
                    "raster_candidates=%u visible_alpha_triangles=%u "
                    "raster_alpha_candidates=%u area_min=%.9g area_max=%.9g "
                    "visible_alpha_min=%.9g visible_alpha_max=%.9g\n",
                    triangleCount, visibleTriangles,
                    static_cast<unsigned int>(packet.cullMode),
                    static_cast<unsigned int>(packet.frontWinding),
                    windowClockwise, windowCounterClockwise,
                    degenerateTriangles, frontFacingTriangles,
                    backFacingTriangles, culledTriangles,
                    rasterCandidateTriangles, visibleAlphaTriangles,
                    rasterAlphaCandidateTriangles,
                    static_cast<double>(areaMinimum),
                    static_cast<double>(areaMaximum),
                    static_cast<double>(visibleAlphaMinimum),
                    static_cast<double>(visibleAlphaMaximum));
            }
            else
            {
                std::fprintf(output,
                    "OPENMW_PS3_WP1105_ATMOSPHERE_RASTER_DRAW schema=1 "
                    "submitted=1 sky_pass=0 triangles=%u visible_triangles=%u "
                    "cull_mode=%u front_winding=%u window_cw=%u window_ccw=%u "
                    "degenerate=%u front_facing=%u back_facing=%u culled=%u "
                    "raster_candidates=%u visible_alpha_triangles=%u "
                    "raster_alpha_candidates=%u area_min=%.9g area_max=%.9g "
                    "visible_alpha_min=%.9g visible_alpha_max=%.9g "
                    "emission=%.9g,%.9g,%.9g,%.9g\n",
                    triangleCount, visibleTriangles,
                    static_cast<unsigned int>(packet.cullMode),
                    static_cast<unsigned int>(packet.frontWinding),
                    windowClockwise, windowCounterClockwise,
                    degenerateTriangles, frontFacingTriangles,
                    backFacingTriangles, culledTriangles,
                    rasterCandidateTriangles, visibleAlphaTriangles,
                    rasterAlphaCandidateTriangles,
                    static_cast<double>(areaMinimum),
                    static_cast<double>(areaMaximum),
                    static_cast<double>(visibleAlphaMinimum),
                    static_cast<double>(visibleAlphaMaximum),
                    static_cast<double>(packet.material.emission[0]),
                    static_cast<double>(packet.material.emission[1]),
                    static_cast<double>(packet.material.emission[2]),
                    static_cast<double>(packet.material.emission[3]));
            }
            static_cast<void>(std::fclose(output));
        }

        bool wp1005CloudFrontFaceTraceEnabled() noexcept
        {
            static const bool enabled = [] {
                std::FILE* const sentinel = std::fopen(
                    Wp1005CloudFrontFaceTraceSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return enabled;
        }

        bool wp1005CloudFrontFaceCompensationEnabled() noexcept
        {
            static const bool enabled = [] {
                std::FILE* const sentinel = std::fopen(
                    Wp1005CloudFrontFaceCompensationSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return enabled;
        }

        void applyWp1005CloudFrontFaceCompensation(NativeDrawPacket& packet)
        {
            if (packet.program != ShaderPack::ProgramId::Sky
                || packet.skyPass != 2
                || !wp1005CloudFrontFaceTraceEnabled()
                || !wp1005CloudFrontFaceCompensationEnabled())
            {
                return;
            }
            packet.frontWinding = packet.frontWinding
                    == Renderer::FrontWinding::CounterClockwise
                ? Renderer::FrontWinding::Clockwise
                : Renderer::FrontWinding::CounterClockwise;
        }

        void traceWp1005CloudFrontFace(const NativeDrawPacket& packet,
            const Renderer::FrontWinding sourceFrontWinding)
        {
            if (packet.program != ShaderPack::ProgramId::Sky
                || packet.skyPass != 2
                || !wp1005CloudFrontFaceTraceEnabled())
            {
                return;
            }
            static bool traced = false;
            if (traced)
                return;
            traced = true;
            const bool compensated
                = packet.frontWinding != sourceFrontWinding;
            std::printf(
                "OPENMW_PS3_WP1005_CLOUD_FRONT_FACE schema=1 trace=1 "
                "compensation=%u\n",
                compensated ? 1U : 0U);
            std::fflush(stdout);
            std::FILE* const output
                = std::fopen(Wp1005CloudFrontFaceTracePath, "wb");
            if (output == nullptr)
                return;
            std::fprintf(output,
                "OPENMW_PS3_WP1005_CLOUD_FRONT_FACE_DRAW schema=1 "
                "submitted=1 compensation=%u source_front_winding=%u "
                "applied_front_winding=%u cull_mode=%u sky_pass=%u\n",
                compensated ? 1U : 0U,
                static_cast<unsigned int>(sourceFrontWinding),
                static_cast<unsigned int>(packet.frontWinding),
                static_cast<unsigned int>(packet.cullMode),
                static_cast<unsigned int>(packet.skyPass));
            static_cast<void>(std::fclose(output));
        }
#endif

        void traceWp984CpuMatrixConventionAnchor(
            const ResolvedDraw& draw, const NativeDrawPacket& sourcePacket,
            const std::array<float, 16>& modelViewProjection)
        {
            static bool traced = false;
            if (traced)
                return;
            traced = true;

            const auto bits = [](const float value)
            {
                std::uint32_t result = 0;
                static_assert(sizeof(result) == sizeof(value));
                std::memcpy(&result, &value, sizeof(result));
                return result;
            };
            const auto writeMatrix = [&bits](std::FILE* const output,
                                         const char* const name,
                                         const std::array<float, 16>& matrix)
            {
                std::fprintf(output, "%s=", name);
                for (std::size_t index = 0; index < matrix.size(); ++index)
                {
                    std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(matrix[index]));
                }
                std::fprintf(output, "\n");
            };
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP984_CPU_MATRIX_ANCHOR schema=1 "
                    "source_program=world_lit source_submitted=1 additive=1 "
                    "release_default=0 expected_order=projection_times_model_view "
                    "shader_vector=column anchor_vertices=3 source_sequence=%llu "
                    "source_traversal=%u source_projection_hash=%016llx\n",
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(
                        resolvedDrawProjectionHash(draw)));
                writeMatrix(output, "source_projection", sourcePacket.projection);
                writeMatrix(output, "source_model_view", sourcePacket.modelView);
                writeMatrix(output, "anchor_projection",
                    Wp984MatrixConventionProjection);
                writeMatrix(output, "anchor_model_view",
                    Wp984MatrixConventionModelView);
                writeMatrix(output, "anchor_mvp", modelViewProjection);
                for (std::size_t vertex = 0;
                     vertex < Wp984MatrixConventionVertices.size(); ++vertex)
                {
                    const auto& source = Wp984MatrixConventionVertices[vertex];
                    const std::array<float, 4> clip
                        = transformWp984Point(modelViewProjection, source);
                    std::fprintf(output,
                        "anchor%u_source=0x%08x,0x%08x,0x%08x,0x%08x "
                        "clip=0x%08x,0x%08x,0x%08x,0x%08x "
                        "ndc=0x%08x,0x%08x,0x%08x\n",
                        static_cast<unsigned int>(vertex), bits(source[0]),
                        bits(source[1]), bits(source[2]), bits(source[3]),
                        bits(clip[0]), bits(clip[1]), bits(clip[2]),
                        bits(clip[3]), bits(clip[0] / clip[3]),
                        bits(clip[1] / clip[3]), bits(clip[2] / clip[3]));
                }
            };
            if (std::FILE* const output
                = std::fopen(Wp984MatrixConventionAnchorTracePath, "wb"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void traceWp971OrdinaryGeometryBoundary(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, const NativeDrawPacket& packet,
            NativeResourceHandle geometry)
        {
            if (!wp971OrdinaryGeometryBoundaryEnabled() || draw.positions == nullptr)
                return;

            static std::array<Wp971OrdinaryDrawKey,
                Wp971MaximumUniqueOrdinaryDraws> observed {};
            static std::size_t observedCount = 0;
            const Wp971OrdinaryDrawKey key
                = { draw.meshIdentity, plan.primitiveIdentity,
                    resolvedDrawMatrixHash(draw), draw.traversalOrder };
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.primitive == key.primitive
                        && candidate.camera == key.camera
                        && candidate.traversal == key.traversal;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            std::array<float, 3> objectMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> objectMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 4> clipMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 4> clipMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> ndcMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> ndcMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::uint32_t minimumIndex = std::numeric_limits<std::uint32_t>::max();
            std::uint32_t maximumIndex = 0;
            std::uint32_t referenced = 0;
            std::uint32_t finite = 0;
            std::uint32_t positiveW = 0;
            std::uint32_t negativeW = 0;
            std::uint32_t nearZeroW = 0;
            std::uint32_t insideClip = 0;
            const std::array<float, 16> modelViewProjection
                = multiplyMatrix(packet.projection, packet.modelView);
            const auto observe = [&](std::uint32_t index)
            {
                if (index >= draw.positions->size())
                    return;
                minimumIndex = std::min(minimumIndex, index);
                maximumIndex = std::max(maximumIndex, index);
                ++referenced;
                const osg::Vec3& point = (*draw.positions)[index];
                const std::array<float, 4> clip
                    = transformPoint(modelViewProjection, point);
                for (std::size_t component = 0; component < 3; ++component)
                {
                    objectMinimum[component]
                        = std::min(objectMinimum[component], point[component]);
                    objectMaximum[component]
                        = std::max(objectMaximum[component], point[component]);
                }
                const bool clipFinite = std::all_of(clip.begin(), clip.end(),
                    [](float value) { return std::isfinite(value); });
                if (!clipFinite)
                    return;
                ++finite;
                for (std::size_t component = 0; component < 4; ++component)
                {
                    clipMinimum[component]
                        = std::min(clipMinimum[component], clip[component]);
                    clipMaximum[component]
                        = std::max(clipMaximum[component], clip[component]);
                }
                constexpr float MinimumPerspectiveMagnitude = 0.000001f;
                if (clip[3] > MinimumPerspectiveMagnitude)
                    ++positiveW;
                else if (clip[3] < -MinimumPerspectiveMagnitude)
                    ++negativeW;
                else
                    ++nearZeroW;
                if (std::fabs(clip[3]) > MinimumPerspectiveMagnitude)
                {
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        const float value = clip[component] / clip[3];
                        ndcMinimum[component] = std::min(ndcMinimum[component], value);
                        ndcMaximum[component] = std::max(ndcMaximum[component], value);
                    }
                }
                if (clip[3] > 0.f && std::fabs(clip[0]) <= clip[3]
                    && std::fabs(clip[1]) <= clip[3]
                    && std::fabs(clip[2]) <= clip[3])
                {
                    ++insideClip;
                }
            };
            if (plan.indexed)
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.indices[element]);
            }
            else
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.first + element);
            }

            const auto bits = [](float value)
            {
                std::uint32_t result = 0;
                static_assert(sizeof(result) == sizeof(value));
                std::memcpy(&result, &value, sizeof(result));
                return result;
            };
            const auto write = [&](std::FILE* output)
            {
                bool written = std::fprintf(output,
                    "OPENMW_PS3_WP971_ORDINARY_GEOMETRY schema=1 ordinal=%u "
                    "sequence=%llu traversal=%u mesh=0x%llx primitive=0x%llx "
                    "camera_hash=%016llx "
                    "geometry=%u vertices=%u first=%u count=%u indexed=%u "
                    "vertex_bytes=%u index_bytes=%u index_min=%u index_max=%u "
                    "referenced=%u finite=%u positive_w=%u negative_w=%u "
                    "near_zero_w=%u inside_clip=%u submitted=1\n",
                    static_cast<unsigned int>(observedCount),
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    static_cast<unsigned long long>(key.camera),
                    geometry, plan.vertexCount, plan.first, plan.indexCount,
                    plan.indexed ? 1U : 0U,
                    static_cast<unsigned int>(plan.vertexBytes),
                    static_cast<unsigned int>(plan.indexBytes),
                    minimumIndex, maximumIndex, referenced, finite, positiveW,
                    negativeW, nearZeroW, insideClip) > 0;
                written = std::fprintf(output,
                    "object_min=0x%08x,0x%08x,0x%08x "
                    "object_max=0x%08x,0x%08x,0x%08x "
                    "clip_min=0x%08x,0x%08x,0x%08x,0x%08x "
                    "clip_max=0x%08x,0x%08x,0x%08x,0x%08x "
                    "ndc_min=0x%08x,0x%08x,0x%08x "
                    "ndc_max=0x%08x,0x%08x,0x%08x\n",
                    bits(objectMinimum[0]), bits(objectMinimum[1]),
                    bits(objectMinimum[2]), bits(objectMaximum[0]),
                    bits(objectMaximum[1]), bits(objectMaximum[2]),
                    bits(clipMinimum[0]), bits(clipMinimum[1]),
                    bits(clipMinimum[2]), bits(clipMinimum[3]),
                    bits(clipMaximum[0]), bits(clipMaximum[1]),
                    bits(clipMaximum[2]), bits(clipMaximum[3]),
                    bits(ndcMinimum[0]), bits(ndcMinimum[1]), bits(ndcMinimum[2]),
                    bits(ndcMaximum[0]), bits(ndcMaximum[1]), bits(ndcMaximum[2])) > 0
                    && written;
                written = std::fprintf(output, "projection=") > 0 && written;
                for (std::size_t index = 0; index < packet.projection.size(); ++index)
                {
                    written = std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(packet.projection[index])) > 0
                        && written;
                }
                written = std::fprintf(output, "\nmodel_view=") > 0 && written;
                for (std::size_t index = 0; index < packet.modelView.size(); ++index)
                {
                    written = std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(packet.modelView[index])) > 0
                        && written;
                }
                written = std::fprintf(output, "\nmvp=") > 0 && written;
                for (std::size_t index = 0; index < modelViewProjection.size(); ++index)
                {
                    written = std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(modelViewProjection[index])) > 0
                        && written;
                }
                return std::fprintf(output, "\n") > 0 && written;
            };

            const char* const mode = observedCount == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp971OrdinaryGeometryBoundaryTracePath, mode))
            {
                static_cast<void>(write(output));
                static_cast<void>(std::fclose(output));
            }
            static_cast<void>(write(stdout));
            std::fflush(stdout);
        }

        void traceWp979EnvironmentTransformCensus(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, const NativeDrawPacket& packet,
            NativeResourceHandle geometry)
        {
            if (!wp979EnvironmentTransformCensusEnabled()
                || draw.positions == nullptr
                || draw.environmentRoute == EnvironmentRouteCategory::None)
            {
                return;
            }

            static std::array<Wp979EnvironmentDrawKey,
                Wp979MaximumUniqueEnvironmentDraws> observed {};
            static std::size_t observedCount = 0;
            const Wp979EnvironmentDrawKey key = { draw.meshIdentity,
                plan.primitiveIdentity, draw.traversalOrder,
                draw.environmentRoute };
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.primitive == key.primitive
                        && candidate.traversal == key.traversal
                        && candidate.route == key.route;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            std::array<float, 3> objectMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> objectMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> viewMinimum = objectMinimum;
            std::array<float, 3> viewMaximum = objectMaximum;
            std::array<float, 4> clipMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 4> clipMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> ndcMinimum = objectMinimum;
            std::array<float, 3> ndcMaximum = objectMaximum;
            const std::array<float, 16> modelViewProjection
                = multiplyMatrix(packet.projection, packet.modelView);
            std::array<float, 4> firstObject {};
            std::array<float, 4> firstView {};
            std::array<float, 4> firstClip {};
            std::uint32_t referenced = 0;
            std::uint32_t finite = 0;
            std::uint32_t positiveW = 0;
            std::uint32_t negativeW = 0;
            std::uint32_t nearZeroW = 0;
            std::uint32_t insideClip = 0;
            const auto transform = [](const std::array<float, 16>& matrix,
                                       const std::array<float, 4>& source)
            {
                std::array<float, 4> result {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                    {
                        result[row] += matrix[row * 4 + inner]
                            * source[inner];
                    }
                }
                return result;
            };
            const auto observe = [&](const std::uint32_t index)
            {
                if (index >= draw.positions->size())
                    return;
                const osg::Vec3& point = (*draw.positions)[index];
                const std::array<float, 4> object
                    = { point.x(), point.y(), point.z(), 1.f };
                const std::array<float, 4> view
                    = transform(packet.modelView, object);
                const std::array<float, 4> clip
                    = transform(packet.projection, view);
                if (referenced == 0)
                {
                    firstObject = object;
                    firstView = view;
                    firstClip = clip;
                }
                ++referenced;
                for (std::size_t component = 0; component < 3; ++component)
                {
                    objectMinimum[component]
                        = std::min(objectMinimum[component], object[component]);
                    objectMaximum[component]
                        = std::max(objectMaximum[component], object[component]);
                    viewMinimum[component]
                        = std::min(viewMinimum[component], view[component]);
                    viewMaximum[component]
                        = std::max(viewMaximum[component], view[component]);
                }
                const bool clipFinite = std::all_of(clip.begin(), clip.end(),
                    [](const float value) { return std::isfinite(value); });
                if (!clipFinite)
                    return;
                ++finite;
                for (std::size_t component = 0; component < 4; ++component)
                {
                    clipMinimum[component]
                        = std::min(clipMinimum[component], clip[component]);
                    clipMaximum[component]
                        = std::max(clipMaximum[component], clip[component]);
                }
                constexpr float MinimumPerspectiveMagnitude = 0.000001f;
                if (clip[3] > MinimumPerspectiveMagnitude)
                    ++positiveW;
                else if (clip[3] < -MinimumPerspectiveMagnitude)
                    ++negativeW;
                else
                    ++nearZeroW;
                if (std::fabs(clip[3]) > MinimumPerspectiveMagnitude)
                {
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        const float value = clip[component] / clip[3];
                        ndcMinimum[component]
                            = std::min(ndcMinimum[component], value);
                        ndcMaximum[component]
                            = std::max(ndcMaximum[component], value);
                    }
                }
                if (clip[3] > 0.f && std::fabs(clip[0]) <= clip[3]
                    && std::fabs(clip[1]) <= clip[3]
                    && std::fabs(clip[2]) <= clip[3])
                {
                    ++insideClip;
                }
            };
            if (plan.indexed)
            {
                for (std::uint32_t element = 0; element < plan.indexCount;
                     ++element)
                {
                    observe(plan.indices[element]);
                }
            }
            else
            {
                for (std::uint32_t element = 0; element < plan.indexCount;
                     ++element)
                {
                    observe(plan.first + element);
                }
            }

            const auto bits = [](const float value)
            {
                std::uint32_t result = 0;
                static_assert(sizeof(result) == sizeof(value));
                std::memcpy(&result, &value, sizeof(result));
                return result;
            };
            const char* const route
                = draw.environmentRoute == EnvironmentRouteCategory::Sky
                ? "sky"
                : (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase
                        ? "terrain_base"
                        : "terrain_blend");
            const bool perspective
                = std::fabs(packet.projection[15]) < 0.00001f;
            const auto writeMatrix = [&bits](std::FILE* const output,
                                         const char* const name,
                                         const std::array<float, 16>& matrix)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output, "%s=", name);
                for (std::size_t index = 0; index < matrix.size(); ++index)
                {
                    std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(matrix[index]));
                }
                std::fprintf(output, "\n");
            };
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM schema=1 "
                    "ordinal=%u route=%s sequence=%llu traversal=%u "
                    "mesh=0x%llx primitive=0x%llx geometry=%u vertices=%u "
                    "first=%u count=%u indexed=%u projection=%s "
                    "projection_hash=%016llx matrix_hash=%016llx "
                    "referenced=%u finite=%u positive_w=%u negative_w=%u "
                    "near_zero_w=%u inside_clip=%u submitted=1\n",
                    static_cast<unsigned int>(observedCount), route,
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    geometry, plan.vertexCount, plan.first, plan.indexCount,
                    plan.indexed ? 1U : 0U,
                    perspective ? "perspective" : "orthographic",
                    static_cast<unsigned long long>(
                        resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)),
                    referenced, finite, positiveW, negativeW, nearZeroW,
                    insideClip);
                const auto writeRange = [&bits, output](const char* const name,
                                            const auto& values)
                {
                    std::fprintf(output, "%s=", name);
                    for (std::size_t index = 0; index < values.size(); ++index)
                    {
                        std::fprintf(output, "%s0x%08x",
                            index == 0 ? "" : ",", bits(values[index]));
                    }
                    std::fprintf(output, "\n");
                };
                writeRange("object_min", objectMinimum);
                writeRange("object_max", objectMaximum);
                writeRange("view_min", viewMinimum);
                writeRange("view_max", viewMaximum);
                writeRange("clip_min", clipMinimum);
                writeRange("clip_max", clipMaximum);
                writeRange("ndc_min", ndcMinimum);
                writeRange("ndc_max", ndcMaximum);
                writeRange("first_object", firstObject);
                writeRange("first_view", firstView);
                writeRange("first_clip", firstClip);
                writeMatrix(output, "projection_matrix", packet.projection);
                writeMatrix(output, "model_view_matrix", packet.modelView);
                writeMatrix(output, "mvp_matrix", modelViewProjection);
            };

            const char* const mode = observedCount == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp979EnvironmentTransformCensusTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void traceWp980OrthographicTerrainDecision(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, const NativeDrawPacket& packet,
            NativeResourceHandle geometry, const bool submitted,
            const bool suppressed)
        {
            if (!wp980OrthographicTerrainGuardEnabled()
                || (draw.environmentRoute != EnvironmentRouteCategory::TerrainBase
                    && draw.environmentRoute
                        != EnvironmentRouteCategory::TerrainBlend))
            {
                return;
            }

            static std::array<Wp979EnvironmentDrawKey,
                Wp980MaximumUniqueTerrainDecisions> observed {};
            static std::size_t observedCount = 0;
            const Wp979EnvironmentDrawKey key = { draw.meshIdentity,
                plan.primitiveIdentity, draw.traversalOrder,
                draw.environmentRoute };
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.primitive == key.primitive
                        && candidate.traversal == key.traversal
                        && candidate.route == key.route;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            const bool perspective
                = std::fabs(packet.projection[15]) < 0.00001f;
            const char* const route
                = draw.environmentRoute == EnvironmentRouteCategory::TerrainBase
                ? "terrain_base"
                : "terrain_blend";
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD schema=1 "
                    "ordinal=%u route=%s sequence=%llu traversal=%u "
                    "mesh=0x%llx primitive=0x%llx geometry=%u vertices=%u "
                    "first=%u count=%u indexed=%u projection=%s "
                    "projection_hash=%016llx matrix_hash=%016llx "
                    "decision=%s submitted=%u suppressed=%u\n",
                    static_cast<unsigned int>(observedCount), route,
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    geometry, plan.vertexCount, plan.first, plan.indexCount,
                    plan.indexed ? 1U : 0U,
                    perspective ? "perspective" : "orthographic",
                    static_cast<unsigned long long>(
                        resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)),
                    suppressed ? "suppressed" : "retained",
                    submitted ? 1U : 0U, suppressed ? 1U : 0U);
            };
            const char* const mode = observedCount == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp980OrthographicTerrainGuardTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void traceWp1095TerrainBaseOutput(const ResolvedDraw& draw,
            const GeometryLoweringPlan& geometryPlan,
            const TextureLoweringPlan& texturePlan,
            const NativeDrawPacket& packet,
            const NativeResourceHandle geometry)
        {
            if (!wp1095TerrainBaseOutputTraceEnabled()
                || draw.environmentRoute != EnvironmentRouteCategory::TerrainBase
                || packet.program != ShaderPack::ProgramId::TerrainBase)
            {
                return;
            }

            struct Key
            {
                std::uint64_t mesh = 0;
                std::uint64_t primitive = 0;
            };
            static std::array<Key, Wp1095MaximumUniqueTerrainBaseDraws> observed {};
            static std::size_t observedCount = 0;
            const Key key { draw.meshIdentity, geometryPlan.primitiveIdentity };
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const Key& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.primitive == key.primitive;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            std::array<float, 3> positionMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> positionMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            if (draw.positions != nullptr)
            {
                for (const osg::Vec3& value : *draw.positions)
                {
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        positionMinimum[component]
                            = std::min(positionMinimum[component], value[component]);
                        positionMaximum[component]
                            = std::max(positionMaximum[component], value[component]);
                    }
                }
            }

            std::array<float, 3> normalMinimum = positionMinimum;
            std::array<float, 3> normalMaximum = positionMaximum;
            if (draw.normals != nullptr)
            {
                normalMinimum = {
                    std::numeric_limits<float>::infinity(),
                    std::numeric_limits<float>::infinity(),
                    std::numeric_limits<float>::infinity(),
                };
                normalMaximum = {
                    -std::numeric_limits<float>::infinity(),
                    -std::numeric_limits<float>::infinity(),
                    -std::numeric_limits<float>::infinity(),
                };
                for (const osg::Vec3& value : *draw.normals)
                {
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        normalMinimum[component]
                            = std::min(normalMinimum[component], value[component]);
                        normalMaximum[component]
                            = std::max(normalMaximum[component], value[component]);
                    }
                }
            }

            std::array<float, 2> texCoordMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 2> texCoordMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            if (draw.texCoords != nullptr)
            {
                for (const osg::Vec2& value : *draw.texCoords)
                {
                    for (std::size_t component = 0; component < 2; ++component)
                    {
                        texCoordMinimum[component]
                            = std::min(texCoordMinimum[component], value[component]);
                        texCoordMaximum[component]
                            = std::max(texCoordMaximum[component], value[component]);
                    }
                }
            }

            std::array<std::uint32_t, 4> colorMinimum {
                std::numeric_limits<std::uint32_t>::max(),
                std::numeric_limits<std::uint32_t>::max(),
                std::numeric_limits<std::uint32_t>::max(),
                std::numeric_limits<std::uint32_t>::max(),
            };
            std::array<std::uint32_t, 4> colorMaximum {};
            std::size_t colorCount = 0;
            std::size_t blackColorCount = 0;
            std::size_t whiteColorCount = 0;
            if (draw.colors != nullptr
                && draw.colorFormat == ColorArrayFormat::UnsignedByte4)
            {
                const auto& colors
                    = *static_cast<const osg::Vec4ubArray*>(draw.colors);
                colorCount = colors.size();
                for (const osg::Vec4ub& value : colors)
                {
                    for (std::size_t component = 0; component < 4; ++component)
                    {
                        colorMinimum[component]
                            = std::min(colorMinimum[component],
                                static_cast<std::uint32_t>(value[component]));
                        colorMaximum[component]
                            = std::max(colorMaximum[component],
                                static_cast<std::uint32_t>(value[component]));
                    }
                    if (value.r() == 0 && value.g() == 0 && value.b() == 0)
                        ++blackColorCount;
                    if (value.r() == 255 && value.g() == 255
                        && value.b() == 255)
                    {
                        ++whiteColorCount;
                    }
                }
            }

            const osg::Image* const image = draw.baseTexture != nullptr
                ? draw.baseTexture->getImage() : nullptr;
            const unsigned char* const textureBytes
                = image != nullptr ? image->data() : nullptr;
            std::uint32_t textureByteMinimum = 255;
            std::uint32_t textureByteMaximum = 0;
            std::size_t textureZeroBytes = 0;
            std::size_t textureFullBytes = 0;
            if (textureBytes != nullptr)
            {
                for (std::size_t index = 0;
                     index < texturePlan.sourceBaseBytes; ++index)
                {
                    textureByteMinimum = std::min(textureByteMinimum,
                        static_cast<std::uint32_t>(textureBytes[index]));
                    textureByteMaximum = std::max(textureByteMaximum,
                        static_cast<std::uint32_t>(textureBytes[index]));
                    if (textureBytes[index] == 0)
                        ++textureZeroBytes;
                    if (textureBytes[index] == 255)
                        ++textureFullBytes;
                }
            }

            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP1095_TERRAIN_BASE_OUTPUT schema=1 "
                    "ordinal=%u sequence=%llu traversal=%u mesh=0x%llx "
                    "primitive=0x%llx geometry=%u vertices=%u first=%u "
                    "count=%u indexed=%u color_format=%u colors=%u "
                    "black_colors=%u white_colors=%u texture=%u "
                    "texture_identity=0x%llx image_identity=0x%llx "
                    "texture_encoding=%u texture_width=%u texture_height=%u "
                    "texture_pitch=%u texture_source_bytes=%u "
                    "texture_native_bytes=%u texture_byte_min=%u "
                    "texture_byte_max=%u texture_zero_bytes=%u "
                    "texture_full_bytes=%u light_count=%u "
                    "projection_hash=%016llx matrix_hash=%016llx\n",
                    static_cast<unsigned int>(observedCount),
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(geometryPlan.primitiveIdentity),
                    geometry, geometryPlan.vertexCount, geometryPlan.first,
                    geometryPlan.indexCount, geometryPlan.indexed ? 1U : 0U,
                    static_cast<unsigned int>(draw.colorFormat),
                    static_cast<unsigned int>(colorCount),
                    static_cast<unsigned int>(blackColorCount),
                    static_cast<unsigned int>(whiteColorCount), packet.texture,
                    static_cast<unsigned long long>(texturePlan.textureIdentity),
                    static_cast<unsigned long long>(texturePlan.imageIdentity),
                    static_cast<unsigned int>(texturePlan.sourceEncoding),
                    texturePlan.width, texturePlan.height, texturePlan.pitch,
                    static_cast<unsigned int>(texturePlan.sourceBaseBytes),
                    static_cast<unsigned int>(texturePlan.nativeBytes),
                    textureByteMinimum, textureByteMaximum,
                    static_cast<unsigned int>(textureZeroBytes),
                    static_cast<unsigned int>(textureFullBytes),
                    static_cast<unsigned int>(packet.lightCount),
                    static_cast<unsigned long long>(resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)));
                std::fprintf(output,
                    "OPENMW_PS3_WP1095_TERRAIN_BASE_RANGES schema=1 "
                    "ordinal=%u position_min=0x%08x,0x%08x,0x%08x "
                    "position_max=0x%08x,0x%08x,0x%08x "
                    "normal_min=0x%08x,0x%08x,0x%08x "
                    "normal_max=0x%08x,0x%08x,0x%08x "
                    "texcoord_min=0x%08x,0x%08x "
                    "texcoord_max=0x%08x,0x%08x "
                    "color_min=%u,%u,%u,%u color_max=%u,%u,%u,%u\n",
                    static_cast<unsigned int>(observedCount),
                    wp974FloatBits(positionMinimum[0]),
                    wp974FloatBits(positionMinimum[1]),
                    wp974FloatBits(positionMinimum[2]),
                    wp974FloatBits(positionMaximum[0]),
                    wp974FloatBits(positionMaximum[1]),
                    wp974FloatBits(positionMaximum[2]),
                    wp974FloatBits(normalMinimum[0]),
                    wp974FloatBits(normalMinimum[1]),
                    wp974FloatBits(normalMinimum[2]),
                    wp974FloatBits(normalMaximum[0]),
                    wp974FloatBits(normalMaximum[1]),
                    wp974FloatBits(normalMaximum[2]),
                    wp974FloatBits(texCoordMinimum[0]),
                    wp974FloatBits(texCoordMinimum[1]),
                    wp974FloatBits(texCoordMaximum[0]),
                    wp974FloatBits(texCoordMaximum[1]),
                    colorMinimum[0], colorMinimum[1], colorMinimum[2],
                    colorMinimum[3], colorMaximum[0], colorMaximum[1],
                    colorMaximum[2], colorMaximum[3]);
                std::fprintf(output,
                    "OPENMW_PS3_WP1095_TERRAIN_BASE_STATE schema=1 "
                    "ordinal=%u global_ambient=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_ambient=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_diffuse=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_emission=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_specular=0x%08x,0x%08x,0x%08x,0x%08x "
                    "shininess=0x%08x emissive_multiplier=0x%08x "
                    "specular_strength=0x%08x "
                    "fog_color=0x%08x,0x%08x,0x%08x,0x%08x "
                    "fog_start=0x%08x fog_scale=0x%08x\n",
                    static_cast<unsigned int>(observedCount),
                    wp974FloatBits(draw.frameState.globalAmbient[0]),
                    wp974FloatBits(draw.frameState.globalAmbient[1]),
                    wp974FloatBits(draw.frameState.globalAmbient[2]),
                    wp974FloatBits(draw.frameState.globalAmbient[3]),
                    wp974FloatBits(packet.material.ambient[0]),
                    wp974FloatBits(packet.material.ambient[1]),
                    wp974FloatBits(packet.material.ambient[2]),
                    wp974FloatBits(packet.material.ambient[3]),
                    wp974FloatBits(packet.material.diffuse[0]),
                    wp974FloatBits(packet.material.diffuse[1]),
                    wp974FloatBits(packet.material.diffuse[2]),
                    wp974FloatBits(packet.material.diffuse[3]),
                    wp974FloatBits(packet.material.emission[0]),
                    wp974FloatBits(packet.material.emission[1]),
                    wp974FloatBits(packet.material.emission[2]),
                    wp974FloatBits(packet.material.emission[3]),
                    wp974FloatBits(packet.material.specular[0]),
                    wp974FloatBits(packet.material.specular[1]),
                    wp974FloatBits(packet.material.specular[2]),
                    wp974FloatBits(packet.material.specular[3]),
                    wp974FloatBits(packet.material.shininess),
                    wp974FloatBits(packet.emissiveMultiplier),
                    wp974FloatBits(packet.specularStrength),
                    wp974FloatBits(draw.frameState.fogColor[0]),
                    wp974FloatBits(draw.frameState.fogColor[1]),
                    wp974FloatBits(draw.frameState.fogColor[2]),
                    wp974FloatBits(draw.frameState.fogColor[3]),
                    wp974FloatBits(draw.frameState.fogStart),
                    wp974FloatBits(draw.frameState.fogScale));
                for (std::size_t light = 0; light < packet.lightCount; ++light)
                {
                    const Renderer::NativeWorldLight& value
                        = packet.lights[light];
                    std::fprintf(output,
                        "OPENMW_PS3_WP1095_TERRAIN_BASE_LIGHT schema=1 "
                        "ordinal=%u light=%u "
                        "position=0x%08x,0x%08x,0x%08x,0x%08x "
                        "ambient=0x%08x,0x%08x,0x%08x,0x%08x "
                        "diffuse=0x%08x,0x%08x,0x%08x,0x%08x "
                        "specular=0x%08x,0x%08x,0x%08x,0x%08x "
                        "attenuation=0x%08x,0x%08x,0x%08x,0x%08x\n",
                        static_cast<unsigned int>(observedCount),
                        static_cast<unsigned int>(light),
                        wp974FloatBits(value.position[0]),
                        wp974FloatBits(value.position[1]),
                        wp974FloatBits(value.position[2]),
                        wp974FloatBits(value.position[3]),
                        wp974FloatBits(value.ambient[0]),
                        wp974FloatBits(value.ambient[1]),
                        wp974FloatBits(value.ambient[2]),
                        wp974FloatBits(value.ambient[3]),
                        wp974FloatBits(value.diffuse[0]),
                        wp974FloatBits(value.diffuse[1]),
                        wp974FloatBits(value.diffuse[2]),
                        wp974FloatBits(value.diffuse[3]),
                        wp974FloatBits(value.specular[0]),
                        wp974FloatBits(value.specular[1]),
                        wp974FloatBits(value.specular[2]),
                        wp974FloatBits(value.specular[3]),
                        wp974FloatBits(value.attenuation[0]),
                        wp974FloatBits(value.attenuation[1]),
                        wp974FloatBits(value.attenuation[2]),
                        wp974FloatBits(value.attenuation[3]));
                }
                std::fprintf(output,
                    "OPENMW_PS3_WP1095_TERRAIN_BASE_TEXTURE_HEAD schema=1 "
                    "ordinal=%u bytes=", static_cast<unsigned int>(observedCount));
                const std::size_t headBytes
                    = std::min<std::size_t>(texturePlan.sourceBaseBytes, 16);
                for (std::size_t index = 0; index < headBytes; ++index)
                {
                    std::fprintf(output, "%s%02x", index == 0 ? "" : ",",
                        textureBytes != nullptr ? textureBytes[index] : 0);
                }
                std::fprintf(output, "\n");
            };

            const char* const mode = observedCount == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp1095TerrainBaseOutputTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        bool traceWp981PerspectiveWorldLitCensus(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan, const TextureLoweringPlan& texturePlan,
            const NativeDrawPacket& packet, NativeResourceHandle geometry)
        {
            if (!wp981PerspectiveWorldLitCensusEnabled()
                || draw.positions == nullptr
                || packet.program != ShaderPack::ProgramId::WorldLit
                || draw.environmentRoute != EnvironmentRouteCategory::None
                || std::fabs(packet.projection[15]) >= 0.00001f)
            {
                return false;
            }

            static std::array<Wp981PerspectiveWorldLitKey,
                Wp981MaximumUniquePerspectiveWorldLitDraws> observed {};
            static std::size_t observedCount = 0;
            static std::size_t initialCabinCount = 0;
            static std::size_t postDoorExteriorCount = 0;
            static bool postDoorExterior = false;
            const auto matchesGeometry = [&draw, &plan](const auto& candidate)
            {
                return candidate.mesh == draw.meshIdentity
                    && candidate.primitive == plan.primitiveIdentity;
            };
            if (!postDoorExterior)
            {
                const bool knownCabinGeometry = std::any_of(observed.begin(),
                    observed.begin() + observedCount, [&](const auto& candidate)
                    {
                        return !candidate.postDoorExterior
                            && matchesGeometry(candidate);
                    });
                if (knownCabinGeometry)
                    return false;
                // WP971 established exactly seven initial-cabin perspective
                // candidates on this deterministic route.  After those seven
                // have repeated, the first new geometry belongs to the
                // post-door exterior and starts a second identity namespace.
                if (initialCabinCount == 7)
                    postDoorExterior = true;
            }
            const Wp981PerspectiveWorldLitKey key = { draw.meshIdentity,
                plan.primitiveIdentity, postDoorExterior };
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.primitive == key.primitive
                        && candidate.postDoorExterior == key.postDoorExterior;
                });
            if (duplicate || observedCount == observed.size())
                return false;
            observed[observedCount++] = key;
            const std::size_t phaseOrdinal = postDoorExterior
                ? ++postDoorExteriorCount : ++initialCabinCount;

            std::array<float, 3> objectMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> objectMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> viewMinimum = objectMinimum;
            std::array<float, 3> viewMaximum = objectMaximum;
            std::array<float, 4> clipMinimum {
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
                std::numeric_limits<float>::infinity(),
            };
            std::array<float, 4> clipMaximum {
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
                -std::numeric_limits<float>::infinity(),
            };
            std::array<float, 3> ndcMinimum = objectMinimum;
            std::array<float, 3> ndcMaximum = objectMaximum;
            std::array<float, 4> firstObject {};
            std::array<float, 4> firstView {};
            std::array<float, 4> firstClip {};
            std::uint32_t minimumIndex = std::numeric_limits<std::uint32_t>::max();
            std::uint32_t maximumIndex = 0;
            std::uint32_t referenced = 0;
            std::uint32_t finite = 0;
            std::uint32_t positiveW = 0;
            std::uint32_t negativeW = 0;
            std::uint32_t nearZeroW = 0;
            std::uint32_t insideClip = 0;
            const std::array<float, 16> modelViewProjection
                = multiplyMatrix(packet.projection, packet.modelView);
            const auto transform = [](const std::array<float, 16>& matrix,
                                       const std::array<float, 4>& source)
            {
                std::array<float, 4> result {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                        result[row] += matrix[row * 4 + inner] * source[inner];
                }
                return result;
            };
            const auto observe = [&](const std::uint32_t index)
            {
                if (index >= draw.positions->size())
                    return;
                minimumIndex = std::min(minimumIndex, index);
                maximumIndex = std::max(maximumIndex, index);
                const osg::Vec3& point = (*draw.positions)[index];
                const std::array<float, 4> object
                    = { point.x(), point.y(), point.z(), 1.f };
                const std::array<float, 4> view
                    = transform(packet.modelView, object);
                const std::array<float, 4> clip
                    = transform(packet.projection, view);
                if (referenced == 0)
                {
                    firstObject = object;
                    firstView = view;
                    firstClip = clip;
                }
                ++referenced;
                for (std::size_t component = 0; component < 3; ++component)
                {
                    objectMinimum[component]
                        = std::min(objectMinimum[component], object[component]);
                    objectMaximum[component]
                        = std::max(objectMaximum[component], object[component]);
                    viewMinimum[component]
                        = std::min(viewMinimum[component], view[component]);
                    viewMaximum[component]
                        = std::max(viewMaximum[component], view[component]);
                }
                const bool clipFinite = std::all_of(clip.begin(), clip.end(),
                    [](const float value) { return std::isfinite(value); });
                if (!clipFinite)
                    return;
                ++finite;
                for (std::size_t component = 0; component < 4; ++component)
                {
                    clipMinimum[component]
                        = std::min(clipMinimum[component], clip[component]);
                    clipMaximum[component]
                        = std::max(clipMaximum[component], clip[component]);
                }
                constexpr float MinimumPerspectiveMagnitude = 0.000001f;
                if (clip[3] > MinimumPerspectiveMagnitude)
                    ++positiveW;
                else if (clip[3] < -MinimumPerspectiveMagnitude)
                    ++negativeW;
                else
                    ++nearZeroW;
                if (std::fabs(clip[3]) > MinimumPerspectiveMagnitude)
                {
                    for (std::size_t component = 0; component < 3; ++component)
                    {
                        const float value = clip[component] / clip[3];
                        ndcMinimum[component]
                            = std::min(ndcMinimum[component], value);
                        ndcMaximum[component]
                            = std::max(ndcMaximum[component], value);
                    }
                }
                if (clip[3] > 0.f && std::fabs(clip[0]) <= clip[3]
                    && std::fabs(clip[1]) <= clip[3]
                    && std::fabs(clip[2]) <= clip[3])
                {
                    ++insideClip;
                }
            };
            if (plan.indexed)
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.indices[element]);
            }
            else
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.first + element);
            }

            const auto bits = [](const float value)
            {
                std::uint32_t result = 0;
                static_assert(sizeof(result) == sizeof(value));
                std::memcpy(&result, &value, sizeof(result));
                return result;
            };
            const auto writeRange = [&bits](std::FILE* const output,
                                        const char* const name, const auto& values)
            {
                std::fprintf(output, "%s=", name);
                for (std::size_t index = 0; index < values.size(); ++index)
                {
                    std::fprintf(output, "%s0x%08x", index == 0 ? "" : ",",
                        bits(values[index]));
                }
                std::fprintf(output, "\n");
            };
            const osg::Image* const image = draw.baseTexture != nullptr
                ? draw.baseTexture->getImage() : nullptr;
            const unsigned char* const textureBytes
                = image != nullptr ? image->data() : nullptr;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP981_PERSPECTIVE_WORLDLIT schema=1 ordinal=%u "
                    "phase=%s phase_ordinal=%u sequence=%llu traversal=%u "
                    "mesh=0x%llx primitive=0x%llx "
                    "material=0x%llx texture=0x%llx geometry=%u "
                    "texture_handle=%u vertices=%u first=%u count=%u indexed=%u "
                    "vertex_bytes=%u index_bytes=%u index_min=%u index_max=%u "
                    "projection_hash=%016llx matrix_hash=%016llx "
                    "referenced=%u finite=%u positive_w=%u negative_w=%u "
                    "near_zero_w=%u inside_clip=%u submitted=1\n",
                    static_cast<unsigned int>(observedCount),
                    postDoorExterior ? "post_door_exterior" : "initial_cabin",
                    static_cast<unsigned int>(phaseOrdinal),
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    static_cast<unsigned long long>(draw.materialIdentity),
                    static_cast<unsigned long long>(draw.textureIdentity),
                    geometry, packet.texture, plan.vertexCount, plan.first,
                    plan.indexCount, plan.indexed ? 1U : 0U,
                    static_cast<unsigned int>(plan.vertexBytes),
                    static_cast<unsigned int>(plan.indexBytes), minimumIndex,
                    maximumIndex, static_cast<unsigned long long>(
                                      resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)),
                    referenced, finite, positiveW, negativeW, nearZeroW,
                    insideClip);
                std::fprintf(output,
                    "texture_width=%d texture_height=%d texture_format=0x%x "
                    "texture_type=0x%x texture_first=%02x,%02x,%02x,%02x "
                    "source_mips=%u native_mips=%u native_encoding=%u "
                    "native_pitch=%u native_bytes=%u active_units=0x%llx "
                    "wrap_s=%u wrap_t=%u min_filter=%u mag_filter=%u "
                    "max_anisotropy=0x%08x min_lod=0x%08x max_lod=0x%08x "
                    "lod_bias=0x%08x\n",
                    image != nullptr ? image->s() : 0,
                    image != nullptr ? image->t() : 0,
                    image != nullptr ? image->getPixelFormat() : 0,
                    image != nullptr ? image->getDataType() : 0,
                    textureBytes != nullptr ? textureBytes[0] : 0,
                    textureBytes != nullptr ? textureBytes[1] : 0,
                    textureBytes != nullptr ? textureBytes[2] : 0,
                    textureBytes != nullptr ? textureBytes[3] : 0,
                    static_cast<unsigned int>(texturePlan.sourceMipLevels),
                    static_cast<unsigned int>(texturePlan.nativeMipLevels),
                    static_cast<unsigned int>(texturePlan.nativeEncoding),
                    texturePlan.pitch,
                    static_cast<unsigned int>(texturePlan.nativeBytes),
                    static_cast<unsigned long long>(draw.activeTextureUnitMask),
                    static_cast<unsigned int>(packet.wrapS),
                    static_cast<unsigned int>(packet.wrapT),
                    static_cast<unsigned int>(packet.minFilter),
                    static_cast<unsigned int>(packet.magFilter),
                    bits(packet.maxAnisotropy), bits(packet.minLod),
                    bits(packet.maxLod), bits(packet.lodBias));
                std::fprintf(output,
                    "depth_test=%u depth_write=%u depth_compare=%u "
                    "depth_near=0x%08x depth_far=0x%08x cull=%u front=%u "
                    "blend=%u alpha_test=%u alpha_ref=0x%08x lights=%u "
                    "shadow_bindings=%u material_present=%u "
                    "material_shininess=0x%08x emissive_multiplier=0x%08x "
                    "specular_strength=0x%08x\n",
                    packet.depthTest ? 1U : 0U, packet.depthWrite ? 1U : 0U,
                    static_cast<unsigned int>(packet.depthCompare),
                    bits(packet.depthNear), bits(packet.depthFar),
                    static_cast<unsigned int>(packet.cullMode),
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(packet.blendMode),
                    packet.alphaTest ? 1U : 0U, bits(packet.alphaRef),
                    static_cast<unsigned int>(packet.lightCount),
                    static_cast<unsigned int>(packet.shadowTextureCount),
                    draw.material != nullptr ? 1U : 0U,
                    bits(packet.material.shininess),
                    bits(packet.emissiveMultiplier), bits(packet.specularStrength));
                writeRange(output, "material_ambient", packet.material.ambient);
                writeRange(output, "material_diffuse", packet.material.diffuse);
                writeRange(output, "material_emission", packet.material.emission);
                writeRange(output, "material_specular", packet.material.specular);
                writeRange(output, "global_ambient", draw.frameState.globalAmbient);
                writeRange(output, "fog_color", draw.frameState.fogColor);
                std::fprintf(output,
                    "fog_start=0x%08x fog_scale=0x%08x\n",
                    bits(draw.frameState.fogStart), bits(draw.frameState.fogScale));
                writeRange(output, "object_min", objectMinimum);
                writeRange(output, "object_max", objectMaximum);
                writeRange(output, "view_min", viewMinimum);
                writeRange(output, "view_max", viewMaximum);
                writeRange(output, "clip_min", clipMinimum);
                writeRange(output, "clip_max", clipMaximum);
                writeRange(output, "ndc_min", ndcMinimum);
                writeRange(output, "ndc_max", ndcMaximum);
                writeRange(output, "first_object", firstObject);
                writeRange(output, "first_view", firstView);
                writeRange(output, "first_clip", firstClip);
                writeRange(output, "projection_matrix", packet.projection);
                writeRange(output, "model_view_matrix", packet.modelView);
                writeRange(output, "mvp_matrix", modelViewProjection);
                writeRange(output, "texture_matrix", packet.textureMatrix);
            };

            const char* const mode = observedCount == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp981PerspectiveWorldLitCensusTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
            return true;
        }

        Wp982PostDoorMixedWDecision evaluateWp982PostDoorMixedWGuard(
            const ResolvedDraw& draw, const GeometryLoweringPlan& plan,
            const NativeDrawPacket& packet)
        {
            Wp982PostDoorMixedWDecision decision;
            if (!wp982PostDoorMixedWGuardEnabled() || draw.positions == nullptr
                || packet.program != ShaderPack::ProgramId::WorldLit
                || draw.environmentRoute != EnvironmentRouteCategory::None
                || std::fabs(packet.projection[15]) >= 0.00001f)
            {
                return decision;
            }
            decision.enabled = true;

            static std::array<Wp982PerspectiveWorldLitKey,
                Wp982MaximumUniquePerspectiveWorldLitDecisions> observed {};
            static std::size_t observedCount = 0;
            static std::size_t initialCabinCount = 0;
            static std::size_t postDoorExteriorCount = 0;
            static std::size_t postDoorMixedWCandidateCount = 0;
            static bool postDoorExterior = false;
            static bool armed = false;
            const auto matchesGeometry = [&draw, &plan](const auto& candidate)
            {
                return candidate.mesh == draw.meshIdentity
                    && candidate.primitive == plan.primitiveIdentity;
            };
            if (!postDoorExterior)
            {
                const auto existing = std::find_if(observed.begin(),
                    observed.begin() + observedCount, [&](const auto& candidate)
                    {
                        return !candidate.postDoorExterior
                            && matchesGeometry(candidate);
                    });
                if (existing != observed.begin() + observedCount)
                {
                    decision.postDoorExterior = false;
                    decision.mixedW = existing->mixedW;
                    decision.ordinal = existing->ordinal;
                    decision.phaseOrdinal = existing->phaseOrdinal;
                    decision.armed = armed;
                    return decision;
                }
                // WP981 cross-checked these seven stable cabin shapes against
                // WP971. The first new identity after them begins the exterior
                // namespace; all cabin submissions remain retained.
                if (initialCabinCount == 7)
                    postDoorExterior = true;
            }
            const auto existing = std::find_if(observed.begin(),
                observed.begin() + observedCount, [&](const auto& candidate)
                {
                    return candidate.postDoorExterior == postDoorExterior
                        && matchesGeometry(candidate);
                });
            if (existing != observed.begin() + observedCount)
            {
                decision.postDoorExterior = existing->postDoorExterior;
                decision.mixedW = existing->mixedW;
                decision.suppress
                    = armed && existing->postDoorExterior && existing->mixedW;
                decision.ordinal = existing->ordinal;
                decision.phaseOrdinal = existing->phaseOrdinal;
                decision.armed = armed;
                return decision;
            }
            if (observedCount == observed.size())
                return decision;

            const auto transform = [](const std::array<float, 16>& matrix,
                                       const std::array<float, 4>& source)
            {
                std::array<float, 4> result {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                        result[row] += matrix[row * 4 + inner] * source[inner];
                }
                return result;
            };
            const auto observe = [&](const std::uint32_t index)
            {
                if (index >= draw.positions->size())
                    return;
                const osg::Vec3& point = (*draw.positions)[index];
                const std::array<float, 4> object
                    = { point.x(), point.y(), point.z(), 1.f };
                const std::array<float, 4> view
                    = transform(packet.modelView, object);
                const std::array<float, 4> clip
                    = transform(packet.projection, view);
                ++decision.referenced;
                if (!std::all_of(clip.begin(), clip.end(),
                        [](const float value) { return std::isfinite(value); }))
                {
                    return;
                }
                constexpr float MinimumPerspectiveMagnitude = 0.000001f;
                if (clip[3] > MinimumPerspectiveMagnitude)
                    ++decision.positiveW;
                else if (clip[3] < -MinimumPerspectiveMagnitude)
                    ++decision.negativeW;
                else
                    ++decision.nearZeroW;
            };
            if (plan.indexed)
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.indices[element]);
            }
            else
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.first + element);
            }

            decision.unique = true;
            decision.postDoorExterior = postDoorExterior;
            decision.mixedW = decision.positiveW != 0 && decision.negativeW != 0;
            // Retain every first observation while learning the stable WP981
            // candidate set. Arm as soon as the sixteenth exterior mixed-W
            // identity is known, then suppress repeats of only those learned
            // candidates; unseen identities remain discoverable and retained.
            decision.suppress = false;
            decision.ordinal = static_cast<std::uint32_t>(observedCount + 1);
            decision.phaseOrdinal = static_cast<std::uint32_t>(postDoorExterior
                    ? ++postDoorExteriorCount
                    : ++initialCabinCount);
            observed[observedCount++] = { draw.meshIdentity,
                plan.primitiveIdentity, decision.postDoorExterior,
                decision.mixedW, decision.ordinal, decision.phaseOrdinal };
            if (decision.postDoorExterior && decision.mixedW)
                ++postDoorMixedWCandidateCount;
            if (postDoorMixedWCandidateCount == 16)
                armed = true;
            decision.armed = armed;
            return decision;
        }

        void traceWp982PostDoorMixedWDecision(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan,
            const Wp982PostDoorMixedWDecision& decision, bool submitted)
        {
            if (!decision.enabled || !decision.unique)
                return;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP982_POST_DOOR_MIXED_W_GUARD schema=1 "
                    "ordinal=%u phase=%s phase_ordinal=%u sequence=%llu "
                    "traversal=%u mesh=0x%llx primitive=0x%llx "
                    "vertices=%u first=%u count=%u indexed=%u "
                    "projection_hash=%016llx matrix_hash=%016llx "
                    "referenced=%u positive_w=%u negative_w=%u near_zero_w=%u "
                    "mixed_w=%u armed=%u decision=%s submitted=%u suppressed=%u\n",
                    decision.ordinal,
                    decision.postDoorExterior
                        ? "post_door_exterior" : "initial_cabin",
                    decision.phaseOrdinal,
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    plan.vertexCount, plan.first, plan.indexCount,
                    plan.indexed ? 1U : 0U,
                    static_cast<unsigned long long>(
                        resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)),
                    decision.referenced, decision.positiveW, decision.negativeW,
                    decision.nearZeroW, decision.mixedW ? 1U : 0U,
                    decision.armed ? 1U : 0U,
                    decision.suppress ? "suppressed"
                        : (decision.postDoorExterior && decision.mixedW
                                ? "candidate_discovered" : "retained"),
                    submitted ? 1U : 0U, decision.suppress ? 1U : 0U);
            };
            const char* const mode = decision.ordinal == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp982PostDoorMixedWGuardTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        Wp983PostDoorAllNegativeWDecision evaluateWp983PostDoorAllNegativeWGuard(
            const ResolvedDraw& draw, const GeometryLoweringPlan& plan,
            const NativeDrawPacket& packet)
        {
            Wp983PostDoorAllNegativeWDecision decision;
            const Wp983PostDoorAllNegativeWMode mode
                = wp983PostDoorAllNegativeWMode();
            if (mode == Wp983PostDoorAllNegativeWMode::Disabled
                || draw.positions == nullptr
                || packet.program != ShaderPack::ProgramId::WorldLit
                || draw.environmentRoute != EnvironmentRouteCategory::None
                || std::fabs(packet.projection[15]) >= 0.00001f)
            {
                return decision;
            }
            decision.enabled = true;
            decision.control = mode == Wp983PostDoorAllNegativeWMode::Control;

            static std::array<Wp983PerspectiveWorldLitKey,
                Wp983MaximumUniquePerspectiveWorldLitDecisions> observed {};
            static std::size_t observedCount = 0;
            static std::size_t initialCabinCount = 0;
            static std::size_t postDoorExteriorCount = 0;
            static std::size_t postDoorAllNegativeWCandidateCount = 0;
            static bool postDoorExterior = false;
            static bool armed = false;
            const auto matchesGeometry = [&draw, &plan](const auto& candidate)
            {
                return candidate.mesh == draw.meshIdentity
                    && candidate.primitive == plan.primitiveIdentity;
            };
            if (!postDoorExterior)
            {
                const auto existing = std::find_if(observed.begin(),
                    observed.begin() + observedCount, [&](const auto& candidate)
                    {
                        return !candidate.postDoorExterior
                            && matchesGeometry(candidate);
                    });
                if (existing != observed.begin() + observedCount)
                {
                    decision.postDoorExterior = false;
                    decision.allNegativeW = existing->allNegativeW;
                    decision.ordinal = existing->ordinal;
                    decision.phaseOrdinal = existing->phaseOrdinal;
                    decision.armed = armed;
                    return decision;
                }
                if (initialCabinCount == 7)
                    postDoorExterior = true;
            }
            const auto existing = std::find_if(observed.begin(),
                observed.begin() + observedCount, [&](const auto& candidate)
                {
                    return candidate.postDoorExterior == postDoorExterior
                        && matchesGeometry(candidate);
                });
            if (existing != observed.begin() + observedCount)
            {
                decision.postDoorExterior = existing->postDoorExterior;
                decision.allNegativeW = existing->allNegativeW;
                decision.candidateRepeat = armed && existing->postDoorExterior
                    && existing->allNegativeW;
                decision.suppress = decision.candidateRepeat && !decision.control;
                decision.ordinal = existing->ordinal;
                decision.phaseOrdinal = existing->phaseOrdinal;
                decision.armed = armed;
                return decision;
            }
            if (observedCount == observed.size())
                return decision;

            const auto transform = [](const std::array<float, 16>& matrix,
                                       const std::array<float, 4>& source)
            {
                std::array<float, 4> result {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                        result[row] += matrix[row * 4 + inner] * source[inner];
                }
                return result;
            };
            const auto observe = [&](const std::uint32_t index)
            {
                if (index >= draw.positions->size())
                    return;
                const osg::Vec3& point = (*draw.positions)[index];
                const std::array<float, 4> object
                    = { point.x(), point.y(), point.z(), 1.f };
                const std::array<float, 4> view
                    = transform(packet.modelView, object);
                const std::array<float, 4> clip
                    = transform(packet.projection, view);
                ++decision.referenced;
                if (!std::all_of(clip.begin(), clip.end(),
                        [](const float value) { return std::isfinite(value); }))
                {
                    return;
                }
                constexpr float MinimumPerspectiveMagnitude = 0.000001f;
                if (clip[3] > MinimumPerspectiveMagnitude)
                    ++decision.positiveW;
                else if (clip[3] < -MinimumPerspectiveMagnitude)
                    ++decision.negativeW;
                else
                    ++decision.nearZeroW;
            };
            if (plan.indexed)
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.indices[element]);
            }
            else
            {
                for (std::uint32_t element = 0; element < plan.indexCount; ++element)
                    observe(plan.first + element);
            }

            decision.unique = true;
            decision.postDoorExterior = postDoorExterior;
            decision.allNegativeW = decision.referenced != 0
                && decision.positiveW == 0
                && decision.negativeW == decision.referenced
                && decision.nearZeroW == 0;
            decision.suppress = false;
            decision.ordinal = static_cast<std::uint32_t>(observedCount + 1);
            decision.phaseOrdinal = static_cast<std::uint32_t>(postDoorExterior
                    ? ++postDoorExteriorCount
                    : ++initialCabinCount);
            observed[observedCount++] = { draw.meshIdentity,
                plan.primitiveIdentity, decision.postDoorExterior,
                decision.allNegativeW, decision.ordinal, decision.phaseOrdinal };
            if (decision.postDoorExterior && decision.allNegativeW)
                ++postDoorAllNegativeWCandidateCount;
            if (postDoorAllNegativeWCandidateCount == 1)
                armed = true;
            decision.armed = armed;
            return decision;
        }

        void traceWp983PostDoorAllNegativeWDecision(const ResolvedDraw& draw,
            const GeometryLoweringPlan& plan,
            const Wp983PostDoorAllNegativeWDecision& decision, bool submitted)
        {
            if (!decision.enabled || !decision.unique)
                return;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP983_POST_DOOR_ALL_NEGATIVE_W_GUARD schema=1 "
                    "ordinal=%u phase=%s phase_ordinal=%u sequence=%llu "
                    "traversal=%u mesh=0x%llx primitive=0x%llx "
                    "vertices=%u first=%u count=%u indexed=%u "
                    "projection_hash=%016llx matrix_hash=%016llx "
                    "referenced=%u positive_w=%u negative_w=%u near_zero_w=%u "
                    "all_negative_w=%u mode=%s armed=%u decision=%s "
                    "submitted=%u suppressed=%u\n",
                    decision.ordinal,
                    decision.postDoorExterior
                        ? "post_door_exterior" : "initial_cabin",
                    decision.phaseOrdinal,
                    static_cast<unsigned long long>(draw.sequence),
                    draw.traversalOrder,
                    static_cast<unsigned long long>(draw.meshIdentity),
                    static_cast<unsigned long long>(plan.primitiveIdentity),
                    plan.vertexCount, plan.first, plan.indexCount,
                    plan.indexed ? 1U : 0U,
                    static_cast<unsigned long long>(
                        resolvedDrawProjectionHash(draw)),
                    static_cast<unsigned long long>(resolvedDrawMatrixHash(draw)),
                    decision.referenced, decision.positiveW, decision.negativeW,
                    decision.nearZeroW, decision.allNegativeW ? 1U : 0U,
                    decision.control ? "control" : "guard",
                    decision.armed ? 1U : 0U,
                    decision.suppress ? "suppressed"
                        : (decision.postDoorExterior && decision.allNegativeW
                                ? "candidate_discovered" : "retained"),
                    submitted ? 1U : 0U, decision.suppress ? 1U : 0U);
            };
            const char* const mode = decision.ordinal == 1 ? "wb" : "ab";
            if (std::FILE* const output
                = std::fopen(Wp983PostDoorAllNegativeWGuardTracePath, mode))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }
        void releaseOversizedTextureStaging(std::vector<std::uint32_t>& pixels)
        {
            if (pixels.capacity() * sizeof(std::uint32_t) > RetainedTextureStagingBytes)
                std::vector<std::uint32_t>().swap(pixels);
            else
                pixels.clear();
        }

        void copyColor(const osg::Vec4& source, std::array<float, 4>& destination)
        {
            std::copy(source.ptr(), source.ptr() + 4, destination.begin());
        }

        bool isFatal(ResourceLowerStatus status)
        {
            return status == ResourceLowerStatus::BackendRejected
                || status == ResourceLowerStatus::StagingAllocationFailed;
        }

        bool wp800ReadbackDiagnosticEnabled()
        {
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp800-native-world-readback.enabled", "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
        }

        void traceFirstWp800WorldDraw(
            const ResolvedDraw& draw, const NativeDrawPacket& packet)
        {
            static bool attempted = false;
            if (attempted || !wp800ReadbackDiagnosticEnabled())
                return;
            attempted = true;

            std::array<std::array<float, 4>, 3> source {};
            std::array<std::array<float, 4>, 3> clip {};
            const std::size_t vertexCount = draw.positions != nullptr
                ? std::min<std::size_t>(draw.positions->size(), source.size()) : 0;
            for (std::size_t vertex = 0; vertex < vertexCount; ++vertex)
            {
                const osg::Vec3& value = (*draw.positions)[vertex];
                source[vertex] = { value.x(), value.y(), value.z(), 1.f };
                std::array<float, 4> view {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                    {
                        view[row] += packet.modelView[row * 4 + inner]
                            * source[vertex][inner];
                    }
                }
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                    {
                        clip[vertex][row] += packet.projection[row * 4 + inner]
                            * view[inner];
                    }
                }
            }

            const auto writeTrace = [&draw, &packet, &source, &clip,
                                        vertexCount](std::FILE* output)
            {
                const auto bits = [](float value)
                {
                    std::uint32_t result = 0;
                    static_assert(sizeof(result) == sizeof(value));
                    std::memcpy(&result, &value, sizeof(result));
                    return result;
                };
                bool written = std::fprintf(output,
                    "OPENMW_PS3_NATIVE_WORLD_DRAW schema=1 vertices=%u "
                    "first=%u count=%u indexed=%u depth_test=%u depth_write=%u "
                    "depth_compare=%u depth_near=0x%08x depth_far=0x%08x cull=%u "
                    "front=%u lights=%u ambient=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_ambient=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_diffuse=0x%08x,0x%08x,0x%08x,0x%08x "
                    "material_emission=0x%08x,0x%08x,0x%08x,0x%08x "
                    "fog_color=0x%08x,0x%08x,0x%08x,0x%08x "
                    "fog_start=0x%08x fog_scale=0x%08x\n",
                    static_cast<unsigned int>(vertexCount), packet.first,
                    packet.count, packet.indexed ? 1U : 0U,
                    packet.depthTest ? 1U : 0U, packet.depthWrite ? 1U : 0U,
                    static_cast<unsigned int>(packet.depthCompare),
                    bits(packet.depthNear), bits(packet.depthFar),
                    static_cast<unsigned int>(packet.cullMode),
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(packet.lightCount),
                    bits(draw.frameState.globalAmbient[0]),
                    bits(draw.frameState.globalAmbient[1]),
                    bits(draw.frameState.globalAmbient[2]),
                    bits(draw.frameState.globalAmbient[3]),
                    bits(packet.material.ambient[0]), bits(packet.material.ambient[1]),
                    bits(packet.material.ambient[2]), bits(packet.material.ambient[3]),
                    bits(packet.material.diffuse[0]), bits(packet.material.diffuse[1]),
                    bits(packet.material.diffuse[2]), bits(packet.material.diffuse[3]),
                    bits(packet.material.emission[0]), bits(packet.material.emission[1]),
                    bits(packet.material.emission[2]), bits(packet.material.emission[3]),
                    bits(draw.frameState.fogColor[0]), bits(draw.frameState.fogColor[1]),
                    bits(draw.frameState.fogColor[2]), bits(draw.frameState.fogColor[3]),
                    bits(draw.frameState.fogStart), bits(draw.frameState.fogScale)) > 0;
                const osg::Image* const image = draw.baseTexture != nullptr
                    ? draw.baseTexture->getImage() : nullptr;
                const unsigned char* const textureBytes
                    = image != nullptr ? image->data() : nullptr;
                written = std::fprintf(output,
                    "texture_width=%d texture_height=%d texture_format=0x%x "
                    "texture_type=0x%x texture_first=%02x,%02x,%02x,%02x\n",
                    image != nullptr ? image->s() : 0,
                    image != nullptr ? image->t() : 0,
                    image != nullptr ? image->getPixelFormat() : 0,
                    image != nullptr ? image->getDataType() : 0,
                    textureBytes != nullptr ? textureBytes[0] : 0,
                    textureBytes != nullptr ? textureBytes[1] : 0,
                    textureBytes != nullptr ? textureBytes[2] : 0,
                    textureBytes != nullptr ? textureBytes[3] : 0) > 0 && written;
                for (std::size_t vertex = 0; vertex < vertexCount; ++vertex)
                {
                    written = std::fprintf(output,
                        "vertex%u=0x%08x,0x%08x,0x%08x,0x%08x "
                        "clip%u=0x%08x,0x%08x,0x%08x,0x%08x\n",
                        static_cast<unsigned int>(vertex),
                        bits(source[vertex][0]), bits(source[vertex][1]),
                        bits(source[vertex][2]), bits(source[vertex][3]),
                        static_cast<unsigned int>(vertex),
                        bits(clip[vertex][0]), bits(clip[vertex][1]),
                        bits(clip[vertex][2]), bits(clip[vertex][3])) > 0 && written;
                }
                written = std::fprintf(output, "projection=") > 0 && written;
                for (std::size_t index = 0; index < packet.projection.size(); ++index)
                {
                    written = std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(packet.projection[index])) > 0
                        && written;
                }
                written = std::fprintf(output, "\nmodel_view=") > 0 && written;
                for (std::size_t index = 0; index < packet.modelView.size(); ++index)
                {
                    written = std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",", bits(packet.modelView[index])) > 0
                        && written;
                }
                return std::fprintf(output, "\n") > 0 && written;
            };

            constexpr const char* Path
                = "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_draw.txt";
            if (std::FILE* const output = std::fopen(Path, "wb"))
            {
                static_cast<void>(writeTrace(output));
                static_cast<void>(std::fclose(output));
            }
            static_cast<void>(writeTrace(stdout));
            std::fflush(stdout);
        }
    }

    OsgNativeResourceSink::~OsgNativeResourceSink()
    {
        clear();
    }

    bool OsgNativeResourceSink::emit(
        const ResolvedDraw& draw, const ShaderPack::Permutation& permutation)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::ResourceEmit);
        ++mStats.drawsVisited;
        switch (draw.environmentRoute)
        {
            case EnvironmentRouteCategory::Sky:
                ++mStats.skyDrawsVisited;
                break;
            case EnvironmentRouteCategory::TerrainBase:
                ++mStats.terrainBaseDrawsVisited;
                break;
            case EnvironmentRouteCategory::TerrainBlend:
                ++mStats.terrainBlendDrawsVisited;
                break;
            case EnvironmentRouteCategory::None:
                break;
        }
        if (draw.tes3mpRemoteActor)
            ++mStats.tes3mpRemoteActorDrawsVisited;
        if (draw.tes3mpRemoteActorUpdated)
            ++mStats.tes3mpRemoteActorUpdatedDrawsVisited;
        const bool worldProgram = permutation.id == ShaderPack::ProgramId::WorldLit;
        if (draw.constantWhiteDiffuse && (!worldProgram || !hasConstantWhiteDiffuseInputs(draw)))
        {
            skip(ResourceLowerStatus::InvalidGeometryData);
            return true;
        }
        const bool terrainBaseProgram
            = permutation.id == ShaderPack::ProgramId::TerrainBase;
        const bool terrainBlendProgram
            = permutation.id == ShaderPack::ProgramId::TerrainBlend;
        const bool weightedTerrainBase = terrainBlendProgram
            && draw.environmentRoute == EnvironmentRouteCategory::TerrainBase
            && draw.blendMode == Renderer::NativeBlendMode::WeightedReplace;
        const bool skyProgram
            = permutation.id == ShaderPack::ProgramId::Sky;
        const bool shadowProgram = permutation.id == ShaderPack::ProgramId::ShadowAlpha;
        if (terrainBaseProgram && draw.blendMode != Renderer::NativeBlendMode::Disabled)
        {
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        if ((draw.environmentRoute == EnvironmentRouteCategory::Sky)
            != skyProgram)
        {
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        if ((draw.environmentRoute == EnvironmentRouteCategory::TerrainBlend || weightedTerrainBase)
            != terrainBlendProgram)
        {
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        const bool moonSkyPass = skyProgram && draw.skyPass == 3;
        const bool secondaryTexture = terrainBlendProgram || moonSkyPass;
        const bool glareSkyPass = skyProgram && draw.skyPass == 6;
        const bool skyOverlay = glareSkyPass || (skyProgram && draw.skyPass == 4 && draw.binNumber == 13);
        if (skyProgram
            && ((draw.activeTextureUnitMask & ~0x8000ULL) != (moonSkyPass ? 3U : 1U)
                || draw.skyPass > 6
                || !std::isfinite(draw.skyOpacity)
                || draw.skyOpacity < 0.f || draw.skyOpacity > 1.f
                || draw.depthTest == skyOverlay || draw.depthWrite
                || draw.depthCompare != Renderer::DepthCompare::LessOrEqual
                || draw.blendMode != (moonSkyPass ? Renderer::NativeBlendMode::PremultipliedAlpha
                    : glareSkyPass ? Renderer::NativeBlendMode::Additive : Renderer::NativeBlendMode::Alpha)
                || (draw.skyPass == 5 && draw.colorWriteMask != 0)
                || draw.alphaTest || draw.shadowBindingCount != 0
                || ((draw.skyPass == 0) != (draw.texCoords == nullptr))))
        {
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
#if defined(__PSL1GHT__)
        if (skyProgram && draw.skyPass == 2
            && wp1002CloudPassSuppressed())
        {
            // WP1002 release-disabled diagnostic: preserve atmosphere and all
            // exact extraction/lowering contracts while omitting only the
            // cloud backend submission for a same-build framebuffer A/B.
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
#endif
        if (terrainBlendProgram
            && (draw.activeTextureUnitMask != 0x3U
                || draw.blendTexture == nullptr
                || draw.blendTextureIdentity == 0
                || !draw.depthTest || !draw.depthWrite
                || draw.depthCompare != (weightedTerrainBase
                    ? Renderer::DepthCompare::LessOrEqual : Renderer::DepthCompare::Equal)
                || draw.blendMode != (weightedTerrainBase
                    ? Renderer::NativeBlendMode::WeightedReplace : Renderer::NativeBlendMode::Additive)
                || draw.alphaTest || draw.shadowBindingCount != 0))
        {
            // The first weighted layer replaces with LEQUAL; later layers add
            // with EQUAL. Both sample the same diffuse/blend shader contract.
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        if (draw.tes3mpRemoteActorUpdated && worldProgram)
        {
            if (mStats.tes3mpRemoteActorUpdatedWorldDrawsVisited == 0)
            {
                mStats.tes3mpRemoteActorUpdatedFirstSequence = draw.sequence;
                mStats.tes3mpRemoteActorUpdatedFirstProjectionHash
                    = resolvedDrawProjectionHash(draw);
                mStats.tes3mpRemoteActorUpdatedFirstMatrixHash
                    = resolvedDrawMatrixHash(draw);
            }
            ++mStats.tes3mpRemoteActorUpdatedWorldDrawsVisited;
        }
        if (!worldProgram && !terrainBaseProgram
            && !terrainBlendProgram && !skyProgram && !shadowProgram)
        {
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        if (shadowProgram && (!draw.alphaTest || !std::isfinite(draw.alphaRef)
                || std::fabs(draw.alphaRef - 0.5f) > 0.0001f))
        {
            // This microcode has one finite alpha-test permutation. Do not
            // lower another threshold as though it were equivalent.
            skip(ResourceLowerStatus::UnsupportedProgram);
            return true;
        }
        if ((worldProgram || terrainBaseProgram || terrainBlendProgram
                || skyProgram)
            && !mBackend.updateWorldFrameState(draw.frameState))
        {
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }

        const bool diagnosticUnlitGeometry
            = draw.singlePlayerWorldDiagnosticUnlitColor;
        const bool diagnosticTriangleGeometry
            = draw.singlePlayerWorldDiagnosticTriangle
            || draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment
            || draw.singlePlayerWorldDiagnosticWorldVertexLightingFragment
            || draw.singlePlayerWorldDiagnosticWorldPositionConstantColor
            || draw.singlePlayerWorldDiagnosticWorldPositionVertexColor
            || draw.singlePlayerWorldDiagnosticWorldSignatureVertexColor
            || draw.singlePlayerWorldDiagnosticWorldInputVertexColor
            || draw.singlePlayerWorldDiagnosticWorldViewPositionVertexColor
            || draw.singlePlayerWorldDiagnosticWorldShadow0VertexColor
            || draw.singlePlayerWorldDiagnosticWorldShadow1VertexColor
            || draw.singlePlayerWorldDiagnosticWorldShadow2VertexColor
            || draw.singlePlayerWorldDiagnosticWorldSecondaryVertexColor
            || draw.singlePlayerWorldDiagnosticWorldViewShadowsVertexColor
            || draw.singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor
            || draw.singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor
            || draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor
            || draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor
            || draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor;
        GeometryLoweringPlan geometryPlan;
        NativeResourceHandle geometry = InvalidNativeResource;
        const bool reusedGeometry
            = !diagnosticUnlitGeometry && !diagnosticTriangleGeometry
            && reuseGeometry(draw, geometryPlan, geometry);
        ResourceLowerStatus status = ResourceLowerStatus::Ready;
        if (!reusedGeometry)
        {
            status = describeGeometry(draw, geometryPlan);
            if (status != ResourceLowerStatus::Ready)
            {
                skip(status);
                return true;
            }
        }
        TextureLoweringPlan texturePlan;
        status = describeTexture(draw, texturePlan);
        if (status != ResourceLowerStatus::Ready)
        {
            skip(status);
            return true;
        }
        TextureLoweringPlan blendTexturePlan;
        ResolvedDraw blendTextureDraw;
        if (secondaryTexture)
        {
            blendTextureDraw = draw;
            blendTextureDraw.baseTexture = draw.blendTexture;
            blendTextureDraw.textureIdentity = draw.blendTextureIdentity;
            status = describeTexture(blendTextureDraw, blendTexturePlan);
            if (status != ResourceLowerStatus::Ready)
            {
                skip(status);
                return true;
            }
        }

        if (diagnosticUnlitGeometry)
        {
            if (!ensureDiagnosticUnlitTriangle(geometryPlan, geometry))
                return !isFatal(mLastResourceStatus);
        }
        else if (diagnosticTriangleGeometry)
        {
            if (!ensureDiagnosticTriangle(geometryPlan, geometry))
                return !isFatal(mLastResourceStatus);
        }
        else if (!reusedGeometry
            && !ensureGeometry(draw, geometryPlan, geometry))
            return !isFatal(mLastResourceStatus);
        NativeResourceHandle texture = InvalidNativeResource;
        if (!ensureTexture(draw, texturePlan, texture))
            return !isFatal(mLastResourceStatus);
        if (terrainBaseProgram && wp1102TerrainWhiteTextureEnabled()
            && !ensureDiagnosticTexture(texture, false))
        {
            return !isFatal(mLastResourceStatus);
        }
        static bool wp1102WhiteTextureReported = false;
        if (terrainBaseProgram && wp1102TerrainWhiteTextureEnabled()
            && !wp1102WhiteTextureReported)
        {
            std::printf(
                "OPENMW_PS3_WP1102_TERRAIN_WHITE_TEXTURE schema=1 "
                "argb=ffffffff width=1 height=1 replacement=1 handle=%u\n",
                texture);
            std::fflush(stdout);
            wp1102WhiteTextureReported = true;
        }
        NativeResourceHandle blendTexture = InvalidNativeResource;
        if (secondaryTexture
            && !ensureTexture(blendTextureDraw, blendTexturePlan, blendTexture, texture))
            return !isFatal(mLastResourceStatus);
        if (draw.tes3mpRemoteActorDiagnosticHighlight
            && !draw.tes3mpRemoteActorDiagnosticPreserveSourceTexture
            && !ensureDiagnosticTexture(texture, true))
        {
            return !isFatal(mLastResourceStatus);
        }

        std::array<NativeResourceHandle, 3> shadowTextures {};
        if (worldProgram && draw.shadowBindingCount != 0 && mResolveFrameTextures)
        {
            std::uint64_t representedTextureUnits = 1;
            if (draw.shadowBindingCount != draw.shadowBindings.size()
                || draw.shadowMatrixValueMask != 0x7U)
            {
                skip(ResourceLowerStatus::UnsupportedAuxiliaryTextures);
                return true;
            }
            for (std::size_t cascade = 0; cascade < draw.shadowBindings.size(); ++cascade)
            {
                const ResolvedShadowBinding& binding = draw.shadowBindings[cascade];
                if (binding.textureIdentity == 0 || binding.texture == nullptr
                    || binding.sourceTextureUnit == 0 || binding.sourceTextureUnit >= 64
                    || (representedTextureUnits & (std::uint64_t { 1 } << binding.sourceTextureUnit)) != 0)
                {
                    skip(ResourceLowerStatus::UnsupportedAuxiliaryTextures);
                    return true;
                }
                representedTextureUnits |= std::uint64_t { 1 } << binding.sourceTextureUnit;
                ++mStats.frameTextureLookups;
                shadowTextures[cascade] = mBackend.resolveFrameTexture({
                    NativeFrameTextureRole::ShadowCascade,
                    binding.textureIdentity,
                    binding.sourceTextureUnit,
                    static_cast<std::uint8_t>(cascade),
                });
                if (shadowTextures[cascade] == InvalidNativeResource)
                {
                    ++mStats.frameTextureMisses;
                    skip(ResourceLowerStatus::UnresolvedFrameTexture);
                    return true;
                }
                ++mStats.frameTextureHits;
            }
        }
        else if (worldProgram && draw.shadowBindingCount != 0)
            mStats.frameTextureBypasses += draw.shadowBindingCount;

        // OpenMW binds globally reserved render textures (for example the
        // opaque-depth input) on the state stack even when this exact, hashed
        // world permutation does not sample them.  The permutation identity is
        // the fail-closed resource contract; therefore only its recognized
        // base and shadow inputs are lowered, while unrelated bound units are
        // passive state rather than an unsupported material feature.

        NativeDrawPacket packet;
        packet.program = permutation.id;
        packet.geometry = geometry;
        packet.texture = texture;
        packet.blendTexture = blendTexture;
        packet.shadowTextures = shadowTextures;
        packet.shadowTextureCount
            = worldProgram && mResolveFrameTextures ? draw.shadowBindingCount : 0;
        if (worldProgram)
        {
            for (std::size_t cascade = 0; cascade < draw.shadowBindings.size(); ++cascade)
                packet.shadowMatrices[cascade] = draw.shadowBindings[cascade].matrix;
        }
        packet.first = geometryPlan.first;
        packet.count = geometryPlan.indexCount;
        packet.indexed = geometryPlan.indexed;
        packet.depthTest = draw.depthTest;
        packet.depthWrite = draw.depthWrite;
        packet.colorWriteMask = draw.colorWriteMask;
        packet.depthCompare = draw.depthCompare;
        packet.blendMode = draw.blendMode;
        packet.cullMode = draw.cullMode;
        packet.frontWinding = draw.frontWinding;
        packet.depthNear = draw.depthNear;
        packet.depthFar = draw.depthFar;
        packet.wrapS = texturePlan.wrapS;
        packet.wrapT = texturePlan.wrapT;
        packet.minFilter = texturePlan.minFilter;
        packet.magFilter = texturePlan.magFilter;
        packet.maxAnisotropy = texturePlan.maxAnisotropy;
        packet.minLod = texturePlan.minLod;
        packet.maxLod = texturePlan.maxLod;
        packet.lodBias = texturePlan.lodBias;
        if (secondaryTexture)
        {
            packet.blendWrapS = blendTexturePlan.wrapS;
            packet.blendWrapT = blendTexturePlan.wrapT;
            packet.blendMinFilter = blendTexturePlan.minFilter;
            packet.blendMagFilter = blendTexturePlan.magFilter;
            packet.blendMaxAnisotropy = blendTexturePlan.maxAnisotropy;
            packet.blendMinLod = blendTexturePlan.minLod;
            packet.blendMaxLod = blendTexturePlan.maxLod;
            packet.blendLodBias = blendTexturePlan.lodBias;
        }
        packet.lights = draw.lights;
        packet.lightCount = draw.lightCount;
        packet.emissiveMultiplier = draw.emissiveMultiplier;
        packet.specularStrength = draw.specularStrength;
        packet.alphaRef = draw.alphaRef;
        packet.alphaTest = draw.alphaTest;
        packet.skyPass = draw.skyPass;
        // WP1108 proved that pass-0 atmosphere vertices and the production
        // fragment program write the expected sky color when culling is
        // disabled, while every back-culled variant is a framebuffer no-op.
        // The atmosphere dome is intentionally two-sided and opaque on the
        // PS3 native path. WP1109 proved that retaining its captured alpha
        // blend still leaves the ordinary background blank. Preserve the
        // captured cull/blend state for cloud pass 2 and every non-sky packet.
        if (skyProgram && packet.skyPass == 0)
        {
            const Renderer::CullMode sourceCullMode = packet.cullMode;
            const Renderer::NativeBlendMode sourceBlendMode = packet.blendMode;
            packet.cullMode = Renderer::CullMode::None;
            packet.blendMode = Renderer::NativeBlendMode::Disabled;
            static bool repairLogged = false;
            if (!repairLogged)
            {
                repairLogged = true;
                std::printf(
                    "OPENMW_PS3_WP1111_ATMOSPHERE_PACKET_LOWERING schema=1 "
                    "release_default=1 sky_pass=0 source_cull=%u "
                    "applied_cull=0 source_blend=%u applied_blend=0 "
                    "cloud_pass_affected=0\n",
                    static_cast<unsigned int>(sourceCullMode),
                    static_cast<unsigned int>(sourceBlendMode));
                std::fflush(stdout);
            }
        }
        packet.skyOpacity = draw.skyOpacity;
        packet.diagnosticUnlitColor
            = draw.singlePlayerWorldDiagnosticUnlitColor;
        packet.diagnosticWorldVertexConstantFragment
            = draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment;
        packet.diagnosticWorldVertexLightingFragment
            = draw.singlePlayerWorldDiagnosticWorldVertexLightingFragment;
        packet.diagnosticWorldPositionConstantColor
            = draw.singlePlayerWorldDiagnosticWorldPositionConstantColor;
        packet.diagnosticWorldPositionVertexColor
            = draw.singlePlayerWorldDiagnosticWorldPositionVertexColor;
        packet.diagnosticWorldSignatureVertexColor
            = draw.singlePlayerWorldDiagnosticWorldSignatureVertexColor;
        packet.diagnosticWorldInputVertexColor
            = draw.singlePlayerWorldDiagnosticWorldInputVertexColor;
        packet.diagnosticWorldViewPositionVertexColor
            = draw.singlePlayerWorldDiagnosticWorldViewPositionVertexColor;
        packet.diagnosticWorldShadow0VertexColor
            = draw.singlePlayerWorldDiagnosticWorldShadow0VertexColor;
        packet.diagnosticWorldShadow1VertexColor
            = draw.singlePlayerWorldDiagnosticWorldShadow1VertexColor;
        packet.diagnosticWorldShadow2VertexColor
            = draw.singlePlayerWorldDiagnosticWorldShadow2VertexColor;
        packet.diagnosticWorldSecondaryVertexColor
            = draw.singlePlayerWorldDiagnosticWorldSecondaryVertexColor;
        packet.diagnosticWorldViewShadowsVertexColor
            = draw.singlePlayerWorldDiagnosticWorldViewShadowsVertexColor;
        packet.diagnosticWorldGlobalAmbientVertexColor
            = draw.singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor;
        packet.diagnosticWorldMaterialAmbientVertexColor
            = draw.singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor;
        packet.diagnosticWorldAmbientEmissionVertexColor
            = draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor;
        packet.diagnosticWorldDirectionalDiffuseVertexColor
            = draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor;
        packet.diagnosticWorldPointLightPrimaryVertexColor
            = draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor;
        if (draw.simpleWater && wp1115WaterCoverageEnabled())
        {
            packet.diagnosticWorldVertexConstantFragment = true;
            static bool reported = false;
            if (!reported)
            {
                reported = true;
                std::printf(
                    "OPENMW_PS3_WP1115_WATER_COVERAGE schema=1 "
                    "diagnostic=1 fragment=constant_magenta "
                    "source_blend=alpha depth_test=%u depth_write=%u "
                    "geometry=%u indices=%u\n",
                    packet.depthTest ? 1U : 0U,
                    packet.depthWrite ? 1U : 0U,
                    packet.geometry, packet.count);
                std::fflush(stdout);
            }
        }
        if (draw.simpleWater && wp1116WaterDepthBypassEnabled())
        {
            const bool sourceDepthTest = packet.depthTest;
            packet.diagnosticWorldVertexConstantFragment = true;
            packet.depthTest = false;
            static bool reported = false;
            if (!reported)
            {
                reported = true;
                std::printf(
                    "OPENMW_PS3_WP1116_WATER_DEPTH_BYPASS schema=1 "
                    "diagnostic=1 fragment=constant_magenta "
                    "depth_test_source=%u depth_test_applied=0 depth_write=%u "
                    "geometry=%u indices=%u\n",
                    sourceDepthTest ? 1U : 0U,
                    packet.depthWrite ? 1U : 0U,
                    packet.geometry, packet.count);
                std::fflush(stdout);
            }
        }
        packet.viewport = draw.viewport;
        packet.scissor = draw.scissor;
        packet.projection = draw.projection;
        packet.modelView = draw.modelView;
        packet.textureMatrix = draw.textureMatrix;
        packet.blendTextureMatrix = draw.blendTextureMatrix;
        if (draw.material != nullptr)
        {
            copyColor(draw.material->getAmbient(osg::Material::FRONT), packet.material.ambient);
            copyColor(draw.material->getDiffuse(osg::Material::FRONT), packet.material.diffuse);
            copyColor(draw.material->getEmission(osg::Material::FRONT), packet.material.emission);
            copyColor(draw.material->getSpecular(osg::Material::FRONT), packet.material.specular);
            packet.material.shininess = draw.material->getShininess(osg::Material::FRONT);
        }
        if (moonSkyPass)
        {
            packet.material.diffuse = draw.moonBlend;
            packet.material.ambient = draw.atmosphereFade;
        }
        if (draw.tes3mpRemoteActorDiagnosticHighlight)
        {
            if (!draw.tes3mpRemoteActorDiagnosticPreserveRasterState)
            {
                packet.depthTest = false;
                packet.depthWrite = false;
                packet.cullMode = Renderer::CullMode::None;
                packet.alphaRef = 0.f;
                packet.alphaTest = false;
            }
            if (!draw.tes3mpRemoteActorDiagnosticPreserveMaterial)
            {
                packet.emissiveMultiplier = 1.f;
                packet.material.ambient = { 1.f, 0.f, 1.f, 1.f };
                packet.material.diffuse = { 1.f, 0.f, 1.f, 1.f };
                packet.material.emission = { 1.f, 0.f, 1.f, 1.f };
                packet.material.specular = { 0.f, 0.f, 0.f, 1.f };
                packet.material.shininess = 0.f;
            }
        }
        if (draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor)
        {
            packet.emissiveMultiplier = 1.f;
            packet.material.ambient = { 1.f, 1.f, 1.f, 1.f };
            packet.material.emission = { 1.f, 0.f, 0.f, 1.f };
        }
        if (draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor)
        {
            packet.lightCount = 1;
            packet.lights[0].position = { 0.f, 0.f, 1.f, 0.f };
            packet.lights[0].ambient = { 0.f, 0.f, 0.f, 1.f };
            packet.lights[0].diffuse = { 1.f, 0.f, 0.f, 1.f };
            packet.lights[0].specular = { 0.f, 0.f, 0.f, 1.f };
            packet.emissiveMultiplier = 1.f;
            packet.material.ambient = { 1.f, 1.f, 1.f, 1.f };
            packet.material.diffuse = { 1.f, 1.f, 1.f, 1.f };
            packet.material.emission = { 0.f, 1.f, 0.f, 1.f };
            packet.material.specular = { 0.f, 0.f, 0.f, 1.f };
        }
        if (draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor)
        {
            packet.lights = {};
            packet.lightCount = 2;
            packet.lights[0].position = { 0.f, 0.f, 1.f, 0.f };
            packet.lights[0].diffuse = { 0.f, 0.f, 0.f, 1.f };
            packet.lights[1].position = { 0.f, 0.f, 1.f, 1.f };
            packet.lights[1].ambient = { 0.f, 1.f, 0.f, 1.f };
            packet.lights[1].diffuse = { 1.f, 0.f, 0.f, 1.f };
            packet.lights[1].attenuation = { 1.f, 0.f, 0.f, 100.f };
            packet.emissiveMultiplier = 1.f;
            packet.material.ambient = { 1.f, 1.f, 1.f, 1.f };
            packet.material.diffuse = { 1.f, 1.f, 1.f, 1.f };
            packet.material.emission = { 0.f, 0.f, 1.f, 1.f };
            packet.material.specular = { 0.f, 0.f, 0.f, 1.f };
        }
        if (worldProgram)
            traceFirstWp800WorldDraw(draw, packet);
        if (terrainBaseProgram)
        {
            traceWp1095TerrainBaseOutput(
                draw, geometryPlan, texturePlan, packet, geometry);
        }
        const bool wp980TerrainGuard
            = wp980OrthographicTerrainGuardEnabled()
            && (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase
                || draw.environmentRoute
                    == EnvironmentRouteCategory::TerrainBlend);
        const bool wp980Perspective
            = std::fabs(packet.projection[15]) < 0.00001f;
        if (wp980TerrainGuard && !wp980Perspective)
        {
            traceWp980OrthographicTerrainDecision(
                draw, geometryPlan, packet, geometry, false, true);
            ++mStats.wp980OrthographicTerrainDrawsSuppressed;
            if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase)
                ++mStats.wp980OrthographicTerrainBaseDrawsSuppressed;
            else
                ++mStats.wp980OrthographicTerrainBlendDrawsSuppressed;
            mLastResourceStatus = ResourceLowerStatus::Ready;
            return true;
        }
        const Wp982PostDoorMixedWDecision wp982Decision
            = evaluateWp982PostDoorMixedWGuard(draw, geometryPlan, packet);
        if (wp982Decision.suppress)
        {
            traceWp982PostDoorMixedWDecision(
                draw, geometryPlan, wp982Decision, false);
            ++mStats.wp982PostDoorMixedWDrawsSuppressed;
            if (wp982Decision.unique)
            {
                ++mStats.wp982UniqueDrawDecisions;
                ++mStats.wp982PostDoorExteriorUniqueDecisions;
                ++mStats.wp982PostDoorMixedWUniqueCandidates;
            }
            mLastResourceStatus = ResourceLowerStatus::Ready;
            return true;
        }
        const Wp983PostDoorAllNegativeWDecision wp983Decision
            = evaluateWp983PostDoorAllNegativeWGuard(draw, geometryPlan, packet);
        if (wp983Decision.suppress)
        {
            traceWp983PostDoorAllNegativeWDecision(
                draw, geometryPlan, wp983Decision, false);
            ++mStats.wp983PostDoorAllNegativeWCandidateRepeats;
            ++mStats.wp983PostDoorAllNegativeWDrawsSuppressed;
            if (wp983Decision.unique)
            {
                ++mStats.wp983UniqueDrawDecisions;
                ++mStats.wp983PostDoorExteriorUniqueDecisions;
                ++mStats.wp983PostDoorAllNegativeWUniqueCandidates;
            }
            mLastResourceStatus = ResourceLowerStatus::Ready;
            return true;
        }
        const Wp987DominantShapeMode wp987Mode
            = wp987DominantShapeMode();
        const bool wp987PerspectiveWorldLit
            = wp987Mode != Wp987DominantShapeMode::Disabled
            && wp985CameraToggleComplete()
            && worldProgram
            && draw.environmentRoute == EnvironmentRouteCategory::None
            && std::fabs(packet.projection[15]) < 0.00001f
            && !draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment;
        const bool wp987TargetShape = wp987PerspectiveWorldLit
            && geometryPlan.vertexCount == Wp987TargetVertexCount
            && geometryPlan.indexCount / 3U == Wp987TargetTriangleCount;
        Wp987DominantShapeFrameState& wp987State
            = wp987DominantShapeFrameState();
        if (wp987PerspectiveWorldLit)
            ++wp987State.observed;
        if (wp987TargetShape)
        {
            ++wp987State.matched;
            if (wp987State.matched == 1)
            {
                wp987State.sequence = draw.sequence;
                wp987State.traversal = draw.traversalOrder;
                wp987State.meshIdentity = draw.meshIdentity;
                wp987State.primitiveIdentity
                    = geometryPlan.primitiveIdentity;
                wp987State.geometry = packet.geometry;
                wp987State.vertexCount
                    = geometryPlan.vertexCount;
                wp987State.triangleCount
                    = geometryPlan.indexCount / 3U;
            }
            if (wp987Mode == Wp987DominantShapeMode::Suppress)
            {
                ++wp987State.suppressed;
                mLastResourceStatus = ResourceLowerStatus::Ready;
                return true;
            }
        }
#if defined(__PSL1GHT__)
        const Renderer::FrontWinding wp1005SourceFrontWinding
            = packet.frontWinding;
        applyWp1005CloudFrontFaceCompensation(packet);
#endif
        if (!mBackend.submit(packet))
        {
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
#if defined(__PSL1GHT__)
        traceWp1005CloudFrontFace(packet, wp1005SourceFrontWinding);
        traceWp1003CloudContract(draw, geometryPlan, texturePlan, packet);
        traceWp1004Wp1105SkyRasterCandidates(draw, geometryPlan, packet);
        traceWp1000SkyNativeSubmission(
            draw, geometryPlan, texturePlan, packet);
#endif
        if (wp987PerspectiveWorldLit)
        {
            if (wp987TargetShape)
                ++wp987State.targetSubmitted;
            else
                ++wp987State.nonTargetSubmitted;
        }
        if (worldProgram
            && draw.environmentRoute == EnvironmentRouteCategory::None
            && std::fabs(packet.projection[15]) < 0.00001f
            && !draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment)
        {
            cacheWp985ContributionAtlas(draw, geometryPlan, packet);
        }
        const bool wp984MatrixAnchor = wp984MatrixConventionAnchorEnabled()
            && worldProgram
            && draw.environmentRoute == EnvironmentRouteCategory::None
            && std::fabs(packet.projection[15]) < 0.00001f
            && !draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment;
        if (wp984MatrixAnchor)
        {
            GeometryLoweringPlan anchorPlan;
            NativeResourceHandle anchorGeometry = InvalidNativeResource;
            if (!ensureDiagnosticTriangle(anchorPlan, anchorGeometry))
                return !isFatal(mLastResourceStatus);

            NativeDrawPacket anchor;
            anchor.program = ShaderPack::ProgramId::WorldLit;
            anchor.geometry = anchorGeometry;
            anchor.texture = packet.texture;
            anchor.first = 0;
            anchor.count = 3;
            anchor.indexed = true;
            anchor.depthTest = false;
            anchor.depthWrite = false;
            anchor.depthCompare = Renderer::DepthCompare::Less;
            anchor.cullMode = Renderer::CullMode::None;
            anchor.frontWinding = Renderer::FrontWinding::CounterClockwise;
            anchor.depthNear = 0.f;
            anchor.depthFar = 1.f;
            anchor.blendMode = Renderer::NativeBlendMode::Disabled;
            anchor.alphaTest = false;
            anchor.diagnosticWorldVertexConstantFragment = true;
            anchor.diagnosticWp984MatrixConventionAnchor = true;
            anchor.projection = Wp984MatrixConventionProjection;
            anchor.modelView = Wp984MatrixConventionModelView;
            anchor.textureMatrix = {
                1.f, 0.f, 0.f, 0.f,
                0.f, 1.f, 0.f, 0.f,
                0.f, 0.f, 1.f, 0.f,
                0.f, 0.f, 0.f, 1.f,
            };
            const std::array<float, 16> anchorMvp = multiplyMatrix(
                anchor.projection, anchor.modelView);
            traceWp984CpuMatrixConventionAnchor(draw, packet, anchorMvp);
            if (!mBackend.submit(anchor))
            {
                skip(ResourceLowerStatus::BackendRejected);
                return false;
            }
        }
        if (wp982Decision.enabled)
        {
            traceWp982PostDoorMixedWDecision(
                draw, geometryPlan, wp982Decision, true);
            ++mStats.wp982PerspectiveWorldLitDrawsRetained;
            if (wp982Decision.unique)
            {
                ++mStats.wp982UniqueDrawDecisions;
                if (wp982Decision.postDoorExterior)
                {
                    ++mStats.wp982PostDoorExteriorUniqueDecisions;
                    if (wp982Decision.mixedW)
                        ++mStats.wp982PostDoorMixedWUniqueCandidates;
                }
                else
                    ++mStats.wp982InitialCabinUniqueRetained;
            }
        }
        if (wp983Decision.enabled)
        {
            traceWp983PostDoorAllNegativeWDecision(
                draw, geometryPlan, wp983Decision, true);
            ++mStats.wp983PerspectiveWorldLitDrawsRetained;
            if (wp983Decision.candidateRepeat)
                ++mStats.wp983PostDoorAllNegativeWCandidateRepeats;
            if (wp983Decision.unique)
            {
                ++mStats.wp983UniqueDrawDecisions;
                if (wp983Decision.postDoorExterior)
                {
                    ++mStats.wp983PostDoorExteriorUniqueDecisions;
                    if (wp983Decision.allNegativeW)
                        ++mStats.wp983PostDoorAllNegativeWUniqueCandidates;
                }
                else
                    ++mStats.wp983InitialCabinUniqueRetained;
            }
        }
        if (worldProgram)
        {
            traceWp971OrdinaryGeometryBoundary(
                draw, geometryPlan, packet, geometry);
        }
        traceWp979EnvironmentTransformCensus(
            draw, geometryPlan, packet, geometry);
        if (worldProgram && std::fabs(packet.projection[15]) < 0.00001f
            && draw.environmentRoute == EnvironmentRouteCategory::None)
        {
            ++mStats.wp981PerspectiveWorldLitDrawsSubmitted;
            if (traceWp981PerspectiveWorldLitCensus(
                    draw, geometryPlan, texturePlan, packet, geometry))
            {
                ++mStats.wp981PerspectiveWorldLitUniqueDraws;
            }
        }
        if (wp980TerrainGuard && wp980Perspective)
        {
            traceWp980OrthographicTerrainDecision(
                draw, geometryPlan, packet, geometry, true, false);
            ++mStats.wp980PerspectiveTerrainDrawsSubmitted;
            if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase)
                ++mStats.wp980PerspectiveTerrainBaseDrawsSubmitted;
            else
                ++mStats.wp980PerspectiveTerrainBlendDrawsSubmitted;
        }
        ++mStats.drawsSubmitted;
        switch (draw.environmentRoute)
        {
            case EnvironmentRouteCategory::Sky:
                ++mStats.skyDrawsSubmitted;
                break;
            case EnvironmentRouteCategory::TerrainBase:
                ++mStats.terrainBaseDrawsSubmitted;
                break;
            case EnvironmentRouteCategory::TerrainBlend:
                ++mStats.terrainBlendDrawsSubmitted;
                break;
            case EnvironmentRouteCategory::None:
                break;
        }
        if (draw.tes3mpRemoteActor)
            ++mStats.tes3mpRemoteActorDrawsSubmitted;
        if (draw.tes3mpRemoteActorUpdated)
        {
            ++mStats.tes3mpRemoteActorUpdatedDrawsSubmitted;
            if (worldProgram)
                ++mStats.tes3mpRemoteActorUpdatedWorldDrawsSubmitted;
        }
        if (draw.tes3mpRemoteActorDiagnosticHighlight)
        {
            ++mStats.tes3mpRemoteActorDiagnosticDrawsSubmitted;
            if (draw.tes3mpRemoteActorDiagnosticPreserveRasterState)
            {
                ++mStats
                    .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted;
            }
            if (draw.tes3mpRemoteActorDiagnosticPreserveSourceTexture)
            {
                ++mStats
                    .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted;
            }
            if (draw.tes3mpRemoteActorDiagnosticPreserveMaterial)
            {
                ++mStats
                    .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted;
            }
        }
        if (draw.singlePlayerWorldDiagnosticBoundsTransform)
        {
            ++mStats.singlePlayerWorldDiagnosticBoundsDrawsSubmitted;
            if (geometryPlan.indexed)
                ++mStats.singlePlayerWorldDiagnosticBoundsIndexedDrawsSubmitted;
            mStats.singlePlayerWorldDiagnosticBoundsVerticesSubmitted
                += geometryPlan.vertexCount;
            mStats.singlePlayerWorldDiagnosticBoundsElementsSubmitted
                += geometryPlan.indexCount;
        }
        if (draw.singlePlayerWorldDiagnosticTriangle)
            ++mStats.singlePlayerWorldDiagnosticTriangleDrawsSubmitted;
        if (draw.singlePlayerWorldDiagnosticUnlitColor)
            ++mStats.singlePlayerWorldDiagnosticUnlitDrawsSubmitted;
        if (draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldVertexConstantFragmentDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldVertexLightingFragment)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldVertexLightingFragmentDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldPositionConstantColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldPositionConstantColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldPositionVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldPositionVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldSignatureVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldInputVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldInputVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldViewPositionVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldViewPositionVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldShadow0VertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldShadow0VertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldShadow1VertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldShadow1VertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldShadow2VertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldShadow2VertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldSecondaryVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldSecondaryVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldViewShadowsVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldViewShadowsVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted;
        }
        if (draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor)
        {
            ++mStats
                  .singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted;
        }
        mLastResourceStatus = ResourceLowerStatus::Ready;
        return true;
    }

    void OsgNativeResourceSink::cacheWp985ContributionAtlas(
        const ResolvedDraw& draw, const GeometryLoweringPlan& plan,
        const NativeDrawPacket& packet)
    {
        if ((!wp985ContributionAtlasEnabled() && !wp986IdentityOverlayEnabled())
            || !wp985CameraToggleComplete())
            return;
        ++mWp985ContributionAtlasObservedCount;
        if (mWp985ContributionAtlasEntryCount
            == mWp985ContributionAtlasEntries.size())
            return;

        Wp985ContributionAtlasEntry& entry
            = mWp985ContributionAtlasEntries[mWp985ContributionAtlasEntryCount++];
        entry = {};
        entry.packet = packet;
        entry.sequence = draw.sequence;
        entry.traversal = draw.traversalOrder;
        entry.meshIdentity = draw.meshIdentity;
        entry.primitiveIdentity = plan.primitiveIdentity;
        entry.vertexCount = plan.vertexCount;
        entry.triangleCount = plan.indexCount / 3U;
        entry.ndcMinimum = {
            std::numeric_limits<float>::infinity(),
            std::numeric_limits<float>::infinity(),
        };
        entry.ndcMaximum = {
            -std::numeric_limits<float>::infinity(),
            -std::numeric_limits<float>::infinity(),
        };
        const std::array<float, 16> modelViewProjection
            = multiplyMatrix(packet.projection, packet.modelView);
        for (std::uint32_t triangle = 0; triangle < entry.triangleCount; ++triangle)
        {
            std::array<std::array<float, 4>, 3> clip {};
            bool valid = true;
            for (std::uint32_t vertex = 0; vertex < 3; ++vertex)
            {
                const std::uint32_t element = triangle * 3U + vertex;
                const std::uint32_t index = plan.indexed
                    ? plan.indices[element] : plan.first + element;
                if (index >= draw.positions->size())
                {
                    valid = false;
                    break;
                }
                clip[vertex] = transformPoint(
                    modelViewProjection, (*draw.positions)[index]);
            }
            if (valid && clipWp985Triangle(
                    clip, entry.ndcMinimum, entry.ndcMaximum))
            {
                ++entry.visibleTriangleCount;
            }
        }
        entry.visible = entry.visibleTriangleCount != 0;
    }

    bool OsgNativeResourceSink::finishWp985ContributionAtlas()
    {
        if (!wp985ContributionAtlasEnabled())
            return true;
        const std::size_t entryCount = mWp985ContributionAtlasEntryCount;
        const std::size_t observedCount = mWp985ContributionAtlasObservedCount;
        mWp985ContributionAtlasEntryCount = 0;
        mWp985ContributionAtlasObservedCount = 0;
        if (wp985DoorTransitionReadbackCaptured()
            || !wp985CameraToggleComplete()
            || entryCount < Wp985MinimumAtlasEntries)
        {
            return true;
        }
        if (entryCount != observedCount)
            return false;
        const std::uint16_t epoch = ++mWp985ContributionAtlasEpoch;

        std::FILE* const trace
            = std::fopen(Wp985ContributionAtlasTracePath, "wb");
        if (trace == nullptr)
            return false;
        std::fprintf(trace,
            "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CONFIG schema=1 "
            "epoch=%u entries=%u observed=%u columns=%u rows=%u "
            "tile_width=%u tile_height=%u "
            "source_submitted_first=1 release_default=0 "
            "replay_until_readback=1 "
            "vertex_program=world_lit fragment_program=constant_magenta "
            "depth_test=0 depth_write=0 cull=none "
            "cpu_clip_planes=left,right,bottom,top,near,far\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(entryCount),
            static_cast<unsigned int>(observedCount),
            static_cast<unsigned int>(Wp985AtlasColumns),
            static_cast<unsigned int>(Wp985AtlasRows),
            static_cast<unsigned int>(Wp985AtlasTileWidth),
            static_cast<unsigned int>(Wp985AtlasTileHeight));
        for (std::size_t ordinal = 0; ordinal < entryCount; ++ordinal)
        {
            const Wp985ContributionAtlasEntry& entry
                = mWp985ContributionAtlasEntries[ordinal];
            const std::uint16_t tileX = static_cast<std::uint16_t>(
                ordinal % Wp985AtlasColumns) * Wp985AtlasTileWidth;
            const std::uint16_t tileY = static_cast<std::uint16_t>(
                ordinal / Wp985AtlasColumns) * Wp985AtlasTileHeight;
            const std::uint16_t rasterTileY = Wp985AtlasFrameHeight
                - tileY - Wp985AtlasTileHeight;
            const float pixelMinX = entry.visible
                ? static_cast<float>(tileX)
                    + (entry.ndcMinimum[0] + 1.f)
                        * static_cast<float>(Wp985AtlasTileWidth) * 0.5f
                : 0.f;
            const float pixelMaxX = entry.visible
                ? static_cast<float>(tileX)
                    + (entry.ndcMaximum[0] + 1.f)
                        * static_cast<float>(Wp985AtlasTileWidth) * 0.5f
                : 0.f;
            const float pixelMinY = entry.visible
                ? static_cast<float>(rasterTileY)
                    + (1.f - entry.ndcMaximum[1])
                        * static_cast<float>(Wp985AtlasTileHeight) * 0.5f
                : 0.f;
            const float pixelMaxY = entry.visible
                ? static_cast<float>(rasterTileY)
                    + (1.f - entry.ndcMinimum[1])
                        * static_cast<float>(Wp985AtlasTileHeight) * 0.5f
                : 0.f;
            std::fprintf(trace,
                "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CPU schema=1 "
                "ordinal=%u sequence=%llu traversal=%u mesh=0x%llx "
                "primitive=0x%llx geometry=%u vertices=%u triangles=%u "
                "visible_triangles=%u visible=%u tile_x=%u tile_y=%u "
                "raster_tile_y=%u "
                "tile_width=%u tile_height=%u "
                "ndc_min_x=%.9g ndc_min_y=%.9g "
                "ndc_max_x=%.9g ndc_max_y=%.9g "
                "pixel_min_x=%.9g pixel_min_y=%.9g "
                "pixel_max_x=%.9g pixel_max_y=%.9g\n",
                static_cast<unsigned int>(ordinal),
                static_cast<unsigned long long>(entry.sequence),
                entry.traversal,
                static_cast<unsigned long long>(entry.meshIdentity),
                static_cast<unsigned long long>(entry.primitiveIdentity),
                entry.packet.geometry, entry.vertexCount, entry.triangleCount,
                entry.visibleTriangleCount, entry.visible ? 1U : 0U,
                static_cast<unsigned int>(tileX),
                static_cast<unsigned int>(tileY),
                static_cast<unsigned int>(rasterTileY),
                static_cast<unsigned int>(Wp985AtlasTileWidth),
                static_cast<unsigned int>(Wp985AtlasTileHeight),
                entry.visible ? entry.ndcMinimum[0] : 0.f,
                entry.visible ? entry.ndcMinimum[1] : 0.f,
                entry.visible ? entry.ndcMaximum[0] : 0.f,
                entry.visible ? entry.ndcMaximum[1] : 0.f,
                pixelMinX, pixelMinY, pixelMaxX, pixelMaxY);
        }
        static_cast<void>(std::fclose(trace));

        std::size_t submitted = 0;
        for (std::size_t ordinal = 0; ordinal < entryCount; ++ordinal)
        {
            NativeDrawPacket atlas = mWp985ContributionAtlasEntries[ordinal].packet;
            const std::uint16_t tileX = static_cast<std::uint16_t>(
                ordinal % Wp985AtlasColumns) * Wp985AtlasTileWidth;
            const std::uint16_t tileY = static_cast<std::uint16_t>(
                ordinal / Wp985AtlasColumns) * Wp985AtlasTileHeight;
            atlas.viewport = { tileX, tileY,
                Wp985AtlasTileWidth, Wp985AtlasTileHeight, true };
            atlas.scissor = { tileX, tileY,
                Wp985AtlasTileWidth, Wp985AtlasTileHeight, true };
            atlas.depthTest = false;
            atlas.depthWrite = false;
            atlas.cullMode = Renderer::CullMode::None;
            atlas.blendMode = Renderer::NativeBlendMode::Disabled;
            atlas.alphaTest = false;
            atlas.diagnosticWorldVertexConstantFragment = true;
            atlas.diagnosticWp985ContributionAtlas = true;
            atlas.diagnosticWp985ContributionAtlasOrdinal
                = static_cast<std::uint8_t>(ordinal);
            atlas.diagnosticWp985ContributionAtlasEpoch = epoch;
            if (!mBackend.submit(atlas))
                return false;
            ++submitted;
        }

        if (std::FILE* const output
            = std::fopen(Wp985ContributionAtlasTracePath, "ab"))
        {
            std::fprintf(output,
                "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_SUMMARY schema=1 "
                "epoch=%u entries=%u submitted=%u marker=1\n",
                static_cast<unsigned int>(epoch),
                static_cast<unsigned int>(entryCount),
                static_cast<unsigned int>(submitted));
            static_cast<void>(std::fclose(output));
        }
        else
            return false;
        std::FILE* const marker
            = std::fopen(Wp985ContributionAtlasReadyMarkerPath, "wb");
        if (marker == nullptr)
            return false;
        const bool markerWritten = std::fprintf(marker,
            "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_READY schema=1 "
            "epoch=%u entries=%u submitted=%u passed=1\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(entryCount),
            static_cast<unsigned int>(submitted)) > 0;
        const bool markerClosed = std::fclose(marker) == 0;
        return markerWritten && markerClosed && submitted == entryCount;
    }

    bool OsgNativeResourceSink::finishWp986IdentityOverlay()
    {
        if (!wp986IdentityOverlayEnabled())
            return true;
        const std::size_t entryCount = mWp985ContributionAtlasEntryCount;
        const std::size_t observedCount = mWp985ContributionAtlasObservedCount;
        mWp985ContributionAtlasEntryCount = 0;
        mWp985ContributionAtlasObservedCount = 0;
        if (wp985DoorTransitionReadbackCaptured()
            || !wp985CameraToggleComplete()
            || entryCount < Wp985MinimumAtlasEntries)
        {
            return true;
        }
        if (entryCount != observedCount)
            return false;
        const std::uint16_t epoch = ++mWp986IdentityOverlayEpoch;

        std::array<std::size_t, Wp986IdentityTargets.size()> sourceOrdinals {};
        for (std::size_t palette = 0;
             palette < Wp986IdentityTargets.size(); ++palette)
        {
            const Wp986IdentityTarget& target = Wp986IdentityTargets[palette];
            std::size_t matchCount = 0;
            std::size_t matchOrdinal = entryCount;
            for (std::size_t ordinal = 0; ordinal < entryCount; ++ordinal)
            {
                const Wp985ContributionAtlasEntry& entry
                    = mWp985ContributionAtlasEntries[ordinal];
                if (entry.vertexCount == target.vertices
                    && entry.triangleCount == target.triangles)
                {
                    if (matchCount == target.occurrence)
                        matchOrdinal = ordinal;
                    ++matchCount;
                }
            }
            if (matchCount != target.expectedOccurrences
                || matchOrdinal == entryCount)
            {
                if (std::FILE* const mismatch
                    = std::fopen(Wp986IdentityOverlayTracePath, "wb"))
                {
                    std::fprintf(mismatch,
                        "OPENMW_PS3_WP986_IDENTITY_OVERLAY_MISMATCH schema=1 "
                        "epoch=%u entries=%u observed=%u palette=%u "
                        "vertices=%u triangles=%u occurrence=%u "
                        "expected_occurrences=%u actual_occurrences=%u "
                        "ready=0\n",
                        static_cast<unsigned int>(epoch),
                        static_cast<unsigned int>(entryCount),
                        static_cast<unsigned int>(observedCount),
                        static_cast<unsigned int>(palette), target.vertices,
                        target.triangles,
                        static_cast<unsigned int>(target.occurrence),
                        static_cast<unsigned int>(target.expectedOccurrences),
                        static_cast<unsigned int>(matchCount));
                    static_cast<void>(std::fclose(mismatch));
                }
                return true;
            }
            sourceOrdinals[palette] = matchOrdinal;
        }

        std::FILE* const trace
            = std::fopen(Wp986IdentityOverlayTracePath, "wb");
        if (trace == nullptr)
            return false;
        std::fprintf(trace,
            "OPENMW_PS3_WP986_IDENTITY_OVERLAY_CONFIG schema=1 "
            "epoch=%u entries=%u observed=%u selected=%u "
            "source_submitted_first=1 release_default=0 "
            "replay_until_readback=1 selection_key=vertices_triangles_occurrence "
            "vertex_program=world_lit "
            "fragment_program=constant_color depth_test=source "
            "depth_compare=less_equal depth_write=0 blend=0 alpha_test=0 "
            "cull=source\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(entryCount),
            static_cast<unsigned int>(observedCount),
            static_cast<unsigned int>(Wp986IdentityTargets.size()));

        for (std::size_t palette = 0;
             palette < Wp986IdentityTargets.size(); ++palette)
        {
            const std::size_t ordinal = sourceOrdinals[palette];
            const Wp985ContributionAtlasEntry& entry
                = mWp985ContributionAtlasEntries[ordinal];
            const Wp986IdentityTarget& target = Wp986IdentityTargets[palette];
            std::fprintf(trace,
                "OPENMW_PS3_WP986_IDENTITY_OVERLAY_CPU schema=1 "
                "epoch=%u palette=%u color=%s source_ordinal=%u "
                "shape_occurrence=%u expected_occurrences=%u "
                "sequence=%llu traversal=%u mesh=0x%llx primitive=0x%llx "
                "geometry=%u vertices=%u triangles=%u visible_triangles=%u "
                "visible=%u viewport_x=%u viewport_y=%u viewport_width=%u "
                "viewport_height=%u scissor_enabled=%u scissor_x=%u "
                "scissor_y=%u scissor_width=%u scissor_height=%u "
                "source_depth_test=%u source_depth_write=%u\n",
                static_cast<unsigned int>(epoch),
                static_cast<unsigned int>(palette), target.color,
                static_cast<unsigned int>(ordinal),
                static_cast<unsigned int>(target.occurrence),
                static_cast<unsigned int>(target.expectedOccurrences),
                static_cast<unsigned long long>(entry.sequence),
                entry.traversal,
                static_cast<unsigned long long>(entry.meshIdentity),
                static_cast<unsigned long long>(entry.primitiveIdentity),
                entry.packet.geometry, entry.vertexCount, entry.triangleCount,
                entry.visibleTriangleCount, entry.visible ? 1U : 0U,
                static_cast<unsigned int>(entry.packet.viewport.x),
                static_cast<unsigned int>(entry.packet.viewport.y),
                static_cast<unsigned int>(entry.packet.viewport.width),
                static_cast<unsigned int>(entry.packet.viewport.height),
                entry.packet.scissor.enabled ? 1U : 0U,
                static_cast<unsigned int>(entry.packet.scissor.x),
                static_cast<unsigned int>(entry.packet.scissor.y),
                static_cast<unsigned int>(entry.packet.scissor.width),
                static_cast<unsigned int>(entry.packet.scissor.height),
                entry.packet.depthTest ? 1U : 0U,
                entry.packet.depthWrite ? 1U : 0U);
        }
        if (std::fclose(trace) != 0)
            return false;

        std::size_t submitted = 0;
        for (std::size_t palette = 0;
             palette < Wp986IdentityTargets.size(); ++palette)
        {
            const Wp985ContributionAtlasEntry& entry
                = mWp985ContributionAtlasEntries[sourceOrdinals[palette]];
            NativeDrawPacket overlay = entry.packet;
            overlay.depthCompare = Renderer::DepthCompare::LessOrEqual;
            overlay.depthWrite = false;
            overlay.blendMode = Renderer::NativeBlendMode::Disabled;
            overlay.alphaTest = false;
            overlay.diagnosticWorldVertexConstantFragment = true;
            overlay.diagnosticWp986IdentityOverlay = true;
            overlay.diagnosticWp986IdentityPaletteIndex
                = static_cast<std::uint8_t>(palette);
            overlay.diagnosticWp986IdentityOverlayEpoch = epoch;
            if (!mBackend.submit(overlay))
                return false;
            ++submitted;
        }
        std::FILE* const summary
            = std::fopen(Wp986IdentityOverlayTracePath, "ab");
        if (summary == nullptr)
            return false;
        std::fprintf(summary,
            "OPENMW_PS3_WP986_IDENTITY_OVERLAY_SUMMARY schema=1 "
            "epoch=%u entries=%u selected=%u submitted=%u marker=1\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(entryCount),
            static_cast<unsigned int>(Wp986IdentityTargets.size()),
            static_cast<unsigned int>(submitted));
        if (std::fclose(summary) != 0)
            return false;

        std::FILE* const marker
            = std::fopen(Wp986IdentityOverlayReadyMarkerPath, "wb");
        if (marker == nullptr)
            return false;
        const bool markerWritten = std::fprintf(marker,
            "OPENMW_PS3_WP986_IDENTITY_OVERLAY_READY schema=1 "
            "epoch=%u entries=%u selected=%u submitted=%u passed=1\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(entryCount),
            static_cast<unsigned int>(Wp986IdentityTargets.size()),
            static_cast<unsigned int>(submitted)) > 0;
        const bool markerClosed = std::fclose(marker) == 0;
        return markerWritten && markerClosed
            && submitted == Wp986IdentityTargets.size();
    }

    bool OsgNativeResourceSink::finishWp987DominantShapeSuppression()
    {
        const Wp987DominantShapeMode mode = wp987DominantShapeMode();
        if (mode == Wp987DominantShapeMode::Disabled)
            return true;
        Wp987DominantShapeFrameState& state
            = wp987DominantShapeFrameState();
        const Wp987DominantShapeFrameState target = state;
        const std::size_t observed = state.observed;
        const std::size_t matched = state.matched;
        const std::size_t suppressed = state.suppressed;
        const std::size_t nonTargetSubmitted = state.nonTargetSubmitted;
        const std::size_t targetSubmitted = state.targetSubmitted;
        const std::uint16_t priorEpoch = state.epoch;
        state = {};
        state.epoch = priorEpoch;
        if (wp985DoorTransitionReadbackCaptured()
            || !wp985CameraToggleComplete()
            || observed < Wp985MinimumAtlasEntries)
        {
            return true;
        }

        const std::uint16_t epoch = ++state.epoch;
        const bool suppress = mode == Wp987DominantShapeMode::Suppress;
        const bool passed = matched == 1
            && suppressed == (suppress ? 1U : 0U)
            && targetSubmitted == (suppress ? 0U : 1U)
            && nonTargetSubmitted + targetSubmitted + suppressed == observed
            && target.vertexCount == Wp987TargetVertexCount
            && target.triangleCount == Wp987TargetTriangleCount;
        std::FILE* const trace = std::fopen(
            Wp987DominantShapeSuppressionTracePath, "wb");
        if (trace == nullptr)
            return false;
        std::fprintf(trace,
            "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_CONFIG schema=2 "
            "epoch=%u variant=%s release_default=0 camera_toggle_complete=1 "
            "program=world_lit environment=none projection=perspective "
            "target_vertices=%u target_triangles=%u target_occurrences=1 "
            "suppression_scope=exact_shape ordinary_sources_retained=1\n",
            static_cast<unsigned int>(epoch), suppress ? "suppressed" : "control",
            Wp987TargetVertexCount,
            Wp987TargetTriangleCount);
        std::fprintf(trace,
            "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_TARGET schema=2 "
            "epoch=%u sequence=%llu traversal=%u mesh=0x%llx "
            "primitive=0x%llx geometry=%u vertices=%u triangles=%u "
            "suppressed=%u submitted=%u\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned long long>(target.sequence), target.traversal,
            static_cast<unsigned long long>(target.meshIdentity),
            static_cast<unsigned long long>(target.primitiveIdentity),
            target.geometry, target.vertexCount, target.triangleCount,
            suppressed == 1 ? 1U : 0U, targetSubmitted == 1 ? 1U : 0U);
        std::fprintf(trace,
            "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_SUMMARY schema=2 "
            "epoch=%u observed=%u target_matches=%u suppressed=%u "
            "target_submitted=%u non_target_submitted=%u "
            "ordinary_submitted=%u passed=%u marker=%u\n",
            static_cast<unsigned int>(epoch),
            static_cast<unsigned int>(observed),
            static_cast<unsigned int>(matched),
            static_cast<unsigned int>(suppressed),
            static_cast<unsigned int>(targetSubmitted),
            static_cast<unsigned int>(nonTargetSubmitted),
            static_cast<unsigned int>(
                targetSubmitted + nonTargetSubmitted),
            passed ? 1U : 0U, passed ? 1U : 0U);
        if (std::fclose(trace) != 0)
            return false;
        if (!passed)
            return true;

        std::FILE* const marker = std::fopen(
            Wp987DominantShapeSuppressionReadyMarkerPath, "wb");
        if (marker == nullptr)
            return false;
        const bool markerWritten = std::fprintf(marker,
            "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_READY schema=2 "
            "epoch=%u variant=%s observed=%u target_matches=%u suppressed=%u "
            "target_submitted=%u non_target_submitted=%u "
            "ordinary_submitted=%u passed=1\n",
            static_cast<unsigned int>(epoch),
            suppress ? "suppressed" : "control",
            static_cast<unsigned int>(observed),
            static_cast<unsigned int>(matched),
            static_cast<unsigned int>(suppressed),
            static_cast<unsigned int>(targetSubmitted),
            static_cast<unsigned int>(nonTargetSubmitted),
            static_cast<unsigned int>(
                targetSubmitted + nonTargetSubmitted)) > 0;
        const bool markerClosed = std::fclose(marker) == 0;
        return markerWritten && markerClosed;
    }

    void OsgNativeResourceSink::reject(const Rejection&)
    {
        ++mStats.bridgeRejections;
    }

    void OsgNativeResourceSink::rejectProgram(
        const ResolvedDraw& draw, const ProgramMapping& mapping)
    {
        ++mStats.shaderRejections;
        if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase)
        {
            ++mStats.terrainBaseProgramRejections;
            mStats.terrainBaseLastProgramStatus = mapping.status;
            mStats.terrainBaseLastProgramSha256
                = mapping.openmwPermutationSha256;
        }
        else if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBlend)
        {
            ++mStats.terrainBlendProgramRejections;
            mStats.terrainBlendLastProgramStatus = mapping.status;
            mStats.terrainBlendLastProgramSha256
                = mapping.openmwPermutationSha256;
            mStats.terrainBlendLastActiveTextureUnitMask
                = draw.activeTextureUnitMask;
            mStats.terrainBlendLastBlendMode = draw.blendMode;
            mStats.terrainBlendLastDepthCompare = draw.depthCompare;
            traceWp974TerrainBlendProgramRejection(draw, mapping);
        }
    }

    bool OsgNativeResourceSink::evictGeometryForBackendCapacity(
        GeometryEntry*& destination)
    {
        if (mGeometryScanLength == 0 || mStats.geometryResidents == 0)
            return false;
        for (std::size_t attempt = 0; attempt < mGeometryScanLength; ++attempt)
        {
            const std::size_t index
                = (mGeometryEvictionCursor + attempt) % mGeometryScanLength;
            GeometryEntry& entry = mGeometry[index];
            if (entry.handle == InvalidNativeResource)
                continue;
            mBackend.releaseGeometry(entry.handle);
            mStats.residentGeometryBytes -= std::min(
                mStats.residentGeometryBytes, entry.nativeBytes);
            entry = {};
            --mStats.geometryResidents;
            ++mStats.geometryInvalidations;
            ++mStats.geometryCapacityEvictions;
            mGeometryEvictionCursor = (index + 1) % mGeometryScanLength;
            destination = &entry;
            return true;
        }
        return false;
    }

    bool OsgNativeResourceSink::evictTextureForBackendCapacity(
        TextureEntry*& destination, NativeResourceHandle protectedHandle)
    {
        if (mTextureScanLength == 0 || mStats.textureResidents == 0)
            return false;
        for (std::size_t attempt = 0; attempt < mTextureScanLength; ++attempt)
        {
            const std::size_t index
                = (mTextureEvictionCursor + attempt) % mTextureScanLength;
            TextureEntry& entry = mTextures[index];
            // This draw has selected its diffuse handle but has not submitted
            // yet. Loading its blend map must evict a different cached image.
            if (entry.handle == InvalidNativeResource || entry.handle == protectedHandle)
                continue;
            mBackend.releaseTexture(entry.handle);
            mStats.residentTextureBytes -= std::min(
                mStats.residentTextureBytes, entry.nativeBytes);
            entry = {};
            --mStats.textureResidents;
            ++mStats.textureInvalidations;
            ++mStats.textureCapacityEvictions;
            mTextureEvictionCursor = (index + 1) % mTextureScanLength;
            destination = &entry;
            return true;
        }
        return false;
    }

    bool OsgNativeResourceSink::reuseGeometry(const ResolvedDraw& draw,
        GeometryLoweringPlan& plan, NativeResourceHandle& handle)
    {
        if (draw.constantWhiteDiffuse && !hasConstantWhiteDiffuseInputs(draw))
            return false;
        const osg::Image* const baseImage
            = draw.baseTexture != nullptr ? draw.baseTexture->getImage() : nullptr;
        const bool constantSkyTexCoords
            = draw.environmentRoute == EnvironmentRouteCategory::Sky
            && draw.skyPass == 0 && draw.texCoords == nullptr
            && baseImage != nullptr && baseImage->s() == 1
            && baseImage->t() == 1;
        if (draw.geometry == nullptr || draw.positions == nullptr
            || draw.normals == nullptr || draw.primitives == nullptr
            || (draw.texCoords == nullptr && !constantSkyTexCoords && !draw.constantWhiteDiffuse))
            return false;

        const auto pointerHash = [](const void* const pointer)
        {
            std::uintptr_t value = reinterpret_cast<std::uintptr_t>(pointer);
            value >>= 4U;
            value ^= value >> 17U;
            value *= static_cast<std::uintptr_t>(0xed5ad4bbU);
            value ^= value >> 11U;
            return static_cast<std::size_t>(value);
        };
        const std::size_t frontSlot = (pointerHash(draw.geometry)
            ^ (pointerHash(draw.primitives) << 1U))
            & (GeometryFrontSlots - 1U);
        const std::uint16_t frontReference = mGeometryFront[frontSlot];
        if (frontReference == 0)
            return false;
        const std::size_t frontIndex
            = static_cast<std::size_t>(frontReference - 1U);
        if (frontIndex >= mGeometryScanLength)
            return false;

        GeometryEntry& entry = mGeometry[frontIndex];
        const std::array<std::uint32_t, 5> modifiedCounts = {
            draw.positions->getModifiedCount(),
            draw.normals->getModifiedCount(),
            draw.texCoords != nullptr ? draw.texCoords->getModifiedCount() : 0,
            draw.colors != nullptr ? draw.colors->getModifiedCount() : 0,
            draw.primitives->getModifiedCount(),
        };
        if (entry.geometry.get() != draw.geometry
            || entry.primitives.get() != draw.primitives
            || entry.positions.get() != draw.positions
            || entry.normals.get() != draw.normals
            || entry.texCoords.get() != draw.texCoords
            || entry.colors.get() != draw.colors
            || entry.modifiedCounts != modifiedCounts
            || entry.handle == InvalidNativeResource
            || draw.positions->empty()
            || draw.positions->size() > (1U << 16U)
            || draw.positions->size()
                > std::numeric_limits<std::uint32_t>::max()
            || draw.normals->size() < draw.positions->size()
            || (draw.texCoords != nullptr
                && draw.texCoords->size() < draw.positions->size())
            || (draw.colors != nullptr
                && draw.colors->getNumElements() < draw.positions->size())
            || draw.normals->getBinding() != osg::Array::BIND_PER_VERTEX
            || (draw.texCoords != nullptr
                && draw.texCoords->getBinding() != osg::Array::BIND_PER_VERTEX)
            || (draw.colors != nullptr
                && draw.colors->getBinding() != osg::Array::BIND_PER_VERTEX)
            || draw.primitives->getMode() != osg::PrimitiveSet::TRIANGLES
            || draw.primitives->getNumInstances() != 0
            || draw.count == 0 || draw.count % 3U != 0)
            return false;

        plan = {};
        plan.identity = draw.meshIdentity;
        plan.primitiveIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(draw.primitives));
        plan.vertexCount = static_cast<std::uint32_t>(draw.positions->size());
        plan.vertexBytes = draw.positions->size()
            * sizeof(NativeWorldVertex);
        plan.first = draw.first;
        plan.indexCount = draw.count;
        plan.indexed = draw.indexed;
        if (draw.indexed)
        {
            const auto* indices
                = dynamic_cast<const osg::DrawElementsUShort*>(draw.primitives);
            if (indices == nullptr || indices->empty() || draw.first != 0
                || indices->size() != draw.count)
                return false;
            plan.indices = &(*indices)[0];
            plan.indexBytes = indices->size() * sizeof(std::uint16_t);
        }
        else
        {
            const auto* arrays
                = dynamic_cast<const osg::DrawArrays*>(draw.primitives);
            if (arrays == nullptr || arrays->getFirst() < 0
                || arrays->getCount() < 0
                || static_cast<std::uint32_t>(arrays->getFirst()) != plan.first
                || static_cast<std::uint32_t>(arrays->getCount())
                    != plan.indexCount
                || plan.first > plan.vertexCount
                || plan.indexCount > plan.vertexCount - plan.first)
                return false;
        }
        plan.positionsModifiedCount = modifiedCounts[0];
        plan.normalsModifiedCount = modifiedCounts[1];
        plan.texCoordsModifiedCount = modifiedCounts[2];
        plan.colorsModifiedCount = modifiedCounts[3];
        plan.primitivesModifiedCount = modifiedCounts[4];
        handle = entry.handle;
        ++mStats.geometryFrontLookups;
        ++mStats.geometryFrontHits;
        ++mStats.geometryLookupSlots;
        ++mStats.geometryHits;
        ++mStats.geometryDescriptionBypasses;
        return true;
    }

    bool OsgNativeResourceSink::ensureGeometry(const ResolvedDraw& draw,
        const GeometryLoweringPlan& plan, NativeResourceHandle& handle)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::GeometryEnsure);
        const auto pointerHash = [](const void* const pointer)
        {
            std::uintptr_t value = reinterpret_cast<std::uintptr_t>(pointer);
            value >>= 4U;
            value ^= value >> 17U;
            value *= static_cast<std::uintptr_t>(0xed5ad4bbU);
            value ^= value >> 11U;
            return static_cast<std::size_t>(value);
        };
        const std::array<std::uint32_t, 5> modifiedCounts = {
            plan.positionsModifiedCount,
            plan.normalsModifiedCount,
            plan.texCoordsModifiedCount,
            plan.colorsModifiedCount,
            plan.primitivesModifiedCount,
        };
        const std::size_t frontSlot = (pointerHash(draw.geometry)
            ^ (pointerHash(draw.primitives) << 1U))
            & (GeometryFrontSlots - 1U);
        ++mStats.geometryFrontLookups;
        const std::uint16_t frontReference = mGeometryFront[frontSlot];
        if (frontReference != 0)
        {
            const std::size_t frontIndex
                = static_cast<std::size_t>(frontReference - 1U);
            if (frontIndex < mGeometryScanLength)
            {
                GeometryEntry& entry = mGeometry[frontIndex];
                ++mStats.geometryLookupSlots;
                if (entry.geometry.get() == draw.geometry
                    && entry.primitives.get() == draw.primitives
                    && entry.positions.get() == draw.positions
                    && entry.normals.get() == draw.normals
                    && entry.texCoords.get() == draw.texCoords
                    && entry.colors.get() == draw.colors
                    && entry.modifiedCounts == modifiedCounts)
                {
                    handle = entry.handle;
                    ++mStats.geometryHits;
                    ++mStats.geometryFrontHits;
                    return true;
                }
            }
        }

        GeometryEntry* destination = nullptr;
        mStats.geometryLookupMaximumSpan = std::max(
            mStats.geometryLookupMaximumSpan,
            static_cast<std::uint32_t>(mGeometryScanLength));
        for (std::size_t index = 0; index < mGeometryScanLength; ++index)
        {
            GeometryEntry& entry = mGeometry[index];
            ++mStats.geometryLookupSlots;
            if (entry.geometry.get() == draw.geometry && entry.primitives.get() == draw.primitives)
            {
                if (entry.positions.get() == draw.positions
                    && entry.normals.get() == draw.normals
                    && entry.texCoords.get() == draw.texCoords
                    && entry.colors.get() == draw.colors
                    && entry.modifiedCounts == modifiedCounts)
                {
                    handle = entry.handle;
                    mGeometryFront[frontSlot]
                        = static_cast<std::uint16_t>(index + 1U);
                    ++mStats.geometryHits;
                    return true;
                }
                mBackend.releaseGeometry(entry.handle);
                mStats.residentGeometryBytes -= entry.nativeBytes;
                entry = {};
                --mStats.geometryResidents;
                ++mStats.geometryInvalidations;
                destination = &entry;
                break;
            }
            if (!entry.geometry.valid() && destination == nullptr)
                destination = &entry;
        }
        if (destination == nullptr && mGeometryScanLength < mGeometry.size())
        {
            destination = &mGeometry[mGeometryScanLength++];
            mStats.geometryLookupMaximumSpan = std::max(
                mStats.geometryLookupMaximumSpan,
                static_cast<std::uint32_t>(mGeometryScanLength));
        }
        if (destination == nullptr)
        {
            skip(ResourceLowerStatus::CacheFull);
            return false;
        }

        const std::size_t nativeBytes = plan.vertexBytes + plan.indexBytes;
        if (nativeBytes > mBudget.geometryBytes - std::min(
                mBudget.geometryBytes, mStats.residentGeometryBytes))
        {
            skip(ResourceLowerStatus::BudgetExceeded);
            return false;
        }

        try
        {
            mStagedVertices.resize(plan.vertexCount);
        }
        catch (const std::bad_alloc&)
        {
            skip(ResourceLowerStatus::StagingAllocationFailed);
            return false;
        }
        const ResourceLowerStatus status = writeGeometryVertices(draw, mStagedVertices);
        if (status != ResourceLowerStatus::Ready)
        {
            skip(status);
            return false;
        }
        const std::span<const std::uint16_t> indices = plan.indexed
            ? std::span<const std::uint16_t>(plan.indices, plan.indexCount)
            : std::span<const std::uint16_t>();
        bool uploaded = mBackend.uploadGeometry(
            plan, mStagedVertices, indices, handle);
        if (!uploaded
            && mBackend.lastRejectReason()
                == Renderer::NativeBackendRejectReason::ResidentSlots
            && evictGeometryForBackendCapacity(destination))
        {
            handle = InvalidNativeResource;
            uploaded = mBackend.uploadGeometry(
                plan, mStagedVertices, indices, handle);
        }
        if (!uploaded || handle == InvalidNativeResource)
        {
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
        destination->geometry = draw.geometry;
        destination->primitives = draw.primitives;
        destination->positions = draw.positions;
        destination->normals = draw.normals;
        destination->texCoords = draw.texCoords;
        destination->colors = draw.colors;
        destination->handle = handle;
        destination->nativeBytes = nativeBytes;
        destination->modifiedCounts = {
            plan.positionsModifiedCount,
            plan.normalsModifiedCount,
            plan.texCoordsModifiedCount,
            plan.colorsModifiedCount,
            plan.primitivesModifiedCount,
        };
        const std::size_t destinationIndex
            = static_cast<std::size_t>(destination - mGeometry.data());
        mGeometryFront[frontSlot]
            = static_cast<std::uint16_t>(destinationIndex + 1U);
        ++mStats.geometryUploads;
        ++mStats.geometryResidents;
        mStats.residentGeometryBytes += nativeBytes;
        mStats.stagedVertexBytes += plan.vertexBytes;
        return true;
    }

    bool OsgNativeResourceSink::ensureTexture(const ResolvedDraw& draw,
        TextureLoweringPlan& plan, NativeResourceHandle& handle,
        NativeResourceHandle protectedHandle)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::TextureEnsure);
        const osg::Image* image = draw.baseTexture->getImage();
        std::uintptr_t textureHash
            = reinterpret_cast<std::uintptr_t>(image) >> 4U;
        textureHash ^= textureHash >> 17U;
        textureHash *= static_cast<std::uintptr_t>(0xed5ad4bbU);
        textureHash ^= textureHash >> 11U;
        const std::size_t frontSlot = static_cast<std::size_t>(textureHash)
            & (TextureFrontSlots - 1U);
        ++mStats.textureFrontLookups;
        const std::uint16_t frontReference = mTextureFront[frontSlot];
        if (frontReference != 0)
        {
            const std::size_t frontIndex
                = static_cast<std::size_t>(frontReference - 1U);
            if (frontIndex < mTextureScanLength)
            {
                TextureEntry& entry = mTextures[frontIndex];
                ++mStats.textureLookupSlots;
                if (entry.image.get() == image
                    && entry.modifiedCount == plan.imageModifiedCount)
                {
                    handle = entry.handle;
                    ++mStats.textureHits;
                    ++mStats.textureFrontHits;
                    return true;
                }
            }
        }

        TextureEntry* destination = nullptr;
        mStats.textureLookupMaximumSpan = std::max(
            mStats.textureLookupMaximumSpan,
            static_cast<std::uint32_t>(mTextureScanLength));
        for (std::size_t index = 0; index < mTextureScanLength; ++index)
        {
            TextureEntry& entry = mTextures[index];
            ++mStats.textureLookupSlots;
            if (entry.image.get() == image)
            {
                if (entry.modifiedCount == plan.imageModifiedCount)
                {
                    handle = entry.handle;
                    mTextureFront[frontSlot]
                        = static_cast<std::uint16_t>(index + 1U);
                    ++mStats.textureHits;
                    return true;
                }
                mBackend.releaseTexture(entry.handle);
                mStats.residentTextureBytes -= entry.nativeBytes;
                entry = {};
                --mStats.textureResidents;
                ++mStats.textureInvalidations;
                destination = &entry;
                break;
            }
            if (!entry.image.valid() && destination == nullptr)
                destination = &entry;
        }
        if (destination == nullptr && mTextureScanLength < mTextures.size())
        {
            destination = &mTextures[mTextureScanLength++];
            mStats.textureLookupMaximumSpan = std::max(
                mStats.textureLookupMaximumSpan,
                static_cast<std::uint32_t>(mTextureScanLength));
        }
        if (destination == nullptr)
        {
            skip(ResourceLowerStatus::CacheFull);
            return false;
        }

        if (plan.nativeBytes > mBudget.textureBytes - std::min(
                mBudget.textureBytes, mStats.residentTextureBytes))
        {
            skip(ResourceLowerStatus::BudgetExceeded);
            return false;
        }

        try
        {
            mStagedPixels.resize(plan.nativeBytes / sizeof(std::uint32_t));
        }
        catch (const std::bad_alloc&)
        {
            skip(ResourceLowerStatus::StagingAllocationFailed);
            return false;
        }
        const ResourceLowerStatus status = writeTextureNative(draw, plan, mStagedPixels);
        if (status != ResourceLowerStatus::Ready)
        {
            releaseOversizedTextureStaging(mStagedPixels);
            skip(status);
            return false;
        }
        if (plan.nativeEncoding == NativeTextureEncoding::Argb8)
        {
            traceWp1102TerrainDecodedTexture(draw, plan,
                std::span<const std::uint32_t>(
                    mStagedPixels.data(), mStagedPixels.size()));
        }
        bool uploaded = mBackend.uploadTexture(plan, mStagedPixels, handle);
        if (!uploaded
            && mBackend.lastRejectReason()
                == Renderer::NativeBackendRejectReason::ResidentSlots
            && evictTextureForBackendCapacity(destination, protectedHandle))
        {
            handle = InvalidNativeResource;
            uploaded = mBackend.uploadTexture(plan, mStagedPixels, handle);
        }
        if (!uploaded && plan.nativeEncoding != NativeTextureEncoding::Argb8)
        {
            ++mStats.compressedTextureFallbackAttempts;
            [[maybe_unused]] const NativeTextureEncoding rejectedEncoding
                = plan.nativeEncoding;
            [[maybe_unused]] const std::uint8_t rejectedMipLevels
                = plan.nativeMipLevels;
            [[maybe_unused]] const std::size_t rejectedBytes = plan.nativeBytes;
            ResourceLowerStatus fallbackStatus = forceTexturePlanArgb8(plan);
            if (fallbackStatus == ResourceLowerStatus::Ready
                && plan.nativeBytes > mBudget.textureBytes - std::min(
                    mBudget.textureBytes, mStats.residentTextureBytes))
            {
                fallbackStatus = ResourceLowerStatus::BudgetExceeded;
            }
            if (fallbackStatus == ResourceLowerStatus::Ready)
            {
                try
                {
                    mStagedPixels.resize(
                        plan.nativeBytes / sizeof(std::uint32_t));
                }
                catch (const std::bad_alloc&)
                {
                    fallbackStatus = ResourceLowerStatus::StagingAllocationFailed;
                }
                if (fallbackStatus == ResourceLowerStatus::Ready)
                {
                    fallbackStatus = writeTextureArgb8(
                        draw, plan, mStagedPixels);
                }
                if (fallbackStatus == ResourceLowerStatus::Ready)
                {
                    traceWp1102TerrainDecodedTexture(draw, plan,
                        std::span<const std::uint32_t>(
                            mStagedPixels.data(), mStagedPixels.size()));
                    handle = InvalidNativeResource;
                    uploaded = mBackend.uploadTexture(
                        plan, mStagedPixels, handle);
                }
            }
#if defined(__PSL1GHT__)
            static unsigned int fallbackTrace = 0;
            if (fallbackTrace < 64)
            {
                std::printf(
                    "OPENMW_PS3_WP1129_COMPRESSED_TEXTURE_FALLBACK schema=1 "
                    "event=%u rejected_encoding=%u rejected_mips=%u "
                    "rejected_bytes=%llu fallback_status=%u fallback_bytes=%llu "
                    "uploaded=%u handle=%u width=%u height=%u\n",
                    fallbackTrace++,
                    static_cast<unsigned int>(rejectedEncoding),
                    static_cast<unsigned int>(rejectedMipLevels),
                    static_cast<unsigned long long>(rejectedBytes),
                    static_cast<unsigned int>(fallbackStatus),
                    static_cast<unsigned long long>(plan.nativeBytes),
                    uploaded ? 1U : 0U, handle, plan.width, plan.height);
                std::fflush(stdout);
            }
#endif
            if (uploaded && handle != InvalidNativeResource)
                ++mStats.compressedTextureFallbacks;
        }
        releaseOversizedTextureStaging(mStagedPixels);
        if (!uploaded || handle == InvalidNativeResource)
        {
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
        destination->image = image;
        destination->handle = handle;
        destination->nativeBytes = plan.nativeBytes;
        destination->modifiedCount = plan.imageModifiedCount;
        const std::size_t destinationIndex
            = static_cast<std::size_t>(destination - mTextures.data());
        mTextureFront[frontSlot]
            = static_cast<std::uint16_t>(destinationIndex + 1U);
        ++mStats.textureUploads;
        ++mStats.textureResidents;
        mStats.residentTextureBytes += plan.nativeBytes;
        mStats.stagedTextureBytes += plan.nativeBytes;
        return true;
    }

    bool OsgNativeResourceSink::ensureDiagnosticTexture(
        NativeResourceHandle& handle, const bool tes3mpDiagnostic)
    {
        if (mDiagnosticTexture != InvalidNativeResource)
        {
            handle = mDiagnosticTexture;
            return true;
        }
        constexpr std::array<std::uint32_t, 1> WhitePixel { 0xffffffffU };
        TextureLoweringPlan plan;
        plan.imageIdentity = 0x5750393844494147ULL;
        plan.textureIdentity = plan.imageIdentity;
        plan.sourceEncoding = Renderer::SourceTextureEncoding::Rgba8;
        plan.wrapS = Renderer::NativeWrapMode::ClampToEdge;
        plan.wrapT = Renderer::NativeWrapMode::ClampToEdge;
        plan.minFilter = Renderer::NativeFilterMode::Nearest;
        plan.magFilter = Renderer::NativeFilterMode::Nearest;
        plan.width = 1;
        plan.height = 1;
        plan.pitch = sizeof(std::uint32_t);
        plan.sourceMipLevels = 1;
        plan.nativeMipLevels = 1;
        plan.sourceBaseBytes = sizeof(std::uint32_t);
        plan.nativeBytes = sizeof(std::uint32_t);
        plan.maxAnisotropy = 1.f;
        plan.minLod = 0.f;
        plan.maxLod = 0.f;
        plan.lodBias = 0.f;
        if (plan.nativeBytes > mBudget.textureBytes - std::min(
                mBudget.textureBytes, mStats.residentTextureBytes)
            || !mBackend.uploadTexture(plan, WhitePixel, mDiagnosticTexture)
            || mDiagnosticTexture == InvalidNativeResource)
        {
            mDiagnosticTexture = InvalidNativeResource;
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
        handle = mDiagnosticTexture;
        ++mStats.textureUploads;
        ++mStats.textureResidents;
        if (tes3mpDiagnostic)
            ++mStats.tes3mpRemoteActorDiagnosticTextureUploads;
        mStats.residentTextureBytes += plan.nativeBytes;
        return true;
    }

    bool OsgNativeResourceSink::ensureDiagnosticTriangle(
        GeometryLoweringPlan& plan, NativeResourceHandle& handle)
    {
        constexpr std::array<NativeWorldVertex, 3> Vertices {{
            { { -0.25f, -0.22f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 0.f, 0.f }, { 1.f, 1.f, 1.f, 1.f } },
            { { 0.25f, -0.22f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 1.f, 0.f }, { 1.f, 1.f, 1.f, 1.f } },
            { { 0.f, 0.28f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 0.5f, 1.f }, { 1.f, 1.f, 1.f, 1.f } },
        }};
        constexpr std::array<std::uint16_t, 3> Indices { 0, 1, 2 };
        plan = {};
        plan.identity = 0x5750393037545249ULL;
        plan.primitiveIdentity = 0x5750393037494e44ULL;
        plan.vertexCount = Vertices.size();
        plan.first = 0;
        plan.indexCount = Indices.size();
        plan.vertexBytes = sizeof(Vertices);
        plan.indexBytes = sizeof(Indices);
        plan.indices = Indices.data();
        plan.indexed = true;
        if (mDiagnosticTriangle != InvalidNativeResource)
        {
            handle = mDiagnosticTriangle;
            return true;
        }
        const std::size_t nativeBytes = plan.vertexBytes + plan.indexBytes;
        if (nativeBytes > mBudget.geometryBytes - std::min(
                mBudget.geometryBytes, mStats.residentGeometryBytes)
            || !mBackend.uploadGeometry(plan, Vertices, Indices,
                mDiagnosticTriangle)
            || mDiagnosticTriangle == InvalidNativeResource)
        {
            mDiagnosticTriangle = InvalidNativeResource;
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
        handle = mDiagnosticTriangle;
        ++mStats.geometryUploads;
        ++mStats.geometryResidents;
        ++mStats.singlePlayerWorldDiagnosticTriangleUploads;
        mStats.residentGeometryBytes += nativeBytes;
        mStats.stagedVertexBytes += plan.vertexBytes;
        return true;
    }

    bool OsgNativeResourceSink::ensureDiagnosticUnlitTriangle(
        GeometryLoweringPlan& plan, NativeResourceHandle& handle)
    {
        constexpr std::array<NativeWorldVertex, 3> Vertices {{
            { { -0.25f, -0.22f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 0.f, 0.f }, { 1.f, 0.f, 1.f, 1.f } },
            { { 0.25f, -0.22f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 1.f, 0.f }, { 1.f, 0.f, 1.f, 1.f } },
            { { 0.f, 0.28f, 0.f, 1.f }, { 0.f, 0.f, 1.f },
                { 0.5f, 1.f }, { 1.f, 0.f, 1.f, 1.f } },
        }};
        constexpr std::array<std::uint16_t, 3> Indices { 0, 1, 2 };
        plan = {};
        plan.identity = 0x5750393038554e4cULL;
        plan.primitiveIdentity = 0x5750393038494e44ULL;
        plan.vertexCount = Vertices.size();
        plan.first = 0;
        plan.indexCount = Indices.size();
        plan.vertexBytes = sizeof(Vertices);
        plan.indexBytes = sizeof(Indices);
        plan.indices = Indices.data();
        plan.indexed = true;
        if (mDiagnosticUnlitTriangle != InvalidNativeResource)
        {
            handle = mDiagnosticUnlitTriangle;
            return true;
        }
        const std::size_t nativeBytes = plan.vertexBytes + plan.indexBytes;
        if (nativeBytes > mBudget.geometryBytes - std::min(
                mBudget.geometryBytes, mStats.residentGeometryBytes)
            || !mBackend.uploadGeometry(plan, Vertices, Indices,
                mDiagnosticUnlitTriangle)
            || mDiagnosticUnlitTriangle == InvalidNativeResource)
        {
            mDiagnosticUnlitTriangle = InvalidNativeResource;
            skip(ResourceLowerStatus::BackendRejected);
            return false;
        }
        handle = mDiagnosticUnlitTriangle;
        ++mStats.geometryUploads;
        ++mStats.geometryResidents;
        ++mStats.singlePlayerWorldDiagnosticUnlitUploads;
        mStats.residentGeometryBytes += nativeBytes;
        mStats.stagedVertexBytes += plan.vertexBytes;
        return true;
    }

    void OsgNativeResourceSink::skip(ResourceLowerStatus status)
    {
        ++mStats.drawsSkipped;
        mLastResourceStatus = status;
    }

    void OsgNativeResourceSink::clear()
    {
        for (std::size_t index = 0; index < mGeometryScanLength; ++index)
        {
            GeometryEntry& entry = mGeometry[index];
            if (entry.handle != InvalidNativeResource)
                mBackend.releaseGeometry(entry.handle);
            entry = {};
        }
        mGeometryScanLength = 0;
        mGeometryEvictionCursor = 0;
        mGeometryFront.fill(0);
        for (std::size_t index = 0; index < mTextureScanLength; ++index)
        {
            TextureEntry& entry = mTextures[index];
            if (entry.handle != InvalidNativeResource)
                mBackend.releaseTexture(entry.handle);
            entry = {};
        }
        mTextureScanLength = 0;
        mTextureEvictionCursor = 0;
        mTextureFront.fill(0);
        if (mDiagnosticTexture != InvalidNativeResource)
            mBackend.releaseTexture(mDiagnosticTexture);
        mDiagnosticTexture = InvalidNativeResource;
        if (mDiagnosticTriangle != InvalidNativeResource)
            mBackend.releaseGeometry(mDiagnosticTriangle);
        mDiagnosticTriangle = InvalidNativeResource;
        if (mDiagnosticUnlitTriangle != InvalidNativeResource)
            mBackend.releaseGeometry(mDiagnosticUnlitTriangle);
        mDiagnosticUnlitTriangle = InvalidNativeResource;
        mStats.geometryResidents = 0;
        mStats.textureResidents = 0;
        mStats.residentGeometryBytes = 0;
        mStats.residentTextureBytes = 0;
        std::vector<NativeWorldVertex>().swap(mStagedVertices);
        releaseOversizedTextureStaging(mStagedPixels);
    }
}
