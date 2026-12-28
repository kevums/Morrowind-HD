#include <platform/ps3/renderer/SunVisibility.hpp>
#include "RsxNativeWorldBackend.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

#include <malloc.h>
#include <sys/memory.h>

extern "C"
{
    std::int32_t rsxContextCallback(gcmContextData* context, std::uint32_t count);
    extern const unsigned char shadow_alpha_vpo[];
    extern const unsigned char shadow_alpha_fpo[];
    extern const unsigned char diagnostic_world_position_constant_color_vpo[];
    extern const unsigned char diagnostic_world_position_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_signature_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_input_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_view_position_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_shadow0_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_shadow1_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_shadow2_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_secondary_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_view_shadows_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_global_ambient_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_material_ambient_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_ambient_emission_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_directional_diffuse_vertex_color_vpo[];
    extern const unsigned char diagnostic_world_point_light_primary_vertex_color_vpo[];
    extern const unsigned char diagnostic_constant_magenta_fpo[];
    extern const unsigned char diagnostic_constant_green_fpo[];
    extern const unsigned char diagnostic_constant_color_fpo[];
    extern const unsigned char ui_textured_vpo[];
    extern const unsigned char ui_textured_fpo[];
    extern const unsigned char ui_textured_stereo_mrt_fpo[];
    extern const unsigned char world_lit_branch_free_primary_vpo[];
    extern const unsigned char world_lit_fpo[];
    extern const unsigned char terrain_base_vpo[];
    extern const unsigned char terrain_base_fpo[];
    extern const unsigned char diagnostic_terrain_fixed_uv_fpo[];
    extern const unsigned char diagnostic_terrain_interpolated_uv_fpo[];
    extern const unsigned char terrain_blend_vpo[];
    extern const unsigned char terrain_blend_fpo[];
    extern const unsigned char sky_vpo[];
    extern const unsigned char sky_fpo[];
    extern const unsigned char diagnostic_wpos_depth_fpo[];
    extern const unsigned char diagnostic_wpos_depth_centered_fpo[];
    extern const unsigned char diagnostic_cloud_fragment_inputs_fpo[];
    extern const unsigned char diagnostic_cloud_final_output_fpo[];
}

namespace OpenMWPS3::Rsx
{
    namespace
    {
        constexpr std::uint32_t SunVisibleReport = 240;
        constexpr std::uint32_t SunTotalReport = 241;
        struct SunQueryState
        {
            std::uint64_t visibleTimestamp = 0;
            std::uint64_t totalTimestamp = 0;
            bool pending = false;
        };
        SunQueryState sunQuery;

        constexpr std::uint8_t RetirementFirstLabel = 244;
        constexpr const char* Wp1168UiResourceTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1168_ui_resource.txt";

        void traceWp1168UiResourceReservation()
        {
            const auto write = [](std::FILE* output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP1168_UI_RESOURCE_RESERVATION schema=1 "
                    "geometry_total=%u geometry_world=%u geometry_ui=%u "
                    "texture_total=%u texture_world=%u texture_ui=%u\n",
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::MaxGeometryResources),
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::MaxWorldGeometryResources),
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::ReservedUiGeometryResources),
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::MaxTextureResources),
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::MaxWorldTextureResources),
                    static_cast<unsigned int>(
                        RsxNativeWorldBackend::ReservedUiTextureResources));
            };
            if (std::FILE* output = std::fopen(Wp1168UiResourceTracePath, "wb"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }
        constexpr const char*
            SinglePlayerWorldDiagnosticAmbientFloorFragmentSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp930-single-player-world-diagnostic-ambient-floor-fragment.enabled";
        constexpr const char*
            SinglePlayerWorldDiagnosticHardcodedGreenFragmentSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp931-single-player-world-diagnostic-hardcoded-green-fragment.enabled";
        constexpr const char*
            SinglePlayerWorldDiagnosticCpuPatchedAmbientFloorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp932-single-player-world-diagnostic-cpu-patched-ambient-floor.enabled";
        constexpr const char* Wp971OrdinaryGeometryBoundarySentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp971-ordinary-geometry-boundary.enabled";
        constexpr const char* Wp972CameraPassSurfaceSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp972-camera-pass-surface.enabled";
        constexpr const char* Wp1006CloudFrozenPixelAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1006-cloud-frozen-pixel-ab.enabled";
        constexpr const char* Wp1006CloudFrozenPixelAbMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1006_cloud_frozen_ab.txt";
        constexpr const char* Wp1006CloudFrozenControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1006_cloud_frozen_control.ppm";
        constexpr const char* Wp1006CloudFrozenCompensatedImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1006_cloud_frozen_compensated.ppm";
        constexpr const char* Wp1007CloudCullDisabledAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1007-cloud-cull-disabled-ab.enabled";
        constexpr const char* Wp1007CloudCullDisabledAbMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1007_cloud_cull_disabled_ab.txt";
        constexpr const char* Wp1007CloudCullControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1007_cloud_cull_control.ppm";
        constexpr const char* Wp1007CloudCullDisabledImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1007_cloud_cull_disabled.ppm";
        constexpr const char* Wp1008CloudDepthDisabledAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1008-cloud-depth-disabled-ab.enabled";
        constexpr const char* Wp1008CloudDepthDisabledAbMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1008_cloud_depth_disabled_ab.txt";
        constexpr const char* Wp1008CloudDepthControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1008_cloud_depth_control.ppm";
        constexpr const char* Wp1008CloudDepthDisabledImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1008_cloud_depth_disabled.ppm";
        constexpr const char* Wp1138CloudManualCompositeSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1138-cloud-manual-composite.enabled";
        constexpr const char* Wp1180CloudGradientCompositeSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1180-cloud-gradient-composite.enabled";
        constexpr const char* Wp1010CloudDepthCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1010-cloud-depth-census.enabled";
        constexpr const char* Wp1010CloudDepthCensusMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1010_cloud_depth_census.txt";
        constexpr const char* Wp1011CloudWposDepthSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1011-cloud-wpos-depth.enabled";
        constexpr const char* Wp1011CloudWposDepthMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1011_cloud_wpos_depth.txt";
        constexpr const char* Wp1011CloudWposDepthControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1011_cloud_wpos_depth_control.ppm";
        constexpr const char* Wp1011CloudWposDepthEncodedImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1011_cloud_wpos_depth_encoded.ppm";
        constexpr const char* Wp1012CloudWposDepthCenteredSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1012-cloud-wpos-depth-centered.enabled";
        constexpr const char* Wp1012CloudWposDepthCenteredMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1012_cloud_wpos_depth_centered.txt";
        constexpr const char* Wp1012CloudWposDepthCenteredControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1012_cloud_wpos_depth_centered_control.ppm";
        constexpr const char* Wp1012CloudWposDepthCenteredEncodedImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1012_cloud_wpos_depth_centered_encoded.ppm";
        constexpr const char* Wp1013CloudDepthCompareAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1013-cloud-depth-compare-atlas.enabled";
        constexpr const char* Wp1013CloudDepthCompareAtlasMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1013_cloud_depth_compare_atlas.txt";
        constexpr const char* Wp1013CloudDepthCompareControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1013_cloud_depth_compare_control.ppm";
        constexpr const char* Wp1013CloudDepthCompareAtlasImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1013_cloud_depth_compare_atlas.ppm";
        constexpr const char* Wp1014CloudFragmentDepthBlendAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1014-cloud-fragment-depth-blend-atlas.enabled";
        constexpr const char* Wp1014CloudFragmentDepthBlendAtlasMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1014_cloud_fragment_depth_blend_atlas.txt";
        constexpr const char* Wp1014CloudFragmentDepthBlendControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1014_cloud_fragment_depth_blend_control.ppm";
        constexpr const char* Wp1014CloudFragmentDepthBlendAtlasImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1014_cloud_fragment_depth_blend_atlas.ppm";
        constexpr const char* Wp1015CloudLateDepthReassertSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1015-cloud-late-depth-reassert.enabled";
        constexpr const char* Wp1015CloudLateDepthReassertMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1015_cloud_late_depth_reassert.txt";
        constexpr const char* Wp1015CloudLateDepthControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1015_cloud_late_depth_control.ppm";
        constexpr const char* Wp1015CloudLateDepthReassertedImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1015_cloud_late_depth_reasserted.ppm";
        constexpr const char* Wp1017CloudPassiveContributionSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1017-cloud-passive-contribution.enabled";
        constexpr const char* Wp1017CloudPassiveContributionMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1017_cloud_passive_contribution.txt";
        constexpr const char* Wp1017CloudPassivePreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1017_cloud_passive_pre.ppm";
        constexpr const char* Wp1017CloudPassivePostImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1017_cloud_passive_post.ppm";
        constexpr const char* Wp1019CloudFragmentInputsSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1019-cloud-fragment-inputs.enabled";
        constexpr const char* Wp1019CloudFragmentInputsMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_fragment_inputs.txt";
        constexpr const char* Wp1019CloudFragmentInputsPreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_fragment_inputs_pre.ppm";
        constexpr const char* Wp1019CloudSampledRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_sampled_rgb.ppm";
        constexpr const char* Wp1019CloudSampledAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_sampled_alpha.ppm";
        constexpr const char* Wp1019CloudVertexAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_vertex_alpha.ppm";
        constexpr const char* Wp1019CloudProductionRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1019_cloud_production_rgb.ppm";
        constexpr const char* Wp1020CloudFinalOutputSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1020-cloud-final-output.enabled";
        constexpr const char* Wp1020CloudFinalOutputMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1020_cloud_final_output.txt";
        constexpr const char* Wp1020CloudFinalOutputPreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1020_cloud_final_output_pre.ppm";
        constexpr const char* Wp1020CloudBlendedProductionImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1020_cloud_blended_production.ppm";
        constexpr const char* Wp1020CloudParametersAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1020_cloud_parameters_alpha.ppm";
        constexpr const char* Wp1020CloudExactProductionRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1020_cloud_exact_production_rgb.ppm";
        constexpr const char* Wp1021CloudLateBlendReassertSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1021-cloud-late-blend-reassert.enabled";
        constexpr const char* Wp1021CloudLateBlendReassertMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1021_cloud_late_blend_reassert.txt";
        constexpr const char* Wp1021CloudLateBlendPreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1021_cloud_late_blend_pre.ppm";
        constexpr const char* Wp1021CloudLateBlendControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1021_cloud_late_blend_control.ppm";
        constexpr const char* Wp1021CloudLateBlendReassertedImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1021_cloud_late_blend_reasserted.ppm";
        constexpr const char* Wp1022CloudProductionAlphaSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1022-cloud-production-alpha.enabled";
        constexpr const char* Wp1022CloudProductionAlphaMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_alpha.txt";
        constexpr const char* Wp1022CloudProductionPreRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_pre_rgb.ppm";
        constexpr const char* Wp1022CloudProductionPreAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_pre_alpha.ppm";
        constexpr const char* Wp1022CloudProductionZeroRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_zero_rgb.ppm";
        constexpr const char* Wp1022CloudProductionZeroAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_zero_alpha.ppm";
        constexpr const char* Wp1022CloudProductionPostRgbImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_post_rgb.ppm";
        constexpr const char* Wp1022CloudProductionPostAlphaImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1022_cloud_production_post_alpha.ppm";
        constexpr const char* Wp1023CloudA8BlendSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1023-cloud-a8-blend.enabled";
        constexpr const char* Wp1023CloudA8BlendMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend.txt";
        constexpr const char* Wp1023CloudA8BlendPreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend_pre.ppm";
        constexpr const char* Wp1023CloudA8BlendX8FirstImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend_x8_first.ppm";
        constexpr const char* Wp1023CloudA8BlendX8RepeatImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend_x8_repeat.ppm";
        constexpr const char* Wp1023CloudA8BlendA8FirstImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend_a8_first.ppm";
        constexpr const char* Wp1023CloudA8BlendA8RepeatImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1023_cloud_a8_blend_a8_repeat.ppm";
        constexpr const char* Wp1024CloudA8RebindSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1024-cloud-a8-rebind.enabled";
        constexpr const char* Wp1024CloudA8RebindMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_a8_rebind.txt";
        constexpr const char* Wp1024CloudA8RebindPreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_a8_rebind_pre.ppm";
        constexpr const char* Wp1024CloudA8RebindOnlyImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_a8_rebind_only.ppm";
        constexpr const char* Wp1024CloudA8RebindFirstDrawImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_a8_first_draw.ppm";
        constexpr const char* Wp1024CloudA8RebindRepeatDrawImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_a8_repeat_draw.ppm";
        constexpr const char* Wp1024CloudX8RebindOnlyImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1024_cloud_x8_rebind_only.ppm";
        constexpr const char* Wp1026CloudPassiveA8SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1026-cloud-passive-a8.enabled";
        constexpr const char* Wp1026CloudPassiveA8MarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1026_cloud_passive_a8.txt";
        constexpr const char* Wp1026CloudPassiveA8PreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1026_cloud_passive_a8_pre.ppm";
        constexpr const char* Wp1026CloudPassiveA8PostImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1026_cloud_passive_a8_post.ppm";
        constexpr const char* Wp1027CloudFinishOnlyA8SentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1027-cloud-finish-only-a8.enabled";
        constexpr const char* Wp1027CloudFinishOnlyA8MarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1027_cloud_finish_only_a8.txt";
        constexpr const char* Wp1029CloudFinishMatchedControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1029-cloud-finish-matched-control.enabled";
        constexpr const char* Wp1029CloudFinishMatchedVariantSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1029-cloud-finish-matched-variant.enabled";
        constexpr const char* Wp1029CloudFinishMatchedMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1029_cloud_finish_matched.txt";
        constexpr const char* Wp1030CloudFinishSilentControlSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1030-cloud-finish-silent-control.enabled";
        constexpr const char* Wp1030CloudFinishSilentVariantSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1030-cloud-finish-silent-variant.enabled";
        constexpr const char* Wp1100TerrainAmbientWhiteSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1100-terrain-ambient-white.enabled";
        constexpr const char* Wp1100TerrainEmissionWhiteSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1100-terrain-emission-white.enabled";
        constexpr const char* Wp1101TerrainConstantMagentaSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1101-terrain-constant-magenta.enabled";
        constexpr const char* Wp1102TerrainFixedUvSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1102-terrain-fixed-uv.enabled";
        constexpr const char* Wp1102TerrainInterpolatedUvSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1102-terrain-interpolated-uv.enabled";
        constexpr const char* Wp1102TerrainWhiteTextureSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1102-terrain-white-texture.enabled";
        constexpr const char* Wp1105AtmospherePassiveContributionSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1105-atmosphere-passive-contribution.enabled";
        constexpr const char* Wp1105AtmospherePassiveContributionMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1105_atmosphere_passive_contribution.txt";
        constexpr const char* Wp1105AtmospherePassivePreImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1105_atmosphere_passive_pre.ppm";
        constexpr const char* Wp1105AtmospherePassivePostImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1105_atmosphere_passive_post.ppm";
        constexpr const char* Wp1105PanoramaReadyPath
            = "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_ready.txt";
        constexpr const char* Wp1106AtmosphereFrontFaceAbSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1106-atmosphere-front-face-ab.enabled";
        constexpr const char* Wp1106AtmosphereFrontFaceAbMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1106_atmosphere_front_face_ab.txt";
        constexpr const char* Wp1106AtmosphereFrontFaceControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1106_atmosphere_front_face_control.ppm";
        constexpr const char* Wp1106AtmosphereFrontFaceClockwiseImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1106_atmosphere_front_face_clockwise.ppm";
        constexpr const char* Wp1107AtmosphereDepthBlendAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1107-atmosphere-depth-blend-atlas.enabled";
        constexpr const char* Wp1107AtmosphereDepthBlendAtlasMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1107_atmosphere_depth_blend_atlas.txt";
        constexpr const char* Wp1107AtmosphereDepthBlendControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1107_atmosphere_depth_blend_control.ppm";
        constexpr const char* Wp1107AtmosphereDepthBlendAtlasImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1107_atmosphere_depth_blend_atlas.ppm";
        constexpr const char* Wp1108AtmosphereCullShaderAtlasSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1108-atmosphere-cull-shader-atlas.enabled";
        constexpr const char* Wp1108AtmosphereCullShaderAtlasMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1108_atmosphere_cull_shader_atlas.txt";
        constexpr const char* Wp1108AtmosphereCullShaderControlImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1108_atmosphere_cull_shader_control.ppm";
        constexpr const char* Wp1108AtmosphereCullShaderAtlasImagePath
            = "/dev_hdd0/tmp/openmw_ps3_wp1108_atmosphere_cull_shader_atlas.ppm";
        constexpr std::array<std::array<float, 4>, 4>
            Wp1019CloudFragmentInputSelectors = {{
                {{ 1.f, 0.f, 0.f, 0.f }},
                {{ 0.f, 1.f, 0.f, 0.f }},
                {{ 0.f, 0.f, 1.f, 0.f }},
                {{ 0.f, 0.f, 0.f, 1.f }},
            }};
        constexpr std::uint16_t Wp1006CloudFrozenWidth = 1280;
        constexpr std::uint16_t Wp1006CloudFrozenHeight = 720;
        constexpr std::uint32_t Wp1006CloudFrozenPitch = 5248;
        constexpr std::uint16_t Wp1006CloudFrozenRowsPerBand = 199;
        constexpr std::size_t Wp1006CloudFrozenMappedBytes
            = 1024U * 1024U;
        static_assert(
            static_cast<std::size_t>(Wp1006CloudFrozenPitch)
                * Wp1006CloudFrozenRowsPerBand
            <= Wp1006CloudFrozenMappedBytes);

        bool captureWpCloudFrozenFrame(gcmContextData* const context,
            std::uint32_t& finishReference,
            const std::uint32_t sourceOffset,
            const std::uint32_t sourcePitch, const char* const path,
            std::uint64_t& imageHash,
            const std::uint8_t monochromeChannelShift = 0xffU)
        {
            sys_mem_addr_t address = 0;
            if (sysMemoryAllocate(Wp1006CloudFrozenMappedBytes,
                    SYS_MEMORY_PAGE_SIZE_1M, &address)
                != 0)
            {
                return false;
            }
            auto* const pixels = reinterpret_cast<std::uint32_t*>(
                static_cast<std::uintptr_t>(address));
            std::memset(pixels, 0xa5, Wp1006CloudFrozenMappedBytes);
            const auto flush = [pixels]
            {
                constexpr std::size_t CacheLineBytes = 128;
                auto* const bytes = reinterpret_cast<unsigned char*>(pixels);
                for (std::size_t offset = 0;
                     offset < Wp1006CloudFrozenMappedBytes;
                     offset += CacheLineBytes)
                {
                    __asm__ volatile(
                        "dcbf 0,%0" : : "r"(bytes + offset) : "memory");
                }
                __asm__ volatile("sync" : : : "memory");
            };
            flush();
            std::uint32_t destinationOffset = 0;
            const bool mapped = gcmMapMainMemory(pixels,
                Wp1006CloudFrozenMappedBytes, &destinationOffset) == 0;
            bool written = false;
            bool unmapped = false;
            imageHash = 1469598103934665603ULL;
            if (mapped)
            {
                std::FILE* const image = std::fopen(path, "wb");
                bool pixelsWritten = image != nullptr
                    && std::fprintf(image, "P6\n%u %u\n255\n",
                        static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                        static_cast<unsigned int>(Wp1006CloudFrozenHeight))
                        > 0;
                const std::size_t stride
                    = Wp1006CloudFrozenPitch / sizeof(std::uint32_t);
                for (std::uint16_t sourceY = 0;
                     sourceY < Wp1006CloudFrozenHeight;)
                {
                    const std::uint16_t rows = std::min<std::uint16_t>(
                        Wp1006CloudFrozenRowsPerBand,
                        Wp1006CloudFrozenHeight - sourceY);
                    flush();
                    rsxSetTransferImage(context,
                        GCM_TRANSFER_LOCAL_TO_MAIN, destinationOffset,
                        Wp1006CloudFrozenPitch, 0, 0, sourceOffset,
                        sourcePitch, 0, sourceY,
                        Wp1006CloudFrozenWidth, rows,
                        sizeof(std::uint32_t));
                    rsxFinish(context, finishReference++);
                    flush();
                    for (std::uint16_t y = 0; y < rows; ++y)
                    {
                        for (std::uint16_t x = 0;
                             x < Wp1006CloudFrozenWidth; ++x)
                        {
                            const std::uint32_t pixel
                                = pixels[static_cast<std::size_t>(y)
                                    * stride + x];
                            unsigned char rgb[3] {};
                            if (monochromeChannelShift <= 24U
                                && monochromeChannelShift % 8U == 0U)
                            {
                                const auto component
                                    = static_cast<unsigned char>(
                                        pixel >> monochromeChannelShift);
                                rgb[0] = component;
                                rgb[1] = component;
                                rgb[2] = component;
                            }
                            else
                            {
                                rgb[0]
                                    = static_cast<unsigned char>(pixel >> 16);
                                rgb[1]
                                    = static_cast<unsigned char>(pixel >> 8);
                                rgb[2] = static_cast<unsigned char>(pixel);
                            }
                            for (const unsigned char component : rgb)
                            {
                                imageHash ^= component;
                                imageHash *= 1099511628211ULL;
                            }
                            if (pixelsWritten
                                && std::fwrite(rgb, sizeof(rgb), 1, image)
                                    != 1)
                            {
                                pixelsWritten = false;
                            }
                        }
                    }
                    sourceY += rows;
                }
                if (image != nullptr)
                    written = std::fclose(image) == 0 && pixelsWritten;
                unmapped = gcmUnmapEaIoAddress(pixels) == 0;
            }
            const bool freed = sysMemoryFree(address) == 0;
            return mapped && written && unmapped && freed;
        }

        struct Wp1010DepthCensus
        {
            std::uint32_t firstRaw = 0;
            std::uint32_t minimumDepth24 = 0x00ffffffU;
            std::uint32_t maximumDepth24 = 0;
            std::uint32_t topMinimumDepth24 = 0x00ffffffU;
            std::uint32_t topMaximumDepth24 = 0;
            std::uint64_t pixels = 0;
            std::uint64_t clearPixels = 0;
            std::uint64_t zeroPixels = 0;
            std::uint64_t topPixels = 0;
            std::uint64_t topClearPixels = 0;
            std::uint64_t topZeroPixels = 0;
            std::uint64_t hash = 1469598103934665603ULL;
        };

        bool captureWp1010DepthCensus(gcmContextData* const context,
            std::uint32_t& finishReference,
            const std::uint32_t sourceOffset,
            const std::uint32_t sourcePitch, Wp1010DepthCensus& census)
        {
            sys_mem_addr_t address = 0;
            if (sysMemoryAllocate(Wp1006CloudFrozenMappedBytes,
                    SYS_MEMORY_PAGE_SIZE_1M, &address)
                != 0)
            {
                return false;
            }
            auto* const pixels = reinterpret_cast<std::uint32_t*>(
                static_cast<std::uintptr_t>(address));
            std::memset(pixels, 0xa5, Wp1006CloudFrozenMappedBytes);
            const auto flush = [pixels]
            {
                constexpr std::size_t CacheLineBytes = 128;
                auto* const bytes = reinterpret_cast<unsigned char*>(pixels);
                for (std::size_t offset = 0;
                     offset < Wp1006CloudFrozenMappedBytes;
                     offset += CacheLineBytes)
                {
                    __asm__ volatile(
                        "dcbf 0,%0" : : "r"(bytes + offset) : "memory");
                }
                __asm__ volatile("sync" : : : "memory");
            };
            flush();
            std::uint32_t destinationOffset = 0;
            const bool mapped = gcmMapMainMemory(pixels,
                Wp1006CloudFrozenMappedBytes, &destinationOffset) == 0;
            bool unmapped = false;
            if (mapped)
            {
                const std::size_t stride
                    = Wp1006CloudFrozenPitch / sizeof(std::uint32_t);
                for (std::uint16_t sourceY = 0;
                     sourceY < Wp1006CloudFrozenHeight;)
                {
                    const std::uint16_t rows = std::min<std::uint16_t>(
                        Wp1006CloudFrozenRowsPerBand,
                        Wp1006CloudFrozenHeight - sourceY);
                    flush();
                    rsxSetTransferImage(context,
                        GCM_TRANSFER_LOCAL_TO_MAIN, destinationOffset,
                        Wp1006CloudFrozenPitch, 0, 0, sourceOffset,
                        sourcePitch, 0, sourceY,
                        Wp1006CloudFrozenWidth, rows,
                        sizeof(std::uint32_t));
                    rsxFinish(context, finishReference++);
                    flush();
                    for (std::uint16_t y = 0; y < rows; ++y)
                    {
                        for (std::uint16_t x = 0;
                             x < Wp1006CloudFrozenWidth; ++x)
                        {
                            const std::uint32_t raw
                                = pixels[static_cast<std::size_t>(y)
                                    * stride + x];
                            const std::uint32_t depth24 = raw >> 8;
                            if (census.pixels == 0)
                                census.firstRaw = raw;
                            census.minimumDepth24
                                = std::min(census.minimumDepth24, depth24);
                            census.maximumDepth24
                                = std::max(census.maximumDepth24, depth24);
                            census.clearPixels += depth24 == 0x00ffffffU;
                            census.zeroPixels += depth24 == 0;
                            ++census.pixels;
                            if (sourceY + y <= 266)
                            {
                                census.topMinimumDepth24 = std::min(
                                    census.topMinimumDepth24, depth24);
                                census.topMaximumDepth24 = std::max(
                                    census.topMaximumDepth24, depth24);
                                census.topClearPixels
                                    += depth24 == 0x00ffffffU;
                                census.topZeroPixels += depth24 == 0;
                                ++census.topPixels;
                            }
                            census.hash ^= raw;
                            census.hash *= 1099511628211ULL;
                        }
                    }
                    sourceY += rows;
                }
                unmapped = gcmUnmapEaIoAddress(pixels) == 0;
            }
            const bool freed = sysMemoryFree(address) == 0;
            return mapped && unmapped && freed
                && census.pixels
                    == static_cast<std::uint64_t>(Wp1006CloudFrozenWidth)
                        * Wp1006CloudFrozenHeight;
        }
        constexpr const char* Wp984MatrixConventionAnchorTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp984_matrix_convention_anchor.txt";
        constexpr const char* Wp985ContributionAtlasTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp985_contribution_atlas.txt";
        constexpr const char* Wp986IdentityOverlayTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay.txt";
        constexpr std::array<std::array<float, 4>, 8> Wp986IdentityPalette {{
            {{ 1.f, 0.f, 0.f, 1.f }},
            {{ 0.f, 1.f, 0.f, 1.f }},
            {{ 0.f, 0.f, 1.f, 1.f }},
            {{ 1.f, 1.f, 0.f, 1.f }},
            {{ 0.f, 1.f, 1.f, 1.f }},
            {{ 1.f, 0.f, 1.f, 1.f }},
            {{ 1.f, 1.f, 1.f, 1.f }},
            {{ 1.f, 0.5f, 0.f, 1.f }},
        }};
        constexpr std::array<const char*, 8> Wp986IdentityPaletteNames {{
            "red", "green", "blue", "yellow", "cyan", "magenta", "white", "orange",
        }};

        bool sentinelEnabled(const char* const path) noexcept
        {
            std::FILE* const file = std::fopen(path, "rb");
            if (file == nullptr)
                return false;
            return std::fclose(file) == 0;
        }

        enum class Wp1100TerrainOutputMode : std::uint8_t
        {
            Disabled,
            AmbientWhite,
            EmissionWhite,
            Conflict,
        };

        Wp1100TerrainOutputMode wp1100TerrainOutputMode() noexcept
        {
            static const Wp1100TerrainOutputMode Mode = []
            {
                const bool ambient
                    = sentinelEnabled(Wp1100TerrainAmbientWhiteSentinelPath);
                const bool emission
                    = sentinelEnabled(Wp1100TerrainEmissionWhiteSentinelPath);
                if (ambient && emission)
                    return Wp1100TerrainOutputMode::Conflict;
                if (ambient)
                    return Wp1100TerrainOutputMode::AmbientWhite;
                if (emission)
                    return Wp1100TerrainOutputMode::EmissionWhite;
                return Wp1100TerrainOutputMode::Disabled;
            }();
            return Mode;
        }

        const char* wp1100TerrainOutputModeName(
            const Wp1100TerrainOutputMode mode) noexcept
        {
            switch (mode)
            {
                case Wp1100TerrainOutputMode::AmbientWhite:
                    return "ambient_white";
                case Wp1100TerrainOutputMode::EmissionWhite:
                    return "emission_white";
                case Wp1100TerrainOutputMode::Conflict:
                    return "conflict";
                case Wp1100TerrainOutputMode::Disabled:
                    return "disabled";
            }
            return "invalid";
        }

        bool wp1101TerrainConstantMagentaEnabled() noexcept
        {
            static const bool Enabled
                = sentinelEnabled(Wp1101TerrainConstantMagentaSentinelPath);
            return Enabled;
        }

        enum class Wp1102TerrainTextureMode : std::uint8_t
        {
            Disabled,
            FixedUv,
            InterpolatedUv,
            WhiteTexture,
            Conflict,
        };

        Wp1102TerrainTextureMode wp1102TerrainTextureMode() noexcept
        {
            static const Wp1102TerrainTextureMode Mode = []
            {
                const bool fixedUv
                    = sentinelEnabled(Wp1102TerrainFixedUvSentinelPath);
                const bool interpolatedUv
                    = sentinelEnabled(Wp1102TerrainInterpolatedUvSentinelPath);
                const bool whiteTexture
                    = sentinelEnabled(Wp1102TerrainWhiteTextureSentinelPath);
                const unsigned int enabled = (fixedUv ? 1U : 0U)
                    + (interpolatedUv ? 1U : 0U)
                    + (whiteTexture ? 1U : 0U);
                if (enabled > 1U)
                    return Wp1102TerrainTextureMode::Conflict;
                if (fixedUv)
                    return Wp1102TerrainTextureMode::FixedUv;
                if (interpolatedUv)
                    return Wp1102TerrainTextureMode::InterpolatedUv;
                if (whiteTexture)
                    return Wp1102TerrainTextureMode::WhiteTexture;
                return Wp1102TerrainTextureMode::Disabled;
            }();
            return Mode;
        }

        const char* wp1102TerrainTextureModeName(
            const Wp1102TerrainTextureMode mode) noexcept
        {
            switch (mode)
            {
                case Wp1102TerrainTextureMode::FixedUv:
                    return "fixed_uv_max5";
                case Wp1102TerrainTextureMode::InterpolatedUv:
                    return "interpolated_uv_raw";
                case Wp1102TerrainTextureMode::WhiteTexture:
                    return "production_white_texture";
                case Wp1102TerrainTextureMode::Conflict:
                    return "conflict";
                case Wp1102TerrainTextureMode::Disabled:
                    return "disabled";
            }
            return "invalid";
        }

        bool singlePlayerWorldDiagnosticAmbientFloorFragmentEnabled() noexcept
        {
            static const bool Enabled = sentinelEnabled(
                SinglePlayerWorldDiagnosticAmbientFloorFragmentSentinelPath);
            return Enabled;
        }

        bool singlePlayerWorldDiagnosticHardcodedGreenFragmentEnabled() noexcept
        {
            static const bool Enabled = sentinelEnabled(
                SinglePlayerWorldDiagnosticHardcodedGreenFragmentSentinelPath);
            return Enabled;
        }

        bool singlePlayerWorldDiagnosticCpuPatchedAmbientFloorEnabled() noexcept
        {
            static const bool Enabled = sentinelEnabled(
                SinglePlayerWorldDiagnosticCpuPatchedAmbientFloorSentinelPath);
            return Enabled;
        }

        void traceWp984RsxMatrixConventionAnchor(
            const Renderer::NativeDrawPacket& packet,
            const std::array<float, 16>& modelViewProjection,
            const rsxVertexProgram* const program,
            const rsxProgramConst* const constant,
            const rsxProgramAttrib* const position)
        {
            static bool traced = false;
            if (traced || !packet.diagnosticWp984MatrixConventionAnchor)
                return;
            traced = true;
            const auto bits = [](const float value)
            {
                std::uint32_t result = 0;
                static_assert(sizeof(result) == sizeof(value));
                std::memcpy(&result, &value, sizeof(result));
                return result;
            };
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP984_RSX_MATRIX_ANCHOR schema=1 "
                    "vertex_program=world_lit fragment_program=constant_magenta "
                    "position_attribute=%u mvp_constant_index=%u "
                    "mvp_constant_type=%u mvp_constant_count=%u "
                    "program_constant_start=%u upload=four_raw_float4_rows "
                    "shader_expression=mul_modelViewProjection_position "
                    "depth_test=0 depth_write=0 cull=none submitted=1\n",
                    position != nullptr ? position->index : 255U,
                    constant != nullptr ? constant->index : 0xffffffffU,
                    constant != nullptr ? constant->type : 255U,
                    constant != nullptr ? constant->count : 0U,
                    program != nullptr ? program->const_start : 0U);
                std::fprintf(output, "rsx_mvp_upload=");
                for (std::size_t index = 0;
                     index < modelViewProjection.size(); ++index)
                {
                    std::fprintf(output, "%s0x%08x",
                        index == 0 ? "" : ",",
                        bits(modelViewProjection[index]));
                }
                std::fprintf(output, "\n");
            };
            if (std::FILE* const output
                = std::fopen(Wp984MatrixConventionAnchorTracePath, "ab"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void traceWp985ContributionAtlas(
            const Renderer::NativeDrawPacket& packet,
            const rsxProgramAttrib* const position,
            const rsxProgramConst* const modelViewProjection)
        {
            if (!packet.diagnosticWp985ContributionAtlas)
                return;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_RSX schema=1 "
                    "epoch=%u ordinal=%u geometry=%u first=%u count=%u indexed=%u "
                    "viewport_x=%u viewport_y=%u viewport_width=%u "
                    "viewport_height=%u scissor_x=%u scissor_y=%u "
                    "scissor_width=%u scissor_height=%u "
                    "vertex_program=world_lit fragment_program=constant_magenta "
                    "position_attribute=%u mvp_constant_index=%u "
                    "mvp_constant_type=%u mvp_constant_count=%u "
                    "depth_test=0 depth_write=0 cull=none submitted=1\n",
                    static_cast<unsigned int>(
                        packet.diagnosticWp985ContributionAtlasEpoch),
                    static_cast<unsigned int>(
                        packet.diagnosticWp985ContributionAtlasOrdinal),
                    packet.geometry, packet.first, packet.count,
                    packet.indexed ? 1U : 0U,
                    static_cast<unsigned int>(packet.viewport.x),
                    static_cast<unsigned int>(packet.viewport.y),
                    static_cast<unsigned int>(packet.viewport.width),
                    static_cast<unsigned int>(packet.viewport.height),
                    static_cast<unsigned int>(packet.scissor.x),
                    static_cast<unsigned int>(packet.scissor.y),
                    static_cast<unsigned int>(packet.scissor.width),
                    static_cast<unsigned int>(packet.scissor.height),
                    position != nullptr ? position->index : 255U,
                    modelViewProjection != nullptr
                        ? modelViewProjection->index : 0xffffffffU,
                    modelViewProjection != nullptr
                        ? modelViewProjection->type : 255U,
                    modelViewProjection != nullptr
                        ? modelViewProjection->count : 0U);
            };
            if (std::FILE* const output
                = std::fopen(Wp985ContributionAtlasTracePath, "ab"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void traceWp986IdentityOverlay(
            const Renderer::NativeDrawPacket& packet,
            const rsxProgramAttrib* const position,
            const rsxProgramConst* const modelViewProjection)
        {
            if (!packet.diagnosticWp986IdentityOverlay
                || packet.diagnosticWp986IdentityPaletteIndex
                    >= Wp986IdentityPaletteNames.size())
                return;
            const auto write = [&](std::FILE* const output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP986_IDENTITY_OVERLAY_RSX schema=1 "
                    "epoch=%u palette=%u color=%s geometry=%u first=%u "
                    "count=%u indexed=%u viewport_x=%u viewport_y=%u "
                    "viewport_width=%u viewport_height=%u scissor_x=%u "
                    "scissor_y=%u scissor_width=%u scissor_height=%u "
                    "vertex_program=world_lit fragment_program=constant_color "
                    "position_attribute=%u mvp_constant_index=%u "
                    "mvp_constant_type=%u mvp_constant_count=%u "
                    "depth_test=%u depth_compare=less_equal depth_write=%u "
                    "submitted=1\n",
                    static_cast<unsigned int>(
                        packet.diagnosticWp986IdentityOverlayEpoch),
                    static_cast<unsigned int>(
                        packet.diagnosticWp986IdentityPaletteIndex),
                    Wp986IdentityPaletteNames[
                        packet.diagnosticWp986IdentityPaletteIndex],
                    packet.geometry, packet.first, packet.count,
                    packet.indexed ? 1U : 0U,
                    static_cast<unsigned int>(packet.viewport.x),
                    static_cast<unsigned int>(packet.viewport.y),
                    static_cast<unsigned int>(packet.viewport.width),
                    static_cast<unsigned int>(packet.viewport.height),
                    static_cast<unsigned int>(packet.scissor.x),
                    static_cast<unsigned int>(packet.scissor.y),
                    static_cast<unsigned int>(packet.scissor.width),
                    static_cast<unsigned int>(packet.scissor.height),
                    position != nullptr ? position->index : 255U,
                    modelViewProjection != nullptr
                        ? modelViewProjection->index : 0xffffffffU,
                    modelViewProjection != nullptr
                        ? modelViewProjection->type : 255U,
                    modelViewProjection != nullptr
                        ? modelViewProjection->count : 0U,
                    packet.depthTest ? 1U : 0U,
                    packet.depthWrite ? 1U : 0U);
            };
            if (std::FILE* const output
                = std::fopen(Wp986IdentityOverlayTracePath, "ab"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        bool wp971OrdinaryGeometryBoundaryEnabled() noexcept
        {
            static const bool Enabled
                = sentinelEnabled(Wp971OrdinaryGeometryBoundarySentinelPath);
            return Enabled;
        }

        bool wp972CameraPassSurfaceEnabled() noexcept
        {
            static const bool Enabled
                = sentinelEnabled(Wp972CameraPassSurfaceSentinelPath);
            return Enabled;
        }

        const char* observedSurfaceName(ObservedRsxSurfaceKind kind) noexcept
        {
            switch (kind)
            {
                case ObservedRsxSurfaceKind::Unknown: return "unknown";
                case ObservedRsxSurfaceKind::MainDisplay: return "main_display";
                case ObservedRsxSurfaceKind::ShadowCascade: return "shadow_cascade";
                case ObservedRsxSurfaceKind::StereoEye: return "stereo_eye";
                case ObservedRsxSurfaceKind::OffscreenColor: return "offscreen_color";
            }
            return "unknown";
        }

        void traceWp971RsxGeometryBoundary(
            Renderer::NativeResourceHandle handle, std::uint32_t vertexOffset,
            std::uint32_t indexOffset, std::uint32_t vertexCount,
            std::uint32_t indexCount, std::size_t bytes,
            const Renderer::NativeDrawPacket& packet)
        {
            if (!wp971OrdinaryGeometryBoundaryEnabled())
                return;
            constexpr std::size_t MaximumUniqueGeometry = 128;
            static std::array<Renderer::NativeResourceHandle,
                MaximumUniqueGeometry> observed {};
            static std::size_t observedCount = 0;
            if (std::find(observed.begin(), observed.begin() + observedCount, handle)
                    != observed.begin() + observedCount
                || observedCount == observed.size())
            {
                return;
            }
            observed[observedCount++] = handle;
            std::printf(
                "OPENMW_PS3_WP971_RSX_GEOMETRY schema=1 ordinal=%u "
                "geometry=%u vertex_offset=%u index_offset=%u vertices=%u "
                "indices=%u bytes=%u first=%u count=%u indexed=%u "
                "vertex_stride=%u position_offset=%u normal_offset=%u "
                "texcoord_offset=%u color_offset=%u index_type=16 submitted=1\n",
                static_cast<unsigned int>(observedCount), handle, vertexOffset,
                indexOffset, vertexCount, indexCount,
                static_cast<unsigned int>(bytes), packet.first, packet.count,
                packet.indexed ? 1U : 0U,
                static_cast<unsigned int>(sizeof(Renderer::NativeWorldVertex)),
                static_cast<unsigned int>(
                    offsetof(Renderer::NativeWorldVertex, position)),
                static_cast<unsigned int>(
                    offsetof(Renderer::NativeWorldVertex, normal)),
                static_cast<unsigned int>(
                    offsetof(Renderer::NativeWorldVertex, texCoord)),
                static_cast<unsigned int>(
                    offsetof(Renderer::NativeWorldVertex, color)));
            std::fflush(stdout);
        }
        std::uint32_t fragmentConstantWord(float value)
        {
            std::uint32_t bits = 0;
            static_assert(sizeof(bits) == sizeof(value));
            std::memcpy(&bits, &value, sizeof(bits));
            return (bits << 16U) | (bits >> 16U);
        }

        std::size_t fragmentConstantComponentCount(
            const rsxProgramConst* const parameter)
        {
            if (parameter == nullptr)
                return 0;
            switch (parameter->type)
            {
                case PARAM_FLOAT:
                case PARAM_FLOAT1:
                case PARAM_BOOL:
                case PARAM_BOOL1: return 1;
                case PARAM_FLOAT2:
                case PARAM_BOOL2: return 2;
                case PARAM_FLOAT3:
                case PARAM_BOOL3: return 3;
                case PARAM_FLOAT4:
                case PARAM_BOOL4: return 4;
                default: return 0;
            }
        }

        bool patchFragmentConstant(const rsxFragmentProgram* const program,
            const rsxProgramConst* const parameter, const float* const value,
            std::uint32_t* const microcode, const std::size_t microcodeBytes)
        {
            const std::size_t componentCount
                = fragmentConstantComponentCount(parameter);
            if (program == nullptr || parameter == nullptr || value == nullptr
                || microcode == nullptr || componentCount == 0
                || parameter->index == 0xffffffffU)
                return false;

            const rsxConstOffsetTable* const offsets
                = rsxFragmentProgramGetConstOffsetTable(program, parameter->index);
            if (offsets == nullptr || offsets->num == 0)
                return false;
            auto* const bytes = reinterpret_cast<std::uint8_t*>(microcode);
            for (std::uint32_t occurrence = 0; occurrence < offsets->num;
                 ++occurrence)
            {
                const std::size_t byteOffset = offsets->offset[occurrence];
                const std::size_t patchBytes
                    = componentCount * sizeof(std::uint32_t);
                if (byteOffset > microcodeBytes
                    || patchBytes > microcodeBytes - byteOffset)
                    return false;
                for (std::size_t component = 0; component < componentCount;
                     ++component)
                {
                    const std::uint32_t word
                        = fragmentConstantWord(value[component]);
                    std::memcpy(bytes + byteOffset
                            + component * sizeof(std::uint32_t),
                        &word, sizeof(word));
                }
            }
            return true;
        }

        bool fragmentConstantMatches(const rsxFragmentProgram* const program,
            const rsxProgramConst* const parameter, const float* const value,
            const std::uint32_t* const microcode,
            const std::size_t microcodeBytes)
        {
            const std::size_t componentCount
                = fragmentConstantComponentCount(parameter);
            if (program == nullptr || parameter == nullptr || value == nullptr
                || microcode == nullptr || componentCount == 0
                || parameter->index == 0xffffffffU)
                return false;

            const rsxConstOffsetTable* const offsets
                = rsxFragmentProgramGetConstOffsetTable(program, parameter->index);
            if (offsets == nullptr || offsets->num == 0)
                return false;
            const auto* const bytes
                = reinterpret_cast<const std::uint8_t*>(microcode);
            for (std::uint32_t occurrence = 0; occurrence < offsets->num;
                 ++occurrence)
            {
                const std::size_t byteOffset = offsets->offset[occurrence];
                const std::size_t patchBytes
                    = componentCount * sizeof(std::uint32_t);
                if (byteOffset > microcodeBytes
                    || patchBytes > microcodeBytes - byteOffset)
                    return false;
                for (std::size_t component = 0; component < componentCount;
                     ++component)
                {
                    std::uint32_t word = 0;
                    std::memcpy(&word, bytes + byteOffset
                            + component * sizeof(std::uint32_t),
                        sizeof(word));
                    if (word != fragmentConstantWord(value[component]))
                        return false;
                }
            }
            return true;
        }

        template <std::size_t Size>
        bool allPresent(const std::array<rsxProgramConst*, Size>& values)
        {
            return std::all_of(values.begin(), values.end(), [](const auto* value) { return value != nullptr; });
        }

        template <std::size_t Size>
        bool allPresentAfterFirst(const std::array<rsxProgramConst*, Size>& values)
        {
            static_assert(Size > 1);
            return std::all_of(values.begin() + 1, values.end(),
                [](const auto* value) { return value != nullptr; });
        }

        std::array<float, 16> multiply(
            const std::array<float, 16>& left, const std::array<float, 16>& right)
        {
            std::array<float, 16> result {};
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t column = 0; column < 4; ++column)
                {
                    float value = 0.f;
                    for (std::size_t inner = 0; inner < 4; ++inner)
                        value += left[row * 4 + inner] * right[inner * 4 + column];
                    result[row * 4 + column] = value;
                }
            }
            return result;
        }

        std::uint32_t depthFunction(Renderer::DepthCompare compare)
        {
            switch (compare)
            {
                case Renderer::DepthCompare::Less: return GCM_LESS;
                case Renderer::DepthCompare::LessOrEqual: return GCM_LEQUAL;
                case Renderer::DepthCompare::Greater: return GCM_GREATER;
                case Renderer::DepthCompare::GreaterOrEqual: return GCM_GEQUAL;
                case Renderer::DepthCompare::Equal: return GCM_EQUAL;
            }
            return GCM_LESS;
        }

        std::uint8_t wrapMode(Renderer::NativeWrapMode wrap)
        {
            switch (wrap)
            {
                case Renderer::NativeWrapMode::Repeat: return GCM_TEXTURE_REPEAT;
                case Renderer::NativeWrapMode::MirroredRepeat: return GCM_TEXTURE_MIRRORED_REPEAT;
                case Renderer::NativeWrapMode::ClampToEdge: return GCM_TEXTURE_CLAMP_TO_EDGE;
            }
            return GCM_TEXTURE_CLAMP_TO_EDGE;
        }

        std::uint8_t filterMode(Renderer::NativeFilterMode filter)
        {
            return filter == Renderer::NativeFilterMode::Nearest
                ? GCM_TEXTURE_NEAREST : GCM_TEXTURE_LINEAR;
        }

        std::uint8_t minificationFilter(
            Renderer::NativeFilterMode filter, const std::uint8_t mipLevels)
        {
            if (mipLevels <= 1)
                return filterMode(filter);
            if (filter == Renderer::NativeFilterMode::LinearMipmapNearest)
                return GCM_TEXTURE_LINEAR_MIPMAP_NEAREST;
            return filter == Renderer::NativeFilterMode::Nearest
                ? GCM_TEXTURE_NEAREST_MIPMAP_NEAREST
                : GCM_TEXTURE_LINEAR_MIPMAP_LINEAR;
        }

        std::uint8_t textureFormat(Renderer::NativeTextureEncoding encoding)
        {
            switch (encoding)
            {
                case Renderer::NativeTextureEncoding::Argb8:
                    return GCM_TEXTURE_FORMAT_A8R8G8B8;
                case Renderer::NativeTextureEncoding::Dxt1:
                    return GCM_TEXTURE_FORMAT_DXT1;
                case Renderer::NativeTextureEncoding::Dxt23:
                    return GCM_TEXTURE_FORMAT_DXT23;
                case Renderer::NativeTextureEncoding::Dxt45:
                    return GCM_TEXTURE_FORMAT_DXT45;
            }
            return GCM_TEXTURE_FORMAT_A8R8G8B8;
        }

        bool textureLayoutBytes(
            const Renderer::TextureLoweringPlan& plan, std::size_t& bytes)
        {
            bytes = 0;
            if (plan.width == 0 || plan.height == 0
                || plan.nativeMipLevels == 0 || plan.nativeMipLevels > 15)
                return false;
            if (plan.nativeEncoding == Renderer::NativeTextureEncoding::Argb8)
            {
                if (plan.nativeMipLevels != 1
                    || plan.pitch < static_cast<std::uint32_t>(plan.width) * 4U)
                    return false;
                bytes = static_cast<std::size_t>(plan.pitch) * plan.height;
                return true;
            }
            const std::size_t blockBytes
                = plan.nativeEncoding == Renderer::NativeTextureEncoding::Dxt1 ? 8U : 16U;
            const std::size_t basePitch
                = static_cast<std::size_t>((plan.width + 3U) / 4U) * blockBytes;
            if (plan.pitch < basePitch)
                return false;
            std::uint16_t mipHeight = plan.height;
            for (std::uint8_t level = 0; level < plan.nativeMipLevels; ++level)
            {
                const std::size_t rows = (mipHeight + 3U) / 4U;
                if (rows > (std::numeric_limits<std::size_t>::max() - bytes) / plan.pitch)
                    return false;
                bytes += rows * plan.pitch;
                mipHeight = std::max<std::uint16_t>(1, mipHeight / 2U);
            }
            return true;
        }

#if defined(__PSL1GHT__)
        void traceWp1129TextureUploadReject(const char* const stage,
            const Renderer::TextureLoweringPlan& plan,
            const std::size_t layoutBytes, const std::size_t sourceBytes)
        {
            static unsigned int event = 0;
            if (event >= 64)
                return;
            std::printf(
                "OPENMW_PS3_WP1129_TEXTURE_UPLOAD_REJECT schema=1 event=%u "
                "stage=%s encoding=%u width=%u height=%u pitch=%u mips=%u "
                "native_bytes=%llu layout_bytes=%llu source_bytes=%llu\n",
                event++, stage,
                static_cast<unsigned int>(plan.nativeEncoding),
                plan.width, plan.height, plan.pitch,
                static_cast<unsigned int>(plan.nativeMipLevels),
                static_cast<unsigned long long>(plan.nativeBytes),
                static_cast<unsigned long long>(layoutBytes),
                static_cast<unsigned long long>(sourceBytes));
            std::fflush(stdout);
        }
#endif

        std::uint8_t anisotropy(float value)
        {
            if (value >= 16.f)
                return GCM_TEXTURE_MAX_ANISO_16;
            if (value >= 12.f)
                return GCM_TEXTURE_MAX_ANISO_12;
            if (value >= 10.f)
                return GCM_TEXTURE_MAX_ANISO_10;
            if (value >= 8.f)
                return GCM_TEXTURE_MAX_ANISO_8;
            if (value >= 6.f)
                return GCM_TEXTURE_MAX_ANISO_6;
            if (value >= 4.f)
                return GCM_TEXTURE_MAX_ANISO_4;
            if (value >= 2.f)
                return GCM_TEXTURE_MAX_ANISO_2;
            return GCM_TEXTURE_MAX_ANISO_1;
        }

        std::uint16_t lodBias(float value)
        {
            const float clamped = std::clamp(value, -16.f, 15.99609375f);
            const float scaled = clamped * 256.f;
            const auto fixed = static_cast<std::int32_t>(
                scaled >= 0.f ? scaled + 0.5f : scaled - 0.5f);
            return static_cast<std::uint16_t>(fixed & 0x1fff);
        }

        std::uint32_t colorRemap(bool depth)
        {
            if (depth)
            {
                return
                    (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
                    | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
                    | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
                    | (GCM_TEXTURE_REMAP_TYPE_ONE << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
                    | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
                    | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
                    | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
                    | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
            }
            return
                (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_B_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_G_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_R_SHIFT)
                | (GCM_TEXTURE_REMAP_TYPE_REMAP << GCM_TEXTURE_REMAP_TYPE_A_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_B << GCM_TEXTURE_REMAP_COLOR_B_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_G << GCM_TEXTURE_REMAP_COLOR_G_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_R << GCM_TEXTURE_REMAP_COLOR_R_SHIFT)
                | (GCM_TEXTURE_REMAP_COLOR_A << GCM_TEXTURE_REMAP_COLOR_A_SHIFT);
        }

        bool requestMatches(const Renderer::NativeFrameTextureRequest& left,
            const Renderer::NativeFrameTextureRequest& right)
        {
            return left.role == right.role && left.textureIdentity == right.textureIdentity
                && left.sourceTextureUnit == right.sourceTextureUnit
                && left.roleIndex == right.roleIndex;
        }

    }

    RsxNativeWorldBackend::~RsxNativeWorldBackend()
    {
        shutdown();
    }

    void RsxNativeWorldBackend::releaseWorldFragmentVariants()
    {
        for (auto& epoch : mWorldFragmentVariants)
        {
            for (WorldFragmentVariant& variant : epoch)
            {
                if (variant.microcode != nullptr)
                    rsxFree(variant.microcode);
                variant = {};
            }
        }
        mWorldFragmentMicrocodeBytes = 0;
        mActiveWorldFragmentEpoch = 0;
        mWorldFragmentVariantCount = 0;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
    }

    bool RsxNativeWorldBackend::initialize(gcmContextData* context)
    {
        if (mInitialized)
            return context == mContext;
        if (context == nullptr)
            return false;

        mContext = context;
        mStats = {};
        mVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(world_lit_branch_free_primary_vpo));
        mFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(world_lit_fpo));
        mTerrainVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(terrain_base_vpo));
        mTerrainFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(terrain_base_fpo));
        mTerrainBlendVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(terrain_blend_vpo));
        mTerrainBlendFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(terrain_blend_fpo));
        mSkyVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(sky_vpo));
        mSkyFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(sky_fpo));
        mDiagnosticWposDepthFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(
                const_cast<unsigned char*>(diagnostic_wpos_depth_fpo));
        mDiagnosticWposDepthCenteredFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(
                diagnostic_wpos_depth_centered_fpo));
        mDiagnosticCloudFragmentInputsProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(
                diagnostic_cloud_fragment_inputs_fpo));
        mDiagnosticCloudFinalOutputProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(
                diagnostic_cloud_final_output_fpo));
        mShadowVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(shadow_alpha_vpo));
        mShadowFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(shadow_alpha_fpo));
        mUiVertexProgram = reinterpret_cast<rsxVertexProgram*>(
            const_cast<unsigned char*>(ui_textured_vpo));
        mUiFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(ui_textured_fpo));
        mUiStereoMrtFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(ui_textured_stereo_mrt_fpo));
        mDiagnosticWorldPositionConstantColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_position_constant_color_vpo));
        mDiagnosticWorldPositionVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_position_vertex_color_vpo));
        mDiagnosticWorldSignatureVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_signature_vertex_color_vpo));
        mDiagnosticWorldInputVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_input_vertex_color_vpo));
        mDiagnosticWorldViewPositionVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_view_position_vertex_color_vpo));
        mDiagnosticWorldShadow0VertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_shadow0_vertex_color_vpo));
        mDiagnosticWorldShadow1VertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_shadow1_vertex_color_vpo));
        mDiagnosticWorldShadow2VertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_shadow2_vertex_color_vpo));
        mDiagnosticWorldSecondaryVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_secondary_vertex_color_vpo));
        mDiagnosticWorldViewShadowsVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_view_shadows_vertex_color_vpo));
        mDiagnosticWorldGlobalAmbientVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_global_ambient_vertex_color_vpo));
        mDiagnosticWorldMaterialAmbientVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_material_ambient_vertex_color_vpo));
        mDiagnosticWorldAmbientEmissionVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_ambient_emission_vertex_color_vpo));
        mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_directional_diffuse_vertex_color_vpo));
        mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram
            = reinterpret_cast<rsxVertexProgram*>(const_cast<unsigned char*>(
                diagnostic_world_point_light_primary_vertex_color_vpo));
        mDiagnosticConstantMagentaFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(
                const_cast<unsigned char*>(diagnostic_constant_magenta_fpo));
        mDiagnosticTerrainFixedUvFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(
                diagnostic_terrain_fixed_uv_fpo));
        mDiagnosticTerrainInterpolatedUvFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(const_cast<unsigned char*>(
                diagnostic_terrain_interpolated_uv_fpo));
        mDiagnosticConstantGreenFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(
                const_cast<unsigned char*>(diagnostic_constant_green_fpo));
        mDiagnosticConstantColorFragmentProgram
            = reinterpret_cast<rsxFragmentProgram*>(
                const_cast<unsigned char*>(diagnostic_constant_color_fpo));
        mDiagnosticConstantColor = rsxFragmentProgramGetConst(
            mDiagnosticConstantColorFragmentProgram, "identityColor");

        std::uint32_t vertexMicrocodeBytes = 0;
        std::uint32_t terrainVertexMicrocodeBytes = 0;
        std::uint32_t terrainFragmentMicrocodeBytes = 0;
        void* terrainFragmentSource = nullptr;
        std::uint32_t terrainBlendVertexMicrocodeBytes = 0;
        std::uint32_t terrainBlendFragmentMicrocodeBytes = 0;
        void* terrainBlendFragmentSource = nullptr;
        std::uint32_t skyVertexMicrocodeBytes = 0;
        std::uint32_t skyFragmentMicrocodeBytes = 0;
        void* skyFragmentSource = nullptr;
        std::uint32_t diagnosticWposDepthFragmentMicrocodeBytes = 0;
        void* diagnosticWposDepthFragmentSource = nullptr;
        std::uint32_t diagnosticWposDepthCenteredFragmentMicrocodeBytes = 0;
        void* diagnosticWposDepthCenteredFragmentSource = nullptr;
        std::uint32_t diagnosticCloudFragmentInputsMicrocodeBytes = 0;
        void* diagnosticCloudFragmentInputsSource = nullptr;
        std::uint32_t diagnosticCloudFinalOutputMicrocodeBytes = 0;
        void* diagnosticCloudFinalOutputSource = nullptr;
        std::uint32_t diagnosticWorldPositionConstantColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldPositionVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldSignatureVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldInputVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldViewPositionVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldShadow0VertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldShadow1VertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldShadow2VertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldSecondaryVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldViewShadowsVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldGlobalAmbientVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldMaterialAmbientVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldAmbientEmissionVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldDirectionalDiffuseVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t diagnosticWorldPointLightPrimaryVertexColorVertexMicrocodeBytes = 0;
        std::uint32_t fragmentMicrocodeBytes = 0;
        void* fragmentSource = nullptr;
        rsxVertexProgramGetUCode(mVertexProgram, &mVertexMicrocode, &vertexMicrocodeBytes);
        rsxVertexProgramGetUCode(mTerrainVertexProgram,
            &mTerrainVertexMicrocode, &terrainVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mTerrainFragmentProgram,
            &terrainFragmentSource, &terrainFragmentMicrocodeBytes);
        rsxVertexProgramGetUCode(mTerrainBlendVertexProgram,
            &mTerrainBlendVertexMicrocode, &terrainBlendVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mTerrainBlendFragmentProgram,
            &terrainBlendFragmentSource, &terrainBlendFragmentMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mSkyVertexProgram, &mSkyVertexMicrocode, &skyVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(
            mSkyFragmentProgram, &skyFragmentSource, &skyFragmentMicrocodeBytes);
        rsxFragmentProgramGetUCode(mDiagnosticWposDepthFragmentProgram,
            &diagnosticWposDepthFragmentSource,
            &diagnosticWposDepthFragmentMicrocodeBytes);
        rsxFragmentProgramGetUCode(mDiagnosticWposDepthCenteredFragmentProgram,
            &diagnosticWposDepthCenteredFragmentSource,
            &diagnosticWposDepthCenteredFragmentMicrocodeBytes);
        rsxFragmentProgramGetUCode(mDiagnosticCloudFragmentInputsProgram,
            &diagnosticCloudFragmentInputsSource,
            &diagnosticCloudFragmentInputsMicrocodeBytes);
        rsxFragmentProgramGetUCode(mDiagnosticCloudFinalOutputProgram,
            &diagnosticCloudFinalOutputSource,
            &diagnosticCloudFinalOutputMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldPositionConstantColorVertexProgram,
            &mDiagnosticWorldPositionConstantColorVertexMicrocode,
            &diagnosticWorldPositionConstantColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldPositionVertexColorVertexProgram,
            &mDiagnosticWorldPositionVertexColorVertexMicrocode,
            &diagnosticWorldPositionVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldSignatureVertexColorVertexProgram,
            &mDiagnosticWorldSignatureVertexColorVertexMicrocode,
            &diagnosticWorldSignatureVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldInputVertexColorVertexProgram,
            &mDiagnosticWorldInputVertexColorVertexMicrocode,
            &diagnosticWorldInputVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldViewPositionVertexColorVertexProgram,
            &mDiagnosticWorldViewPositionVertexColorVertexMicrocode,
            &diagnosticWorldViewPositionVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldShadow0VertexColorVertexProgram,
            &mDiagnosticWorldShadow0VertexColorVertexMicrocode,
            &diagnosticWorldShadow0VertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldShadow1VertexColorVertexProgram,
            &mDiagnosticWorldShadow1VertexColorVertexMicrocode,
            &diagnosticWorldShadow1VertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldShadow2VertexColorVertexProgram,
            &mDiagnosticWorldShadow2VertexColorVertexMicrocode,
            &diagnosticWorldShadow2VertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldSecondaryVertexColorVertexProgram,
            &mDiagnosticWorldSecondaryVertexColorVertexMicrocode,
            &diagnosticWorldSecondaryVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldViewShadowsVertexColorVertexProgram,
            &mDiagnosticWorldViewShadowsVertexColorVertexMicrocode,
            &diagnosticWorldViewShadowsVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
            &mDiagnosticWorldGlobalAmbientVertexColorVertexMicrocode,
            &diagnosticWorldGlobalAmbientVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
            &mDiagnosticWorldMaterialAmbientVertexColorVertexMicrocode,
            &diagnosticWorldMaterialAmbientVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
            &mDiagnosticWorldAmbientEmissionVertexColorVertexMicrocode,
            &diagnosticWorldAmbientEmissionVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
            &mDiagnosticWorldDirectionalDiffuseVertexColorVertexMicrocode,
            &diagnosticWorldDirectionalDiffuseVertexColorVertexMicrocodeBytes);
        rsxVertexProgramGetUCode(
            mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
            &mDiagnosticWorldPointLightPrimaryVertexColorVertexMicrocode,
            &diagnosticWorldPointLightPrimaryVertexColorVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mFragmentProgram, &fragmentSource, &fragmentMicrocodeBytes);
        if (mVertexMicrocode == nullptr || fragmentSource == nullptr
            || mTerrainVertexMicrocode == nullptr
            || terrainFragmentSource == nullptr
            || mTerrainBlendVertexMicrocode == nullptr
            || terrainBlendFragmentSource == nullptr
            || mSkyVertexMicrocode == nullptr
            || skyFragmentSource == nullptr
            || diagnosticWposDepthFragmentSource == nullptr
            || diagnosticWposDepthCenteredFragmentSource == nullptr
            || diagnosticCloudFragmentInputsSource == nullptr
            || diagnosticCloudFinalOutputSource == nullptr
            || mDiagnosticWorldPositionConstantColorVertexMicrocode == nullptr
            || mDiagnosticWorldPositionVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldSignatureVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldInputVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldViewPositionVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldShadow0VertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldShadow1VertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldShadow2VertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldSecondaryVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldViewShadowsVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldGlobalAmbientVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldMaterialAmbientVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldAmbientEmissionVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldDirectionalDiffuseVertexColorVertexMicrocode == nullptr
            || mDiagnosticWorldPointLightPrimaryVertexColorVertexMicrocode == nullptr
            || vertexMicrocodeBytes == 0 || fragmentMicrocodeBytes == 0
            || terrainVertexMicrocodeBytes == 0
            || terrainFragmentMicrocodeBytes == 0
            || terrainBlendVertexMicrocodeBytes == 0
            || terrainBlendFragmentMicrocodeBytes == 0
            || skyVertexMicrocodeBytes == 0
            || skyFragmentMicrocodeBytes == 0
            || diagnosticWposDepthFragmentMicrocodeBytes == 0
            || diagnosticWposDepthCenteredFragmentMicrocodeBytes == 0
            || diagnosticCloudFragmentInputsMicrocodeBytes == 0
            || diagnosticCloudFinalOutputMicrocodeBytes == 0
            || diagnosticWorldPositionConstantColorVertexMicrocodeBytes == 0
            || diagnosticWorldPositionVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldSignatureVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldInputVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldViewPositionVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldShadow0VertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldShadow1VertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldShadow2VertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldSecondaryVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldViewShadowsVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldGlobalAmbientVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldMaterialAmbientVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldAmbientEmissionVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldDirectionalDiffuseVertexColorVertexMicrocodeBytes == 0
            || diagnosticWorldPointLightPrimaryVertexColorVertexMicrocodeBytes == 0)
        {
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=world_ucode vertex=%u fragment=%u "
                "terrain_vertex=%u terrain_fragment=%u "
                "terrain_blend_vertex=%u terrain_blend_fragment=%u "
                "sky_vertex=%u sky_fragment=%u "
                "diagnostic_wpos_depth_fragment=%u "
                "diagnostic_wpos_depth_centered_fragment=%u "
                "diagnostic_cloud_fragment_inputs=%u "
                "diagnostic_cloud_final_output=%u "
                "diagnostic_constant_vertex=%u diagnostic_color_vertex=%u "
                "diagnostic_signature_vertex=%u diagnostic_input_vertex=%u "
                "diagnostic_view_position_vertex=%u "
                "diagnostic_shadow0_vertex=%u "
                "diagnostic_shadow1_vertex=%u "
                "diagnostic_shadow2_vertex=%u "
                "diagnostic_secondary_vertex=%u "
                "diagnostic_view_shadows_vertex=%u "
                "diagnostic_global_ambient_vertex=%u "
                "diagnostic_material_ambient_vertex=%u "
                "diagnostic_ambient_emission_vertex=%u "
                "diagnostic_directional_diffuse_vertex=%u "
                "diagnostic_point_light_primary_vertex=%u\n",
                static_cast<unsigned int>(vertexMicrocodeBytes),
                static_cast<unsigned int>(fragmentMicrocodeBytes),
                static_cast<unsigned int>(terrainVertexMicrocodeBytes),
                static_cast<unsigned int>(terrainFragmentMicrocodeBytes),
                static_cast<unsigned int>(terrainBlendVertexMicrocodeBytes),
                static_cast<unsigned int>(terrainBlendFragmentMicrocodeBytes),
                static_cast<unsigned int>(skyVertexMicrocodeBytes),
                static_cast<unsigned int>(skyFragmentMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWposDepthFragmentMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWposDepthCenteredFragmentMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticCloudFragmentInputsMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticCloudFinalOutputMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldPositionConstantColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldPositionVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldSignatureVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldInputVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldViewPositionVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldShadow0VertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldShadow1VertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldShadow2VertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldSecondaryVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldViewShadowsVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldGlobalAmbientVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldMaterialAmbientVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldAmbientEmissionVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldDirectionalDiffuseVertexColorVertexMicrocodeBytes),
                static_cast<unsigned int>(
                    diagnosticWorldPointLightPrimaryVertexColorVertexMicrocodeBytes));
            return false;
        }

        mPositionAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "position");
        mNormalAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "normal");
        mTexcoordAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "texcoord");
        mColorAttribute = rsxVertexProgramGetAttrib(mVertexProgram, "vertexColor");
        mDiffuseSampler = rsxFragmentProgramGetAttrib(mFragmentProgram, "diffuseMap");
        for (std::size_t index = 0; index < mShadowSamplers.size(); ++index)
        {
            char name[32] {};
            ::snprintf(name, sizeof(name), "shadowTexture%u", static_cast<unsigned int>(index));
            mShadowSamplers[index] = rsxFragmentProgramGetAttrib(mFragmentProgram, name);
        }

        mModelViewProjection = rsxVertexProgramGetConst(mVertexProgram, "modelViewProjection");
        mModelView = rsxVertexProgramGetConst(mVertexProgram, "modelView");
        mTextureMatrix = rsxVertexProgramGetConst(mVertexProgram, "textureMatrix");
        for (std::size_t index = 0; index < mShadowMatrices.size(); ++index)
        {
            char name[32] {};
            ::snprintf(name, sizeof(name), "shadowMatrix%u", static_cast<unsigned int>(index));
            mShadowMatrices[index] = rsxVertexProgramGetConst(mVertexProgram, name);
        }
        const auto loadArray = [this](std::array<rsxProgramConst*, 8>& constants, const char* base)
        {
            for (std::size_t index = 0; index < constants.size(); ++index)
            {
                char name[40] {};
                ::snprintf(name, sizeof(name), "%s[%u]", base, static_cast<unsigned int>(index));
                constants[index] = rsxVertexProgramGetConst(mVertexProgram, name);
            }
        };
        loadArray(mLightPosition, "lightPosition");
        loadArray(mLightAmbient, "lightAmbient");
        loadArray(mLightDiffuse, "lightDiffuse");
        loadArray(mLightSpecular, "lightSpecular");
        loadArray(mLightAttenuation, "lightAttenuation");
        mPointLightCount = rsxVertexProgramGetConst(mVertexProgram, "pointLightCount");
        mMaterialAmbient = rsxVertexProgramGetConst(mVertexProgram, "materialAmbient");
        mMaterialDiffuse = rsxVertexProgramGetConst(mVertexProgram, "materialDiffuse");
        mMaterialEmission = rsxVertexProgramGetConst(mVertexProgram, "materialEmission");
        mMaterialSpecular = rsxVertexProgramGetConst(mVertexProgram, "materialSpecular");
        mMaterialShininess = rsxVertexProgramGetConst(mVertexProgram, "materialShininess");
        mGlobalAmbient = rsxVertexProgramGetConst(mVertexProgram, "globalAmbient");
        mEmissiveMultiplier = rsxVertexProgramGetConst(mVertexProgram, "emissiveMult");
        mSpecularStrength = rsxVertexProgramGetConst(mVertexProgram, "specularStrength");
        mFogColor = rsxFragmentProgramGetConst(mFragmentProgram, "fogColor");
        mFogStart = rsxFragmentProgramGetConst(mFragmentProgram, "fogStart");
        mFogScale = rsxFragmentProgramGetConst(mFragmentProgram, "fogScale");
        mMaximumShadowDistance = rsxFragmentProgramGetConst(
            mFragmentProgram, "maximumShadowMapDistance");
        mShadowFadeStart = rsxFragmentProgramGetConst(mFragmentProgram, "shadowFadeStart");
        mShadowDepthBias = rsxFragmentProgramGetConst(mFragmentProgram, "shadowDepthBias");
        mShadowCompareSign = rsxFragmentProgramGetConst(mFragmentProgram, "shadowCompareSign");
        mShadowContribution = rsxFragmentProgramGetConst(mFragmentProgram, "shadowContribution");
        mAlphaRef = rsxFragmentProgramGetConst(mFragmentProgram, "alphaRef");
        mAlphaTestEnabled = rsxFragmentProgramGetConst(mFragmentProgram, "alphaTestEnabled");
        mAmbientFloor = rsxFragmentProgramGetConst(mFragmentProgram, "ambientFloor");

        mTerrainPositionAttribute
            = rsxVertexProgramGetAttrib(mTerrainVertexProgram, "position");
        mTerrainNormalAttribute
            = rsxVertexProgramGetAttrib(mTerrainVertexProgram, "normal");
        mTerrainTexcoordAttribute
            = rsxVertexProgramGetAttrib(mTerrainVertexProgram, "texcoord");
        mTerrainColorAttribute
            = rsxVertexProgramGetAttrib(mTerrainVertexProgram, "vertexColor");
        mTerrainDiffuseSampler
            = rsxFragmentProgramGetAttrib(mTerrainFragmentProgram, "diffuseMap");
        mDiagnosticTerrainFixedUvDiffuseSampler
            = rsxFragmentProgramGetAttrib(
                mDiagnosticTerrainFixedUvFragmentProgram, "diffuseMap");
        mDiagnosticTerrainInterpolatedUvDiffuseSampler
            = rsxFragmentProgramGetAttrib(
                mDiagnosticTerrainInterpolatedUvFragmentProgram, "diffuseMap");
        mTerrainModelViewProjection = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "modelViewProjection");
        mTerrainModelView
            = rsxVertexProgramGetConst(mTerrainVertexProgram, "modelView");
        mTerrainTextureMatrix
            = rsxVertexProgramGetConst(mTerrainVertexProgram, "textureMatrix");
        const auto loadTerrainArray = [this](
                                          std::array<rsxProgramConst*, 8>& constants,
                                          const char* base)
        {
            for (std::size_t index = 0; index < constants.size(); ++index)
            {
                char name[40] {};
                ::snprintf(name, sizeof(name), "%s[%u]", base,
                    static_cast<unsigned int>(index));
                constants[index]
                    = rsxVertexProgramGetConst(mTerrainVertexProgram, name);
            }
        };
        loadTerrainArray(mTerrainLightPosition, "lightPosition");
        loadTerrainArray(mTerrainLightAmbient, "lightAmbient");
        loadTerrainArray(mTerrainLightDiffuse, "lightDiffuse");
        loadTerrainArray(mTerrainLightSpecular, "lightSpecular");
        loadTerrainArray(mTerrainLightAttenuation, "lightAttenuation");
        mTerrainPointLightCount = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "pointLightCount");
        mTerrainMaterialEmission = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "materialEmission");
        mTerrainMaterialSpecular = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "materialSpecular");
        mTerrainMaterialShininess = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "materialShininess");
        mTerrainGlobalAmbient = rsxVertexProgramGetConst(
            mTerrainVertexProgram, "globalAmbient");
        mTerrainFogColor = rsxFragmentProgramGetConst(
            mTerrainFragmentProgram, "fogColor");
        mTerrainFogStart = rsxFragmentProgramGetConst(
            mTerrainFragmentProgram, "fogStart");
        mTerrainFogScale = rsxFragmentProgramGetConst(
            mTerrainFragmentProgram, "fogScale");

        mTerrainBlendPositionAttribute = rsxVertexProgramGetAttrib(
            mTerrainBlendVertexProgram, "position");
        mTerrainBlendNormalAttribute = rsxVertexProgramGetAttrib(
            mTerrainBlendVertexProgram, "normal");
        mTerrainBlendTexcoordAttribute = rsxVertexProgramGetAttrib(
            mTerrainBlendVertexProgram, "texcoord");
        mTerrainBlendColorAttribute = rsxVertexProgramGetAttrib(
            mTerrainBlendVertexProgram, "vertexColor");
        mTerrainBlendDiffuseSampler = rsxFragmentProgramGetAttrib(
            mTerrainBlendFragmentProgram, "diffuseMap");
        mTerrainBlendMapSampler = rsxFragmentProgramGetAttrib(
            mTerrainBlendFragmentProgram, "blendMap");
        mTerrainBlendModelViewProjection = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "modelViewProjection");
        mTerrainBlendModelView = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "modelView");
        mTerrainBlendTextureMatrix = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "textureMatrix");
        mTerrainBlendMapTextureMatrix = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "blendTextureMatrix");
        const auto loadTerrainBlendArray = [this](
                                                   std::array<rsxProgramConst*, 8>& constants,
                                                   const char* base)
        {
            for (std::size_t index = 0; index < constants.size(); ++index)
            {
                char name[40] {};
                ::snprintf(name, sizeof(name), "%s[%u]", base,
                    static_cast<unsigned int>(index));
                constants[index] = rsxVertexProgramGetConst(
                    mTerrainBlendVertexProgram, name);
            }
        };
        loadTerrainBlendArray(mTerrainBlendLightPosition, "lightPosition");
        loadTerrainBlendArray(mTerrainBlendLightAmbient, "lightAmbient");
        loadTerrainBlendArray(mTerrainBlendLightDiffuse, "lightDiffuse");
        loadTerrainBlendArray(mTerrainBlendLightSpecular, "lightSpecular");
        loadTerrainBlendArray(mTerrainBlendLightAttenuation, "lightAttenuation");
        mTerrainBlendPointLightCount = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "pointLightCount");
        mTerrainBlendMaterialEmission = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "materialEmission");
        mTerrainBlendMaterialSpecular = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "materialSpecular");
        mTerrainBlendMaterialShininess = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "materialShininess");
        mTerrainBlendGlobalAmbient = rsxVertexProgramGetConst(
            mTerrainBlendVertexProgram, "globalAmbient");
        mTerrainBlendFogColor = rsxFragmentProgramGetConst(
            mTerrainBlendFragmentProgram, "fogColor");
        mTerrainBlendFogStart = rsxFragmentProgramGetConst(
            mTerrainBlendFragmentProgram, "fogStart");
        mTerrainBlendFogScale = rsxFragmentProgramGetConst(
            mTerrainBlendFragmentProgram, "fogScale");

        mSkyPositionAttribute
            = rsxVertexProgramGetAttrib(mSkyVertexProgram, "position");
        mSkyTexcoordAttribute
            = rsxVertexProgramGetAttrib(mSkyVertexProgram, "texcoord");
        mSkyColorAttribute
            = rsxVertexProgramGetAttrib(mSkyVertexProgram, "vertexColor");
        mSkyDiffuseSampler
            = rsxFragmentProgramGetAttrib(mSkyFragmentProgram, "diffuseMap");
        mSkyModelViewProjection = rsxVertexProgramGetConst(
            mSkyVertexProgram, "modelViewProjection");
        mSkyTextureMatrix
            = rsxVertexProgramGetConst(mSkyVertexProgram, "textureMatrix");
        mSkyMaterialEmission
            = rsxVertexProgramGetConst(mSkyVertexProgram, "materialEmission");
        mSkyFogColor
            = rsxVertexProgramGetConst(mSkyVertexProgram, "fogColor");
        mSkyParameters
            = rsxVertexProgramGetConst(mSkyVertexProgram, "skyParameters");
        mDiagnosticCloudFragmentInputsDiffuseSampler
            = rsxFragmentProgramGetAttrib(
                mDiagnosticCloudFragmentInputsProgram, "diffuseMap");
        mDiagnosticCloudFragmentInputsSelector
            = rsxFragmentProgramGetConst(
                mDiagnosticCloudFragmentInputsProgram, "diagnosticSelector");
        mDiagnosticCloudFinalOutputDiffuseSampler
            = rsxFragmentProgramGetAttrib(
                mDiagnosticCloudFinalOutputProgram, "diffuseMap");

        mShadowPositionAttribute = rsxVertexProgramGetAttrib(mShadowVertexProgram, "position");
        mShadowTexcoordAttribute = rsxVertexProgramGetAttrib(mShadowVertexProgram, "texcoord");
        mShadowColorAttribute = rsxVertexProgramGetAttrib(mShadowVertexProgram, "vertexColor");
        mShadowDiffuseSampler = rsxFragmentProgramGetAttrib(mShadowFragmentProgram, "diffuseMap");
        mShadowModelViewProjection = rsxVertexProgramGetConst(
            mShadowVertexProgram, "modelViewProjection");
        mShadowTextureMatrix = rsxVertexProgramGetConst(mShadowVertexProgram, "textureMatrix");
        mShadowMaterialAlpha = rsxVertexProgramGetConst(mShadowVertexProgram, "materialAlpha");

        mUiPositionAttribute = rsxVertexProgramGetAttrib(mUiVertexProgram, "position");
        mUiTexcoordAttribute = rsxVertexProgramGetAttrib(mUiVertexProgram, "texcoord");
        mUiColorAttribute = rsxVertexProgramGetAttrib(mUiVertexProgram, "color");
        mUiDiffuseSampler = rsxFragmentProgramGetAttrib(mUiFragmentProgram, "diffuseMap");
        mUiStereoMrtDiffuseSampler = rsxFragmentProgramGetAttrib(
            mUiStereoMrtFragmentProgram, "diffuseMap");
        mUiTextureMatrix = rsxVertexProgramGetConst(mUiVertexProgram, "textureMatrix");

        mDiagnosticWorldPositionConstantColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPositionConstantColorVertexProgram, "position");
        mDiagnosticWorldPositionConstantColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPositionConstantColorVertexProgram, "texcoord");
        mDiagnosticWorldPositionConstantColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPositionConstantColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldPositionConstantColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPositionConstantColorVertexProgram,
                "textureMatrix");

        mDiagnosticWorldPositionVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPositionVertexColorVertexProgram, "position");
        mDiagnosticWorldPositionVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPositionVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldPositionVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPositionVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldPositionVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPositionVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldPositionVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPositionVertexColorVertexProgram,
                "textureMatrix");

        mDiagnosticWorldSignatureVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSignatureVertexColorVertexProgram, "position");
        mDiagnosticWorldSignatureVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSignatureVertexColorVertexProgram, "normal");
        mDiagnosticWorldSignatureVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSignatureVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldSignatureVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSignatureVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldSignatureVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldSignatureVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                "modelView");
        mDiagnosticWorldSignatureVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                "textureMatrix");
        for (std::size_t index = 0;
             index < mDiagnosticWorldSignatureVertexColorShadowMatrices.size();
             ++index)
        {
            char name[32] {};
            ::snprintf(name, sizeof(name), "shadowMatrix%u",
                static_cast<unsigned int>(index));
            mDiagnosticWorldSignatureVertexColorShadowMatrices[index]
                = rsxVertexProgramGetConst(
                    mDiagnosticWorldSignatureVertexColorVertexProgram, name);
        }

        mDiagnosticWorldInputVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldInputVertexColorVertexProgram, "position");
        mDiagnosticWorldInputVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldInputVertexColorVertexProgram, "normal");
        mDiagnosticWorldInputVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldInputVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldInputVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldInputVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldInputVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldInputVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldInputVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldInputVertexColorVertexProgram,
                "textureMatrix");

        mDiagnosticWorldViewPositionVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "position");
        mDiagnosticWorldViewPositionVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "normal");
        mDiagnosticWorldViewPositionVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "texcoord");
        mDiagnosticWorldViewPositionVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "vertexColor");
        mDiagnosticWorldViewPositionVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldViewPositionVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "modelView");
        mDiagnosticWorldViewPositionVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                "textureMatrix");

        mDiagnosticWorldShadow0VertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow0VertexColorVertexProgram, "position");
        mDiagnosticWorldShadow0VertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow0VertexColorVertexProgram, "normal");
        mDiagnosticWorldShadow0VertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow0VertexColorVertexProgram, "texcoord");
        mDiagnosticWorldShadow0VertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow0VertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldShadow0VertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldShadow0VertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow0VertexColorVertexProgram, "modelView");
        mDiagnosticWorldShadow0VertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldShadow0VertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                "shadowMatrix0");

        mDiagnosticWorldShadow1VertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow1VertexColorVertexProgram, "position");
        mDiagnosticWorldShadow1VertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow1VertexColorVertexProgram, "normal");
        mDiagnosticWorldShadow1VertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow1VertexColorVertexProgram, "texcoord");
        mDiagnosticWorldShadow1VertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow1VertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldShadow1VertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldShadow1VertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow1VertexColorVertexProgram, "modelView");
        mDiagnosticWorldShadow1VertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldShadow1VertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldShadow1VertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                "shadowMatrix1");

        mDiagnosticWorldShadow2VertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow2VertexColorVertexProgram, "position");
        mDiagnosticWorldShadow2VertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow2VertexColorVertexProgram, "normal");
        mDiagnosticWorldShadow2VertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow2VertexColorVertexProgram, "texcoord");
        mDiagnosticWorldShadow2VertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldShadow2VertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldShadow2VertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldShadow2VertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram, "modelView");
        mDiagnosticWorldShadow2VertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldShadow2VertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldShadow2VertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldShadow2VertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                "shadowMatrix2");

        mDiagnosticWorldSecondaryVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSecondaryVertexColorVertexProgram, "position");
        mDiagnosticWorldSecondaryVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSecondaryVertexColorVertexProgram, "normal");
        mDiagnosticWorldSecondaryVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSecondaryVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldSecondaryVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldSecondaryVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldSecondaryVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldSecondaryVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram, "modelView");
        mDiagnosticWorldSecondaryVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldSecondaryVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldSecondaryVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldSecondaryVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                "shadowMatrix2");

        mDiagnosticWorldViewShadowsVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram, "position");
        mDiagnosticWorldViewShadowsVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram, "normal");
        mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldViewShadowsVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldViewShadowsVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldViewShadowsVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram, "modelView");
        mDiagnosticWorldViewShadowsVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                "shadowMatrix2");

        mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram, "position");
        mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram, "normal");
        mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldGlobalAmbientVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldGlobalAmbientVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldGlobalAmbientVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram, "modelView");
        mDiagnosticWorldGlobalAmbientVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "shadowMatrix2");
        mDiagnosticWorldGlobalAmbientVertexColorGlobalAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                "globalAmbient");

        mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram, "position");
        mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram, "normal");
        mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldMaterialAmbientVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldMaterialAmbientVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldMaterialAmbientVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram, "modelView");
        mDiagnosticWorldMaterialAmbientVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "shadowMatrix2");
        mDiagnosticWorldMaterialAmbientVertexColorGlobalAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "globalAmbient");
        mDiagnosticWorldMaterialAmbientVertexColorMaterialAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                "materialAmbient");

        mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram, "position");
        mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram, "normal");
        mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram, "texcoord");
        mDiagnosticWorldAmbientEmissionVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram, "vertexColor");
        mDiagnosticWorldAmbientEmissionVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldAmbientEmissionVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram, "modelView");
        mDiagnosticWorldAmbientEmissionVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "shadowMatrix2");
        mDiagnosticWorldAmbientEmissionVertexColorGlobalAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "globalAmbient");
        mDiagnosticWorldAmbientEmissionVertexColorMaterialAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "materialAmbient");
        mDiagnosticWorldAmbientEmissionVertexColorMaterialEmission
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "materialEmission");
        mDiagnosticWorldAmbientEmissionVertexColorEmissiveMultiplier
            = rsxVertexProgramGetConst(
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                "emissiveMult");

        mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "position");
        mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "normal");
        mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "texcoord");
        mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "vertexColor");
        mDiagnosticWorldDirectionalDiffuseVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldDirectionalDiffuseVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "modelView");
        mDiagnosticWorldDirectionalDiffuseVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "shadowMatrix2");
        mDiagnosticWorldDirectionalDiffuseVertexColorLightPosition0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "lightPosition[0]");
        mDiagnosticWorldDirectionalDiffuseVertexColorLightDiffuse0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "lightDiffuse[0]");
        mDiagnosticWorldDirectionalDiffuseVertexColorGlobalAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "globalAmbient");
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "materialAmbient");
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialDiffuse
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "materialDiffuse");
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialEmission
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "materialEmission");
        mDiagnosticWorldDirectionalDiffuseVertexColorEmissiveMultiplier
            = rsxVertexProgramGetConst(
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                "emissiveMult");

        mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "position");
        mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "normal");
        mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "texcoord");
        mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute
            = rsxVertexProgramGetAttrib(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "vertexColor");
        mDiagnosticWorldPointLightPrimaryVertexColorModelViewProjection
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "modelViewProjection");
        mDiagnosticWorldPointLightPrimaryVertexColorModelView
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "modelView");
        mDiagnosticWorldPointLightPrimaryVertexColorTextureMatrix
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "textureMatrix");
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix0
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "shadowMatrix0");
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix1
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "shadowMatrix1");
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix2
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "shadowMatrix2");
        for (std::size_t index = 0;
             index < mDiagnosticWorldPointLightPrimaryVertexColorLightPosition.size();
             ++index)
        {
            char name[48] {};
            ::snprintf(name, sizeof(name), "lightPosition[%u]",
                static_cast<unsigned int>(index));
            mDiagnosticWorldPointLightPrimaryVertexColorLightPosition[index]
                = rsxVertexProgramGetConst(
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    name);
            ::snprintf(name, sizeof(name), "lightAmbient[%u]",
                static_cast<unsigned int>(index));
            mDiagnosticWorldPointLightPrimaryVertexColorLightAmbient[index]
                = rsxVertexProgramGetConst(
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    name);
            ::snprintf(name, sizeof(name), "lightDiffuse[%u]",
                static_cast<unsigned int>(index));
            mDiagnosticWorldPointLightPrimaryVertexColorLightDiffuse[index]
                = rsxVertexProgramGetConst(
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    name);
            ::snprintf(name, sizeof(name), "lightAttenuation[%u]",
                static_cast<unsigned int>(index));
            mDiagnosticWorldPointLightPrimaryVertexColorLightAttenuation[index]
                = rsxVertexProgramGetConst(
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    name);
        }
        mDiagnosticWorldPointLightPrimaryVertexColorPointLightCount
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "pointLightCount");
        mDiagnosticWorldPointLightPrimaryVertexColorGlobalAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "globalAmbient");
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialAmbient
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "materialAmbient");
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialDiffuse
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "materialDiffuse");
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialEmission
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "materialEmission");
        mDiagnosticWorldPointLightPrimaryVertexColorEmissiveMultiplier
            = rsxVertexProgramGetConst(
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                "emissiveMult");

        const bool reflectionComplete = mPositionAttribute != nullptr
            && mNormalAttribute != nullptr && mTexcoordAttribute != nullptr
            && mColorAttribute != nullptr && mDiffuseSampler != nullptr
            && std::all_of(mShadowSamplers.begin(), mShadowSamplers.end(),
                [](const auto* value) { return value != nullptr; })
            && mModelViewProjection != nullptr && mModelView != nullptr
            && mTextureMatrix != nullptr && allPresent(mShadowMatrices)
            && allPresent(mLightPosition)
            && allPresentAfterFirst(mLightAmbient)
            && allPresent(mLightDiffuse) && mLightSpecular[0] != nullptr
            && allPresentAfterFirst(mLightAttenuation)
            && mPointLightCount != nullptr
            && mMaterialAmbient != nullptr && mMaterialDiffuse != nullptr
            && mMaterialEmission != nullptr && mMaterialSpecular != nullptr
            && mMaterialShininess != nullptr && mGlobalAmbient != nullptr
            && mEmissiveMultiplier != nullptr && mSpecularStrength != nullptr
            && mFogColor != nullptr && mFogStart != nullptr && mFogScale != nullptr
            && mMaximumShadowDistance != nullptr && mShadowFadeStart != nullptr
            && mShadowDepthBias != nullptr && mShadowCompareSign != nullptr
            && mShadowContribution != nullptr && mAlphaRef != nullptr
            && mAlphaTestEnabled != nullptr && mAmbientFloor != nullptr
            && mDiagnosticConstantColor != nullptr
            && mTerrainPositionAttribute != nullptr
            && mTerrainNormalAttribute != nullptr
            && mTerrainTexcoordAttribute != nullptr
            && mTerrainColorAttribute != nullptr
            && mTerrainDiffuseSampler != nullptr
            && mDiagnosticTerrainFixedUvDiffuseSampler != nullptr
            && mDiagnosticTerrainInterpolatedUvDiffuseSampler != nullptr
            && mTerrainModelViewProjection != nullptr
            && mTerrainModelView != nullptr
            && mTerrainTextureMatrix != nullptr
            && allPresent(mTerrainLightPosition)
            && allPresentAfterFirst(mTerrainLightAmbient)
            && allPresent(mTerrainLightDiffuse)
            && mTerrainLightSpecular[0] != nullptr
            && allPresentAfterFirst(mTerrainLightAttenuation)
            && mTerrainPointLightCount != nullptr
            && mTerrainMaterialEmission != nullptr
            && mTerrainMaterialSpecular != nullptr
            && mTerrainMaterialShininess != nullptr
            && mTerrainGlobalAmbient != nullptr
            && mTerrainFogColor != nullptr
            && mTerrainFogStart != nullptr
            && mTerrainFogScale != nullptr
            && mTerrainBlendPositionAttribute != nullptr
            && mTerrainBlendNormalAttribute != nullptr
            && mTerrainBlendTexcoordAttribute != nullptr
            && mTerrainBlendColorAttribute != nullptr
            && mTerrainBlendDiffuseSampler != nullptr
            && mTerrainBlendMapSampler != nullptr
            && mTerrainBlendModelViewProjection != nullptr
            && mTerrainBlendModelView != nullptr
            && mTerrainBlendTextureMatrix != nullptr
            && mTerrainBlendMapTextureMatrix != nullptr
            && allPresent(mTerrainBlendLightPosition)
            && allPresentAfterFirst(mTerrainBlendLightAmbient)
            && allPresent(mTerrainBlendLightDiffuse)
            && mTerrainBlendLightSpecular[0] != nullptr
            && allPresentAfterFirst(mTerrainBlendLightAttenuation)
            && mTerrainBlendPointLightCount != nullptr
            && mTerrainBlendMaterialEmission != nullptr
            && mTerrainBlendMaterialSpecular != nullptr
            && mTerrainBlendMaterialShininess != nullptr
            && mTerrainBlendGlobalAmbient != nullptr
            && mTerrainBlendFogColor != nullptr
            && mTerrainBlendFogStart != nullptr
            && mTerrainBlendFogScale != nullptr
            && mShadowPositionAttribute != nullptr && mShadowTexcoordAttribute != nullptr
            && mShadowColorAttribute != nullptr && mShadowDiffuseSampler != nullptr
            && mShadowModelViewProjection != nullptr && mShadowTextureMatrix != nullptr
            && mShadowMaterialAlpha != nullptr
            && mUiPositionAttribute != nullptr && mUiTexcoordAttribute != nullptr
            && mUiColorAttribute != nullptr && mUiDiffuseSampler != nullptr
            && mUiTextureMatrix != nullptr
            && mDiagnosticWorldPositionConstantColorPositionAttribute != nullptr
            && mDiagnosticWorldPositionConstantColorTexcoordAttribute != nullptr
            && mDiagnosticWorldPositionConstantColorModelViewProjection != nullptr
            && mDiagnosticWorldPositionConstantColorTextureMatrix != nullptr
            && mDiagnosticWorldPositionVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldPositionVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldPositionVertexColorColorAttribute != nullptr
            && mDiagnosticWorldPositionVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldPositionVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldSignatureVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldSignatureVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldSignatureVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldSignatureVertexColorColorAttribute != nullptr
            && mDiagnosticWorldSignatureVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldSignatureVertexColorModelView != nullptr
            && mDiagnosticWorldSignatureVertexColorTextureMatrix != nullptr
            && allPresent(mDiagnosticWorldSignatureVertexColorShadowMatrices)
            && mDiagnosticWorldSignatureVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldSignatureVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldSignatureVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldSignatureVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldInputVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldInputVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldInputVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldInputVertexColorColorAttribute != nullptr
            && mDiagnosticWorldInputVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldInputVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldInputVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldInputVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldInputVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldInputVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldViewPositionVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldViewPositionVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldViewPositionVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldViewPositionVertexColorColorAttribute != nullptr
            && mDiagnosticWorldViewPositionVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldViewPositionVertexColorModelView != nullptr
            && mDiagnosticWorldViewPositionVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldViewPositionVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldViewPositionVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldViewPositionVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldViewPositionVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldShadow0VertexColorPositionAttribute != nullptr
            && mDiagnosticWorldShadow0VertexColorNormalAttribute != nullptr
            && mDiagnosticWorldShadow0VertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldShadow0VertexColorColorAttribute != nullptr
            && mDiagnosticWorldShadow0VertexColorModelViewProjection != nullptr
            && mDiagnosticWorldShadow0VertexColorModelView != nullptr
            && mDiagnosticWorldShadow0VertexColorTextureMatrix != nullptr
            && mDiagnosticWorldShadow0VertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldShadow0VertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldShadow0VertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldShadow0VertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldShadow0VertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldShadow1VertexColorPositionAttribute != nullptr
            && mDiagnosticWorldShadow1VertexColorNormalAttribute != nullptr
            && mDiagnosticWorldShadow1VertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldShadow1VertexColorColorAttribute != nullptr
            && mDiagnosticWorldShadow1VertexColorModelViewProjection != nullptr
            && mDiagnosticWorldShadow1VertexColorModelView != nullptr
            && mDiagnosticWorldShadow1VertexColorTextureMatrix != nullptr
            && mDiagnosticWorldShadow1VertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldShadow1VertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldShadow1VertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldShadow1VertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldShadow1VertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldShadow1VertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldShadow2VertexColorPositionAttribute != nullptr
            && mDiagnosticWorldShadow2VertexColorNormalAttribute != nullptr
            && mDiagnosticWorldShadow2VertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldShadow2VertexColorColorAttribute != nullptr
            && mDiagnosticWorldShadow2VertexColorModelViewProjection != nullptr
            && mDiagnosticWorldShadow2VertexColorModelView != nullptr
            && mDiagnosticWorldShadow2VertexColorTextureMatrix != nullptr
            && mDiagnosticWorldShadow2VertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldShadow2VertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldShadow2VertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldShadow2VertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldShadow2VertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldShadow2VertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldShadow2VertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldSecondaryVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldSecondaryVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldSecondaryVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldSecondaryVertexColorColorAttribute != nullptr
            && mDiagnosticWorldSecondaryVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldSecondaryVertexColorModelView != nullptr
            && mDiagnosticWorldSecondaryVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldSecondaryVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldSecondaryVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldSecondaryVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldSecondaryVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldSecondaryVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldSecondaryVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldSecondaryVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldViewShadowsVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldViewShadowsVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldViewShadowsVertexColorColorAttribute != nullptr
            && mDiagnosticWorldViewShadowsVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldViewShadowsVertexColorModelView != nullptr
            && mDiagnosticWorldViewShadowsVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldViewShadowsVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldViewShadowsVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldViewShadowsVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldViewShadowsVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldViewShadowsVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldViewShadowsVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorColorAttribute != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorModelView != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorGlobalAmbient != nullptr
            && mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldGlobalAmbientVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorColorAttribute != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorModelView != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorGlobalAmbient != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorMaterialAmbient != nullptr
            && mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldMaterialAmbientVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorColorAttribute != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorModelView != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorGlobalAmbient != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorMaterialAmbient != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorMaterialEmission != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorEmissiveMultiplier != nullptr
            && mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldAmbientEmissionVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorModelView != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix2 != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorLightPosition0 != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorLightDiffuse0 != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorGlobalAmbient != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorMaterialAmbient != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorMaterialDiffuse != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorMaterialEmission != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorEmissiveMultiplier != nullptr
            && mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute->index
                == mColorAttribute->index
            && mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorModelViewProjection != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorModelView != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorTextureMatrix != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix0 != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix1 != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix2 != nullptr
            && allPresent(mDiagnosticWorldPointLightPrimaryVertexColorLightPosition)
            && allPresentAfterFirst(
                mDiagnosticWorldPointLightPrimaryVertexColorLightAmbient)
            && allPresent(mDiagnosticWorldPointLightPrimaryVertexColorLightDiffuse)
            && allPresentAfterFirst(
                mDiagnosticWorldPointLightPrimaryVertexColorLightAttenuation)
            && mDiagnosticWorldPointLightPrimaryVertexColorPointLightCount != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorGlobalAmbient != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorMaterialAmbient != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorMaterialDiffuse != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorMaterialEmission != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorEmissiveMultiplier != nullptr
            && mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute->index
                == mPositionAttribute->index
            && mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute->index
                == mNormalAttribute->index
            && mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute->index
                == mTexcoordAttribute->index
            && mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute->index
                == mColorAttribute->index;
        if (!reflectionComplete)
        {
            const std::uint32_t shadowMask
                = (mShadowPositionAttribute != nullptr ? 1U << 0 : 0U)
                | (mShadowTexcoordAttribute != nullptr ? 1U << 1 : 0U)
                | (mShadowColorAttribute != nullptr ? 1U << 2 : 0U)
                | (mShadowDiffuseSampler != nullptr ? 1U << 3 : 0U)
                | (mShadowModelViewProjection != nullptr ? 1U << 4 : 0U)
                | (mShadowTextureMatrix != nullptr ? 1U << 5 : 0U)
                | (mShadowMaterialAlpha != nullptr ? 1U << 6 : 0U);
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=reflection shadow_mask=0x%03x\n",
                shadowMask);
            return false;
        }

        mWorldFragmentMicrocodeBytes = fragmentMicrocodeBytes;
        for (std::size_t epochIndex = 0;
             epochIndex < mWorldFragmentVariants.size(); ++epochIndex)
        {
            for (std::size_t variantIndex = 0;
                 variantIndex < mWorldFragmentVariants[epochIndex].size(); ++variantIndex)
            {
                WorldFragmentVariant& variant
                    = mWorldFragmentVariants[epochIndex][variantIndex];
                variant.microcode = static_cast<std::uint32_t*>(
                    rsxMemalign(64, fragmentMicrocodeBytes));
                if (variant.microcode == nullptr)
                {
                    std::printf(
                        "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=world_fragment_alloc "
                        "bytes=%u epoch=%u variant=%u\n",
                        static_cast<unsigned int>(fragmentMicrocodeBytes),
                        static_cast<unsigned int>(epochIndex),
                        static_cast<unsigned int>(variantIndex));
                    releaseWorldFragmentVariants();
                    return false;
                }
                std::memcpy(variant.microcode, fragmentSource, fragmentMicrocodeBytes);
                if (rsxAddressToOffset(variant.microcode, &variant.offset) != 0)
                {
                    std::printf(
                        "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=world_fragment_offset "
                        "epoch=%u variant=%u\n",
                        static_cast<unsigned int>(epochIndex),
                        static_cast<unsigned int>(variantIndex));
                    releaseWorldFragmentVariants();
                    return false;
                }
            }
        }
        void* shadowFragmentSource = nullptr;
        std::uint32_t shadowVertexMicrocodeBytes = 0;
        std::uint32_t shadowFragmentMicrocodeBytes = 0;
        rsxVertexProgramGetUCode(mShadowVertexProgram,
            &mShadowVertexMicrocode, &shadowVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mShadowFragmentProgram,
            &shadowFragmentSource, &shadowFragmentMicrocodeBytes);
        if (mShadowVertexMicrocode == nullptr || shadowFragmentSource == nullptr
            || shadowVertexMicrocodeBytes == 0 || shadowFragmentMicrocodeBytes == 0)
        {
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=shadow_ucode vertex=%u fragment=%u\n",
                static_cast<unsigned int>(shadowVertexMicrocodeBytes),
                static_cast<unsigned int>(shadowFragmentMicrocodeBytes));
            return false;
        }
        mShadowFragmentMicrocode = static_cast<std::uint32_t*>(
            rsxMemalign(64, shadowFragmentMicrocodeBytes));
        if (mShadowFragmentMicrocode == nullptr)
        {
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=shadow_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(shadowFragmentMicrocodeBytes));
            return false;
        }
        std::memcpy(mShadowFragmentMicrocode,
            shadowFragmentSource, shadowFragmentMicrocodeBytes);
        if (rsxAddressToOffset(
                mShadowFragmentMicrocode, &mShadowFragmentMicrocodeOffset) != 0)
        {
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=shadow_fragment_offset\n");
            return false;
        }
        void* uiFragmentSource = nullptr;
        std::uint32_t uiVertexMicrocodeBytes = 0;
        std::uint32_t uiFragmentMicrocodeBytes = 0;
        rsxVertexProgramGetUCode(mUiVertexProgram,
            &mUiVertexMicrocode, &uiVertexMicrocodeBytes);
        rsxFragmentProgramGetUCode(mUiFragmentProgram,
            &uiFragmentSource, &uiFragmentMicrocodeBytes);
        if (mUiVertexMicrocode == nullptr || uiFragmentSource == nullptr
            || uiVertexMicrocodeBytes == 0 || uiFragmentMicrocodeBytes == 0)
        {
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=ui_ucode vertex=%u fragment=%u\n",
                static_cast<unsigned int>(uiVertexMicrocodeBytes),
                static_cast<unsigned int>(uiFragmentMicrocodeBytes));
            return false;
        }
        mUiFragmentMicrocode = static_cast<std::uint32_t*>(
            rsxMemalign(64, uiFragmentMicrocodeBytes));
        if (mUiFragmentMicrocode == nullptr)
        {
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=ui_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(uiFragmentMicrocodeBytes));
            return false;
        }
        std::memcpy(mUiFragmentMicrocode, uiFragmentSource, uiFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mUiFragmentMicrocode, &mUiFragmentMicrocodeOffset) != 0)
        {
            rsxFree(mUiFragmentMicrocode);
            mUiFragmentMicrocode = nullptr;
            mUiFragmentMicrocodeOffset = 0;
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=ui_fragment_offset\n");
            return false;
        }
        void* diagnosticConstantMagentaFragmentSource = nullptr;
        std::uint32_t diagnosticConstantMagentaFragmentMicrocodeBytes = 0;
        rsxFragmentProgramGetUCode(mDiagnosticConstantMagentaFragmentProgram,
            &diagnosticConstantMagentaFragmentSource,
            &diagnosticConstantMagentaFragmentMicrocodeBytes);
        if (diagnosticConstantMagentaFragmentSource == nullptr
            || diagnosticConstantMagentaFragmentMicrocodeBytes == 0)
        {
            rsxFree(mUiFragmentMicrocode);
            mUiFragmentMicrocode = nullptr;
            mUiFragmentMicrocodeOffset = 0;
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_magenta_ucode fragment=%u\n",
                static_cast<unsigned int>(
                    diagnosticConstantMagentaFragmentMicrocodeBytes));
            return false;
        }
        mDiagnosticConstantMagentaFragmentMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(
                64, diagnosticConstantMagentaFragmentMicrocodeBytes));
        if (mDiagnosticConstantMagentaFragmentMicrocode == nullptr)
        {
            rsxFree(mUiFragmentMicrocode);
            mUiFragmentMicrocode = nullptr;
            mUiFragmentMicrocodeOffset = 0;
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_magenta_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(
                    diagnosticConstantMagentaFragmentMicrocodeBytes));
            return false;
        }
        std::memcpy(mDiagnosticConstantMagentaFragmentMicrocode,
            diagnosticConstantMagentaFragmentSource,
            diagnosticConstantMagentaFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mDiagnosticConstantMagentaFragmentMicrocode,
                &mDiagnosticConstantMagentaFragmentMicrocodeOffset) != 0)
        {
            rsxFree(mDiagnosticConstantMagentaFragmentMicrocode);
            mDiagnosticConstantMagentaFragmentMicrocode = nullptr;
            mDiagnosticConstantMagentaFragmentMicrocodeOffset = 0;
            rsxFree(mUiFragmentMicrocode);
            mUiFragmentMicrocode = nullptr;
            mUiFragmentMicrocodeOffset = 0;
            rsxFree(mShadowFragmentMicrocode);
            mShadowFragmentMicrocode = nullptr;
            mShadowFragmentMicrocodeOffset = 0;
            releaseWorldFragmentVariants();
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_magenta_fragment_offset\n");
            return false;
        }
        const auto initializeDiagnosticTextureFragment
            = [](rsxFragmentProgram* const program,
                  std::uint32_t*& microcode, std::uint32_t& offset,
                  const char* const stage) noexcept
        {
            void* source = nullptr;
            std::uint32_t bytes = 0;
            rsxFragmentProgramGetUCode(program, &source, &bytes);
            if (source == nullptr || bytes == 0)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=%s_ucode "
                    "fragment=%u\n",
                    stage, static_cast<unsigned int>(bytes));
                return false;
            }
            microcode = static_cast<std::uint32_t*>(rsxMemalign(64, bytes));
            if (microcode == nullptr)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=%s_alloc "
                    "bytes=%u\n",
                    stage, static_cast<unsigned int>(bytes));
                return false;
            }
            std::memcpy(microcode, source, bytes);
            if (rsxAddressToOffset(microcode, &offset) == 0)
                return true;
            rsxFree(microcode);
            microcode = nullptr;
            offset = 0;
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=%s_offset\n",
                stage);
            return false;
        };
        if (!initializeDiagnosticTextureFragment(
                mDiagnosticTerrainFixedUvFragmentProgram,
                mDiagnosticTerrainFixedUvFragmentMicrocode,
                mDiagnosticTerrainFixedUvFragmentMicrocodeOffset,
                "diagnostic_terrain_fixed_uv_fragment")
            || !initializeDiagnosticTextureFragment(
                mDiagnosticTerrainInterpolatedUvFragmentProgram,
                mDiagnosticTerrainInterpolatedUvFragmentMicrocode,
                mDiagnosticTerrainInterpolatedUvFragmentMicrocodeOffset,
                "diagnostic_terrain_interpolated_uv_fragment"))
        {
            shutdown();
            return false;
        }
        void* diagnosticConstantGreenFragmentSource = nullptr;
        std::uint32_t diagnosticConstantGreenFragmentMicrocodeBytes = 0;
        rsxFragmentProgramGetUCode(mDiagnosticConstantGreenFragmentProgram,
            &diagnosticConstantGreenFragmentSource,
            &diagnosticConstantGreenFragmentMicrocodeBytes);
        if (diagnosticConstantGreenFragmentSource == nullptr
            || diagnosticConstantGreenFragmentMicrocodeBytes == 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_green_ucode fragment=%u\n",
                static_cast<unsigned int>(
                    diagnosticConstantGreenFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        mDiagnosticConstantGreenFragmentMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(
                64, diagnosticConstantGreenFragmentMicrocodeBytes));
        if (mDiagnosticConstantGreenFragmentMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_green_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(
                    diagnosticConstantGreenFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mDiagnosticConstantGreenFragmentMicrocode,
            diagnosticConstantGreenFragmentSource,
            diagnosticConstantGreenFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mDiagnosticConstantGreenFragmentMicrocode,
                &mDiagnosticConstantGreenFragmentMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_green_fragment_offset\n");
            shutdown();
            return false;
        }
        void* diagnosticConstantColorFragmentSource = nullptr;
        std::uint32_t diagnosticConstantColorFragmentMicrocodeBytes = 0;
        rsxFragmentProgramGetUCode(mDiagnosticConstantColorFragmentProgram,
            &diagnosticConstantColorFragmentSource,
            &diagnosticConstantColorFragmentMicrocodeBytes);
        if (diagnosticConstantColorFragmentSource == nullptr
            || diagnosticConstantColorFragmentMicrocodeBytes == 0
            || mDiagnosticConstantColor == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_constant_color_ucode fragment=%u constant=%u\n",
                static_cast<unsigned int>(
                    diagnosticConstantColorFragmentMicrocodeBytes),
                mDiagnosticConstantColor != nullptr ? 1U : 0U);
            shutdown();
            return false;
        }
        static_assert(Wp986IdentityPalette.size()
            == Wp986IdentityPaletteSize);
        for (std::size_t paletteIndex = 0;
             paletteIndex < mDiagnosticIdentityFragmentVariants.size();
             ++paletteIndex)
        {
            DiagnosticIdentityFragmentVariant& variant
                = mDiagnosticIdentityFragmentVariants[paletteIndex];
            variant.microcode = static_cast<std::uint32_t*>(rsxMemalign(
                64, diagnosticConstantColorFragmentMicrocodeBytes));
            if (variant.microcode == nullptr)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=diagnostic_constant_color_alloc bytes=%u palette=%u\n",
                    static_cast<unsigned int>(
                        diagnosticConstantColorFragmentMicrocodeBytes),
                    static_cast<unsigned int>(paletteIndex));
                shutdown();
                return false;
            }
            std::memcpy(variant.microcode,
                diagnosticConstantColorFragmentSource,
                diagnosticConstantColorFragmentMicrocodeBytes);
            if (!patchFragmentConstant(mDiagnosticConstantColorFragmentProgram,
                    mDiagnosticConstantColor,
                    Wp986IdentityPalette[paletteIndex].data(),
                    variant.microcode,
                    diagnosticConstantColorFragmentMicrocodeBytes)
                || !fragmentConstantMatches(
                    mDiagnosticConstantColorFragmentProgram,
                    mDiagnosticConstantColor,
                    Wp986IdentityPalette[paletteIndex].data(),
                    variant.microcode,
                    diagnosticConstantColorFragmentMicrocodeBytes)
                || rsxAddressToOffset(variant.microcode, &variant.offset) != 0)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=diagnostic_constant_color_patch palette=%u\n",
                    static_cast<unsigned int>(paletteIndex));
                shutdown();
                return false;
            }
        }
        mTerrainFragmentMicrocodeBytes = terrainFragmentMicrocodeBytes;
        for (std::size_t epochIndex = 0;
             epochIndex < mTerrainFragmentEpochs.size(); ++epochIndex)
        {
            TerrainFragmentEpoch& epoch = mTerrainFragmentEpochs[epochIndex];
            epoch.microcode = static_cast<std::uint32_t*>(
                rsxMemalign(64, terrainFragmentMicrocodeBytes));
            if (epoch.microcode == nullptr)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=terrain_fragment_alloc bytes=%u epoch=%u\n",
                    static_cast<unsigned int>(terrainFragmentMicrocodeBytes),
                    static_cast<unsigned int>(epochIndex));
                shutdown();
                return false;
            }
            std::memcpy(epoch.microcode,
                terrainFragmentSource, terrainFragmentMicrocodeBytes);
            if (rsxAddressToOffset(epoch.microcode, &epoch.offset) != 0)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=terrain_fragment_offset epoch=%u\n",
                    static_cast<unsigned int>(epochIndex));
                shutdown();
                return false;
            }
        }
        mTerrainBlendFragmentMicrocodeBytes
            = terrainBlendFragmentMicrocodeBytes;
        for (std::size_t epochIndex = 0;
             epochIndex < mTerrainBlendFragmentEpochs.size(); ++epochIndex)
        {
            TerrainFragmentEpoch& epoch
                = mTerrainBlendFragmentEpochs[epochIndex];
            epoch.microcode = static_cast<std::uint32_t*>(
                rsxMemalign(64, terrainBlendFragmentMicrocodeBytes));
            if (epoch.microcode == nullptr)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=terrain_blend_fragment_alloc bytes=%u epoch=%u\n",
                    static_cast<unsigned int>(
                        terrainBlendFragmentMicrocodeBytes),
                    static_cast<unsigned int>(epochIndex));
                shutdown();
                return false;
            }
            std::memcpy(epoch.microcode, terrainBlendFragmentSource,
                terrainBlendFragmentMicrocodeBytes);
            if (rsxAddressToOffset(epoch.microcode, &epoch.offset) != 0)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=terrain_blend_fragment_offset epoch=%u\n",
                    static_cast<unsigned int>(epochIndex));
                shutdown();
                return false;
            }
        }
        mSkyFragmentMicrocode = static_cast<std::uint32_t*>(
            rsxMemalign(64, skyFragmentMicrocodeBytes));
        if (mSkyFragmentMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=sky_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(skyFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mSkyFragmentMicrocode,
            skyFragmentSource, skyFragmentMicrocodeBytes);
        if (rsxAddressToOffset(
                mSkyFragmentMicrocode, &mSkyFragmentMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=sky_fragment_offset\n");
            shutdown();
            return false;
        }
        mDiagnosticWposDepthFragmentMicrocode
            = static_cast<std::uint32_t*>(
                rsxMemalign(64, diagnosticWposDepthFragmentMicrocodeBytes));
        if (mDiagnosticWposDepthFragmentMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_wpos_depth_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(
                    diagnosticWposDepthFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mDiagnosticWposDepthFragmentMicrocode,
            diagnosticWposDepthFragmentSource,
            diagnosticWposDepthFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mDiagnosticWposDepthFragmentMicrocode,
                &mDiagnosticWposDepthFragmentMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_wpos_depth_fragment_offset\n");
            shutdown();
            return false;
        }
        mDiagnosticWposDepthCenteredFragmentMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(
                64, diagnosticWposDepthCenteredFragmentMicrocodeBytes));
        if (mDiagnosticWposDepthCenteredFragmentMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_wpos_depth_centered_fragment_alloc "
                "bytes=%u\n",
                static_cast<unsigned int>(
                    diagnosticWposDepthCenteredFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mDiagnosticWposDepthCenteredFragmentMicrocode,
            diagnosticWposDepthCenteredFragmentSource,
            diagnosticWposDepthCenteredFragmentMicrocodeBytes);
        if (rsxAddressToOffset(
                mDiagnosticWposDepthCenteredFragmentMicrocode,
                &mDiagnosticWposDepthCenteredFragmentMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_wpos_depth_centered_fragment_offset\n");
            shutdown();
            return false;
        }
        mDiagnosticCloudFragmentInputsMicrocodeBytes
            = diagnosticCloudFragmentInputsMicrocodeBytes;
        for (std::size_t plane = 0;
             plane < mDiagnosticCloudFragmentInputsMicrocodes.size(); ++plane)
        {
            mDiagnosticCloudFragmentInputsMicrocodes[plane]
                = static_cast<std::uint32_t*>(rsxMemalign(
                    64, diagnosticCloudFragmentInputsMicrocodeBytes));
            if (mDiagnosticCloudFragmentInputsMicrocodes[plane] == nullptr)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=diagnostic_cloud_fragment_inputs_alloc "
                    "bytes=%u plane=%u\n",
                    static_cast<unsigned int>(
                        diagnosticCloudFragmentInputsMicrocodeBytes),
                    static_cast<unsigned int>(plane));
                shutdown();
                return false;
            }
            std::memcpy(mDiagnosticCloudFragmentInputsMicrocodes[plane],
                diagnosticCloudFragmentInputsSource,
                diagnosticCloudFragmentInputsMicrocodeBytes);
            const bool patched = patchFragmentConstant(
                mDiagnosticCloudFragmentInputsProgram,
                mDiagnosticCloudFragmentInputsSelector,
                Wp1019CloudFragmentInputSelectors[plane].data(),
                mDiagnosticCloudFragmentInputsMicrocodes[plane],
                diagnosticCloudFragmentInputsMicrocodeBytes);
            const bool verified = fragmentConstantMatches(
                mDiagnosticCloudFragmentInputsProgram,
                mDiagnosticCloudFragmentInputsSelector,
                Wp1019CloudFragmentInputSelectors[plane].data(),
                mDiagnosticCloudFragmentInputsMicrocodes[plane],
                diagnosticCloudFragmentInputsMicrocodeBytes);
            if (!patched || !verified
                || rsxAddressToOffset(
                    mDiagnosticCloudFragmentInputsMicrocodes[plane],
                    &mDiagnosticCloudFragmentInputsMicrocodeOffsets[plane])
                    != 0)
            {
                std::printf(
                    "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                    "stage=diagnostic_cloud_fragment_inputs_prepare "
                    "plane=%u patched=%u verified=%u\n",
                    static_cast<unsigned int>(plane), patched ? 1U : 0U,
                    verified ? 1U : 0U);
                shutdown();
                return false;
            }
        }
        __asm__ volatile("sync" : : : "memory");
        mDiagnosticCloudFinalOutputMicrocode
            = static_cast<std::uint32_t*>(rsxMemalign(
                64, diagnosticCloudFinalOutputMicrocodeBytes));
        if (mDiagnosticCloudFinalOutputMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_cloud_final_output_alloc bytes=%u\n",
                static_cast<unsigned int>(
                    diagnosticCloudFinalOutputMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mDiagnosticCloudFinalOutputMicrocode,
            diagnosticCloudFinalOutputSource,
            diagnosticCloudFinalOutputMicrocodeBytes);
        if (rsxAddressToOffset(mDiagnosticCloudFinalOutputMicrocode,
                &mDiagnosticCloudFinalOutputMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=diagnostic_cloud_final_output_offset\n");
            shutdown();
            return false;
        }
        void* uiStereoMrtFragmentSource = nullptr;
        std::uint32_t uiStereoMrtFragmentMicrocodeBytes = 0;
        rsxFragmentProgramGetUCode(mUiStereoMrtFragmentProgram,
            &uiStereoMrtFragmentSource, &uiStereoMrtFragmentMicrocodeBytes);
        if (uiStereoMrtFragmentSource == nullptr
            || uiStereoMrtFragmentMicrocodeBytes == 0
            || mUiStereoMrtDiffuseSampler == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=ui_stereo_mrt_ucode fragment=%u sampler=%u\n",
                static_cast<unsigned int>(
                    uiStereoMrtFragmentMicrocodeBytes),
                mUiStereoMrtDiffuseSampler != nullptr ? 1U : 0U);
            shutdown();
            return false;
        }
        mUiStereoMrtFragmentMicrocode = static_cast<std::uint32_t*>(
            rsxMemalign(64, uiStereoMrtFragmentMicrocodeBytes));
        if (mUiStereoMrtFragmentMicrocode == nullptr)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=ui_stereo_mrt_fragment_alloc bytes=%u\n",
                static_cast<unsigned int>(
                    uiStereoMrtFragmentMicrocodeBytes));
            shutdown();
            return false;
        }
        std::memcpy(mUiStereoMrtFragmentMicrocode,
            uiStereoMrtFragmentSource, uiStereoMrtFragmentMicrocodeBytes);
        if (rsxAddressToOffset(mUiStereoMrtFragmentMicrocode,
                &mUiStereoMrtFragmentMicrocodeOffset) != 0)
        {
            std::printf(
                "OPENMW_PS3_NATIVE_WORLD_INIT_FAIL "
                "stage=ui_stereo_mrt_fragment_offset\n");
            shutdown();
            return false;
        }
        if (!initializeRetirementEpochs())
        {
            shutdown();
            std::printf("OPENMW_PS3_NATIVE_WORLD_INIT_FAIL stage=retirement_epochs\n");
            return false;
        }
        mInitialized = true;
        traceWp1168UiResourceReservation();
        return true;
    }

    bool RsxNativeWorldBackend::beginWorldFrame(std::uint16_t width, std::uint16_t height,
        const Renderer::NativeWorldFrameState& state, bool shadowSamplingEnabled)
    {
        if (!mInitialized || mFrameActive || mShadowCascadeActive
            || width == 0 || height == 0
            || (mStereoRoutingEnabled
                && (width != mStereoLogicalWidth
                    || height != mStereoLogicalHeight)))
            return false;
        reclaimCompletedRetirements();
        RetirementEpoch& currentRetirement = mRetirementEpochs[mCurrentRetirementEpoch];
        if (currentRetirement.inFlight)
            forceRetirementProgress();
        if (currentRetirement.inFlight || currentRetirement.count != 0)
            return false;
        mFrameWidth = width;
        mFrameHeight = height;
        mWorldFrameWidth = width;
        mWorldFrameHeight = height;
        mShadowSamplingEnabled = shadowSamplingEnabled;
        mWorldFrameState = state;
        mActiveWorldFragmentEpoch = mCurrentRetirementEpoch;
        mWorldFragmentVariantCount = 0;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        for (WorldFragmentVariant& variant
            : mWorldFragmentVariants[mActiveWorldFragmentEpoch])
        {
            variant.key = {};
            variant.prepared = false;
        }
        mTerrainFragmentEpochs[mActiveWorldFragmentEpoch].prepared = false;
        mTerrainBlendFragmentEpochs[mActiveWorldFragmentEpoch].prepared = false;
        mLastConstantState = {};
        mSkyAtmosphereBackground = {};
        mHaveConstantState = false;
        mHaveSkyAtmosphereBackground = false;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        mDeferredStereoUiPacketCount = 0;
        mFrameActive = true;
        return true;
    }

    bool RsxNativeWorldBackend::isValid(const RsxDrawSurface& surface)
    {
        return surface.colorPitch != 0 && surface.depthPitch != 0
            && surface.colorOffset != surface.depthOffset
            && surface.width != 0 && surface.height != 0
            && surface.colorPitch >= static_cast<std::uint32_t>(surface.width) * 4U
            && surface.depthPitch >= static_cast<std::uint32_t>(surface.width) * 4U;
    }

    bool RsxNativeWorldBackend::configureStereoRouting(
        const std::array<RsxDrawSurface, 2>& eyeSurfaces,
        std::uint16_t logicalWidth, std::uint16_t logicalHeight)
    {
        if (!mInitialized || mFrameActive || mShadowCascadeActive
            || logicalWidth == 0 || logicalHeight == 0
            || (logicalWidth & 1U) != 0
            || !isValid(eyeSurfaces[0]) || !isValid(eyeSurfaces[1])
            || eyeSurfaces[0].width != eyeSurfaces[1].width
            || eyeSurfaces[0].height != eyeSurfaces[1].height
            || eyeSurfaces[0] == eyeSurfaces[1]
            || eyeSurfaces[0].colorOffset == eyeSurfaces[1].colorOffset
            || eyeSurfaces[0].depthOffset == eyeSurfaces[1].depthOffset)
            return false;
        mEyeSurfaces = eyeSurfaces;
        mStereoLogicalWidth = logicalWidth;
        mStereoLogicalHeight = logicalHeight;
        mStereoEyeWidth = eyeSurfaces[0].width;
        mStereoEyeHeight = eyeSurfaces[0].height;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        mStereoRoutingEnabled = true;
        return true;
    }

    bool RsxNativeWorldBackend::configureFramePackedRouting(
        const std::array<RsxDrawSurface, 2>& eyeSurfaces,
        std::uint16_t logicalWidth, std::uint16_t logicalHeight)
    {
        return configureStereoRouting(
            eyeSurfaces, logicalWidth, logicalHeight);
    }

    void RsxNativeWorldBackend::disableFramePackedRouting()
    {
        if (mFrameActive || mShadowCascadeActive)
            return;
        mEyeSurfaces = {};
        mStereoLogicalWidth = 0;
        mStereoLogicalHeight = 0;
        mStereoEyeWidth = 0;
        mStereoEyeHeight = 0;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        mStereoRoutingEnabled = false;
    }

    void RsxNativeWorldBackend::invalidateDrawSurfaceBinding()
    {
        mDepthOverrideBound = false;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
    }

    void RsxNativeWorldBackend::observeRsxSurface(
        const ObservedRsxSurfaceKind kind, const std::uint8_t index,
        const std::uint32_t colorOffset, const std::uint32_t colorPitch,
        const std::uint32_t depthOffset, const std::uint32_t depthPitch,
        const std::uint16_t width, const std::uint16_t height)
    {
        mObservedSurfaceKind = kind;
        mObservedSurfaceIndex = index;
        mObservedSurfaceColorOffset = colorOffset;
        mObservedSurfaceColorPitch = colorPitch;
        mObservedSurfaceDepthOffset = depthOffset;
        mObservedSurfaceDepthPitch = depthPitch;
        mObservedSurfaceWidth = width;
        mObservedSurfaceHeight = height;
        ++mObservedSurfaceSerial;
    }

    bool RsxNativeWorldBackend::beginShadowCascade(
        std::uint8_t cascadeIndex, std::uint16_t width, std::uint16_t height)
    {
        if (!mInitialized || !mFrameActive || mShadowCascadeActive
            || cascadeIndex >= 3 || width == 0 || height == 0)
            return false;
        mShadowCascadeActive = true;
        mActiveShadowCascade = cascadeIndex;
        mFrameWidth = width;
        mFrameHeight = height;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        rsxSetBlendEquation(mContext, GCM_FUNC_MIN, GCM_FUNC_MIN);
        rsxSetBlendFunc(mContext, GCM_ONE, GCM_ONE, GCM_ONE, GCM_ONE);
        rsxSetBlendEnable(mContext, GCM_TRUE);
        // Bind immutable cascade programs once. Re-emitting the shadow vertex
        // microcode for every caster packet needlessly consumes the finite
        // command ring and can overwrite an earlier surface bind on long bins.
        rsxLoadVertexProgram(mContext, mShadowVertexProgram, mShadowVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mShadowFragmentProgram,
            mShadowFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        ++mStats.shadowCascadePasses;
        if (wp972CameraPassSurfaceEnabled())
        {
            std::printf(
                "OPENMW_PS3_WP972_BACKEND_SHADOW schema=1 stage=begin "
                "cascade=%u shadow_active=1 surface=%s surface_index=%u "
                "surface_serial=%llu color_offset=%u depth_offset=%u "
                "width=%u height=%u\n",
                static_cast<unsigned int>(cascadeIndex),
                observedSurfaceName(mObservedSurfaceKind),
                static_cast<unsigned int>(mObservedSurfaceIndex),
                static_cast<unsigned long long>(mObservedSurfaceSerial),
                mObservedSurfaceColorOffset, mObservedSurfaceDepthOffset,
                static_cast<unsigned int>(mObservedSurfaceWidth),
                static_cast<unsigned int>(mObservedSurfaceHeight));
            std::fflush(stdout);
        }
        return true;
    }

    void RsxNativeWorldBackend::endShadowCascade()
    {
        if (!mShadowCascadeActive)
            return;
        if (wp972CameraPassSurfaceEnabled())
        {
            std::printf(
                "OPENMW_PS3_WP972_BACKEND_SHADOW schema=1 stage=end "
                "cascade=%u shadow_active=1 surface=%s surface_index=%u "
                "surface_serial=%llu color_offset=%u depth_offset=%u "
                "width=%u height=%u\n",
                static_cast<unsigned int>(mActiveShadowCascade),
                observedSurfaceName(mObservedSurfaceKind),
                static_cast<unsigned int>(mObservedSurfaceIndex),
                static_cast<unsigned long long>(mObservedSurfaceSerial),
                mObservedSurfaceColorOffset, mObservedSurfaceDepthOffset,
                static_cast<unsigned int>(mObservedSurfaceWidth),
                static_cast<unsigned int>(mObservedSurfaceHeight));
            std::fflush(stdout);
        }
        mShadowCascadeActive = false;
        mActiveShadowCascade = 0;
        mFrameWidth = mWorldFrameWidth;
        mFrameHeight = mWorldFrameHeight;
        mLastConstantState = {};
        mHaveConstantState = false;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        rsxSetBlendEnable(mContext, GCM_FALSE);
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
    }

    void RsxNativeWorldBackend::endWorldFrame()
    {
        if (!mFrameActive || mShadowCascadeActive)
            return;
        flushDeferredStereoUi();
        clearFrameTextures();
        RetirementEpoch& epoch = mRetirementEpochs[mCurrentRetirementEpoch];
        std::uint32_t fence = epoch.nextFence++;
        if (fence == 0)
            fence = epoch.nextFence++;
        epoch.expectedFence = fence;
        epoch.inFlight = true;
        rsxSetWriteBackendLabel(mContext,
            static_cast<std::uint8_t>(RetirementFirstLabel + mCurrentRetirementEpoch), fence);
        ++mStats.retirementFences;
        mLastSealedRetirementEpoch = mCurrentRetirementEpoch;
        mHaveSealedRetirementEpoch = true;
        mCurrentRetirementEpoch = (mCurrentRetirementEpoch + 1) % mRetirementEpochs.size();
        mFrameActive = false;
        mFrameWidth = 0;
        mFrameHeight = 0;
        mWorldFrameWidth = 0;
        mWorldFrameHeight = 0;
        mWorldFragmentVariantCount = 0;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        mDeferredStereoUiPacketCount = 0;
    }

    bool RsxNativeWorldBackend::updateWorldFrameState(
        const Renderer::NativeWorldFrameState& state)
    {
        const auto traceRejectedState = [&](const char* cause) {
            auto& diagnostic = Renderer::nearbyRenderDiagnostic;
            if (!diagnostic.enabled.load() || !diagnostic.active.load())
                return;
            static std::atomic<std::uint32_t> samples { 0 };
            const auto sample = Renderer::NearbyRenderDiagnostic::reserve(samples, 8);
            if (sample == 0)
                return;
            std::printf("OPENMW_PS3_WP1304_FRAME_STATE_REJECTION schema=1 sample=%u frame=%u "
                "cause=%s initialized=%u frame_active=%u shadow_active=%u constants=%u variants=%u "
                "terrain_prepared=%u blend_prepared=%u "
                "old_ambient=%.9g,%.9g,%.9g,%.9g new_ambient=%.9g,%.9g,%.9g,%.9g "
                "old_fog=%.9g,%.9g,%.9g,%.9g,%.9g,%.9g new_fog=%.9g,%.9g,%.9g,%.9g,%.9g,%.9g "
                "old_shadow=%.9g,%.9g,%.9g,%.9g new_shadow=%.9g,%.9g,%.9g,%.9g\n",
                sample, diagnostic.frame.load(), cause, mInitialized ? 1U : 0U, mFrameActive ? 1U : 0U,
                mShadowCascadeActive ? 1U : 0U, mHaveConstantState ? 1U : 0U,
                static_cast<unsigned int>(mWorldFragmentVariantCount),
                mTerrainFragmentEpochs[mActiveWorldFragmentEpoch].prepared ? 1U : 0U,
                mTerrainBlendFragmentEpochs[mActiveWorldFragmentEpoch].prepared ? 1U : 0U,
                mWorldFrameState.globalAmbient[0], mWorldFrameState.globalAmbient[1],
                mWorldFrameState.globalAmbient[2], mWorldFrameState.globalAmbient[3],
                state.globalAmbient[0], state.globalAmbient[1], state.globalAmbient[2], state.globalAmbient[3],
                mWorldFrameState.fogColor[0], mWorldFrameState.fogColor[1], mWorldFrameState.fogColor[2],
                mWorldFrameState.fogColor[3], mWorldFrameState.fogStart, mWorldFrameState.fogScale,
                state.fogColor[0], state.fogColor[1], state.fogColor[2], state.fogColor[3], state.fogStart, state.fogScale,
                mWorldFrameState.maximumShadowDistance, mWorldFrameState.shadowFadeStart,
                mWorldFrameState.shadowDepthBias, mWorldFrameState.shadowCompareSign,
                state.maximumShadowDistance, state.shadowFadeStart, state.shadowDepthBias, state.shadowCompareSign);
            std::fflush(stdout);
        };
        if (!mInitialized || !mFrameActive || mShadowCascadeActive)
        {
            traceRejectedState("inactive");
            return false;
        }
        if (state == mWorldFrameState)
            return true;
        if (mHaveConstantState || mWorldFragmentVariantCount != 0
            || mTerrainFragmentEpochs[mActiveWorldFragmentEpoch].prepared
            || mTerrainBlendFragmentEpochs[mActiveWorldFragmentEpoch].prepared)
        {
            traceRejectedState("state_locked");
            return false;
        }
        mWorldFrameState = state;
        return true;
    }

    bool RsxNativeWorldBackend::initializeRetirementEpochs()
    {
        for (std::size_t index = 0; index < mRetirementEpochs.size(); ++index)
        {
            RetirementEpoch& epoch = mRetirementEpochs[index];
            epoch.labelAddress = reinterpret_cast<volatile std::uint32_t*>(
                gcmGetLabelAddress(static_cast<std::uint8_t>(RetirementFirstLabel + index)));
            if (epoch.labelAddress == nullptr)
                return false;
            *epoch.labelAddress = 0;
        }
        __asm__ volatile("sync" : : : "memory");
        return true;
    }

    void RsxNativeWorldBackend::freeRetiredAllocation(const RetiredAllocation& allocation)
    {
        if (allocation.secondary != nullptr)
            rsxFree(allocation.secondary);
        if (allocation.primary != nullptr)
            rsxFree(allocation.primary);
        mAllocatedGeometryBytes -= std::min(mAllocatedGeometryBytes, allocation.geometryBytes);
        mAllocatedTextureBytes -= std::min(mAllocatedTextureBytes, allocation.textureBytes);
        mStats.allocatedGeometryBytes = mAllocatedGeometryBytes;
        mStats.allocatedTextureBytes = mAllocatedTextureBytes;
    }

    void RsxNativeWorldBackend::reclaimEpoch(RetirementEpoch& epoch)
    {
        const std::size_t reclaimed = epoch.count;
        for (std::size_t index = 0; index < epoch.count; ++index)
        {
            freeRetiredAllocation(epoch.allocations[index]);
            epoch.allocations[index] = {};
        }
        epoch.count = 0;
        epoch.expectedFence = 0;
        epoch.inFlight = false;
        mStats.retirementReclaims += static_cast<std::uint32_t>(reclaimed);
    }

    void RsxNativeWorldBackend::reclaimCompletedRetirements()
    {
        __asm__ volatile("sync" : : : "memory");
        for (RetirementEpoch& epoch : mRetirementEpochs)
        {
            if (epoch.inFlight && epoch.labelAddress != nullptr
                && *epoch.labelAddress == epoch.expectedFence)
                reclaimEpoch(epoch);
        }
    }

    void RsxNativeWorldBackend::forceRetirementProgress()
    {
        const bool hasPendingEpoch = std::any_of(mRetirementEpochs.begin(),
            mRetirementEpochs.end(), [](const RetirementEpoch& epoch)
            { return epoch.inFlight || epoch.count != 0; });
        if (!hasPendingEpoch || mContext == nullptr)
            return;
        rsxFinish(mContext, mRetirementFinishReference++);
        ++mStats.retirementStalls;
        for (RetirementEpoch& epoch : mRetirementEpochs)
        {
            if (epoch.count != 0)
                reclaimEpoch(epoch);
            else if (epoch.inFlight)
            {
                epoch.expectedFence = 0;
                epoch.inFlight = false;
            }
        }
    }

    bool RsxNativeWorldBackend::queueRetirement(const RetiredAllocation& allocation)
    {
        ++mStats.resourceRetirements;
        RetirementEpoch* epoch = nullptr;
        if (mFrameActive)
            epoch = &mRetirementEpochs[mCurrentRetirementEpoch];
        else if (mHaveSealedRetirementEpoch)
        {
            reclaimCompletedRetirements();
            RetirementEpoch& last = mRetirementEpochs[mLastSealedRetirementEpoch];
            if (last.inFlight)
                epoch = &last;
        }
        if (epoch == nullptr)
        {
            freeRetiredAllocation(allocation);
            ++mStats.retirementReclaims;
            return true;
        }
        if (epoch->count == epoch->allocations.size())
        {
            forceRetirementProgress();
            epoch = mFrameActive ? &mRetirementEpochs[mCurrentRetirementEpoch] : nullptr;
            if (epoch == nullptr)
            {
                freeRetiredAllocation(allocation);
                ++mStats.retirementReclaims;
                return true;
            }
        }
        epoch->allocations[epoch->count++] = allocation;
        return true;
    }

    bool RsxNativeWorldBackend::retirementBudgetAvailable(
        std::size_t geometryBytes, std::size_t textureBytes)
    {
        reclaimCompletedRetirements();
        const auto available = [this, geometryBytes, textureBytes]()
        {
            return geometryBytes <= GeometryBudgetBytes
                && geometryBytes <= GeometryBudgetBytes - std::min(
                    GeometryBudgetBytes, mAllocatedGeometryBytes)
                && textureBytes <= TextureBudgetBytes
                && textureBytes <= TextureBudgetBytes - std::min(
                    TextureBudgetBytes, mAllocatedTextureBytes);
        };
        if (!available())
            forceRetirementProgress();
        return available();
    }

    Renderer::NativeResourceHandle RsxNativeWorldBackend::makeHandle(
        std::size_t index, std::uint16_t generation)
    {
        return (static_cast<std::uint32_t>(generation) << 16)
            | static_cast<std::uint32_t>(index + 1);
    }

    bool RsxNativeWorldBackend::decodeHandle(Renderer::NativeResourceHandle handle,
        std::size_t limit, std::size_t& index, std::uint16_t& generation)
    {
        const std::uint32_t encodedIndex = handle & 0xffffU;
        if (encodedIndex == 0)
            return false;
        index = static_cast<std::size_t>(encodedIndex - 1);
        generation = static_cast<std::uint16_t>(handle >> 16);
        return index < limit && generation != 0;
    }

    std::uint16_t RsxNativeWorldBackend::nextGeneration(std::uint16_t generation)
    {
        ++generation;
        return generation == 0 ? 1 : generation;
    }

    RsxNativeWorldBackend::GeometryResource* RsxNativeWorldBackend::geometry(
        Renderer::NativeResourceHandle handle)
    {
        std::size_t index = 0;
        std::uint16_t generation = 0;
        if (!decodeHandle(handle, mGeometry.size(), index, generation))
            return nullptr;
        GeometryResource& resource = mGeometry[index];
        return resource.valid && resource.generation == generation ? &resource : nullptr;
    }

    const RsxNativeWorldBackend::GeometryResource* RsxNativeWorldBackend::geometry(
        Renderer::NativeResourceHandle handle) const
    {
        return const_cast<RsxNativeWorldBackend*>(this)->geometry(handle);
    }

    RsxNativeWorldBackend::TextureResource* RsxNativeWorldBackend::texture(
        Renderer::NativeResourceHandle handle)
    {
        std::size_t index = 0;
        std::uint16_t generation = 0;
        if (!decodeHandle(handle, mTextures.size(), index, generation))
            return nullptr;
        TextureResource& resource = mTextures[index];
        return resource.valid && resource.generation == generation ? &resource : nullptr;
    }

    const RsxNativeWorldBackend::TextureResource* RsxNativeWorldBackend::texture(
        Renderer::NativeResourceHandle handle) const
    {
        return const_cast<RsxNativeWorldBackend*>(this)->texture(handle);
    }

    bool RsxNativeWorldBackend::uploadGeometry(const Renderer::GeometryLoweringPlan& plan,
        std::span<const Renderer::NativeWorldVertex> vertices,
        std::span<const std::uint16_t> indices, Renderer::NativeResourceHandle& handle)
    {
        handle = Renderer::InvalidNativeResource;
        if (!mInitialized || plan.vertexCount == 0 || vertices.size() != plan.vertexCount
            || plan.vertexBytes != vertices.size_bytes()
            || plan.indexCount == 0 || plan.indexCount % 3U != 0
            || plan.indexed != !indices.empty()
            || (plan.indexed && (indices.size() != plan.indexCount
                || plan.indexBytes != indices.size_bytes()
                || std::any_of(indices.begin(), indices.end(), [&plan](std::uint16_t index)
                    { return index >= plan.vertexCount; })))
            || (!plan.indexed && (plan.indexBytes != 0 || plan.first > plan.vertexCount
                || plan.indexCount > plan.vertexCount - plan.first)))
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidRequest;
            return false;
        }
        if (plan.resourceClass == Renderer::NativeResourceClass::World
            && mWorldGeometryResources >= MaxWorldGeometryResources)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::ResidentSlots;
            return false;
        }
        const std::size_t bytes = plan.vertexBytes + plan.indexBytes;
        if (bytes < plan.vertexBytes || !retirementBudgetAvailable(bytes, 0))
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::RetirementBudget;
            return false;
        }

        auto iterator = std::find_if(mGeometry.begin(), mGeometry.end(),
            [](const GeometryResource& resource) { return !resource.valid; });
        if (iterator == mGeometry.end())
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::ResidentSlots;
            return false;
        }
        GeometryResource& resource = *iterator;
        const std::uint16_t generation = nextGeneration(resource.generation);
        void* vertexMemory = rsxMemalign(128, plan.vertexBytes);
        std::uint16_t* indexMemory = plan.indexed
            ? static_cast<std::uint16_t*>(rsxMemalign(128, plan.indexBytes)) : nullptr;
        if (vertexMemory == nullptr || (plan.indexed && indexMemory == nullptr))
        {
            if (indexMemory != nullptr)
                rsxFree(indexMemory);
            if (vertexMemory != nullptr)
                rsxFree(vertexMemory);
            mLastRejectReason = Renderer::NativeBackendRejectReason::AllocationFailed;
            return false;
        }
        std::uint32_t vertexOffset = 0;
        std::uint32_t indexOffset = 0;
        if (rsxAddressToOffset(vertexMemory, &vertexOffset) != 0
            || (plan.indexed && rsxAddressToOffset(indexMemory, &indexOffset) != 0))
        {
            if (indexMemory != nullptr)
                rsxFree(indexMemory);
            rsxFree(vertexMemory);
            mLastRejectReason
                = Renderer::NativeBackendRejectReason::AddressTranslationFailed;
            return false;
        }
        std::memcpy(vertexMemory, vertices.data(), plan.vertexBytes);
        if (plan.indexed)
            std::memcpy(indexMemory, indices.data(), plan.indexBytes);
        resource.vertices = vertexMemory;
        resource.indices = indexMemory;
        resource.vertexOffset = vertexOffset;
        resource.indexOffset = indexOffset;
        resource.vertexCount = plan.vertexCount;
        resource.indexCount = plan.indexCount;
        resource.generation = generation;
        resource.bytes = bytes;
        resource.resourceClass = plan.resourceClass;
        resource.valid = true;
        handle = makeHandle(static_cast<std::size_t>(iterator - mGeometry.begin()), generation);
        ++mStats.geometryUploads;
        mStats.residentGeometryBytes += bytes;
        mAllocatedGeometryBytes += bytes;
        if (plan.resourceClass == Renderer::NativeResourceClass::World)
            ++mWorldGeometryResources;
        mStats.allocatedGeometryBytes = mAllocatedGeometryBytes;
        mLastRejectReason = Renderer::NativeBackendRejectReason::None;
        return true;
    }

    bool RsxNativeWorldBackend::uploadTexture(const Renderer::TextureLoweringPlan& plan,
        std::span<const std::uint32_t> argbPixels, Renderer::NativeResourceHandle& handle)
    {
        handle = Renderer::InvalidNativeResource;
        std::size_t layoutBytes = 0;
        const bool layoutValid = textureLayoutBytes(plan, layoutBytes);
        if (!mInitialized || !layoutValid
            || plan.nativeBytes != layoutBytes
            || plan.nativeBytes != argbPixels.size_bytes())
        {
#if defined(__PSL1GHT__)
            const char* const stage = !mInitialized ? "uninitialized"
                : !layoutValid ? "layout"
                : plan.nativeBytes != layoutBytes ? "layout_bytes"
                : "source_bytes";
            traceWp1129TextureUploadReject(
                stage, plan, layoutBytes, argbPixels.size_bytes());
#endif
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidRequest;
            return false;
        }
        if (plan.resourceClass == Renderer::NativeResourceClass::World
            && mWorldTextureResources >= MaxWorldTextureResources)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::ResidentSlots;
            return false;
        }
        if (!retirementBudgetAvailable(0, plan.nativeBytes))
        {
#if defined(__PSL1GHT__)
            traceWp1129TextureUploadReject(
                "retirement_budget", plan, layoutBytes, argbPixels.size_bytes());
#endif
            mLastRejectReason = Renderer::NativeBackendRejectReason::RetirementBudget;
            return false;
        }
        auto iterator = std::find_if(mTextures.begin(), mTextures.end(),
            [](const TextureResource& resource) { return !resource.valid; });
        if (iterator == mTextures.end())
        {
#if defined(__PSL1GHT__)
            traceWp1129TextureUploadReject(
                "resident_slots", plan, layoutBytes, argbPixels.size_bytes());
#endif
            mLastRejectReason = Renderer::NativeBackendRejectReason::ResidentSlots;
            return false;
        }
        TextureResource& resource = *iterator;
        const std::uint16_t generation = nextGeneration(resource.generation);
        void* pixels = rsxMemalign(128, plan.nativeBytes);
        std::uint32_t offset = 0;
        if (pixels == nullptr || rsxAddressToOffset(pixels, &offset) != 0)
        {
#if defined(__PSL1GHT__)
            traceWp1129TextureUploadReject(pixels == nullptr ? "rsx_allocate"
                : "rsx_offset", plan, layoutBytes, argbPixels.size_bytes());
#endif
            if (pixels != nullptr)
                rsxFree(pixels);
            mLastRejectReason = pixels == nullptr
                ? Renderer::NativeBackendRejectReason::AllocationFailed
                : Renderer::NativeBackendRejectReason::AddressTranslationFailed;
            return false;
        }
        std::memcpy(pixels, argbPixels.data(), plan.nativeBytes);
        resource.pixels = pixels;
        resource.offset = offset;
        resource.pitch = plan.pitch;
        resource.width = plan.width;
        resource.height = plan.height;
        resource.encoding = plan.nativeEncoding;
        resource.mipLevels = plan.nativeMipLevels;
        resource.generation = generation;
        resource.bytes = plan.nativeBytes;
        resource.resourceClass = plan.resourceClass;
        resource.depth = false;
        resource.owned = true;
        resource.valid = true;
        handle = makeHandle(static_cast<std::size_t>(iterator - mTextures.begin()), generation);
        ++mStats.textureUploads;
        mStats.residentTextureBytes += plan.nativeBytes;
        mAllocatedTextureBytes += plan.nativeBytes;
        if (plan.resourceClass == Renderer::NativeResourceClass::World)
            ++mWorldTextureResources;
        mStats.allocatedTextureBytes = mAllocatedTextureBytes;
        mLastRejectReason = Renderer::NativeBackendRejectReason::None;
        return true;
    }

    bool RsxNativeWorldBackend::registerFrameTexture(
        const Renderer::NativeFrameTextureRequest& request, const RsxFrameTextureSurface& surface)
    {
        if (!mInitialized || request.role != Renderer::NativeFrameTextureRole::ShadowCascade
            || request.textureIdentity == 0 || request.sourceTextureUnit == 0
            || request.sourceTextureUnit >= 64 || request.roleIndex >= 3
            || surface.pitch == 0 || surface.width == 0 || surface.height == 0)
            return false;
        for (const FrameTextureEntry& entry : mFrameTextures)
        {
            if (entry.valid && requestMatches(entry.request, request))
                return false;
        }
        auto frameIterator = std::find_if(mFrameTextures.begin(), mFrameTextures.end(),
            [](const FrameTextureEntry& entry) { return !entry.valid; });
        auto textureIterator = std::find_if(mTextures.begin(), mTextures.end(),
            [](const TextureResource& resource) { return !resource.valid; });
        if (frameIterator == mFrameTextures.end() || textureIterator == mTextures.end())
            return false;
        TextureResource& resource = *textureIterator;
        const std::uint16_t generation = nextGeneration(resource.generation);
        resource.pixels = nullptr;
        resource.offset = surface.offset;
        resource.pitch = surface.pitch;
        resource.width = surface.width;
        resource.height = surface.height;
        resource.encoding = Renderer::NativeTextureEncoding::Argb8;
        resource.mipLevels = 1;
        resource.generation = generation;
        resource.bytes = 0;
        resource.depth = surface.depth;
        resource.owned = false;
        resource.valid = true;
        frameIterator->request = request;
        frameIterator->handle = makeHandle(
            static_cast<std::size_t>(textureIterator - mTextures.begin()), generation);
        frameIterator->valid = true;
        ++mStats.frameTextureRegistrations;
        return true;
    }

    Renderer::NativeResourceHandle RsxNativeWorldBackend::resolveFrameTexture(
        const Renderer::NativeFrameTextureRequest& request)
    {
        ++mStats.frameTextureLookups;
        for (const FrameTextureEntry& entry : mFrameTextures)
        {
            if (entry.valid && requestMatches(entry.request, request)
                && texture(entry.handle) != nullptr)
            {
                ++mStats.frameTextureHits;
                return entry.handle;
            }
        }
        ++mStats.frameTextureMisses;
        return Renderer::InvalidNativeResource;
    }

    bool RsxNativeWorldBackend::bindTexture(rsxProgramAttrib* sampler,
        const TextureResource& resource, Renderer::NativeWrapMode wrapS,
        Renderer::NativeWrapMode wrapT, Renderer::NativeFilterMode minFilter,
        Renderer::NativeFilterMode magFilter, float maxAnisotropy, float bias)
    {
        if (sampler == nullptr || !resource.valid || resource.pitch == 0
            || resource.width == 0 || resource.height == 0
            || !std::isfinite(maxAnisotropy) || maxAnisotropy < 1.f || !std::isfinite(bias))
            return false;
        gcmTexture textureDescriptor {};
        textureDescriptor.format = static_cast<std::uint8_t>((resource.depth
            ? GCM_TEXTURE_FORMAT_DEPTH24_D8 : textureFormat(resource.encoding))
            | GCM_TEXTURE_FORMAT_LIN);
        textureDescriptor.mipmap = resource.mipLevels;
        textureDescriptor.dimension = GCM_TEXTURE_DIMS_2D;
        textureDescriptor.cubemap = GCM_FALSE;
        textureDescriptor.remap = colorRemap(resource.depth);
        textureDescriptor.width = resource.width;
        textureDescriptor.height = resource.height;
        textureDescriptor.depth = 1;
        textureDescriptor.location = GCM_LOCATION_RSX;
        textureDescriptor.pitch = resource.pitch;
        textureDescriptor.offset = resource.offset;
        const auto unit = static_cast<std::uint8_t>(sampler->index);
        rsxLoadTexture(mContext, unit, &textureDescriptor);
        rsxTextureControl(mContext, unit, GCM_TRUE, 0,
            static_cast<std::uint16_t>((resource.mipLevels - 1U) << 8U),
            anisotropy(maxAnisotropy));
        rsxTextureFilter(mContext, unit, lodBias(bias),
            minificationFilter(minFilter, resource.mipLevels), filterMode(magFilter),
            GCM_TEXTURE_CONVOLUTION_QUINCUNX);
        rsxTextureWrapMode(mContext, unit, wrapMode(wrapS), wrapMode(wrapT),
            GCM_TEXTURE_CLAMP_TO_EDGE, GCM_TEXTURE_UNSIGNED_REMAP_NORMAL,
            GCM_TEXTURE_ZFUNC_LESS, 0);
        return true;
    }

    void RsxNativeWorldBackend::rejectDraw()
    {
        ++mStats.drawsRejected;
    }

    void RsxNativeWorldBackend::acceptDraw(ShaderPack::ProgramId program)
    {
        ++mStats.drawsSubmitted;
        if (program == ShaderPack::ProgramId::WorldLit)
            ++mStats.worldDrawsSubmitted;
        else if (program == ShaderPack::ProgramId::TerrainBase)
            ++mStats.terrainBaseDrawsSubmitted;
        else if (program == ShaderPack::ProgramId::TerrainBlend)
            ++mStats.terrainBlendDrawsSubmitted;
        else if (program == ShaderPack::ProgramId::UiTextured)
            ++mStats.uiDrawsSubmitted;
        else if (program == ShaderPack::ProgramId::ShadowAlpha)
        {
            ++mStats.shadowDrawsSubmitted;
            if (mStats.shadowDrawsSubmitted % ShadowSubmissionStallDraws == 0)
            {
                // A flush publishes commands but does not keep a fast PPU from
                // lapping the RSX in the 512 KiB circular FIFO. Bound the live
                // caster producer until a larger asynchronous ring is proven.
                rsxFinish(mContext, mRetirementFinishReference++);
                ++mStats.submissionStalls;
            }
        }
        if (mStats.drawsSubmitted % SubmissionFlushDraws == 0)
        {
            // A live OpenMW render bin can contain hundreds of state-heavy
            // packets. Publish bounded chunks while the CPU is still lowering
            // the frame so the RSX can advance its GET pointer before the
            // command context reaches its wrap callback.
            rsxFlushBuffer(mContext);
            ++mStats.submissionFlushes;
        }
    }

    bool RsxNativeWorldBackend::submit(const Renderer::NativeDrawPacket& packet)
    {
        if (mDepthOverrideActive && packet.program != ShaderPack::ProgramId::WorldLit)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidRequest;
            rejectDraw();
            return false;
        }
        if (!Renderer::validColorWriteMask(packet.colorWriteMask))
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidPacket;
            rejectDraw();
            return false;
        }
        if (mDepthOverrideActive && !mStereoRoutingEnabled
            && !bindDrawTarget(Renderer::NativeDrawTarget::Current))
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidRequest;
            rejectDraw();
            return false;
        }
        if (mStereoRoutingEnabled && !mShadowCascadeActive)
        {
            if (packet.program == ShaderPack::ProgramId::UiTextured)
                return deferStereoUi(packet);
            if (packet.program == ShaderPack::ProgramId::WorldLit)
                return submitRouted(packet, Renderer::StereoDrawKind::Perspective);
            if (packet.program == ShaderPack::ProgramId::TerrainBase)
                return submitRouted(packet, Renderer::StereoDrawKind::Perspective);
            if (packet.program == ShaderPack::ProgramId::TerrainBlend)
                return submitRouted(packet, Renderer::StereoDrawKind::Perspective);
            if (packet.program == ShaderPack::ProgramId::Sky)
                return submitRouted(packet, packet.skyPass == 5
                    ? Renderer::StereoDrawKind::Perspective : Renderer::StereoDrawKind::SharedSky);
        }
        if (packet.program == ShaderPack::ProgramId::UiTextured)
            return submitUi(packet);
        if (packet.program == ShaderPack::ProgramId::WorldLit)
            return submitWorld(packet);
        if (packet.program == ShaderPack::ProgramId::TerrainBase)
            return submitTerrainBase(packet);
        if (packet.program == ShaderPack::ProgramId::TerrainBlend)
            return submitTerrainBlend(packet);
        if (packet.program == ShaderPack::ProgramId::Sky)
            return submitSky(packet);
        if (packet.program == ShaderPack::ProgramId::ShadowAlpha)
            return submitShadowCaster(packet);
        mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidPacket;
        rejectDraw();
        return false;
    }

    bool RsxNativeWorldBackend::deferStereoUi(
        const Renderer::NativeDrawPacket& packet)
    {
        if (!mInitialized || !mFrameActive || mShadowCascadeActive)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::FrameInactive;
            rejectDraw();
            return false;
        }
        if (mDeferredStereoUiPacketCount >= mDeferredStereoUiPackets.size())
        {
            ++mStats.stereoUiQueueOverflows;
            mDeferredStereoUiPacketCount = 0;
            mLastRejectReason = Renderer::NativeBackendRejectReason::CommandBuffer;
            rejectDraw();
            return false;
        }
        mDeferredStereoUiPackets[mDeferredStereoUiPacketCount++] = packet;
        ++mStats.deferredStereoUiPackets;
        mLastRejectReason = Renderer::NativeBackendRejectReason::None;
        return true;
    }

    void RsxNativeWorldBackend::flushDeferredStereoUi()
    {
        if (mDeferredStereoUiPacketCount == 0)
            return;
        ++mStats.stereoUiFlushes;
        const std::size_t packetCount = mDeferredStereoUiPacketCount;
        // Clear first so an unexpected nested submission cannot append behind
        // the active range. All queued resources remain live until the frame's
        // retirement fence is emitted below.
        mDeferredStereoUiPacketCount = 0;
        for (std::size_t index = 0; index < packetCount; ++index)
        {
            if (submitRouted(mDeferredStereoUiPackets[index],
                    Renderer::StereoDrawKind::FixedUi))
                ++mStats.flushedStereoUiPackets;
        }
    }

    bool RsxNativeWorldBackend::beginDepthSurfaceOverride(
        Renderer::NativeDrawTarget view, const RsxDrawSurface& surface, bool colorHasAlpha)
    {
        if (!mInitialized || !mFrameActive || mShadowCascadeActive || !isValid(surface)
            || (mDepthOverrideActive && view != mDepthOverrideView)
            || (mStereoRoutingEnabled
                ? (view != Renderer::NativeDrawTarget::LeftEye && view != Renderer::NativeDrawTarget::RightEye)
                : view != Renderer::NativeDrawTarget::Current))
            return false;
        if (mStereoRoutingEnabled)
        {
            const auto& scene = mEyeSurfaces[view == Renderer::NativeDrawTarget::LeftEye ? 0 : 1];
            if (surface.colorOffset != scene.colorOffset || surface.colorPitch != scene.colorPitch
                || surface.width != scene.width || surface.height != scene.height)
                return false;
        }
        if (!bindSurface(surface, colorHasAlpha))
            return false;
        mDepthOverrideSurface = surface;
        mDepthOverrideView = view;
        mDepthOverrideColorHasAlpha = colorHasAlpha;
        mDepthOverrideActive = true;
        mDepthOverrideBound = true;
        mBoundDrawTarget = view;
        return true;
    }

    void RsxNativeWorldBackend::endDepthSurfaceOverride()
    {
        mDepthOverrideActive = false;
        mDepthOverrideBound = false;
        mDepthOverrideSurface = {};
        mDepthOverrideView = Renderer::NativeDrawTarget::Current;
        mDepthOverrideColorHasAlpha = false;
        invalidateDrawSurfaceBinding();
    }

    bool RsxNativeWorldBackend::bindSurface(const RsxDrawSurface& target, bool colorHasAlpha)
    {
        if (!isValid(target))
            return false;
        gcmSurface surface {};
        surface.colorFormat = colorHasAlpha ? GCM_SURFACE_A8R8G8B8 : GCM_SURFACE_X8R8G8B8;
        surface.colorTarget = GCM_SURFACE_TARGET_0;
        surface.colorLocation[0] = GCM_LOCATION_RSX;
        surface.colorOffset[0] = target.colorOffset;
        surface.colorPitch[0] = target.colorPitch;
        for (std::uint32_t attachment = 1; attachment < 4; ++attachment)
        {
            surface.colorLocation[attachment] = GCM_LOCATION_RSX;
            surface.colorOffset[attachment] = 0;
            surface.colorPitch[attachment] = 64;
        }
        surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
        surface.depthLocation = GCM_LOCATION_RSX;
        surface.depthOffset = target.depthOffset;
        surface.depthPitch = target.depthPitch;
        surface.type = GCM_SURFACE_TYPE_LINEAR;
        surface.antiAlias = GCM_SURFACE_CENTER_1;
        surface.width = target.width;
        surface.height = target.height;
        surface.x = 0;
        surface.y = 0;
        rsxSetSurface(mContext, &surface);
        return true;
    }

    bool RsxNativeWorldBackend::bindDrawTarget(
        Renderer::NativeDrawTarget target)
    {
        if (mDepthOverrideActive)
        {
            if (target != mDepthOverrideView)
                return false;
            if (mDepthOverrideBound && target == mBoundDrawTarget)
                return true;
            if (!bindSurface(mDepthOverrideSurface, mDepthOverrideColorHasAlpha))
                return false;
            mDepthOverrideBound = true;
            mBoundDrawTarget = target;
            return true;
        }
        if (target == Renderer::NativeDrawTarget::Current)
            return true;
        if (target == mBoundDrawTarget)
            return true;
        const std::size_t eye
            = target == Renderer::NativeDrawTarget::LeftEye ? 0U : 1U;
        if (!bindSurface(mEyeSurfaces[eye]))
            return false;
        mBoundDrawTarget = target;
        ++mStats.eyeSurfaceBinds;
        return true;
    }

    bool RsxNativeWorldBackend::bindStereoUiMrtSurface()
    {
        if (!mStereoRoutingEnabled
            || !isValid(mEyeSurfaces[0]) || !isValid(mEyeSurfaces[1])
            || mEyeSurfaces[0].width != mEyeSurfaces[1].width
            || mEyeSurfaces[0].height != mEyeSurfaces[1].height)
            return false;
        if (mBoundDrawTarget == Renderer::NativeDrawTarget::StereoEyes)
            return true;

        gcmSurface surface {};
        surface.colorFormat = GCM_SURFACE_X8R8G8B8;
        surface.colorTarget = GCM_SURFACE_TARGET_MRT1;
        surface.colorLocation[0] = GCM_LOCATION_RSX;
        surface.colorLocation[1] = GCM_LOCATION_RSX;
        surface.colorOffset[0] = mEyeSurfaces[0].colorOffset;
        surface.colorOffset[1] = mEyeSurfaces[1].colorOffset;
        surface.colorPitch[0] = mEyeSurfaces[0].colorPitch;
        surface.colorPitch[1] = mEyeSurfaces[1].colorPitch;
        for (std::uint32_t attachment = 2; attachment < 4; ++attachment)
        {
            surface.colorLocation[attachment] = GCM_LOCATION_RSX;
            surface.colorOffset[attachment] = 0;
            surface.colorPitch[attachment] = 64;
        }
        surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
        surface.depthLocation = GCM_LOCATION_RSX;
        surface.depthOffset = mEyeSurfaces[0].depthOffset;
        surface.depthPitch = mEyeSurfaces[0].depthPitch;
        surface.type = GCM_SURFACE_TYPE_LINEAR;
        surface.antiAlias = GCM_SURFACE_CENTER_1;
        surface.width = mEyeSurfaces[0].width;
        surface.height = mEyeSurfaces[0].height;
        surface.x = 0;
        surface.y = 0;
        rsxSetSurface(mContext, &surface);
        mBoundDrawTarget = Renderer::NativeDrawTarget::StereoEyes;
        ++mStats.eyeSurfaceBinds;
        return true;
    }

    bool RsxNativeWorldBackend::submitRouted(
        const Renderer::NativeDrawPacket& packet,
        Renderer::StereoDrawKind kind)
    {
        Renderer::NativeDrawRoutingPlan plan
            = Renderer::routeStereoDraw(kind, packet.viewport,
                packet.scissor, mStereoLogicalWidth, mStereoLogicalHeight,
                mStereoEyeWidth, mStereoEyeHeight);
        ++mStats.stereoRoutePlans;
        const std::uint16_t logicalEyeWidth
            = static_cast<std::uint16_t>(mStereoLogicalWidth / 2U);
        const bool authoritativeFixedUi
            = kind == Renderer::StereoDrawKind::FixedUi
            && packet.viewport.enabled && packet.viewport.x == 0
            && packet.viewport.y == 0
            && packet.viewport.width == logicalEyeWidth
            && packet.viewport.height == mStereoLogicalHeight;
        const bool redundantFixedUi
            = kind == Renderer::StereoDrawKind::FixedUi
            && packet.viewport.enabled
            && packet.viewport.x == logicalEyeWidth
            && packet.viewport.y == 0
            && packet.viewport.width == logicalEyeWidth
            && packet.viewport.height == mStereoLogicalHeight;
#if defined(__PSL1GHT__)
        static std::uint32_t perspectiveTraceOrdinal = 0;
        const bool tracePerspective
            = kind == Renderer::StereoDrawKind::Perspective
            && perspectiveTraceOrdinal < 32U;
        if (tracePerspective)
        {
            ++perspectiveTraceOrdinal;
            std::printf(
                "OPENMW_PS3_STEREO_PERSPECTIVE_ROUTE schema=1 ordinal=%u "
                "program=%u source_viewport=%u,%u,%u,%u "
                "source_scissor=%u,%u,%u,%u,%u valid=%u routes=%u "
                "target=%u projection_0=%f projection_8=%f "
                "model_view_3=%f model_view_7=%f model_view_11=%f\n",
                perspectiveTraceOrdinal,
                static_cast<unsigned int>(packet.program),
                packet.viewport.x, packet.viewport.y,
                packet.viewport.width, packet.viewport.height,
                packet.scissor.x, packet.scissor.y,
                packet.scissor.width, packet.scissor.height,
                packet.scissor.enabled ? 1U : 0U,
                plan.valid ? 1U : 0U, plan.routeCount,
                plan.routeCount != 0
                    ? static_cast<unsigned int>(plan.routes[0].target) : 0U,
                packet.projection[0], packet.projection[8],
                packet.modelView[3], packet.modelView[7], packet.modelView[11]);
            std::fflush(stdout);
        }
#endif
        if (!plan.valid)
        {
            ++mStats.stereoRouteRejections;
#if defined(__PSL1GHT__)
            std::printf(
                "OPENMW_PS3_STEREO_ROUTE_REJECT schema=1 stage=plan "
                "program=%u kind=%u viewport=%u,%u,%u,%u "
                "scissor=%u,%u,%u,%u,%u logical=%ux%u eye=%ux%u\n",
                static_cast<unsigned int>(packet.program),
                static_cast<unsigned int>(kind),
                packet.viewport.x, packet.viewport.y,
                packet.viewport.width, packet.viewport.height,
                packet.scissor.x, packet.scissor.y,
                packet.scissor.width, packet.scissor.height,
                packet.scissor.enabled ? 1U : 0U,
                mStereoLogicalWidth, mStereoLogicalHeight,
                mStereoEyeWidth, mStereoEyeHeight);
            std::fflush(stdout);
#endif
            rejectDraw();
            return false;
        }
        if (plan.routeCount == 0)
        {
            ++mStats.stereoDrawsClipped;
            if (redundantFixedUi)
                ++mStats.fixedUiRedundantSuppressions;
            return true;
        }
        if (kind == Renderer::StereoDrawKind::FixedUi
            && plan.routeCount == 2)
        {
            ++mStats.uiEyeDuplications;
            if (authoritativeFixedUi)
                ++mStats.fixedUiAuthoritativeDuplications;
        }
        const bool stereoUiMrt = kind == Renderer::StereoDrawKind::FixedUi
            && plan.routeCount == 2
            && plan.routes[0].target == Renderer::NativeDrawTarget::LeftEye
            && plan.routes[1].target == Renderer::NativeDrawTarget::RightEye
            && plan.routes[0].viewport == plan.routes[1].viewport
            && plan.routes[0].scissor == plan.routes[1].scissor;
        if (stereoUiMrt)
        {
            if (!bindStereoUiMrtSurface())
            {
                ++mStats.stereoRouteRejections;
                rejectDraw();
                return false;
            }
            Renderer::NativeDrawPacket routed = packet;
            routed.viewport = plan.routes[0].viewport;
            routed.scissor = plan.routes[0].scissor;
            if (!submitUi(routed, true))
            {
                ++mStats.stereoRouteRejections;
                return false;
            }
            ++mStats.stereoUiMrtDraws;
            ++mStats.stereoUiDrawsSaved;
            ++mStats.leftEyeUiDraws;
            ++mStats.rightEyeUiDraws;
            return true;
        }
        for (std::uint8_t index = 0; index < plan.routeCount; ++index)
        {
            const Renderer::NativeDrawRoute& route = plan.routes[index];
            if (packet.program == ShaderPack::ProgramId::Sky && packet.skyPass == 5
                && route.target == Renderer::NativeDrawTarget::RightEye)
                continue;
            if (!bindDrawTarget(route.target))
            {
                ++mStats.stereoRouteRejections;
                rejectDraw();
                return false;
            }
            Renderer::NativeDrawPacket routed = packet;
            routed.viewport = route.viewport;
            routed.scissor = route.scissor;
            const bool submitted = kind == Renderer::StereoDrawKind::FixedUi
                ? submitUi(routed)
                : routed.program == ShaderPack::ProgramId::TerrainBase
                    ? submitTerrainBase(routed)
                    : routed.program == ShaderPack::ProgramId::TerrainBlend
                        ? submitTerrainBlend(routed)
                        : routed.program == ShaderPack::ProgramId::Sky
                            ? submitSky(routed) : submitWorld(routed);
            if (!submitted)
            {
                ++mStats.stereoRouteRejections;
#if defined(__PSL1GHT__)
                std::printf(
                    "OPENMW_PS3_STEREO_ROUTE_REJECT schema=1 stage=submit "
                    "program=%u kind=%u target=%u reason=%u "
                    "viewport=%u,%u,%u,%u scissor=%u,%u,%u,%u,%u\n",
                    static_cast<unsigned int>(routed.program),
                    static_cast<unsigned int>(kind),
                    static_cast<unsigned int>(route.target),
                    static_cast<unsigned int>(mLastRejectReason),
                    routed.viewport.x, routed.viewport.y,
                    routed.viewport.width, routed.viewport.height,
                    routed.scissor.x, routed.scissor.y,
                    routed.scissor.width, routed.scissor.height,
                    routed.scissor.enabled ? 1U : 0U);
                std::fflush(stdout);
#endif
                return false;
            }
            const bool left
                = route.target == Renderer::NativeDrawTarget::LeftEye;
            if (kind == Renderer::StereoDrawKind::FixedUi)
            {
                if (left)
                    ++mStats.leftEyeUiDraws;
                else
                    ++mStats.rightEyeUiDraws;
            }
            else if (left)
                ++mStats.leftEyePerspectiveDraws;
            else
                ++mStats.rightEyePerspectiveDraws;
        }
        return true;
    }

    bool RsxNativeWorldBackend::submitUi(
        const Renderer::NativeDrawPacket& packet, const bool stereoMrt)
    {
        const GeometryResource* geometryResource = geometry(packet.geometry);
        const TextureResource* textureResource = texture(packet.texture);
        const bool viewportInBounds = packet.viewport.enabled
            && packet.viewport.width != 0 && packet.viewport.height != 0
            && packet.viewport.x <= mFrameWidth && packet.viewport.y <= mFrameHeight
            && packet.viewport.width <= mFrameWidth - packet.viewport.x
            && packet.viewport.height <= mFrameHeight - packet.viewport.y;
        const bool scissorInBounds = !packet.scissor.enabled
            || (packet.scissor.width != 0 && packet.scissor.height != 0
                && packet.scissor.x <= mFrameWidth && packet.scissor.y <= mFrameHeight
                && packet.scissor.width <= mFrameWidth - packet.scissor.x
                && packet.scissor.height <= mFrameHeight - packet.scissor.y);
        if (!mInitialized || !mFrameActive || mShadowCascadeActive)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::FrameInactive;
            rejectDraw();
            return false;
        }
        if (geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::ResourceMissing;
            rejectDraw();
            return false;
        }
        if (packet.count == 0 || packet.count % 3U != 0
            || packet.indexed || packet.depthTest || packet.depthWrite || packet.alphaTest
            || packet.shadowTextureCount != 0 || packet.lightCount != 0
            || packet.blendMode == Renderer::NativeBlendMode::Disabled
            || !viewportInBounds
            || packet.first > geometryResource->vertexCount
            || packet.count > geometryResource->vertexCount - packet.first
            || !scissorInBounds)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidPacket;
            rejectDraw();
            return false;
        }

        // Restore every packet's channels, including after a depth-only draw.
        rsxSetColorMask(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
            GCM_COLOR_MASK_R, GCM_COLOR_MASK_G, GCM_COLOR_MASK_B, GCM_COLOR_MASK_A));

        const auto remainingWords = static_cast<std::uint32_t>(
            std::max<std::ptrdiff_t>(0, mContext->end - mContext->current));
        if (remainingWords < SubmissionPacketHeadroomWords
            && rsxContextCallback(mContext, SubmissionPacketHeadroomWords) != 0)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::CommandBuffer;
            rejectDraw();
            return false;
        }
        if (remainingWords < SubmissionPacketHeadroomWords)
            ++mStats.packetBoundaryRotations;

        const float viewportScale[4] = {
            static_cast<float>(packet.viewport.width) * 0.5f,
            static_cast<float>(packet.viewport.height) * -0.5f,
            0.5f,
            0.f,
        };
        const float viewportOffset[4] = {
            static_cast<float>(packet.viewport.x)
                + static_cast<float>(packet.viewport.width) * 0.5f,
            static_cast<float>(mFrameHeight - packet.viewport.y - packet.viewport.height)
                + static_cast<float>(packet.viewport.height) * 0.5f,
            0.5f,
            0.f,
        };
        rsxSetViewport(mContext, packet.viewport.x,
            static_cast<std::uint16_t>(mFrameHeight - packet.viewport.y - packet.viewport.height),
            packet.viewport.width, packet.viewport.height,
            0.f, 1.f, viewportScale, viewportOffset);
        if (packet.scissor.enabled)
        {
            rsxSetScissor(mContext, packet.scissor.x,
                static_cast<std::uint16_t>(mFrameHeight
                    - packet.scissor.y - packet.scissor.height),
                packet.scissor.width, packet.scissor.height);
        }
        else
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        rsxSetDepthTestEnable(mContext, GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);
        rsxSetCullFaceEnable(mContext, GCM_FALSE);
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
        const bool additive
            = packet.blendMode == Renderer::NativeBlendMode::Additive;
        const bool premultiplied
            = packet.blendMode == Renderer::NativeBlendMode::PremultipliedAlpha;
        const std::uint16_t source
            = premultiplied ? GCM_ONE : GCM_SRC_ALPHA;
        const std::uint16_t destination
            = additive ? GCM_ONE : GCM_ONE_MINUS_SRC_ALPHA;
        rsxSetBlendFunc(mContext, source, destination, source, destination);
        rsxSetBlendEnable(mContext, GCM_TRUE);

        rsxLoadVertexProgram(mContext, mUiVertexProgram, mUiVertexMicrocode);
        rsxFragmentProgram* const uiFragmentProgram = stereoMrt
            ? mUiStereoMrtFragmentProgram : mUiFragmentProgram;
        const std::uint32_t uiFragmentMicrocodeOffset = stereoMrt
            ? mUiStereoMrtFragmentMicrocodeOffset : mUiFragmentMicrocodeOffset;
        rsxProgramAttrib* const uiDiffuseSampler = stereoMrt
            ? mUiStereoMrtDiffuseSampler : mUiDiffuseSampler;
        rsxLoadFragmentProgramLocation(mContext, uiFragmentProgram,
            uiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        // UI and perspective draws can be interleaved between brute-force
        // stereo eye traversals. Loading the UI programs invalidates both
        // cached world bindings even though the CPU-side packet constants
        // remain unchanged. Force the next world draw to restore its vertex
        // and fragment programs before uploading the second-eye matrices.
        mHaveConstantState = false;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        static constexpr std::array<float, 16> Identity = {
            1.f, 0.f, 0.f, 0.f,
            0.f, 1.f, 0.f, 0.f,
            0.f, 0.f, 1.f, 0.f,
            0.f, 0.f, 0.f, 1.f,
        };
        rsxSetVertexProgramParameter(mContext, mUiVertexProgram,
            mUiTextureMatrix, Identity.data());
        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        if (!bindTexture(uiDiffuseSampler, *textureResource,
                packet.wrapS, packet.wrapT, packet.minFilter, packet.magFilter,
                packet.maxAnisotropy, packet.lodBias))
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::TextureBinding;
            rejectDraw();
            return false;
        }

        const std::uint32_t vertexOffset = geometryResource->vertexOffset;
        constexpr std::uint32_t VertexStride = sizeof(Renderer::NativeWorldVertex);
        rsxBindVertexArrayAttrib(mContext, mUiPositionAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, position), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mUiTexcoordAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord), VertexStride, 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mUiColorAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, color), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        if (stereoMrt)
        {
            rsxSetColorMaskMrt(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
                GCM_COLOR_MASK_MRT1_R, GCM_COLOR_MASK_MRT1_G, GCM_COLOR_MASK_MRT1_B, GCM_COLOR_MASK_MRT1_A));
            rsxSetBlendEnableMrt(mContext, GCM_TRUE, GCM_FALSE, GCM_FALSE);
        }
        rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, packet.first, packet.count);
#if defined(__PSL1GHT__)
        if (packet.softwareCursor)
        {
            static bool reported[2] = { false, false };
            const std::size_t reportIndex = stereoMrt ? 1U : 0U;
            if (!reported[reportIndex])
            {
                std::printf(
                    "OPENMW_PS3_SOFTWARE_CURSOR_DRAW schema=2 stage=rsx_draw "
                    "submitted=1 stereo_mrt=%u viewport=%u,%u,%u,%u count=%u\n",
                    stereoMrt ? 1U : 0U,
                    packet.viewport.x, packet.viewport.y,
                    packet.viewport.width, packet.viewport.height,
                    packet.count);
                std::fflush(stdout);
                reported[reportIndex] = true;
            }
        }
#endif
        if (stereoMrt)
        {
            rsxSetBlendEnableMrt(mContext, GCM_FALSE, GCM_FALSE, GCM_FALSE);
            rsxSetColorMaskMrt(mContext, 0);
        }
        rsxSetBlendEnable(mContext, GCM_FALSE);
        rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        acceptDraw(packet.program);
        mLastRejectReason = Renderer::NativeBackendRejectReason::None;
        return true;
    }

    bool RsxNativeWorldBackend::selectWorldFragmentVariant(
        const Renderer::NativeDrawPacket& packet)
    {
        const auto key = Renderer::worldFragmentKey(packet);
        auto& variants = mWorldFragmentVariants[mActiveWorldFragmentEpoch];
        std::size_t selected = MaxWorldFragmentVariants;
        for (std::size_t index = 0; index < mWorldFragmentVariantCount; ++index)
        {
            const WorldFragmentVariant& variant = variants[index];
            if (variant.prepared && variant.key == key)
            {
                selected = index;
                break;
            }
        }

        if (selected == MaxWorldFragmentVariants)
        {
            if (mWorldFragmentVariantCount >= variants.size())
                return false;
            selected = mWorldFragmentVariantCount++;
            WorldFragmentVariant& variant = variants[selected];
            if (variant.microcode == nullptr || variant.offset == 0)
                return false;

            const auto setFragment = [this, &variant](
                                         rsxProgramConst* parameter, const float* value)
            {
                return patchFragmentConstant(mFragmentProgram, parameter, value,
                    variant.microcode, mWorldFragmentMicrocodeBytes);
            };
            const float fogStart[4] = { mWorldFrameState.fogStart, 0.f, 0.f, 0.f };
            const float fogScale[4] = { mWorldFrameState.fogScale, 0.f, 0.f, 0.f };
            const auto fogColor = Renderer::worldFragmentFogColor(key, mWorldFrameState);
            const float shadowDistance[4]
                = { mWorldFrameState.maximumShadowDistance, 0.f, 0.f, 0.f };
            const float shadowFade[4]
                = { mWorldFrameState.shadowFadeStart, 0.f, 0.f, 0.f };
            const float shadowBias[4]
                = { mWorldFrameState.shadowDepthBias, 0.f, 0.f, 0.f };
            const float shadowSign[4]
                = { mWorldFrameState.shadowCompareSign, 0.f, 0.f, 0.f };
            const float shadowContribution[4]
                = { mShadowSamplingEnabled ? 1.f : 0.f, 0.f, 0.f, 0.f };
            const float alphaRef[4] = { packet.alphaRef, 0.f, 0.f, 0.f };
            const float alphaTest[4]
                = { packet.alphaTest ? 1.f : 0.f, 0.f, 0.f, 0.f };
            constexpr float DiagnosticAmbientFloor[4]
                = { 0.f, 1.f, 0.f, 1.f };
            const bool diagnosticCpuPatchedAmbientFloor
                = singlePlayerWorldDiagnosticCpuPatchedAmbientFloorEnabled();
            const bool diagnosticAmbientFloor
                = singlePlayerWorldDiagnosticAmbientFloorFragmentEnabled();
            const float* const ambientFloor
                = diagnosticAmbientFloor || diagnosticCpuPatchedAmbientFloor
                ? DiagnosticAmbientFloor
                : mWorldFrameState.globalAmbient.data();
            if (diagnosticAmbientFloor)
            {
                static bool reported = false;
                if (!reported)
                {
                    std::printf(
                        "OPENMW_PS3_WORLDLIT_FRAGMENT_CONSTANT schema=1 "
                        "ambient_floor=0x00000000,0x3f800000,0x00000000,"
                        "0x3f800000 texcoord1_dependency=0\n");
                    std::fflush(stdout);
                    reported = true;
                }
            }
            if (!setFragment(mFogColor, fogColor.data())
                || !setFragment(mFogStart, fogStart)
                || !setFragment(mFogScale, fogScale)
                || !setFragment(mMaximumShadowDistance, shadowDistance)
                || !setFragment(mShadowFadeStart, shadowFade)
                || !setFragment(mShadowDepthBias, shadowBias)
                || !setFragment(mShadowCompareSign, shadowSign)
                || !setFragment(mShadowContribution, shadowContribution)
                || !setFragment(mAlphaRef, alphaRef)
                || !setFragment(mAlphaTestEnabled, alphaTest)
                || !setFragment(mAmbientFloor, ambientFloor))
                return false;
            __asm__ volatile("sync" : : : "memory");
            if (diagnosticCpuPatchedAmbientFloor)
            {
                const bool localReadback = fragmentConstantMatches(
                    mFragmentProgram, mAmbientFloor, ambientFloor,
                    variant.microcode, mWorldFragmentMicrocodeBytes);
                const rsxConstOffsetTable* const offsets
                    = rsxFragmentProgramGetConstOffsetTable(
                        mFragmentProgram, mAmbientFloor->index);
                static bool reported = false;
                if (!reported)
                {
                    std::printf(
                        "OPENMW_PS3_WORLDLIT_FRAGMENT_CONSTANT_PATH schema=1 "
                        "path=epoch_cpu_patch sync=1 occurrences=%u "
                        "local_readback=%u ambient_floor=0x00000000,"
                        "0x3f800000,0x00000000,0x3f800000 "
                        "expected_color=white\n",
                        static_cast<unsigned int>(
                            offsets != nullptr ? offsets->num : 0),
                        localReadback ? 1U : 0U);
                    std::fflush(stdout);
                    reported = true;
                }
                if (!localReadback)
                    return false;
            }
            variant.key = key;
            variant.prepared = true;
        }

        auto& diagnostic = Renderer::nearbyRenderDiagnostic;
        if (diagnostic.enabled.load() && diagnostic.active.load())
        {
            // Three opt-in observations: ordinary fog, first additive fog,
            // and ordinary fog selected after an additive draw. Reading the
            // immutable local microcode also checks every patched occurrence.
            static std::atomic<std::uint32_t> observed { 0 };
            const auto before = observed.load();
            const std::uint32_t phase = key.additiveFog ? 2U : ((before & 2U) != 0 ? 4U : 1U);
            if ((before & phase) == 0 && (observed.fetch_or(phase) & phase) == 0)
            {
                const auto fog = Renderer::worldFragmentFogColor(key, mWorldFrameState);
                const auto& variant = variants[selected];
                const bool matched = fragmentConstantMatches(mFragmentProgram, mFogColor, fog.data(),
                    variant.microcode, mWorldFragmentMicrocodeBytes);
                std::printf("OPENMW_PS3_WP1319_WORLD_FOG_VARIANT schema=1 phase=%u frame=%u "
                    "epoch=%u slot=%u offset=%u additive_fog=%u alpha_test=%u alpha_ref=%.6f "
                    "fog_r=%.6f fog_g=%.6f fog_b=%.6f weather_r=%.6f weather_g=%.6f weather_b=%.6f "
                    "local_readback=%u\n", phase, diagnostic.frame.load(),
                    static_cast<unsigned int>(mActiveWorldFragmentEpoch), static_cast<unsigned int>(selected),
                    variant.offset, key.additiveFog ? 1U : 0U, key.alphaTest ? 1U : 0U, key.alphaRef,
                    fog[0], fog[1], fog[2], mWorldFrameState.fogColor[0], mWorldFrameState.fogColor[1],
                    mWorldFrameState.fogColor[2], matched ? 1U : 0U);
                std::fflush(stdout);
            }
        }

        if (mBoundWorldFragmentVariant != selected)
        {
            const WorldFragmentVariant& variant = variants[selected];
            rsxLoadFragmentProgramLocation(
                mContext, mFragmentProgram, variant.offset, GCM_LOCATION_RSX);
            mBoundWorldFragmentVariant = selected;
        }
        return true;
    }

    bool RsxNativeWorldBackend::submitTerrainBase(
        const Renderer::NativeDrawPacket& packet)
    {
        const Wp1100TerrainOutputMode wp1100Mode = wp1100TerrainOutputMode();
        const bool wp1101ConstantMagenta
            = wp1101TerrainConstantMagentaEnabled();
        const Wp1102TerrainTextureMode wp1102Mode
            = wp1102TerrainTextureMode();
        const bool blendLayer
            = packet.program == ShaderPack::ProgramId::TerrainBlend;
        const bool weightedBase = blendLayer
            && packet.blendMode == Renderer::NativeBlendMode::WeightedReplace;
        const bool baseLayer
            = packet.program == ShaderPack::ProgramId::TerrainBase;
        const GeometryResource* geometryResource = geometry(packet.geometry);
        const TextureResource* textureResource = texture(packet.texture);
        const TextureResource* blendTextureResource
            = blendLayer ? texture(packet.blendTexture) : nullptr;
        const Renderer::NativeViewport viewport = packet.viewport.enabled
            ? packet.viewport
            : Renderer::NativeViewport { 0, 0, mFrameWidth, mFrameHeight, true };
        const bool viewportInBounds = viewport.width != 0 && viewport.height != 0
            && viewport.x <= mFrameWidth && viewport.y <= mFrameHeight
            && viewport.width <= mFrameWidth - viewport.x
            && viewport.height <= mFrameHeight - viewport.y;
        const bool scissorInBounds = !packet.scissor.enabled
            || (packet.scissor.width != 0 && packet.scissor.height != 0
                && packet.scissor.x <= mFrameWidth
                && packet.scissor.y <= mFrameHeight
                && packet.scissor.width <= mFrameWidth - packet.scissor.x
                && packet.scissor.height <= mFrameHeight - packet.scissor.y);
        if (!mInitialized || !mFrameActive || mShadowCascadeActive
            || wp1100Mode == Wp1100TerrainOutputMode::Conflict
            || wp1102Mode == Wp1102TerrainTextureMode::Conflict
            || (wp1101ConstantMagenta
                && wp1102Mode != Wp1102TerrainTextureMode::Disabled)
            || (!baseLayer && !blendLayer)
            || geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned || packet.count == 0
            || packet.count % 3U != 0
            || packet.lightCount > packet.lights.size()
            || packet.alphaTest
            || (baseLayer
                && packet.blendMode != Renderer::NativeBlendMode::Disabled)
            || (blendLayer
                && (blendTextureResource == nullptr
                    || !blendTextureResource->owned
                    || packet.blendMode != (weightedBase
                        ? Renderer::NativeBlendMode::WeightedReplace : Renderer::NativeBlendMode::Additive)
                    || !packet.depthTest || !packet.depthWrite
                    || packet.depthCompare != (weightedBase
                        ? Renderer::DepthCompare::LessOrEqual : Renderer::DepthCompare::Equal)))
            || packet.shadowTextureCount != 0
            || packet.depthNear < 0.f || packet.depthFar > 1.f
            || packet.depthNear > packet.depthFar
            || (packet.indexed && (geometryResource->indices == nullptr
                || packet.first > geometryResource->indexCount
                || packet.count > geometryResource->indexCount - packet.first))
            || (!packet.indexed && (packet.first > geometryResource->vertexCount
                || packet.count > geometryResource->vertexCount - packet.first))
            || !viewportInBounds || !scissorInBounds)
        {
            rejectDraw();
            return false;
        }

        // Restore every packet's channels, including after a depth-only draw.
        rsxSetColorMask(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
            GCM_COLOR_MASK_R, GCM_COLOR_MASK_G, GCM_COLOR_MASK_B, GCM_COLOR_MASK_A));

        const auto remainingWords = static_cast<std::uint32_t>(
            std::max<std::ptrdiff_t>(0, mContext->end - mContext->current));
        if (remainingWords < SubmissionPacketHeadroomWords)
        {
            if (rsxContextCallback(mContext, SubmissionPacketHeadroomWords) != 0)
            {
                rejectDraw();
                return false;
            }
            ++mStats.packetBoundaryRotations;
        }

        TerrainFragmentEpoch& fragment
            = blendLayer
                ? mTerrainBlendFragmentEpochs[mActiveWorldFragmentEpoch]
                : mTerrainFragmentEpochs[mActiveWorldFragmentEpoch];
        rsxVertexProgram* const terrainVertexProgram = blendLayer
            ? mTerrainBlendVertexProgram : mTerrainVertexProgram;
        rsxFragmentProgram* const terrainFragmentProgram = blendLayer
            ? mTerrainBlendFragmentProgram : mTerrainFragmentProgram;
        void* const terrainVertexMicrocode = blendLayer
            ? mTerrainBlendVertexMicrocode : mTerrainVertexMicrocode;
        rsxProgramConst* const terrainFogColor = blendLayer
            ? mTerrainBlendFogColor : mTerrainFogColor;
        rsxProgramConst* const terrainFogStart = blendLayer
            ? mTerrainBlendFogStart : mTerrainFogStart;
        rsxProgramConst* const terrainFogScale = blendLayer
            ? mTerrainBlendFogScale : mTerrainFogScale;
        const std::size_t terrainFragmentMicrocodeBytes = blendLayer
            ? mTerrainBlendFragmentMicrocodeBytes
            : mTerrainFragmentMicrocodeBytes;
        rsxProgramAttrib* const terrainPositionAttribute = blendLayer
            ? mTerrainBlendPositionAttribute : mTerrainPositionAttribute;
        rsxProgramAttrib* const terrainNormalAttribute = blendLayer
            ? mTerrainBlendNormalAttribute : mTerrainNormalAttribute;
        rsxProgramAttrib* const terrainTexcoordAttribute = blendLayer
            ? mTerrainBlendTexcoordAttribute : mTerrainTexcoordAttribute;
        rsxProgramAttrib* const terrainColorAttribute = blendLayer
            ? mTerrainBlendColorAttribute : mTerrainColorAttribute;
        rsxProgramAttrib* const terrainDiffuseSampler = blendLayer
            ? mTerrainBlendDiffuseSampler : mTerrainDiffuseSampler;
        rsxFragmentProgram* selectedTerrainFragmentProgram
            = terrainFragmentProgram;
        std::uint32_t selectedTerrainFragmentOffset = fragment.offset;
        rsxProgramAttrib* selectedTerrainDiffuseSampler
            = terrainDiffuseSampler;
        if (baseLayer
            && wp1102Mode == Wp1102TerrainTextureMode::FixedUv)
        {
            selectedTerrainFragmentProgram
                = mDiagnosticTerrainFixedUvFragmentProgram;
            selectedTerrainFragmentOffset
                = mDiagnosticTerrainFixedUvFragmentMicrocodeOffset;
            selectedTerrainDiffuseSampler
                = mDiagnosticTerrainFixedUvDiffuseSampler;
        }
        else if (baseLayer
            && wp1102Mode == Wp1102TerrainTextureMode::InterpolatedUv)
        {
            selectedTerrainFragmentProgram
                = mDiagnosticTerrainInterpolatedUvFragmentProgram;
            selectedTerrainFragmentOffset
                = mDiagnosticTerrainInterpolatedUvFragmentMicrocodeOffset;
            selectedTerrainDiffuseSampler
                = mDiagnosticTerrainInterpolatedUvDiffuseSampler;
        }
        rsxProgramConst* const terrainModelViewProjection = blendLayer
            ? mTerrainBlendModelViewProjection : mTerrainModelViewProjection;
        rsxProgramConst* const terrainModelView = blendLayer
            ? mTerrainBlendModelView : mTerrainModelView;
        rsxProgramConst* const terrainTextureMatrix = blendLayer
            ? mTerrainBlendTextureMatrix : mTerrainTextureMatrix;
        const auto& terrainLightPosition = blendLayer
            ? mTerrainBlendLightPosition : mTerrainLightPosition;
        const auto& terrainLightAmbient = blendLayer
            ? mTerrainBlendLightAmbient : mTerrainLightAmbient;
        const auto& terrainLightDiffuse = blendLayer
            ? mTerrainBlendLightDiffuse : mTerrainLightDiffuse;
        const auto& terrainLightSpecular = blendLayer
            ? mTerrainBlendLightSpecular : mTerrainLightSpecular;
        const auto& terrainLightAttenuation = blendLayer
            ? mTerrainBlendLightAttenuation : mTerrainLightAttenuation;
        rsxProgramConst* const terrainPointLightCount = blendLayer
            ? mTerrainBlendPointLightCount : mTerrainPointLightCount;
        rsxProgramConst* const terrainMaterialEmission = blendLayer
            ? mTerrainBlendMaterialEmission : mTerrainMaterialEmission;
        rsxProgramConst* const terrainMaterialSpecular = blendLayer
            ? mTerrainBlendMaterialSpecular : mTerrainMaterialSpecular;
        rsxProgramConst* const terrainMaterialShininess = blendLayer
            ? mTerrainBlendMaterialShininess : mTerrainMaterialShininess;
        rsxProgramConst* const terrainGlobalAmbient = blendLayer
            ? mTerrainBlendGlobalAmbient : mTerrainGlobalAmbient;
        if (fragment.microcode == nullptr || fragment.offset == 0)
        {
            rejectDraw();
            return false;
        }
        if (!fragment.prepared)
        {
            const float fogStart[4]
                = { mWorldFrameState.fogStart, 0.f, 0.f, 0.f };
            const float fogScale[4]
                = { mWorldFrameState.fogScale, 0.f, 0.f, 0.f };
            if (!patchFragmentConstant(terrainFragmentProgram,
                    terrainFogColor, mWorldFrameState.fogColor.data(),
                    fragment.microcode, terrainFragmentMicrocodeBytes)
                || !patchFragmentConstant(terrainFragmentProgram,
                    terrainFogStart, fogStart, fragment.microcode,
                    terrainFragmentMicrocodeBytes)
                || !patchFragmentConstant(terrainFragmentProgram,
                    terrainFogScale, fogScale, fragment.microcode,
                    terrainFragmentMicrocodeBytes))
            {
                rejectDraw();
                return false;
            }
            __asm__ volatile("sync" : : : "memory");
            fragment.prepared = true;
        }

        const float viewportScale[4] = {
            static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(viewport.height) * -0.5f,
            (packet.depthFar - packet.depthNear) * 0.5f,
            0.f,
        };
        const float viewportOffset[4] = {
            static_cast<float>(viewport.x)
                + static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(mFrameHeight - viewport.y - viewport.height)
                + static_cast<float>(viewport.height) * 0.5f,
            (packet.depthFar + packet.depthNear) * 0.5f,
            0.f,
        };
        rsxSetViewport(mContext, viewport.x,
            static_cast<std::uint16_t>(
                mFrameHeight - viewport.y - viewport.height),
            viewport.width, viewport.height, packet.depthNear,
            packet.depthFar, viewportScale, viewportOffset);
        if (packet.scissor.enabled)
        {
            rsxSetScissor(mContext, packet.scissor.x,
                static_cast<std::uint16_t>(mFrameHeight
                    - packet.scissor.y - packet.scissor.height),
                packet.scissor.width, packet.scissor.height);
        }
        else
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        rsxSetDepthTestEnable(mContext,
            packet.depthTest ? GCM_TRUE : GCM_FALSE);
        rsxSetDepthWriteEnable(mContext,
            packet.depthWrite ? GCM_TRUE : GCM_FALSE);
        rsxSetDepthFunc(mContext, depthFunction(packet.depthCompare));
        rsxSetFrontFace(mContext,
            packet.frontWinding == Renderer::FrontWinding::Clockwise
                ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
        if (packet.cullMode == Renderer::CullMode::FrontAndBack)
        {
            acceptDraw(packet.program);
            return true;
        }
        if (packet.cullMode == Renderer::CullMode::None)
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
        else
        {
            rsxSetCullFace(mContext,
                packet.cullMode == Renderer::CullMode::Front
                    ? GCM_CULL_FRONT : GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
        }
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        if (blendLayer)
        {
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            const auto destination = weightedBase ? GCM_ZERO : GCM_ONE;
            rsxSetBlendFunc(mContext,
                GCM_SRC_ALPHA, destination, GCM_SRC_ALPHA, destination);
            rsxSetBlendEnable(mContext, GCM_TRUE);
        }
        else
            rsxSetBlendEnable(mContext, GCM_FALSE);

        mHaveConstantState = false;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        rsxLoadVertexProgram(mContext,
            terrainVertexProgram, terrainVertexMicrocode);
        if (baseLayer && wp1101ConstantMagenta)
        {
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticConstantMagentaFragmentProgram,
                mDiagnosticConstantMagentaFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
        }
        else
        {
            rsxLoadFragmentProgramLocation(mContext,
                selectedTerrainFragmentProgram,
                selectedTerrainFragmentOffset, GCM_LOCATION_RSX);
        }

        const std::array<float, 16> modelViewProjection
            = multiply(packet.projection, packet.modelView);
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainModelViewProjection, modelViewProjection.data());
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainModelView, packet.modelView.data());
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainTextureMatrix, packet.textureMatrix.data());
        if (blendLayer)
        {
            rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                mTerrainBlendMapTextureMatrix,
                packet.blendTextureMatrix.data());
        }
        constexpr float Zero[4] = { 0.f, 0.f, 0.f, 0.f };
        constexpr float White[4] = { 1.f, 1.f, 1.f, 1.f };
        constexpr float SafeZeroDirection[4] = { 0.f, 0.f, 1.f, 0.f };
        for (std::size_t index = 0; index < packet.lights.size(); ++index)
        {
            const Renderer::NativeWorldLight* light
                = index < packet.lightCount ? &packet.lights[index] : nullptr;
            rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                terrainLightPosition[index],
                light != nullptr ? light->position.data()
                    : (index == 0 ? SafeZeroDirection : Zero));
            if (terrainLightAmbient[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                    terrainLightAmbient[index],
                    light != nullptr ? light->ambient.data() : Zero);
            }
            rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                terrainLightDiffuse[index],
                light != nullptr ? light->diffuse.data() : Zero);
            if (terrainLightSpecular[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                    terrainLightSpecular[index],
                    light != nullptr ? light->specular.data() : Zero);
            }
            if (terrainLightAttenuation[index] != nullptr)
            {
                rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
                    terrainLightAttenuation[index],
                    light != nullptr ? light->attenuation.data() : Zero);
            }
        }
        const float lightCount[4]
            = { static_cast<float>(packet.lightCount), 0.f, 0.f, 0.f };
        const float shininess[4]
            = { packet.material.shininess, 0.f, 0.f, 0.f };
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainPointLightCount, lightCount);
        const float* const materialEmission
            = wp1100Mode == Wp1100TerrainOutputMode::EmissionWhite
            ? White : packet.material.emission.data();
        const float* const globalAmbient
            = wp1100Mode == Wp1100TerrainOutputMode::AmbientWhite
            ? White : mWorldFrameState.globalAmbient.data();
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainMaterialEmission, materialEmission);
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainMaterialSpecular, packet.material.specular.data());
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainMaterialShininess, shininess);
        rsxSetVertexProgramParameter(mContext, terrainVertexProgram,
            terrainGlobalAmbient, globalAmbient);

        static bool wp1100Reported = false;
        if (!wp1100Reported && baseLayer
            && wp1100Mode != Wp1100TerrainOutputMode::Disabled)
        {
            std::printf(
                "OPENMW_PS3_WP1100_TERRAIN_OUTPUT_AB schema=1 mode=%s "
                "source_ambient=%.6f,%.6f,%.6f,%.6f "
                "upload_ambient=%.6f,%.6f,%.6f,%.6f "
                "source_emission=%.6f,%.6f,%.6f,%.6f "
                "upload_emission=%.6f,%.6f,%.6f,%.6f light_count=%u\n",
                wp1100TerrainOutputModeName(wp1100Mode),
                mWorldFrameState.globalAmbient[0],
                mWorldFrameState.globalAmbient[1],
                mWorldFrameState.globalAmbient[2],
                mWorldFrameState.globalAmbient[3], globalAmbient[0],
                globalAmbient[1], globalAmbient[2], globalAmbient[3],
                packet.material.emission[0], packet.material.emission[1],
                packet.material.emission[2], packet.material.emission[3],
                materialEmission[0], materialEmission[1],
                materialEmission[2], materialEmission[3],
                static_cast<unsigned int>(packet.lightCount));
            std::fflush(stdout);
            wp1100Reported = true;
        }

        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        if (!bindTexture(selectedTerrainDiffuseSampler, *textureResource,
                packet.wrapS, packet.wrapT, packet.minFilter,
                packet.magFilter, packet.maxAnisotropy, packet.lodBias))
        {
            rejectDraw();
            return false;
        }
        if (blendLayer
            && !bindTexture(mTerrainBlendMapSampler, *blendTextureResource,
                packet.blendWrapS, packet.blendWrapT,
                packet.blendMinFilter, packet.blendMagFilter,
                packet.blendMaxAnisotropy, packet.blendLodBias))
        {
            rejectDraw();
            return false;
        }
        const std::uint32_t vertexOffset = geometryResource->vertexOffset;
        constexpr std::uint32_t VertexStride
            = sizeof(Renderer::NativeWorldVertex);
        rsxBindVertexArrayAttrib(mContext,
            terrainPositionAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, position),
            VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext,
            terrainNormalAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, normal),
            VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext,
            terrainTexcoordAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord),
            VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext,
            terrainColorAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, color),
            VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        if (packet.indexed)
        {
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                geometryResource->indexOffset
                    + packet.first * sizeof(std::uint16_t),
                packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
        else
        {
            rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                packet.first, packet.count);
        }
        if (blendLayer)
            rsxSetBlendEnable(mContext, GCM_FALSE);
        rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        static bool reportedBase = false;
        static bool reportedBlend = false;
        static bool wp1303Reported = false;
        if (blendLayer && !wp1303Reported)
        {
            std::printf(
                "OPENMW_PS3_WP1303_TERRAIN_BLEND_BRANCH_FREE schema=1 "
                "point_slots=7 dynamic_branch=0 directional_specular=1 "
                "point_specular=0 blendmap=1 vertex_alpha=1 submitted=1\n");
            std::fflush(stdout);
            wp1303Reported = true;
        }
        if (baseLayer && !reportedBase)
        {
            std::printf(
                "OPENMW_PS3_WP968_TERRAIN_BASE_NATIVE schema=1 "
                "program=terrain_base opaque=1 blendmap=0 shadows=0 "
                "radial_fog=0 exponential_fog=0\n");
            std::fflush(stdout);
            reportedBase = true;
        }
        static bool wp1103Reported = false;
        if (baseLayer && !wp1103Reported)
        {
            std::printf(
                "OPENMW_PS3_WP1103_TERRAIN_BRANCH_FREE_LIGHTING schema=1 "
                "vertex_program=terrain_base point_slots=7 dynamic_branch=0 "
                "fragment_program=terrain_base release_default=1 submitted=1\n");
            std::fflush(stdout);
            wp1103Reported = true;
        }
        static bool wp1101Reported = false;
        if (baseLayer && wp1101ConstantMagenta && !wp1101Reported)
        {
            std::printf(
                "OPENMW_PS3_WP1101_TERRAIN_CONSTANT_FRAGMENT schema=1 "
                "program=diagnostic_constant_magenta inputs=0 constants=0 "
                "depth_test=%u depth_write=%u depth_compare=%u cull_mode=%u "
                "texture_bound=1 submitted=1\n",
                packet.depthTest ? 1U : 0U, packet.depthWrite ? 1U : 0U,
                static_cast<unsigned int>(packet.depthCompare),
                static_cast<unsigned int>(packet.cullMode));
            std::fflush(stdout);
            wp1101Reported = true;
        }
        static bool wp1102Reported = false;
        if (baseLayer
            && wp1102Mode != Wp1102TerrainTextureMode::Disabled
            && !wp1102Reported)
        {
            const char* const fragmentProgram
                = wp1102Mode == Wp1102TerrainTextureMode::FixedUv
                ? "diagnostic_terrain_fixed_uv"
                : (wp1102Mode == Wp1102TerrainTextureMode::InterpolatedUv
                        ? "diagnostic_terrain_interpolated_uv"
                        : "terrain_base");
            std::printf(
                "OPENMW_PS3_WP1102_TERRAIN_TEXTURE_PATH schema=1 mode=%s "
                "fragment_program=%s sampler_index=%u depth_test=%u "
                "depth_write=%u depth_compare=%u cull_mode=%u "
                "texture_bound=1 submitted=1\n",
                wp1102TerrainTextureModeName(wp1102Mode), fragmentProgram,
                static_cast<unsigned int>(selectedTerrainDiffuseSampler->index),
                packet.depthTest ? 1U : 0U, packet.depthWrite ? 1U : 0U,
                static_cast<unsigned int>(packet.depthCompare),
                static_cast<unsigned int>(packet.cullMode));
            std::fflush(stdout);
            wp1102Reported = true;
        }
        if (blendLayer && !reportedBlend)
        {
            std::printf(
                "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE schema=1 "
                "program=terrain_blend diffuse_unit=0 blendmap_unit=1 "
                "src=src_alpha dst=one depth=equal shadows=0 "
                "radial_fog=0 exponential_fog=0\n");
            std::fflush(stdout);
            reportedBlend = true;
        }
        acceptDraw(packet.program);
        return true;
    }

    bool RsxNativeWorldBackend::submitTerrainBlend(
        const Renderer::NativeDrawPacket& packet)
    {
        return submitTerrainBase(packet);
    }

    void RsxNativeWorldBackend::traceWp972RsxWorldDraw(
        const Renderer::NativeDrawPacket& packet) const
    {
        if (!wp972CameraPassSurfaceEnabled())
            return;
        struct DrawKey
        {
            Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
            std::array<float, 16> projection {};
        };
        constexpr std::size_t MaximumUniqueDraws = 128;
        static std::array<DrawKey, MaximumUniqueDraws> observed {};
        static std::size_t observedCount = 0;
        const auto duplicate = std::find_if(observed.begin(),
            observed.begin() + observedCount, [&packet](const DrawKey& key)
            {
                return key.geometry == packet.geometry
                    && key.projection == packet.projection;
            });
        if (duplicate != observed.begin() + observedCount
            || observedCount == observed.size())
        {
            return;
        }
        observed[observedCount++] = { packet.geometry, packet.projection };
        const bool perspective = std::fabs(packet.projection[15]) < 0.00001f;
        std::printf(
            "OPENMW_PS3_WP972_RSX_WORLD_DRAW schema=1 ordinal=%u "
            "geometry=%u projection=%s selected_program=world_lit "
            "shadow_active=%u active_cascade=%u surface=%s "
            "surface_index=%u surface_serial=%llu color_offset=%u "
            "color_pitch=%u depth_offset=%u depth_pitch=%u "
            "width=%u height=%u submitted=1\n",
            static_cast<unsigned int>(observedCount), packet.geometry,
            perspective ? "perspective" : "orthographic",
            mShadowCascadeActive ? 1U : 0U,
            mShadowCascadeActive
                ? static_cast<unsigned int>(mActiveShadowCascade) : 255U,
            observedSurfaceName(mObservedSurfaceKind),
            static_cast<unsigned int>(mObservedSurfaceIndex),
            static_cast<unsigned long long>(mObservedSurfaceSerial),
            mObservedSurfaceColorOffset, mObservedSurfaceColorPitch,
            mObservedSurfaceDepthOffset, mObservedSurfaceDepthPitch,
            static_cast<unsigned int>(mObservedSurfaceWidth),
            static_cast<unsigned int>(mObservedSurfaceHeight));
        std::fflush(stdout);
    }

    bool RsxNativeWorldBackend::submitSky(
        const Renderer::NativeDrawPacket& packet)
    {
        const GeometryResource* const geometryResource
            = geometry(packet.geometry);
        const TextureResource* const textureResource
            = texture(packet.texture);
        const Renderer::NativeViewport viewport = packet.viewport.enabled
            ? packet.viewport
            : Renderer::NativeViewport { 0, 0, mFrameWidth, mFrameHeight, true };
        static const bool wp1138ManualCompositeEnabled
            = sentinelEnabled(Wp1138CloudManualCompositeSentinelPath);
        static const bool wp1180GradientCompositeEnabled
            = sentinelEnabled(Wp1180CloudGradientCompositeSentinelPath);
        const bool wp1138ManualCompositeRequested
            = wp1138ManualCompositeEnabled && packet.skyPass == 2;
        const bool wp1180GradientCompositeRequested
            = wp1180GradientCompositeEnabled && packet.skyPass == 2;
        const bool atmosphereManualFade = packet.skyPass == 0;
        const bool moonSkyPass = packet.skyPass == 3;
        const bool querySkyPass = packet.skyPass == 5;
        const bool glareSkyPass = packet.skyPass == 6;
        const bool earlyCelestial = packet.skyPass == 1 || packet.skyPass == 3
            || (packet.skyPass == 4 && packet.depthTest);
        const bool skyOverlay = glareSkyPass || (packet.skyPass == 4 && !packet.depthTest);
        const auto* maskResource = moonSkyPass ? texture(packet.blendTexture) : nullptr;
        auto* maskSampler = moonSkyPass && mSkyFragmentProgram != nullptr
            ? rsxFragmentProgramGetAttrib(mSkyFragmentProgram, "maskMap") : nullptr;
        const bool viewportInBounds = viewport.width != 0
            && viewport.height != 0 && viewport.x <= mFrameWidth
            && viewport.y <= mFrameHeight
            && viewport.width <= mFrameWidth - viewport.x
            && viewport.height <= mFrameHeight - viewport.y;
        const bool scissorInBounds = !packet.scissor.enabled
            || (packet.scissor.width != 0 && packet.scissor.height != 0
                && packet.scissor.x <= mFrameWidth
                && packet.scissor.y <= mFrameHeight
                && packet.scissor.width
                    <= mFrameWidth - packet.scissor.x
                && packet.scissor.height
                    <= mFrameHeight - packet.scissor.y);
        if (!mInitialized || !mFrameActive || mShadowCascadeActive
            || packet.program != ShaderPack::ProgramId::Sky
            || geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned || packet.count == 0
            || packet.count % 3U != 0
            || packet.skyPass > 6
            || (querySkyPass && packet.colorWriteMask != 0)
            || (moonSkyPass && (maskResource == nullptr || !maskResource->owned || maskSampler == nullptr))
            || !std::isfinite(packet.skyOpacity)
            || packet.skyOpacity < 0.f || packet.skyOpacity > 1.f
            || packet.depthTest == skyOverlay || packet.depthWrite
            || packet.depthCompare != Renderer::DepthCompare::LessOrEqual
            || (packet.skyPass == 0
                && packet.blendMode != Renderer::NativeBlendMode::Disabled)
            || (packet.skyPass != 0 && packet.blendMode != (moonSkyPass
                ? Renderer::NativeBlendMode::PremultipliedAlpha
                : glareSkyPass ? Renderer::NativeBlendMode::Additive : Renderer::NativeBlendMode::Alpha))
            || packet.alphaTest || packet.shadowTextureCount != 0
            || packet.depthNear < 0.f || packet.depthFar > 1.f
            || packet.depthNear > packet.depthFar
            || (packet.indexed && (geometryResource->indices == nullptr
                || packet.first > geometryResource->indexCount
                || packet.count
                    > geometryResource->indexCount - packet.first))
            || (!packet.indexed
                && (packet.first > geometryResource->vertexCount
                    || packet.count
                        > geometryResource->vertexCount - packet.first))
            || !viewportInBounds || !scissorInBounds
            || mSkyVertexProgram == nullptr || mSkyFragmentProgram == nullptr
            || mSkyVertexMicrocode == nullptr
            || mSkyFragmentMicrocode == nullptr
            || mSkyPositionAttribute == nullptr
            || mSkyTexcoordAttribute == nullptr || mSkyColorAttribute == nullptr
            || mSkyDiffuseSampler == nullptr
            || mSkyModelViewProjection == nullptr
            || mSkyTextureMatrix == nullptr
            || mSkyMaterialEmission == nullptr || mSkyFogColor == nullptr
            || mSkyParameters == nullptr)
        {
            rejectDraw();
            return false;
        }
        if (packet.skyPass == 0)
        {
            mSkyAtmosphereBackground = packet.material.emission;
            mHaveSkyAtmosphereBackground = true;
        }
        const bool wp1138ManualComposite = wp1138ManualCompositeRequested
            && mHaveSkyAtmosphereBackground;
        const bool wp1180GradientComposite = wp1180GradientCompositeRequested
            && mHaveSkyAtmosphereBackground;

        // Restore every packet's channels, including after a depth-only draw.
        rsxSetColorMask(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
            GCM_COLOR_MASK_R, GCM_COLOR_MASK_G, GCM_COLOR_MASK_B, GCM_COLOR_MASK_A));

        const auto remainingWords = static_cast<std::uint32_t>(
            std::max<std::ptrdiff_t>(0, mContext->end - mContext->current));
        if (remainingWords < SubmissionPacketHeadroomWords)
        {
            if (rsxContextCallback(
                    mContext, SubmissionPacketHeadroomWords) != 0)
            {
                rejectDraw();
                return false;
            }
            ++mStats.packetBoundaryRotations;
        }

        const float viewportScale[4] = {
            static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(viewport.height) * -0.5f,
            (packet.depthFar - packet.depthNear) * 0.5f,
            0.f,
        };
        const float viewportOffset[4] = {
            static_cast<float>(viewport.x)
                + static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(mFrameHeight - viewport.y - viewport.height)
                + static_cast<float>(viewport.height) * 0.5f,
            (packet.depthFar + packet.depthNear) * 0.5f,
            0.f,
        };
        rsxSetViewport(mContext, viewport.x,
            static_cast<std::uint16_t>(
                mFrameHeight - viewport.y - viewport.height),
            viewport.width, viewport.height, packet.depthNear,
            packet.depthFar, viewportScale, viewportOffset);
        if (packet.scissor.enabled)
        {
            rsxSetScissor(mContext, packet.scissor.x,
                static_cast<std::uint16_t>(mFrameHeight
                    - packet.scissor.y - packet.scissor.height),
                packet.scissor.width, packet.scissor.height);
        }
        else
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        // Celestial draws are in the background bin. Each eye draws its world
        // after this bin, so the world supplies occlusion without an eye-local depth dependency.
        rsxSetDepthTestEnable(mContext, packet.depthTest && !earlyCelestial ? GCM_TRUE : GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);
        rsxSetDepthFunc(mContext, GCM_LEQUAL);
        rsxSetFrontFace(mContext,
            packet.frontWinding == Renderer::FrontWinding::Clockwise
                ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
        if (packet.cullMode == Renderer::CullMode::FrontAndBack)
        {
            acceptDraw(packet.program);
            return true;
        }
        if (packet.cullMode == Renderer::CullMode::None)
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
        else
        {
            rsxSetCullFace(mContext,
                packet.cullMode == Renderer::CullMode::Front
                    ? GCM_CULL_FRONT : GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
        }
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        if (wp1138ManualComposite || wp1180GradientComposite
            || atmosphereManualFade || querySkyPass
            || packet.blendMode == Renderer::NativeBlendMode::Disabled)
            rsxSetBlendEnable(mContext, GCM_FALSE);
        else
        {
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            const std::uint16_t source = moonSkyPass ? GCM_ONE : GCM_SRC_ALPHA;
            const std::uint16_t destination = glareSkyPass ? GCM_ONE : GCM_ONE_MINUS_SRC_ALPHA;
            rsxSetBlendFunc(mContext, source, destination, source, destination);
            rsxSetBlendEnable(mContext, GCM_TRUE);
        }

        mHaveConstantState = false;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        rsxLoadVertexProgram(
            mContext, mSkyVertexProgram, mSkyVertexMicrocode);
        rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
            mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
        const std::array<float, 16> modelViewProjection
            = multiply(packet.projection, packet.modelView);
        rsxSetVertexProgramParameter(mContext, mSkyVertexProgram,
            mSkyModelViewProjection, modelViewProjection.data());
        rsxSetVertexProgramParameter(mContext, mSkyVertexProgram,
            mSkyTextureMatrix, packet.textureMatrix.data());
        rsxSetVertexProgramParameter(mContext, mSkyVertexProgram,
            mSkyMaterialEmission, (moonSkyPass ? packet.material.diffuse : packet.material.emission).data());
        std::array<float, 4> skyFogColor = moonSkyPass ? packet.material.ambient : mWorldFrameState.fogColor;
        if (wp1138ManualComposite || wp1180GradientComposite)
            skyFogColor[3] = mSkyAtmosphereBackground[2];
        rsxSetVertexProgramParameter(mContext, mSkyVertexProgram,
            mSkyFogColor, skyFogColor.data());
        float skyMode = packet.skyPass == 2
            ? (wp1180GradientComposite ? 3.f
                : (wp1138ManualComposite ? 2.f : 1.f))
            : 0.f;
        if (atmosphereManualFade)
            skyMode = -1.f;
        else if (packet.skyPass == 1)
            skyMode = 4.f;
        else if (moonSkyPass)
            skyMode = 5.f;
        else if (packet.skyPass == 4)
            skyMode = 6.f;
        else if (querySkyPass)
            skyMode = 7.f;
        else if (glareSkyPass)
            skyMode = 8.f;
        const std::array<float, 4> skyParameters = {
            skyMode,
            (packet.skyPass == 4 || glareSkyPass) ? packet.material.diffuse[3] : packet.skyOpacity,
            packet.skyPass == 1 ? packet.material.diffuse[3] * 2.f
                : ((wp1138ManualComposite || wp1180GradientComposite)
                    ? mSkyAtmosphereBackground[0] : 0.f),
            (wp1138ManualComposite || wp1180GradientComposite)
                ? mSkyAtmosphereBackground[1] : 0.f,
        };
        rsxSetVertexProgramParameter(mContext, mSkyVertexProgram,
            mSkyParameters, skyParameters.data());
        if (wp1138ManualComposite)
        {
            static bool logged = false;
            if (!logged)
            {
                logged = true;
                std::printf(
                    "OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE schema=1 "
                    "enabled=1 sky_pass=2 surface=x8r8g8b8 "
                    "hardware_blend=disabled background=atmosphere_pass0 "
                    "fog_horizon_fade=preserved "
                    "world_depth_occlusion=preserved\n");
                std::fflush(stdout);
            }
        }
        if (wp1180GradientComposite)
        {
            static bool logged = false;
            if (!logged)
            {
                logged = true;
                std::printf(
                    "OPENMW_PS3_WP1180_CLOUD_GRADIENT_COMPOSITE schema=1 "
                    "enabled=1 release_default=0 sky_pass=2 "
                    "surface=x8r8g8b8 hardware_blend=disabled "
                    "background=per_fragment_wp1141_atmosphere_fade "
                    "source_rgb=desktop_cloud_formula "
                    "source_alpha=texture_times_vertex_times_opacity "
                    "world_depth_occlusion=preserved\n");
                std::fflush(stdout);
            }
        }
        if (atmosphereManualFade)
        {
            static bool logged = false;
            if (!logged)
            {
                logged = true;
                std::printf(
                    "OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE schema=1 "
                    "release_default=1 sky_pass=0 surface=x8r8g8b8 "
                    "hardware_blend=disabled background=fog_clear "
                    "alpha=pass_color emission_alpha=normalized_one "
                    "desktop_contract=wp1124 "
                    "world_depth_occlusion=preserved\n");
                std::fflush(stdout);
            }
        }

        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        if (!bindTexture(mSkyDiffuseSampler, *textureResource,
                packet.wrapS, packet.wrapT, packet.minFilter,
                packet.magFilter, packet.maxAnisotropy, packet.lodBias)
            || (moonSkyPass && !bindTexture(maskSampler, *maskResource,
                packet.blendWrapS, packet.blendWrapT, packet.blendMinFilter,
                packet.blendMagFilter, packet.blendMaxAnisotropy, packet.blendLodBias)))
        {
            rejectDraw();
            return false;
        }

        const std::uint32_t vertexOffset = geometryResource->vertexOffset;
        constexpr std::uint32_t VertexStride
            = sizeof(Renderer::NativeWorldVertex);
        rsxBindVertexArrayAttrib(mContext, mSkyPositionAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, position),
            VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mSkyTexcoordAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord),
            VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mSkyColorAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, color),
            VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        const auto drawSky = [&]
        {
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(
                    mContext, GCM_TYPE_TRIANGLES, packet.first, packet.count);
            }
        };
        if (querySkyPass)
        {
            const volatile auto* visible = gcmGetReportDataAddress(SunVisibleReport);
            const volatile auto* total = gcmGetReportDataAddress(SunTotalReport);
            if (!visible || !total)
                return false;
            const auto visibleTimestamp = visible->timer;
            const auto totalTimestamp = total->timer;
            if (sunQuery.pending)
            {
                if (visibleTimestamp == sunQuery.visibleTimestamp || totalTimestamp == sunQuery.totalTimestamp)
                    return true;
                const auto visibleCount = gcmGetReport(GCM_ZPASS_PIXEL_CNT, SunVisibleReport);
                const auto totalCount = gcmGetReport(GCM_ZPASS_PIXEL_CNT, SunTotalReport);
                Renderer::sunVisibleRatio.store(totalCount == 0 ? 0.f
                    : static_cast<float>(std::min(visibleCount, totalCount)) / totalCount,
                    std::memory_order_relaxed);
            }
            sunQuery = { visibleTimestamp, totalTimestamp, true };

            // Both draws use the same alpha threshold and viewport. Only the
            // depth comparison changes. The reports are consumed asynchronously.
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetColorMask(mContext, 0);
            rsxSetAlphaFunc(mContext, GCM_GREATER, 204);
            rsxSetAlphaTestEnable(mContext, GCM_TRUE);
            rsxSetZPixelCountEnable(mContext, GCM_TRUE);
            rsxSetClearReport(mContext, GCM_ZPASS_PIXEL_CNT);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            rsxSetReport(mContext, GCM_ZPASS_PIXEL_CNT, SunVisibleReport);
            rsxSetClearReport(mContext, GCM_ZPASS_PIXEL_CNT);
            rsxSetDepthFunc(mContext, GCM_ALWAYS);
            drawSky();
            rsxSetReport(mContext, GCM_ZPASS_PIXEL_CNT, SunTotalReport);
            rsxSetZPixelCountEnable(mContext, GCM_FALSE);
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            acceptDraw(packet.program);
            return true;
        }
        if (earlyCelestial || skyOverlay)
        {
            // The flash sprite has transparent padding. Avoid writing its
            // rectangular footprint even when the display surface drops alpha.
            const bool texturedSun = packet.skyPass == 4;
            if (texturedSun)
            {
                rsxSetAlphaFunc(mContext, GCM_GREATER, 0);
                rsxSetAlphaTestEnable(mContext, GCM_TRUE);
            }
            drawSky();
            if (texturedSun)
                rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            acceptDraw(packet.program);
            return true;
        }
        static const bool wp1006Enabled
            = sentinelEnabled(Wp1006CloudFrozenPixelAbSentinelPath);
        static const bool wp1007Enabled
            = sentinelEnabled(Wp1007CloudCullDisabledAbSentinelPath);
        static const bool wp1008Enabled
            = sentinelEnabled(Wp1008CloudDepthDisabledAbSentinelPath);
        static const bool wp1010Enabled
            = sentinelEnabled(Wp1010CloudDepthCensusSentinelPath);
        static const bool wp1011Enabled
            = sentinelEnabled(Wp1011CloudWposDepthSentinelPath);
        static const bool wp1012Enabled
            = sentinelEnabled(Wp1012CloudWposDepthCenteredSentinelPath);
        static const bool wp1013Enabled
            = sentinelEnabled(Wp1013CloudDepthCompareAtlasSentinelPath);
        static const bool wp1014Enabled
            = sentinelEnabled(Wp1014CloudFragmentDepthBlendAtlasSentinelPath);
        static const bool wp1015Enabled
            = sentinelEnabled(Wp1015CloudLateDepthReassertSentinelPath);
        static const bool wp1017Enabled
            = sentinelEnabled(Wp1017CloudPassiveContributionSentinelPath);
        static const bool wp1019Enabled
            = sentinelEnabled(Wp1019CloudFragmentInputsSentinelPath);
        static const bool wp1020Enabled
            = sentinelEnabled(Wp1020CloudFinalOutputSentinelPath);
        static const bool wp1021Enabled
            = sentinelEnabled(Wp1021CloudLateBlendReassertSentinelPath);
        static const bool wp1022Enabled
            = sentinelEnabled(Wp1022CloudProductionAlphaSentinelPath);
        static const bool wp1023Enabled
            = sentinelEnabled(Wp1023CloudA8BlendSentinelPath);
        static const bool wp1024Enabled
            = sentinelEnabled(Wp1024CloudA8RebindSentinelPath);
        static const bool wp1026Enabled
            = sentinelEnabled(Wp1026CloudPassiveA8SentinelPath);
        static const bool wp1027Enabled
            = sentinelEnabled(Wp1027CloudFinishOnlyA8SentinelPath);
        static const bool wp1029ControlEnabled
            = sentinelEnabled(Wp1029CloudFinishMatchedControlSentinelPath);
        static const bool wp1029VariantEnabled
            = sentinelEnabled(Wp1029CloudFinishMatchedVariantSentinelPath);
        static const bool wp1030ControlEnabled
            = sentinelEnabled(Wp1030CloudFinishSilentControlSentinelPath);
        static const bool wp1030VariantEnabled
            = sentinelEnabled(Wp1030CloudFinishSilentVariantSentinelPath);
        static const bool wp1105Enabled
            = sentinelEnabled(Wp1105AtmospherePassiveContributionSentinelPath);
        static const bool wp1106Enabled
            = sentinelEnabled(Wp1106AtmosphereFrontFaceAbSentinelPath);
        static const bool wp1107Enabled
            = sentinelEnabled(Wp1107AtmosphereDepthBlendAtlasSentinelPath);
        static const bool wp1108Enabled
            = sentinelEnabled(Wp1108AtmosphereCullShaderAtlasSentinelPath);
        static bool wp1006Completed = false;
        static bool wp1007Completed = false;
        static bool wp1008Completed = false;
        static bool wp1010Completed = false;
        static bool wp1011Completed = false;
        static bool wp1012Completed = false;
        static bool wp1013Completed = false;
        static bool wp1014Completed = false;
        static bool wp1015Completed = false;
        static bool wp1017Completed = false;
        static bool wp1019Completed = false;
        static bool wp1020Completed = false;
        static bool wp1021Completed = false;
        static bool wp1022Completed = false;
        static bool wp1023Completed = false;
        static bool wp1024Completed = false;
        static bool wp1026Completed = false;
        static bool wp1027Completed = false;
        static bool wp1029Completed = false;
        static bool wp1030Completed = false;
        static bool wp1105Completed = false;
        static bool wp1106Completed = false;
        static bool wp1107Completed = false;
        static bool wp1108Completed = false;
        if (wp1024Enabled && !wp1024Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1024Completed = true;
            std::printf(
                "OPENMW_PS3_WP1024_CLOUD_A8_REBIND schema=1 enabled=1\n");
            std::fflush(stdout);

            const auto bindObservedMainSurface
                = [&](const std::uint8_t colorFormat)
            {
                gcmSurface surface {};
                surface.colorFormat = colorFormat;
                surface.colorTarget = GCM_SURFACE_TARGET_0;
                surface.colorLocation[0] = GCM_LOCATION_RSX;
                surface.colorOffset[0] = mObservedSurfaceColorOffset;
                surface.colorPitch[0] = mObservedSurfaceColorPitch;
                for (std::uint32_t attachment = 1; attachment < 4; ++attachment)
                {
                    surface.colorLocation[attachment] = GCM_LOCATION_RSX;
                    surface.colorOffset[attachment] = 0;
                    surface.colorPitch[attachment] = 64;
                }
                surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
                surface.depthLocation = GCM_LOCATION_RSX;
                surface.depthOffset = mObservedSurfaceDepthOffset;
                surface.depthPitch = mObservedSurfaceDepthPitch;
                surface.type = GCM_SURFACE_TYPE_LINEAR;
                surface.antiAlias = GCM_SURFACE_CENTER_1;
                surface.width = mObservedSurfaceWidth;
                surface.height = mObservedSurfaceHeight;
                surface.x = 0;
                surface.y = 0;
                rsxSetSurface(mContext, &surface);
            };
            const auto setSourceScissor = [&]
            {
                if (packet.scissor.enabled)
                {
                    rsxSetScissor(mContext, packet.scissor.x,
                        static_cast<std::uint16_t>(mFrameHeight
                            - packet.scissor.y - packet.scissor.height),
                        packet.scissor.width, packet.scissor.height);
                }
                else
                    rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            };
            const auto setExactProductionBlendState = [&]
            {
                rsxSetDepthWriteEnable(mContext, GCM_FALSE);
                rsxSetCullFace(mContext, GCM_CULL_BACK);
                rsxSetCullFaceEnable(mContext, GCM_TRUE);
                rsxSetAlphaTestEnable(mContext, GCM_FALSE);
                rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
                rsxSetBlendFunc(mContext, GCM_SRC_ALPHA,
                    GCM_ONE_MINUS_SRC_ALPHA, GCM_SRC_ALPHA,
                    GCM_ONE_MINUS_SRC_ALPHA);
                rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                    mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
                rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
                setSourceScissor();
                rsxSetDepthTestEnable(mContext, GCM_TRUE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                rsxSetBlendEnable(mContext, GCM_TRUE);
            };

            bindObservedMainSurface(GCM_SURFACE_X8R8G8B8);
            std::uint64_t preHash = 0;
            const bool preCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1024CloudA8RebindPreImagePath, preHash);

            bindObservedMainSurface(GCM_SURFACE_A8R8G8B8);
            std::uint64_t a8RebindOnlyHash = 0;
            const bool a8RebindOnlyCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1024CloudA8RebindOnlyImagePath, a8RebindOnlyHash);

            setExactProductionBlendState();
            drawSky();
            std::uint64_t a8FirstDrawHash = 0;
            const bool a8FirstDrawCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1024CloudA8RebindFirstDrawImagePath, a8FirstDrawHash);

            setExactProductionBlendState();
            drawSky();
            std::uint64_t a8RepeatDrawHash = 0;
            const bool a8RepeatDrawCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1024CloudA8RebindRepeatDrawImagePath, a8RepeatDrawHash);

            bindObservedMainSurface(GCM_SURFACE_X8R8G8B8);
            std::uint64_t x8RebindOnlyHash = 0;
            const bool x8RebindOnlyCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1024CloudX8RebindOnlyImagePath, x8RebindOnlyHash);
            setExactProductionBlendState();

            std::FILE* const marker
                = std::fopen(Wp1024CloudA8RebindMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1024_CLOUD_A8_REBIND_RESULT schema=1 "
                    "same_packet=1 geometry=%u texture=%u vertices=%u "
                    "indices=%u exact_geometry=1 "
                    "sequence=x8_pre,a8_rebind,a8_draw,a8_repeat,x8_rebind "
                    "draws_after_rebind=0,0,1,2,2 "
                    "changed_state=surface_color_format_only "
                    "same_storage=1 surface_restored=x8r8g8b8 "
                    "fragment_program=sky texture_binding=source "
                    "blend=enabled blend_equation=add "
                    "blend_function=src_alpha_one_minus_src_alpha "
                    "depth_enabled=1 depth_func=lequal "
                    "depth_write=disabled cull=back scissor=source "
                    "width=%u height=%u pre_captured=%u "
                    "a8_rebind_only_captured=%u a8_first_draw_captured=%u "
                    "a8_repeat_draw_captured=%u x8_rebind_only_captured=%u "
                    "pre_hash=%016llx a8_rebind_only_hash=%016llx "
                    "a8_first_draw_hash=%016llx "
                    "a8_repeat_draw_hash=%016llx "
                    "x8_rebind_only_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preCaptured ? 1U : 0U,
                    a8RebindOnlyCaptured ? 1U : 0U,
                    a8FirstDrawCaptured ? 1U : 0U,
                    a8RepeatDrawCaptured ? 1U : 0U,
                    x8RebindOnlyCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(preHash),
                    static_cast<unsigned long long>(a8RebindOnlyHash),
                    static_cast<unsigned long long>(a8FirstDrawHash),
                    static_cast<unsigned long long>(a8RepeatDrawHash),
                    static_cast<unsigned long long>(x8RebindOnlyHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1023Enabled && !wp1023Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1023Completed = true;
            std::printf(
                "OPENMW_PS3_WP1023_CLOUD_A8_BLEND schema=1 enabled=1\n");
            std::fflush(stdout);

            const auto bindObservedMainSurface
                = [&](const std::uint8_t colorFormat)
            {
                gcmSurface surface {};
                surface.colorFormat = colorFormat;
                surface.colorTarget = GCM_SURFACE_TARGET_0;
                surface.colorLocation[0] = GCM_LOCATION_RSX;
                surface.colorOffset[0] = mObservedSurfaceColorOffset;
                surface.colorPitch[0] = mObservedSurfaceColorPitch;
                for (std::uint32_t attachment = 1; attachment < 4; ++attachment)
                {
                    surface.colorLocation[attachment] = GCM_LOCATION_RSX;
                    surface.colorOffset[attachment] = 0;
                    surface.colorPitch[attachment] = 64;
                }
                surface.depthFormat = GCM_SURFACE_ZETA_Z24S8;
                surface.depthLocation = GCM_LOCATION_RSX;
                surface.depthOffset = mObservedSurfaceDepthOffset;
                surface.depthPitch = mObservedSurfaceDepthPitch;
                surface.type = GCM_SURFACE_TYPE_LINEAR;
                surface.antiAlias = GCM_SURFACE_CENTER_1;
                surface.width = mObservedSurfaceWidth;
                surface.height = mObservedSurfaceHeight;
                surface.x = 0;
                surface.y = 0;
                rsxSetSurface(mContext, &surface);
            };
            const auto setSourceScissor = [&]
            {
                if (packet.scissor.enabled)
                {
                    rsxSetScissor(mContext, packet.scissor.x,
                        static_cast<std::uint16_t>(mFrameHeight
                            - packet.scissor.y - packet.scissor.height),
                        packet.scissor.width, packet.scissor.height);
                }
                else
                    rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            };
            const auto setExactProductionBlendState = [&]
            {
                rsxSetDepthWriteEnable(mContext, GCM_FALSE);
                rsxSetCullFace(mContext, GCM_CULL_BACK);
                rsxSetCullFaceEnable(mContext, GCM_TRUE);
                rsxSetAlphaTestEnable(mContext, GCM_FALSE);
                rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
                rsxSetBlendFunc(mContext, GCM_SRC_ALPHA,
                    GCM_ONE_MINUS_SRC_ALPHA, GCM_SRC_ALPHA,
                    GCM_ONE_MINUS_SRC_ALPHA);
                rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                    mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
                rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
                setSourceScissor();
                rsxSetDepthTestEnable(mContext, GCM_TRUE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                rsxSetBlendEnable(mContext, GCM_TRUE);
            };

            bindObservedMainSurface(GCM_SURFACE_X8R8G8B8);
            std::uint64_t preHash = 0;
            const bool preCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1023CloudA8BlendPreImagePath, preHash);

            setExactProductionBlendState();
            drawSky();
            std::uint64_t x8FirstHash = 0;
            const bool x8FirstCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1023CloudA8BlendX8FirstImagePath, x8FirstHash);

            setExactProductionBlendState();
            drawSky();
            std::uint64_t x8RepeatHash = 0;
            const bool x8RepeatCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1023CloudA8BlendX8RepeatImagePath, x8RepeatHash);

            bindObservedMainSurface(GCM_SURFACE_A8R8G8B8);
            setExactProductionBlendState();
            drawSky();
            std::uint64_t a8FirstHash = 0;
            const bool a8FirstCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1023CloudA8BlendA8FirstImagePath, a8FirstHash);

            setExactProductionBlendState();
            drawSky();
            std::uint64_t a8RepeatHash = 0;
            const bool a8RepeatCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1023CloudA8BlendA8RepeatImagePath, a8RepeatHash);

            bindObservedMainSurface(GCM_SURFACE_X8R8G8B8);
            setExactProductionBlendState();

            std::FILE* const marker
                = std::fopen(Wp1023CloudA8BlendMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1023_CLOUD_A8_BLEND_RESULT schema=1 "
                    "same_packet=1 geometry=%u texture=%u vertices=%u "
                    "indices=%u exact_geometry=1 sequence=x8,x8,a8,a8 "
                    "changed_state=surface_color_format_only "
                    "same_storage=1 surface_restored=x8r8g8b8 "
                    "fragment_program=sky texture_binding=source "
                    "blend=enabled blend_equation=add "
                    "blend_function=src_alpha_one_minus_src_alpha "
                    "depth_enabled=1 depth_func=lequal "
                    "depth_write=disabled cull=back scissor=source "
                    "width=%u height=%u pre_captured=%u "
                    "x8_first_captured=%u x8_repeat_captured=%u "
                    "a8_first_captured=%u a8_repeat_captured=%u "
                    "pre_hash=%016llx x8_first_hash=%016llx "
                    "x8_repeat_hash=%016llx a8_first_hash=%016llx "
                    "a8_repeat_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preCaptured ? 1U : 0U,
                    x8FirstCaptured ? 1U : 0U,
                    x8RepeatCaptured ? 1U : 0U,
                    a8FirstCaptured ? 1U : 0U,
                    a8RepeatCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(preHash),
                    static_cast<unsigned long long>(x8FirstHash),
                    static_cast<unsigned long long>(x8RepeatHash),
                    static_cast<unsigned long long>(a8FirstHash),
                    static_cast<unsigned long long>(a8RepeatHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1022Enabled && !wp1022Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1022Completed = true;
            std::printf(
                "OPENMW_PS3_WP1022_CLOUD_PRODUCTION_ALPHA "
                "schema=1 enabled=1\n");
            std::fflush(stdout);

            std::uint64_t preRgbHash = 0;
            const bool preRgbCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionPreRgbImagePath, preRgbHash);
            std::uint64_t preAlphaHash = 0;
            const bool preAlphaCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionPreAlphaImagePath, preAlphaHash, 24U);

            rsxSetClearColor(mContext, 0U);
            if ((packet.colorWriteMask & Renderer::ColorWriteAlpha) != 0)
                rsxClearSurface(mContext, GCM_CLEAR_A);
            std::uint64_t zeroRgbHash = 0;
            const bool zeroRgbCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionZeroRgbImagePath, zeroRgbHash);
            std::uint64_t zeroAlphaHash = 0;
            const bool zeroAlphaCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionZeroAlphaImagePath, zeroAlphaHash, 24U);
            const auto setSourceScissor = [&]
            {
                if (packet.scissor.enabled)
                {
                    rsxSetScissor(mContext, packet.scissor.x,
                        static_cast<std::uint16_t>(mFrameHeight
                            - packet.scissor.y - packet.scissor.height),
                        packet.scissor.width, packet.scissor.height);
                }
                else
                    rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            };

            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mSkyDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            drawSky();

            std::uint64_t postRgbHash = 0;
            const bool postRgbCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionPostRgbImagePath, postRgbHash);
            std::uint64_t postAlphaHash = 0;
            const bool postAlphaCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1022CloudProductionPostAlphaImagePath, postAlphaHash, 24U);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);

            std::FILE* const marker
                = std::fopen(Wp1022CloudProductionAlphaMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1022_CLOUD_PRODUCTION_ALPHA_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u exact_geometry=1 "
                    "fragment_program=sky texture_binding=source "
                    "blend=disabled depth_enabled=1 depth_func=lequal "
                    "depth_write=disabled cull=back scissor=source "
                    "surface_format=a8r8g8b8_diagnostic_override "
                    "production_default_surface_format=x8r8g8b8 "
                    "surface_override_scope=main_display_sentinel_only "
                    "color_mask=rgba alpha_zero_control=clear_a_only "
                    "alpha_source=surface_most_significant_byte "
                    "alpha_shift=24 alpha_image=grayscale_p6 "
                    "width=%u height=%u pre_rgb_captured=%u "
                    "pre_alpha_captured=%u zero_rgb_captured=%u "
                    "zero_alpha_captured=%u post_rgb_captured=%u "
                    "post_alpha_captured=%u pre_rgb_hash=%016llx "
                    "pre_alpha_hash=%016llx zero_rgb_hash=%016llx "
                    "zero_alpha_hash=%016llx post_rgb_hash=%016llx "
                    "post_alpha_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preRgbCaptured ? 1U : 0U,
                    preAlphaCaptured ? 1U : 0U,
                    zeroRgbCaptured ? 1U : 0U,
                    zeroAlphaCaptured ? 1U : 0U,
                    postRgbCaptured ? 1U : 0U,
                    postAlphaCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(preRgbHash),
                    static_cast<unsigned long long>(preAlphaHash),
                    static_cast<unsigned long long>(zeroRgbHash),
                    static_cast<unsigned long long>(zeroAlphaHash),
                    static_cast<unsigned long long>(postRgbHash),
                    static_cast<unsigned long long>(postAlphaHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1021Enabled && !wp1021Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1021Completed = true;
            std::printf(
                "OPENMW_PS3_WP1021_CLOUD_LATE_BLEND_REASSERT "
                "schema=1 enabled=1\n");
            std::fflush(stdout);

            std::uint64_t preHash = 0;
            const bool preCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1021CloudLateBlendPreImagePath, preHash);
            const auto setSourceScissor = [&]
            {
                if (packet.scissor.enabled)
                {
                    rsxSetScissor(mContext, packet.scissor.x,
                        static_cast<std::uint16_t>(mFrameHeight
                            - packet.scissor.y - packet.scissor.height),
                        packet.scissor.width, packet.scissor.height);
                }
                else
                    rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            };

            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            // Match the failing WP1020 ordering: blend enable precedes the
            // repeated production fragment-program and texture binding.
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mSkyDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1021CloudLateBlendControlImagePath, controlHash);

            // This is the only render-state command changed by the variant.
            rsxSetBlendEnable(mContext, GCM_TRUE);
            drawSky();
            std::uint64_t reassertedHash = 0;
            const bool reassertedCaptured = captureWpCloudFrozenFrame(
                mContext, mRetirementFinishReference,
                mObservedSurfaceColorOffset, mObservedSurfaceColorPitch,
                Wp1021CloudLateBlendReassertedImagePath, reassertedHash);

            std::FILE* const marker
                = std::fopen(Wp1021CloudLateBlendReassertMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1021_CLOUD_LATE_BLEND_REASSERT_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u exact_geometry=1 "
                    "control_blend_enable_order=before_fragment_and_texture "
                    "variant_blend_enable_order=after_fragment_and_texture "
                    "changed_render_state_commands=blend_enable_only "
                    "blend_equation=add "
                    "blend_function=src_alpha_one_minus_src_alpha "
                    "depth_enabled=1 depth_func=lequal "
                    "depth_write=disabled cull=back scissor=source "
                    "fragment_program=sky texture_binding=source "
                    "width=%u height=%u pre_captured=%u "
                    "control_captured=%u reasserted_captured=%u "
                    "pre_hash=%016llx control_hash=%016llx "
                    "reasserted_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preCaptured ? 1U : 0U, controlCaptured ? 1U : 0U,
                    reassertedCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(preHash),
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(reassertedHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1020Enabled && !wp1020Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticCloudFinalOutputProgram != nullptr
            && mDiagnosticCloudFinalOutputMicrocode != nullptr
            && mDiagnosticCloudFinalOutputDiffuseSampler != nullptr
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1020Completed = true;
            std::printf(
                "OPENMW_PS3_WP1020_CLOUD_FINAL_OUTPUT schema=1 enabled=1\n");
            std::fflush(stdout);

            std::uint64_t preHash = 0;
            const bool preCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1020CloudFinalOutputPreImagePath, preHash);
            const auto setSourceScissor = [&]
            {
                if (packet.scissor.enabled)
                {
                    rsxSetScissor(mContext, packet.scissor.x,
                        static_cast<std::uint16_t>(mFrameHeight
                            - packet.scissor.y - packet.scissor.height),
                        packet.scissor.width, packet.scissor.height);
                }
                else
                    rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            };

            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mSkyDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t blendedProductionHash = 0;
            const bool blendedProductionCaptured = captureWpCloudFrozenFrame(
                mContext, mRetirementFinishReference,
                mObservedSurfaceColorOffset, mObservedSurfaceColorPitch,
                Wp1020CloudBlendedProductionImagePath,
                blendedProductionHash);

            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticCloudFinalOutputProgram,
                mDiagnosticCloudFinalOutputMicrocodeOffset,
                GCM_LOCATION_RSX);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mDiagnosticCloudFinalOutputDiffuseSampler,
                    *textureResource, packet.wrapS, packet.wrapT,
                    packet.minFilter, packet.magFilter,
                    packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t parametersAlphaHash = 0;
            const bool parametersAlphaCaptured = captureWpCloudFrozenFrame(
                mContext, mRetirementFinishReference,
                mObservedSurfaceColorOffset, mObservedSurfaceColorPitch,
                Wp1020CloudParametersAlphaImagePath, parametersAlphaHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mSkyDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t exactRgbHash = 0;
            const bool exactRgbCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1020CloudExactProductionRgbImagePath, exactRgbHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            setSourceScissor();
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);

            std::FILE* const marker
                = std::fopen(Wp1020CloudFinalOutputMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1020_CLOUD_FINAL_OUTPUT_RESULT schema=1 "
                    "same_packet=1 geometry=%u texture=%u vertices=%u "
                    "indices=%u exact_geometry=1 "
                    "late_depth_reassert_each_draw=1 "
                    "late_scissor_reassert_each_draw=1 depth_enabled=1 "
                    "depth_func=lequal depth_write=disabled cull=back "
                    "scissor=source texture_binding=source "
                    "blended_production_blend=enabled "
                    "diagnostic_planes_blend=disabled "
                    "planes=texture_weight_opacity_final_alpha,"
                    "exact_production_sky_rgb,blended_production "
                    "production_fragment=sky "
                    "width=%u height=%u pre_captured=%u "
                    "blended_production_captured=%u "
                    "parameters_alpha_captured=%u exact_rgb_captured=%u "
                    "pre_hash=%016llx blended_production_hash=%016llx "
                    "parameters_alpha_hash=%016llx exact_rgb_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preCaptured ? 1U : 0U,
                    blendedProductionCaptured ? 1U : 0U,
                    parametersAlphaCaptured ? 1U : 0U,
                    exactRgbCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(preHash),
                    static_cast<unsigned long long>(blendedProductionHash),
                    static_cast<unsigned long long>(parametersAlphaHash),
                    static_cast<unsigned long long>(exactRgbHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1019Enabled && !wp1019Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticCloudFragmentInputsProgram != nullptr
            && std::all_of(
                mDiagnosticCloudFragmentInputsMicrocodes.begin(),
                mDiagnosticCloudFragmentInputsMicrocodes.end(),
                [](const std::uint32_t* const microcode)
                { return microcode != nullptr; })
            && mDiagnosticCloudFragmentInputsMicrocodeBytes != 0
            && mDiagnosticCloudFragmentInputsDiffuseSampler != nullptr
            && mDiagnosticCloudFragmentInputsSelector != nullptr
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1019Completed = true;
            std::printf(
                "OPENMW_PS3_WP1019_CLOUD_FRAGMENT_INPUTS schema=1 "
                "enabled=1\n");
            std::fflush(stdout);

            std::uint64_t preHash = 0;
            const bool preCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1019CloudFragmentInputsPreImagePath, preHash);

            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mDiagnosticCloudFragmentInputsDiffuseSampler,
                    *textureResource, packet.wrapS, packet.wrapT,
                    packet.minFilter, packet.magFilter,
                    packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }

            constexpr std::array<const char*, 4> ImagePaths = {{
                Wp1019CloudSampledRgbImagePath,
                Wp1019CloudSampledAlphaImagePath,
                Wp1019CloudVertexAlphaImagePath,
                Wp1019CloudProductionRgbImagePath,
            }};
            std::array<std::uint64_t, 4> planeHashes {};
            constexpr std::uint32_t PatchMask = 0xfU;
            constexpr std::uint32_t ReadbackMask = 0xfU;
            std::uint32_t captureMask = 0;
            for (std::size_t plane = 0;
                 plane < Wp1019CloudFragmentInputSelectors.size(); ++plane)
            {
                rsxLoadFragmentProgramLocation(mContext,
                    mDiagnosticCloudFragmentInputsProgram,
                    mDiagnosticCloudFragmentInputsMicrocodeOffsets[plane],
                    GCM_LOCATION_RSX);
                // Match the repaired ordinary cloud ordering after every
                // diagnostic fragment-program bind.
                rsxSetDepthTestEnable(mContext, GCM_TRUE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                drawSky();
                if (captureWpCloudFrozenFrame(mContext,
                        mRetirementFinishReference,
                        mObservedSurfaceColorOffset,
                        mObservedSurfaceColorPitch, ImagePaths[plane],
                        planeHashes[plane]))
                {
                    captureMask |= 1U << plane;
                }
            }

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            if (packet.scissor.enabled)
            {
                rsxSetScissor(mContext, packet.scissor.x,
                    static_cast<std::uint16_t>(mFrameHeight
                        - packet.scissor.y - packet.scissor.height),
                    packet.scissor.width, packet.scissor.height);
            }
            else
                rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);

            std::FILE* const marker
                = std::fopen(Wp1019CloudFragmentInputsMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1019_CLOUD_FRAGMENT_INPUTS_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u exact_geometry=1 "
                    "late_depth_reassert_each_draw=1 depth_enabled=1 "
                    "depth_func=lequal depth_write=disabled cull=back "
                    "scissor=source texture_binding=source "
                    "blend=disabled diagnostic_output_alpha=one "
                    "immutable_plane_microcodes=1 "
                    "planes=sampled_rgb,sampled_alpha,vertex_alpha,"
                    "production_preblend_rgb width=%u height=%u "
                    "pre_captured=%u patch_mask=%x readback_mask=%x "
                    "capture_mask=%x pre_hash=%016llx "
                    "sampled_rgb_hash=%016llx sampled_alpha_hash=%016llx "
                    "vertex_alpha_hash=%016llx "
                    "production_rgb_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    preCaptured ? 1U : 0U, PatchMask, ReadbackMask,
                    captureMask,
                    static_cast<unsigned long long>(preHash),
                    static_cast<unsigned long long>(planeHashes[0]),
                    static_cast<unsigned long long>(planeHashes[1]),
                    static_cast<unsigned long long>(planeHashes[2]),
                    static_cast<unsigned long long>(planeHashes[3]));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1015Enabled && !wp1015Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1015Completed = true;
            std::printf(
                "OPENMW_PS3_WP1015_CLOUD_LATE_DEPTH_REASSERT schema=1 "
                "enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1015CloudLateDepthControlImagePath, controlHash);

            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t reassertedHash = 0;
            const bool reassertedCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1015CloudLateDepthReassertedImagePath, reassertedHash);

            std::FILE* const marker
                = std::fopen(Wp1015CloudLateDepthReassertMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1015_CLOUD_LATE_DEPTH_REASSERT_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u control_depth_enabled=1 "
                    "control_depth_func=lequal "
                    "control_depth_order=before_fragment_and_texture "
                    "variant_depth_enabled=1 variant_depth_func=lequal "
                    "variant_depth_order=after_fragment_and_texture "
                    "changed_commands=depth_test_enable_and_depth_func_only "
                    "depth_write=disabled cull=back scissor=source "
                    "fragment_program=sky texture_binding=source "
                    "blend=source_alpha_one_minus_source_alpha "
                    "width=%u height=%u control_captured=%u "
                    "reasserted_captured=%u control_hash=%016llx "
                    "reasserted_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    reassertedCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(reassertedHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1014Enabled && !wp1014Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1014Completed = true;
            std::printf(
                "OPENMW_PS3_WP1014_CLOUD_FRAGMENT_DEPTH_BLEND_ATLAS "
                "schema=1 enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1014CloudFragmentDepthBlendControlImagePath, controlHash);

            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            struct DepthBlendCondition
            {
                bool depthEnabled;
                bool blendEnabled;
            };
            constexpr std::array<DepthBlendCondition, 4> Conditions = {{
                { true, true },
                { true, false },
                { false, true },
                { false, false },
            }};
            constexpr std::array<std::uint16_t, 5> BandEdges = {
                0, 320, 640, 960, 1280,
            };
            for (std::size_t band = 0; band < Conditions.size(); ++band)
            {
                rsxSetScissor(mContext, BandEdges[band], 0,
                    static_cast<std::uint16_t>(
                        BandEdges[band + 1] - BandEdges[band]),
                    Wp1006CloudFrozenHeight);
                rsxSetDepthTestEnable(mContext,
                    Conditions[band].depthEnabled ? GCM_TRUE : GCM_FALSE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                rsxSetBlendEnable(mContext,
                    Conditions[band].blendEnabled ? GCM_TRUE : GCM_FALSE);
                drawSky();
            }
            std::uint64_t atlasHash = 0;
            const bool atlasCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1014CloudFragmentDepthBlendAtlasImagePath, atlasHash);

            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            if (packet.scissor.enabled)
            {
                rsxSetScissor(mContext, packet.scissor.x,
                    static_cast<std::uint16_t>(mFrameHeight
                        - packet.scissor.y - packet.scissor.height),
                    packet.scissor.width, packet.scissor.height);
            }
            else
                rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            std::FILE* const marker = std::fopen(
                Wp1014CloudFragmentDepthBlendAtlasMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1014_CLOUD_FRAGMENT_DEPTH_BLEND_ATLAS_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u depth_surface=wp1010_max_clear "
                    "fragment_depth=wp1012_strictly_below_one "
                    "depth_write=disabled cull=none "
                    "fragment_program=sky texture_binding=source "
                    "blend_function=src_alpha_one_minus_src_alpha "
                    "bands=lequal_blend_on:0:320,"
                    "lequal_blend_off:320:320,"
                    "depth_off_blend_on:640:320,"
                    "depth_off_blend_off:960:320 width=%u height=%u "
                    "control_captured=%u atlas_captured=%u "
                    "control_hash=%016llx atlas_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    atlasCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(atlasHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1013Enabled && !wp1013Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticConstantMagentaFragmentProgram != nullptr
            && mDiagnosticConstantMagentaFragmentMicrocode != nullptr
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1013Completed = true;
            std::printf(
                "OPENMW_PS3_WP1013_CLOUD_DEPTH_COMPARE_ATLAS schema=1 "
                "enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1013CloudDepthCompareControlImagePath, controlHash);

            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticConstantMagentaFragmentProgram,
                mDiagnosticConstantMagentaFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
            constexpr std::array<std::uint32_t, 7> CompareFunctions = {
                GCM_NEVER, GCM_LESS, GCM_EQUAL, GCM_LEQUAL,
                GCM_GREATER, GCM_GEQUAL, GCM_ALWAYS,
            };
            constexpr std::array<std::uint16_t, 8> BandEdges = {
                0, 183, 366, 549, 732, 915, 1098, 1280,
            };
            for (std::size_t band = 0; band < CompareFunctions.size(); ++band)
            {
                rsxSetScissor(mContext, BandEdges[band], 0,
                    static_cast<std::uint16_t>(
                        BandEdges[band + 1] - BandEdges[band]),
                    Wp1006CloudFrozenHeight);
                rsxSetDepthFunc(mContext, CompareFunctions[band]);
                drawSky();
            }
            std::uint64_t atlasHash = 0;
            const bool atlasCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1013CloudDepthCompareAtlasImagePath, atlasHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            if (packet.scissor.enabled)
            {
                rsxSetScissor(mContext, packet.scissor.x,
                    static_cast<std::uint16_t>(mFrameHeight
                        - packet.scissor.y - packet.scissor.height),
                    packet.scissor.width, packet.scissor.height);
            }
            else
                rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            std::FILE* const marker
                = std::fopen(Wp1013CloudDepthCompareAtlasMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1013_CLOUD_DEPTH_COMPARE_ATLAS_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u depth_surface=wp1010_max_clear "
                    "fragment_depth=wp1012_strictly_below_one "
                    "depth_test=enabled depth_write=disabled cull=none "
                    "blend=disabled fragment_program=constant_magenta "
                    "bands=never:0:183,less:183:183,equal:366:183,"
                    "lequal:549:183,greater:732:183,gequal:915:183,"
                    "always:1098:182 width=%u height=%u "
                    "control_captured=%u atlas_captured=%u "
                    "control_hash=%016llx atlas_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    atlasCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(atlasHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1012Enabled && !wp1012Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticWposDepthCenteredFragmentProgram != nullptr
            && mDiagnosticWposDepthCenteredFragmentMicrocode != nullptr
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1012Completed = true;
            std::printf(
                "OPENMW_PS3_WP1012_CLOUD_WPOS_DEPTH_CENTERED schema=1 "
                "enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1012CloudWposDepthCenteredControlImagePath, controlHash);

            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            rsxSetDepthTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticWposDepthCenteredFragmentProgram,
                mDiagnosticWposDepthCenteredFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
            drawSky();
            std::uint64_t encodedHash = 0;
            const bool encodedCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1012CloudWposDepthCenteredEncodedImagePath, encodedHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            std::FILE* const marker
                = std::fopen(Wp1012CloudWposDepthCenteredMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1012_CLOUD_WPOS_DEPTH_CENTERED_RESULT "
                    "schema=1 same_packet=1 geometry=%u texture=%u "
                    "vertices=%u indices=%u source_depth=lequal "
                    "diagnostic_depth=disabled source_cull=back "
                    "diagnostic_cull=none source_blend=alpha "
                    "diagnostic_blend=disabled vertex_program=sky "
                    "fragment_program=diagnostic_wpos_depth_centered "
                    "red=clamp_wpos_z_minus_0.99_mul_100 "
                    "green=clamp_wpos_z_minus_1_mul_4096_plus_0.5 "
                    "blue=clamp_wpos_z_minus_1_mul_262144_plus_0.5 "
                    "width=%u height=%u control_captured=%u "
                    "encoded_captured=%u control_hash=%016llx "
                    "encoded_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    encodedCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(encodedHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1011Enabled && !wp1011Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticWposDepthFragmentProgram != nullptr
            && mDiagnosticWposDepthFragmentMicrocode != nullptr
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1011Completed = true;
            std::printf(
                "OPENMW_PS3_WP1011_CLOUD_WPOS_DEPTH schema=1 enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1011CloudWposDepthControlImagePath, controlHash);

            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            rsxSetDepthTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticWposDepthFragmentProgram,
                mDiagnosticWposDepthFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
            drawSky();
            std::uint64_t encodedHash = 0;
            const bool encodedCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1011CloudWposDepthEncodedImagePath, encodedHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            std::FILE* const marker
                = std::fopen(Wp1011CloudWposDepthMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1011_CLOUD_WPOS_DEPTH_RESULT schema=1 "
                    "same_packet=1 geometry=%u texture=%u vertices=%u "
                    "indices=%u source_depth=lequal diagnostic_depth=disabled "
                    "source_cull=back diagnostic_cull=none "
                    "source_blend=alpha diagnostic_blend=disabled "
                    "vertex_program=sky fragment_program=diagnostic_wpos_depth "
                    "red=clamp_wpos_z green=clamp_wpos_z_div_256 "
                    "blue=clamp_wpos_z_div_16777215 width=%u height=%u "
                    "control_captured=%u encoded_captured=%u "
                    "control_hash=%016llx encoded_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    encodedCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(encodedHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1010Enabled && !wp1010Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceDepthPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1010Completed = true;
            std::printf(
                "OPENMW_PS3_WP1010_CLOUD_DEPTH_CENSUS schema=1 enabled=1\n");
            std::fflush(stdout);

            Wp1010DepthCensus census;
            const bool captured = captureWp1010DepthCensus(mContext,
                mRetirementFinishReference, mObservedSurfaceDepthOffset,
                mObservedSurfaceDepthPitch, census);

            std::uint32_t projectedFinite = 0;
            std::uint32_t projectedPositiveW = 0;
            float projectedWindowMinimum
                = std::numeric_limits<float>::infinity();
            float projectedWindowMaximum
                = -std::numeric_limits<float>::infinity();
            std::uint32_t projectedDepth24Minimum = 0x00ffffffU;
            std::uint32_t projectedDepth24Maximum = 0;
            const auto* const vertices
                = static_cast<const Renderer::NativeWorldVertex*>(
                    geometryResource->vertices);
            for (std::uint32_t vertex = 0;
                 vertex < geometryResource->vertexCount; ++vertex)
            {
                std::array<float, 4> clip {};
                for (std::size_t row = 0; row < 4; ++row)
                {
                    for (std::size_t inner = 0; inner < 4; ++inner)
                    {
                        clip[row] += modelViewProjection[row * 4 + inner]
                            * vertices[vertex].position[inner];
                    }
                }
                if (!std::all_of(clip.begin(), clip.end(),
                        [](const float value) { return std::isfinite(value); }))
                {
                    continue;
                }
                ++projectedFinite;
                if (clip[3] <= 0.000001f)
                    continue;
                ++projectedPositiveW;
                const float ndcDepth = clip[2] / clip[3];
                const float windowDepth = ndcDepth * viewportScale[2]
                    + viewportOffset[2];
                if (!std::isfinite(windowDepth))
                    continue;
                projectedWindowMinimum
                    = std::min(projectedWindowMinimum, windowDepth);
                projectedWindowMaximum
                    = std::max(projectedWindowMaximum, windowDepth);
                const float clampedDepth
                    = std::clamp(windowDepth, 0.f, 1.f);
                const auto depth24 = static_cast<std::uint32_t>(
                    static_cast<double>(clampedDepth) * 16777215.0 + 0.5);
                projectedDepth24Minimum
                    = std::min(projectedDepth24Minimum, depth24);
                projectedDepth24Maximum
                    = std::max(projectedDepth24Maximum, depth24);
            }

            std::FILE* const marker
                = std::fopen(Wp1010CloudDepthCensusMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1010_CLOUD_DEPTH_CENSUS_RESULT schema=1 "
                    "captured=%u geometry=%u vertices=%u depth_offset=%08x "
                    "depth_pitch=%u width=%u height=%u first_raw=%08x "
                    "pixels=%llu clear_pixels=%llu zero_pixels=%llu "
                    "min_depth24=%06x max_depth24=%06x top_pixels=%llu "
                    "top_clear_pixels=%llu top_zero_pixels=%llu "
                    "top_min_depth24=%06x top_max_depth24=%06x "
                    "depth_hash=%016llx projected_finite=%u "
                    "projected_positive_w=%u projected_window_min=%.9g "
                    "projected_window_max=%.9g projected_depth24_min=%06x "
                    "projected_depth24_max=%06x\n",
                    captured ? 1U : 0U, packet.geometry,
                    geometryResource->vertexCount,
                    mObservedSurfaceDepthOffset, mObservedSurfaceDepthPitch,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    census.firstRaw,
                    static_cast<unsigned long long>(census.pixels),
                    static_cast<unsigned long long>(census.clearPixels),
                    static_cast<unsigned long long>(census.zeroPixels),
                    census.minimumDepth24, census.maximumDepth24,
                    static_cast<unsigned long long>(census.topPixels),
                    static_cast<unsigned long long>(census.topClearPixels),
                    static_cast<unsigned long long>(census.topZeroPixels),
                    census.topMinimumDepth24, census.topMaximumDepth24,
                    static_cast<unsigned long long>(census.hash),
                    projectedFinite, projectedPositiveW,
                    static_cast<double>(projectedWindowMinimum),
                    static_cast<double>(projectedWindowMaximum),
                    projectedDepth24Minimum, projectedDepth24Maximum);
                static_cast<void>(std::fclose(marker));
            }
            drawSky();
        }
        else if (wp1108Enabled && !wp1108Completed && packet.skyPass == 0
            && packet.cullMode == Renderer::CullMode::Back
            && mDiagnosticConstantMagentaFragmentProgram != nullptr
            && mDiagnosticConstantMagentaFragmentMicrocode != nullptr
            && sentinelEnabled(Wp1105PanoramaReadyPath)
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1108Completed = true;
            std::printf(
                "OPENMW_PS3_WP1108_ATMOSPHERE_CULL_SHADER_ATLAS schema=1 "
                "enabled=1 panorama_ready=1\n");
            std::fflush(stdout);

            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1108AtmosphereCullShaderControlImagePath, controlHash);

            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            struct AtmosphereCullShaderCondition
            {
                bool constantFragment;
                bool depthEnabled;
            };
            constexpr std::array<AtmosphereCullShaderCondition, 4> Conditions = {{
                { false, true },
                { true, true },
                { false, false },
                { true, false },
            }};
            constexpr std::array<std::uint16_t, 5> BandEdges = {
                0, 320, 640, 960, 1280,
            };
            for (std::size_t band = 0; band < Conditions.size(); ++band)
            {
                rsxSetScissor(mContext, BandEdges[band], 0,
                    static_cast<std::uint16_t>(
                        BandEdges[band + 1] - BandEdges[band]),
                    Wp1006CloudFrozenHeight);
                if (Conditions[band].constantFragment)
                {
                    rsxLoadFragmentProgramLocation(mContext,
                        mDiagnosticConstantMagentaFragmentProgram,
                        mDiagnosticConstantMagentaFragmentMicrocodeOffset,
                        GCM_LOCATION_RSX);
                }
                else
                {
                    rsxLoadFragmentProgramLocation(mContext,
                        mSkyFragmentProgram, mSkyFragmentMicrocodeOffset,
                        GCM_LOCATION_RSX);
                }
                rsxSetDepthTestEnable(mContext,
                    Conditions[band].depthEnabled ? GCM_TRUE : GCM_FALSE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                drawSky();
            }
            std::uint64_t atlasHash = 0;
            const bool atlasCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1108AtmosphereCullShaderAtlasImagePath, atlasHash);

            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            rsxSetFrontFace(mContext,
                packet.frontWinding == Renderer::FrontWinding::Clockwise
                    ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
            if (packet.scissor.enabled)
            {
                rsxSetScissor(mContext, packet.scissor.x,
                    static_cast<std::uint16_t>(mFrameHeight
                        - packet.scissor.y - packet.scissor.height),
                    packet.scissor.width, packet.scissor.height);
            }
            else
                rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);

            std::FILE* const marker
                = std::fopen(Wp1108AtmosphereCullShaderAtlasMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1108_ATMOSPHERE_CULL_SHADER_ATLAS_RESULT "
                    "schema=1 same_packet=1 panorama_ready=1 sky_pass=0 "
                    "passive_control=1 condition_draws=4 clear=0 cull=none "
                    "blend=disabled depth_write=disabled "
                    "source_state_restored=1 cloud_pass_affected=0 "
                    "geometry=%u texture=%u vertices=%u indices=%u "
                    "bands=production_lequal:0:320,"
                    "constant_lequal:320:320,"
                    "production_depth_off:640:320,"
                    "constant_depth_off:960:320 width=%u height=%u "
                    "control_captured=%u atlas_captured=%u "
                    "control_hash=%016llx atlas_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    atlasCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(atlasHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1107Enabled && !wp1107Completed && packet.skyPass == 0
            && packet.cullMode == Renderer::CullMode::Back
            && packet.frontWinding == Renderer::FrontWinding::CounterClockwise
            && sentinelEnabled(Wp1105PanoramaReadyPath)
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1107Completed = true;
            std::printf(
                "OPENMW_PS3_WP1107_ATMOSPHERE_DEPTH_BLEND_ATLAS schema=1 "
                "enabled=1 panorama_ready=1\n");
            std::fflush(stdout);

            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1107AtmosphereDepthBlendControlImagePath, controlHash);

            rsxSetFrontFace(mContext, GCM_FRONTFACE_CW);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            rsxSetDepthWriteEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            struct AtmosphereDepthBlendCondition
            {
                bool depthEnabled;
                bool blendEnabled;
            };
            constexpr std::array<AtmosphereDepthBlendCondition, 4> Conditions = {{
                { true, true },
                { true, false },
                { false, true },
                { false, false },
            }};
            constexpr std::array<std::uint16_t, 5> BandEdges = {
                0, 320, 640, 960, 1280,
            };
            for (std::size_t band = 0; band < Conditions.size(); ++band)
            {
                rsxSetScissor(mContext, BandEdges[band], 0,
                    static_cast<std::uint16_t>(
                        BandEdges[band + 1] - BandEdges[band]),
                    Wp1006CloudFrozenHeight);
                rsxSetDepthTestEnable(mContext,
                    Conditions[band].depthEnabled ? GCM_TRUE : GCM_FALSE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                rsxSetBlendEnable(mContext,
                    Conditions[band].blendEnabled ? GCM_TRUE : GCM_FALSE);
                drawSky();
            }
            std::uint64_t atlasHash = 0;
            const bool atlasCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1107AtmosphereDepthBlendAtlasImagePath, atlasHash);

            rsxSetFrontFace(mContext, GCM_FRONTFACE_CCW);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            rsxSetBlendEnable(mContext, GCM_TRUE);
            rsxSetCullFace(mContext, GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            if (packet.scissor.enabled)
            {
                rsxSetScissor(mContext, packet.scissor.x,
                    static_cast<std::uint16_t>(mFrameHeight
                        - packet.scissor.y - packet.scissor.height),
                    packet.scissor.width, packet.scissor.height);
            }
            else
                rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);

            std::FILE* const marker
                = std::fopen(Wp1107AtmosphereDepthBlendAtlasMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1107_ATMOSPHERE_DEPTH_BLEND_ATLAS_RESULT "
                    "schema=1 same_packet=1 panorama_ready=1 sky_pass=0 "
                    "passive_control=1 condition_draws=4 clear=0 "
                    "source_front_winding=0 atlas_front_winding=1 "
                    "restored_front_winding=0 cull_mode=2 "
                    "cloud_pass_affected=0 geometry=%u texture=%u "
                    "vertices=%u indices=%u depth_write=disabled "
                    "fragment_program=sky texture_binding=source "
                    "blend_function=src_alpha_one_minus_src_alpha "
                    "bands=lequal_blend_on:0:320,"
                    "lequal_blend_off:320:320,"
                    "depth_off_blend_on:640:320,"
                    "depth_off_blend_off:960:320 width=%u height=%u "
                    "control_captured=%u atlas_captured=%u "
                    "control_hash=%016llx atlas_hash=%016llx\n",
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    atlasCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(atlasHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1106Enabled && !wp1106Completed && packet.skyPass == 0
            && packet.cullMode == Renderer::CullMode::Back
            && packet.frontWinding == Renderer::FrontWinding::CounterClockwise
            && sentinelEnabled(Wp1105PanoramaReadyPath)
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1106Completed = true;
            std::printf(
                "OPENMW_PS3_WP1106_ATMOSPHERE_FRONT_FACE_AB schema=1 "
                "enabled=1 panorama_ready=1\n");
            std::fflush(stdout);

            // Match the ordinary sky path's late depth-state assertion after
            // fragment-program and texture binding for both members of the
            // A/B. The only differing state value remains front winding.
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1106AtmosphereFrontFaceControlImagePath, controlHash);

            rsxSetFrontFace(mContext, GCM_FRONTFACE_CW);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetDepthFunc(mContext, GCM_LEQUAL);
            drawSky();
            std::uint64_t clockwiseHash = 0;
            const bool clockwiseCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1106AtmosphereFrontFaceClockwiseImagePath, clockwiseHash);
            rsxSetFrontFace(mContext, GCM_FRONTFACE_CCW);

            std::FILE* const marker
                = std::fopen(Wp1106AtmosphereFrontFaceAbMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1106_ATMOSPHERE_FRONT_FACE_AB_RESULT "
                    "schema=1 same_packet=1 panorama_ready=1 sky_pass=0 "
                    "ordinary_control_draw=1 variant_duplicate_draw=1 "
                    "clear=0 changed_state=front_winding_only "
                    "late_depth_reassert_before_each_draw=1 "
                    "source_front_winding=%u variant_front_winding=%u "
                    "restored_front_winding=%u cull_mode=%u "
                    "cloud_pass_affected=0 geometry=%u texture=%u "
                    "vertices=%u indices=%u depth_enabled=1 "
                    "depth_func=lequal depth_write=disabled "
                    "blend=source_alpha_one_minus_source_alpha "
                    "surface_format=x8r8g8b8 width=%u height=%u "
                    "control_captured=%u variant_captured=%u "
                    "control_hash=%016llx variant_hash=%016llx\n",
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(Renderer::FrontWinding::Clockwise),
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(packet.cullMode),
                    packet.geometry, packet.texture,
                    geometryResource->vertexCount, packet.count,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    clockwiseCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(clockwiseHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1006Enabled && !wp1006Completed && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1006Completed = true;
            std::printf(
                "OPENMW_PS3_WP1006_CLOUD_FROZEN_AB schema=1 enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1006CloudFrozenControlImagePath, controlHash);
            const Renderer::FrontWinding compensatedFront
                = packet.frontWinding
                    == Renderer::FrontWinding::CounterClockwise
                ? Renderer::FrontWinding::Clockwise
                : Renderer::FrontWinding::CounterClockwise;
            rsxSetFrontFace(mContext,
                compensatedFront == Renderer::FrontWinding::Clockwise
                    ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
            drawSky();
            std::uint64_t compensatedHash = 0;
            const bool compensatedCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1006CloudFrozenCompensatedImagePath, compensatedHash);
            std::FILE* const marker
                = std::fopen(Wp1006CloudFrozenPixelAbMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1006_CLOUD_FROZEN_AB_RESULT schema=1 "
                    "same_packet=1 source_front_winding=%u "
                    "compensated_front_winding=%u cull_mode=%u "
                    "geometry=%u texture=%u width=%u height=%u "
                    "control_captured=%u compensated_captured=%u "
                    "control_hash=%016llx compensated_hash=%016llx\n",
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(compensatedFront),
                    static_cast<unsigned int>(packet.cullMode),
                    packet.geometry, packet.texture,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    compensatedCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(compensatedHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1007Enabled && !wp1007Completed
            && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1007Completed = true;
            std::printf(
                "OPENMW_PS3_WP1007_CLOUD_CULL_DISABLED_AB schema=1 "
                "enabled=1\n");
            std::fflush(stdout);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1007CloudCullControlImagePath, controlHash);
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            drawSky();
            std::uint64_t cullDisabledHash = 0;
            const bool cullDisabledCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1007CloudCullDisabledImagePath, cullDisabledHash);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            std::FILE* const marker
                = std::fopen(Wp1007CloudCullDisabledAbMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1007_CLOUD_CULL_DISABLED_AB_RESULT "
                    "schema=1 same_packet=1 source_front_winding=%u "
                    "cull_mode=%u control_cull_enabled=1 "
                    "variant_cull_enabled=0 geometry=%u texture=%u "
                    "width=%u height=%u control_captured=%u "
                    "variant_captured=%u control_hash=%016llx "
                    "variant_hash=%016llx\n",
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(packet.cullMode),
                    packet.geometry, packet.texture,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    cullDisabledCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(cullDisabledHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else if (wp1008Enabled && !wp1008Completed
            && packet.skyPass == 2
            && packet.cullMode == Renderer::CullMode::Back
            && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
            && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
            && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
            && mObservedSurfaceColorPitch
                >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                    * sizeof(std::uint32_t))
        {
            wp1008Completed = true;
            std::printf(
                "OPENMW_PS3_WP1008_CLOUD_DEPTH_DISABLED_AB schema=1 "
                "enabled=1\n");
            std::fflush(stdout);
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
            drawSky();
            std::uint64_t controlHash = 0;
            const bool controlCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1008CloudDepthControlImagePath, controlHash);
            rsxSetDepthTestEnable(mContext, GCM_FALSE);
            drawSky();
            std::uint64_t depthDisabledHash = 0;
            const bool depthDisabledCaptured = captureWpCloudFrozenFrame(mContext,
                mRetirementFinishReference, mObservedSurfaceColorOffset,
                mObservedSurfaceColorPitch,
                Wp1008CloudDepthDisabledImagePath, depthDisabledHash);
            rsxSetDepthTestEnable(mContext, GCM_TRUE);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
            std::FILE* const marker
                = std::fopen(Wp1008CloudDepthDisabledAbMarkerPath, "wb");
            if (marker != nullptr)
            {
                std::fprintf(marker,
                    "OPENMW_PS3_WP1008_CLOUD_DEPTH_DISABLED_AB_RESULT "
                    "schema=1 same_packet=1 source_front_winding=%u "
                    "cull_mode=%u control_cull_enabled=0 "
                    "variant_cull_enabled=0 control_depth_enabled=1 "
                    "variant_depth_enabled=0 geometry=%u texture=%u "
                    "width=%u height=%u control_captured=%u "
                    "variant_captured=%u control_hash=%016llx "
                    "variant_hash=%016llx\n",
                    static_cast<unsigned int>(packet.frontWinding),
                    static_cast<unsigned int>(packet.cullMode),
                    packet.geometry, packet.texture,
                    static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                    static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                    controlCaptured ? 1U : 0U,
                    depthDisabledCaptured ? 1U : 0U,
                    static_cast<unsigned long long>(controlHash),
                    static_cast<unsigned long long>(depthDisabledHash));
                static_cast<void>(std::fclose(marker));
            }
        }
        else
        {
            const bool captureWp1017 = wp1017Enabled && !wp1017Completed
                && packet.skyPass == 2
                && packet.cullMode == Renderer::CullMode::Back
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
                && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
                && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
                && mObservedSurfaceColorPitch
                    >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                        * sizeof(std::uint32_t);
            const bool captureWp1026 = wp1026Enabled && !wp1026Completed
                && packet.skyPass == 2
                && packet.cullMode == Renderer::CullMode::Back
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
                && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
                && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
                && mObservedSurfaceColorPitch
                    >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                        * sizeof(std::uint32_t);
            const bool captureWp1105 = wp1105Enabled && !wp1105Completed
                && packet.skyPass == 0
                && sentinelEnabled(Wp1105PanoramaReadyPath)
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay
                && mObservedSurfaceWidth >= Wp1006CloudFrozenWidth
                && mObservedSurfaceHeight >= Wp1006CloudFrozenHeight
                && mObservedSurfaceColorPitch
                    >= static_cast<std::uint32_t>(mObservedSurfaceWidth)
                        * sizeof(std::uint32_t);
            const bool finishWp1027 = wp1027Enabled && !wp1027Completed
                && packet.skyPass == 2
                && packet.cullMode == Renderer::CullMode::Back
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay;
            const bool instrumentWp1029
                = wp1029ControlEnabled != wp1029VariantEnabled
                && !wp1029Completed && packet.skyPass == 2
                && packet.cullMode == Renderer::CullMode::Back
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay;
            const bool finishWp1029 = instrumentWp1029 && wp1029VariantEnabled;
            const bool silentWp1030
                = wp1030ControlEnabled != wp1030VariantEnabled
                && !wp1030Completed && packet.skyPass == 2
                && packet.cullMode == Renderer::CullMode::Back
                && mObservedSurfaceKind == ObservedRsxSurfaceKind::MainDisplay;
            const bool finishWp1030 = silentWp1030 && wp1030VariantEnabled;
            std::uint64_t preHash = 0;
            bool preCaptured = false;
            if (captureWp1017)
            {
                wp1017Completed = true;
                std::printf(
                    "OPENMW_PS3_WP1017_CLOUD_PASSIVE_CONTRIBUTION "
                    "schema=1 enabled=1\n");
                std::fflush(stdout);
                preCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1017CloudPassivePreImagePath, preHash);
            }
            if (captureWp1026)
            {
                wp1026Completed = true;
                std::printf(
                    "OPENMW_PS3_WP1026_CLOUD_PASSIVE_A8 schema=1 enabled=1\n");
                std::fflush(stdout);
                preCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1026CloudPassiveA8PreImagePath, preHash);
            }
            if (captureWp1105)
            {
                wp1105Completed = true;
                std::printf(
                    "OPENMW_PS3_WP1105_ATMOSPHERE_PASSIVE_CONTRIBUTION "
                    "schema=1 enabled=1 panorama_ready=1\n");
                std::fflush(stdout);
                preCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1105AtmospherePassivePreImagePath, preHash);
            }
            // Fragment-program and texture binding precede the final state
            // assertion. WP1108 produced the expected atmosphere output only
            // when its program and complete raster state were asserted here,
            // while WP1110's equivalent packet-level state regressed to a
            // near-black panorama. Keep cloud pass 2 on its established late
            // depth assertion and make pass 0 match WP1108's proven ordering.
            if (packet.skyPass == 0)
            {
                rsxLoadFragmentProgramLocation(mContext, mSkyFragmentProgram,
                    mSkyFragmentMicrocodeOffset, GCM_LOCATION_RSX);
                rsxSetCullFaceEnable(mContext, GCM_FALSE);
                rsxSetAlphaTestEnable(mContext, GCM_FALSE);
                rsxSetBlendEnable(mContext, GCM_FALSE);
                rsxSetDepthTestEnable(mContext, GCM_TRUE);
                rsxSetDepthWriteEnable(mContext, GCM_FALSE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
                static bool lateReassertLogged = false;
                if (!lateReassertLogged)
                {
                    lateReassertLogged = true;
                    std::printf(
                        "OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT "
                        "schema=1 release_default=1 sky_pass=0 "
                        "after_texture_bind=1 fragment_program=sky "
                        "cull=none alpha_test=disabled blend=disabled "
                        "depth_test=enabled depth_func=lequal "
                        "depth_write=disabled cloud_pass_affected=0\n");
                    std::fflush(stdout);
                }
            }
            else
            {
                // WP1015 proved that this late depth assertion restores the
                // production cloud contribution.
                rsxSetDepthTestEnable(mContext, GCM_TRUE);
                rsxSetDepthFunc(mContext, GCM_LEQUAL);
            }
            if (finishWp1027)
            {
                wp1027Completed = true;
                std::printf(
                    "OPENMW_PS3_WP1027_CLOUD_FINISH_ONLY_A8 "
                    "schema=1 enabled=1\n");
                std::fflush(stdout);
                rsxFinish(mContext, mRetirementFinishReference++);
            }
            if (instrumentWp1029)
            {
                wp1029Completed = true;
                std::printf(
                    "OPENMW_PS3_WP1029_CLOUD_FINISH_MATCHED schema=1 "
                    "enabled=1 mode=%u finish=%u\n",
                    finishWp1029 ? 1U : 0U, finishWp1029 ? 1U : 0U);
                std::fflush(stdout);
                if (finishWp1029)
                    rsxFinish(mContext, mRetirementFinishReference++);
            }
            if (silentWp1030)
            {
                wp1030Completed = true;
                if (finishWp1030)
                    rsxFinish(mContext, mRetirementFinishReference++);
            }
            drawSky();
            if (captureWp1017)
            {
                std::uint64_t postHash = 0;
                const bool postCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1017CloudPassivePostImagePath, postHash);
                std::FILE* const marker = std::fopen(
                    Wp1017CloudPassiveContributionMarkerPath, "wb");
                if (marker != nullptr)
                {
                    std::fprintf(marker,
                        "OPENMW_PS3_WP1017_CLOUD_PASSIVE_CONTRIBUTION_RESULT "
                        "schema=1 ordinary_production_draw=1 "
                        "render_state_changed=0 duplicate_draw=0 geometry=%u "
                        "texture=%u vertices=%u indices=%u depth_enabled=1 "
                        "depth_func=lequal depth_write=disabled cull=back "
                        "scissor=source fragment_program=sky "
                        "texture_binding=source "
                        "blend=source_alpha_one_minus_source_alpha "
                        "width=%u height=%u pre_captured=%u post_captured=%u "
                        "pre_hash=%016llx post_hash=%016llx\n",
                        packet.geometry, packet.texture,
                        geometryResource->vertexCount, packet.count,
                        static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                        static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                        preCaptured ? 1U : 0U,
                        postCaptured ? 1U : 0U,
                        static_cast<unsigned long long>(preHash),
                        static_cast<unsigned long long>(postHash));
                    static_cast<void>(std::fclose(marker));
                }
            }
            if (captureWp1026)
            {
                std::uint64_t postHash = 0;
                const bool postCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1026CloudPassiveA8PostImagePath, postHash);
                std::FILE* const marker
                    = std::fopen(Wp1026CloudPassiveA8MarkerPath, "wb");
                if (marker != nullptr)
                {
                    std::fprintf(marker,
                        "OPENMW_PS3_WP1026_CLOUD_PASSIVE_A8_RESULT schema=1 "
                        "ordinary_production_draw=1 render_state_changed=0 "
                        "duplicate_draw=0 geometry=%u texture=%u vertices=%u "
                        "indices=%u depth_enabled=1 depth_func=lequal "
                        "depth_write=disabled cull=back scissor=source "
                        "fragment_program=sky texture_binding=source "
                        "blend=source_alpha_one_minus_source_alpha "
                        "surface_format=a8r8g8b8 width=%u height=%u "
                        "pre_captured=%u post_captured=%u "
                        "pre_hash=%016llx post_hash=%016llx\n",
                        packet.geometry, packet.texture,
                        geometryResource->vertexCount, packet.count,
                        static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                        static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                        preCaptured ? 1U : 0U,
                        postCaptured ? 1U : 0U,
                        static_cast<unsigned long long>(preHash),
                        static_cast<unsigned long long>(postHash));
                    static_cast<void>(std::fclose(marker));
                }
            }
            if (captureWp1105)
            {
                std::uint64_t postHash = 0;
                const bool postCaptured = captureWpCloudFrozenFrame(mContext,
                    mRetirementFinishReference, mObservedSurfaceColorOffset,
                    mObservedSurfaceColorPitch,
                    Wp1105AtmospherePassivePostImagePath, postHash);
                std::FILE* const marker = std::fopen(
                    Wp1105AtmospherePassiveContributionMarkerPath, "wb");
                if (marker != nullptr)
                {
                    std::fprintf(marker,
                        "OPENMW_PS3_WP1105_ATMOSPHERE_PASSIVE_RESULT schema=1 "
                        "ordinary_production_draw=1 panorama_ready=1 "
                        "render_state_changed=0 duplicate_draw=0 clear=0 "
                        "sky_pass=0 geometry=%u texture=%u vertices=%u "
                        "indices=%u depth_enabled=1 depth_func=lequal "
                        "depth_write=disabled cull_mode=%u front_winding=%u "
                        "scissor=source fragment_program=sky "
                        "texture_binding=source "
                        "blend=source_alpha_one_minus_source_alpha "
                        "surface_format=x8r8g8b8 width=%u height=%u "
                        "pre_captured=%u post_captured=%u "
                        "pre_hash=%016llx post_hash=%016llx\n",
                        packet.geometry, packet.texture,
                        geometryResource->vertexCount, packet.count,
                        static_cast<unsigned int>(packet.cullMode),
                        static_cast<unsigned int>(packet.frontWinding),
                        static_cast<unsigned int>(Wp1006CloudFrozenWidth),
                        static_cast<unsigned int>(Wp1006CloudFrozenHeight),
                        preCaptured ? 1U : 0U,
                        postCaptured ? 1U : 0U,
                        static_cast<unsigned long long>(preHash),
                        static_cast<unsigned long long>(postHash));
                    static_cast<void>(std::fclose(marker));
                }
            }
            if (finishWp1027)
            {
                std::FILE* const marker
                    = std::fopen(Wp1027CloudFinishOnlyA8MarkerPath, "wb");
                if (marker != nullptr)
                {
                    std::fprintf(marker,
                        "OPENMW_PS3_WP1027_CLOUD_FINISH_ONLY_A8_RESULT "
                        "schema=1 ordinary_production_draw=1 "
                        "finish_before_draw=1 finish_count=1 transfer=0 "
                        "readback=0 duplicate_draw=0 clear=0 "
                        "render_state_changed=0 geometry=%u texture=%u "
                        "vertices=%u indices=%u depth_enabled=1 "
                        "depth_func=lequal depth_write=disabled cull=back "
                        "scissor=source fragment_program=sky "
                        "texture_binding=source "
                        "blend=source_alpha_one_minus_source_alpha "
                        "surface_format=a8r8g8b8\n",
                        packet.geometry, packet.texture,
                        geometryResource->vertexCount, packet.count);
                    static_cast<void>(std::fclose(marker));
                }
            }
            if (instrumentWp1029)
            {
                std::FILE* const marker
                    = std::fopen(Wp1029CloudFinishMatchedMarkerPath, "wb");
                if (marker != nullptr)
                {
                    std::fprintf(marker,
                        "OPENMW_PS3_WP1029_CLOUD_FINISH_MATCHED_RESULT "
                        "schema=1 instrumentation=matched mode=%u finish=%u "
                        "ordinary_production_draw=1 finish_before_draw=%u "
                        "finish_count=%u transfer=0 readback=0 duplicate_draw=0 "
                        "clear=0 render_state_changed=0 geometry=%u texture=%u "
                        "vertices=%u indices=%u depth_enabled=1 "
                        "depth_func=lequal depth_write=disabled cull=back "
                        "scissor=source fragment_program=sky "
                        "texture_binding=source "
                        "blend=source_alpha_one_minus_source_alpha "
                        "surface_format=a8r8g8b8\n",
                        finishWp1029 ? 1U : 0U, finishWp1029 ? 1U : 0U,
                        finishWp1029 ? 1U : 0U, finishWp1029 ? 1U : 0U,
                        packet.geometry, packet.texture,
                        geometryResource->vertexCount, packet.count);
                    static_cast<void>(std::fclose(marker));
                }
            }
        }
        acceptDraw(packet.program);
        return true;
    }

    bool RsxNativeWorldBackend::submitWorld(const Renderer::NativeDrawPacket& packet)
    {
        const GeometryResource* geometryResource = geometry(packet.geometry);
        const TextureResource* textureResource = texture(packet.texture);
        const Renderer::NativeViewport viewport = packet.viewport.enabled
            ? packet.viewport
            : Renderer::NativeViewport { 0, 0, mFrameWidth, mFrameHeight, true };
        const bool viewportInBounds = viewport.width != 0 && viewport.height != 0
            && viewport.x <= mFrameWidth && viewport.y <= mFrameHeight
            && viewport.width <= mFrameWidth - viewport.x
            && viewport.height <= mFrameHeight - viewport.y;
        const bool scissorInBounds = !packet.scissor.enabled
            || (packet.scissor.width != 0 && packet.scissor.height != 0
                && packet.scissor.x <= mFrameWidth
                && packet.scissor.y <= mFrameHeight
                && packet.scissor.width <= mFrameWidth - packet.scissor.x
                && packet.scissor.height <= mFrameHeight - packet.scissor.y);
        if (!mInitialized || !mFrameActive || mShadowCascadeActive
            || geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned || packet.count == 0 || packet.count % 3U != 0
            || packet.lightCount > packet.lights.size()
            || (packet.blendMode != Renderer::NativeBlendMode::Disabled
                && packet.blendMode != Renderer::NativeBlendMode::Alpha
                && packet.blendMode != Renderer::NativeBlendMode::Additive)
            || !std::isfinite(packet.alphaRef)
            || packet.depthNear < 0.f || packet.depthFar > 1.f
            || packet.depthNear > packet.depthFar
            || (packet.indexed && (geometryResource->indices == nullptr
                || packet.first > geometryResource->indexCount
                || packet.count > geometryResource->indexCount - packet.first))
            || (!packet.indexed && (packet.first > geometryResource->vertexCount
                || packet.count > geometryResource->vertexCount - packet.first))
            || (packet.shadowTextureCount != 0 && packet.shadowTextureCount != 3)
            || !viewportInBounds || !scissorInBounds)
        {
            rejectDraw();
            return false;
        }

        std::array<const TextureResource*, 3> shadowResources {};
        for (std::size_t index = 0; index < shadowResources.size(); ++index)
        {
            shadowResources[index] = packet.shadowTextureCount == 3
                ? texture(packet.shadowTextures[index]) : textureResource;
            if (shadowResources[index] == nullptr)
            {
                rejectDraw();
                return false;
            }
        }

        // PSL1GHT's default FIFO is split into 32 KiB fragments with a jump
        // word at each fragment end. Keep an entire state-heavy world packet
        // within one fragment; this also avoids placing a reflected matrix
        // upload across the callback's reserved jump slot.
        // Restore every packet's channels, including after a depth-only draw.
        rsxSetColorMask(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
            GCM_COLOR_MASK_R, GCM_COLOR_MASK_G, GCM_COLOR_MASK_B, GCM_COLOR_MASK_A));

        const auto remainingWords = static_cast<std::uint32_t>(
            std::max<std::ptrdiff_t>(0, mContext->end - mContext->current));
        if (remainingWords < SubmissionPacketHeadroomWords)
        {
            if (rsxContextCallback(mContext, SubmissionPacketHeadroomWords) != 0)
            {
                rejectDraw();
                return false;
            }
            ++mStats.packetBoundaryRotations;
        }

        if (!mHaveConstantState)
        {
            rsxLoadVertexProgram(mContext, mVertexProgram, mVertexMicrocode);
            rsxSetVertexProgramParameter(mContext, mVertexProgram,
                mGlobalAmbient, mWorldFrameState.globalAmbient.data());
        }

        const float viewportScale[4] = {
            static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(viewport.height) * -0.5f,
            (packet.depthFar - packet.depthNear) * 0.5f,
            0.f,
        };
        const float viewportOffset[4] = {
            static_cast<float>(viewport.x)
                + static_cast<float>(viewport.width) * 0.5f,
            static_cast<float>(mFrameHeight - viewport.y - viewport.height)
                + static_cast<float>(viewport.height) * 0.5f,
            (packet.depthFar + packet.depthNear) * 0.5f,
            0.f,
        };
        rsxSetViewport(mContext, viewport.x,
            static_cast<std::uint16_t>(
                mFrameHeight - viewport.y - viewport.height),
            viewport.width, viewport.height,
            packet.depthNear, packet.depthFar, viewportScale, viewportOffset);
        if (packet.scissor.enabled)
        {
            rsxSetScissor(mContext, packet.scissor.x,
                static_cast<std::uint16_t>(mFrameHeight
                    - packet.scissor.y - packet.scissor.height),
                packet.scissor.width, packet.scissor.height);
        }
        else
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        rsxSetDepthTestEnable(mContext, packet.depthTest ? GCM_TRUE : GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, packet.depthWrite ? GCM_TRUE : GCM_FALSE);
        rsxSetDepthFunc(mContext, depthFunction(packet.depthCompare));
        rsxSetFrontFace(mContext, packet.frontWinding == Renderer::FrontWinding::Clockwise
                ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
        if (packet.cullMode == Renderer::CullMode::FrontAndBack)
        {
            acceptDraw(packet.program);
            return true;
        }
        if (packet.cullMode == Renderer::CullMode::None)
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
        else
        {
            rsxSetCullFace(mContext, packet.cullMode == Renderer::CullMode::Front
                    ? GCM_CULL_FRONT : GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
        }

        // World packets must publish blend state too: the preceding draw can
        // be sky, terrain or UI. Never inherit its blend enable/factors.
        rsxSetAlphaTestEnable(mContext, GCM_FALSE);
        if (packet.blendMode == Renderer::NativeBlendMode::Alpha
            || packet.blendMode == Renderer::NativeBlendMode::Additive)
        {
            const auto destination = packet.blendMode == Renderer::NativeBlendMode::Additive
                ? GCM_ONE : GCM_ONE_MINUS_SRC_ALPHA;
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            rsxSetBlendFunc(mContext, GCM_SRC_ALPHA, destination, GCM_SRC_ALPHA, destination);
            rsxSetBlendEnable(mContext, GCM_TRUE);
        }
        else
            rsxSetBlendEnable(mContext, GCM_FALSE);

        if (packet.diagnosticUnlitColor)
        {
            static constexpr std::array<float, 16> Identity = {
                1.f, 0.f, 0.f, 0.f,
                0.f, 1.f, 0.f, 0.f,
                0.f, 0.f, 1.f, 0.f,
                0.f, 0.f, 0.f, 1.f,
            };
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext, mUiVertexProgram,
                mUiVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext, mUiVertexProgram,
                mUiTextureMatrix, Identity.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext, mUiPositionAttribute->index, 0,
                vertexOffset + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext, mUiTexcoordAttribute->index, 0,
                vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext, mUiColorAttribute->index, 0,
                vertexOffset + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticUnlitDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldPositionConstantColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldPositionConstantColorVertexProgram,
                mDiagnosticWorldPositionConstantColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPositionConstantColorVertexProgram,
                mDiagnosticWorldPositionConstantColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPositionConstantColorVertexProgram,
                mDiagnosticWorldPositionConstantColorTextureMatrix,
                packet.textureMatrix.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPositionConstantColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPositionConstantColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldPositionConstantColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldPositionVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldPositionVertexColorVertexProgram,
                mDiagnosticWorldPositionVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPositionVertexColorVertexProgram,
                mDiagnosticWorldPositionVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPositionVertexColorVertexProgram,
                mDiagnosticWorldPositionVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPositionVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPositionVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPositionVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldPositionVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldSignatureVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                mDiagnosticWorldSignatureVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                mDiagnosticWorldSignatureVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                mDiagnosticWorldSignatureVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSignatureVertexColorVertexProgram,
                mDiagnosticWorldSignatureVertexColorTextureMatrix,
                packet.textureMatrix.data());
            for (std::size_t index = 0;
                 index < mDiagnosticWorldSignatureVertexColorShadowMatrices.size();
                 ++index)
            {
                rsxSetVertexProgramParameter(mContext,
                    mDiagnosticWorldSignatureVertexColorVertexProgram,
                    mDiagnosticWorldSignatureVertexColorShadowMatrices[index],
                    packet.shadowMatrices[index].data());
            }
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSignatureVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSignatureVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSignatureVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSignatureVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldSignatureVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldInputVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldInputVertexColorVertexProgram,
                mDiagnosticWorldInputVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldInputVertexColorVertexProgram,
                mDiagnosticWorldInputVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldInputVertexColorVertexProgram,
                mDiagnosticWorldInputVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldInputVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldInputVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldInputVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldInputVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldInputVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldViewPositionVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                mDiagnosticWorldViewPositionVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                mDiagnosticWorldViewPositionVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                mDiagnosticWorldViewPositionVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewPositionVertexColorVertexProgram,
                mDiagnosticWorldViewPositionVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewPositionVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewPositionVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewPositionVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewPositionVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldViewPositionVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldShadow0VertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                mDiagnosticWorldShadow0VertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                mDiagnosticWorldShadow0VertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                mDiagnosticWorldShadow0VertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                mDiagnosticWorldShadow0VertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow0VertexColorVertexProgram,
                mDiagnosticWorldShadow0VertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow0VertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow0VertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow0VertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow0VertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldShadow0VertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldShadow1VertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow1VertexColorVertexProgram,
                mDiagnosticWorldShadow1VertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow1VertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow1VertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow1VertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow1VertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldShadow1VertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldShadow2VertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldShadow2VertexColorVertexProgram,
                mDiagnosticWorldShadow2VertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow2VertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow2VertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow2VertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldShadow2VertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldShadow2VertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldSecondaryVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldSecondaryVertexColorVertexProgram,
                mDiagnosticWorldSecondaryVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSecondaryVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSecondaryVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSecondaryVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldSecondaryVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldSecondaryVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldViewShadowsVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldViewShadowsVertexColorVertexProgram,
                mDiagnosticWorldViewShadowsVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewShadowsVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewShadowsVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldViewShadowsVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldViewShadowsVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldGlobalAmbientVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,
                mDiagnosticWorldGlobalAmbientVertexColorGlobalAmbient,
                mWorldFrameState.globalAmbient.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldGlobalAmbientVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldGlobalAmbientVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldMaterialAmbientVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorGlobalAmbient,
                mWorldFrameState.globalAmbient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorVertexProgram,
                mDiagnosticWorldMaterialAmbientVertexColorMaterialAmbient,
                packet.material.ambient.data());
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldMaterialAmbientVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldMaterialAmbientVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldAmbientEmissionVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            const float emissiveMultiplier[4]
                = { packet.emissiveMultiplier, 0.f, 0.f, 0.f };
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorGlobalAmbient,
                mWorldFrameState.globalAmbient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorMaterialAmbient,
                packet.material.ambient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorMaterialEmission,
                packet.material.emission.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorVertexProgram,
                mDiagnosticWorldAmbientEmissionVertexColorEmissiveMultiplier,
                emissiveMultiplier);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldAmbientEmissionVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldAmbientEmissionVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldDirectionalDiffuseVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            const float emissiveMultiplier[4]
                = { packet.emissiveMultiplier, 0.f, 0.f, 0.f };
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorLightPosition0,
                packet.lights[0].position.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorLightDiffuse0,
                packet.lights[0].diffuse.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorGlobalAmbient,
                mWorldFrameState.globalAmbient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorMaterialAmbient,
                packet.material.ambient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorMaterialDiffuse,
                packet.material.diffuse.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorMaterialEmission,
                packet.material.emission.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram,
                mDiagnosticWorldDirectionalDiffuseVertexColorEmissiveMultiplier,
                emissiveMultiplier);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        if (packet.diagnosticWorldPointLightPrimaryVertexColor)
        {
            const std::array<float, 16> modelViewProjection
                = multiply(packet.projection, packet.modelView);
            const float pointLightCount[4]
                = { static_cast<float>(packet.lightCount), 0.f, 0.f, 0.f };
            const float emissiveMultiplier[4]
                = { packet.emissiveMultiplier, 0.f, 0.f, 0.f };
            mHaveConstantState = false;
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadVertexProgram(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorModelViewProjection,
                modelViewProjection.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorModelView,
                packet.modelView.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorTextureMatrix,
                packet.textureMatrix.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix0,
                packet.shadowMatrices[0].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix1,
                packet.shadowMatrices[1].data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix2,
                packet.shadowMatrices[2].data());
            for (std::size_t index = 0; index < packet.lights.size(); ++index)
            {
                rsxSetVertexProgramParameter(mContext,
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    mDiagnosticWorldPointLightPrimaryVertexColorLightPosition[index],
                    packet.lights[index].position.data());
                rsxSetVertexProgramParameter(mContext,
                    mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                    mDiagnosticWorldPointLightPrimaryVertexColorLightDiffuse[index],
                    packet.lights[index].diffuse.data());
                if (index != 0)
                {
                    rsxSetVertexProgramParameter(mContext,
                        mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                        mDiagnosticWorldPointLightPrimaryVertexColorLightAmbient[index],
                        packet.lights[index].ambient.data());
                    rsxSetVertexProgramParameter(mContext,
                        mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                        mDiagnosticWorldPointLightPrimaryVertexColorLightAttenuation[index],
                        packet.lights[index].attenuation.data());
                }
            }
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorPointLightCount,
                pointLightCount);
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorGlobalAmbient,
                mWorldFrameState.globalAmbient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorMaterialAmbient,
                packet.material.ambient.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorMaterialDiffuse,
                packet.material.diffuse.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorMaterialEmission,
                packet.material.emission.data());
            rsxSetVertexProgramParameter(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram,
                mDiagnosticWorldPointLightPrimaryVertexColorEmissiveMultiplier,
                emissiveMultiplier);
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            const std::uint32_t vertexOffset = geometryResource->vertexOffset;
            constexpr std::uint32_t VertexStride
                = sizeof(Renderer::NativeWorldVertex);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, position),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, normal),
                VertexStride, 3, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, texCoord),
                VertexStride, 2, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            rsxBindVertexArrayAttrib(mContext,
                mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute->index,
                0, vertexOffset
                    + offsetof(Renderer::NativeWorldVertex, color),
                VertexStride, 4, GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
            if (packet.indexed)
            {
                rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                    geometryResource->indexOffset
                        + packet.first * sizeof(std::uint16_t),
                    packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
            }
            else
            {
                rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES,
                    packet.first, packet.count);
            }
            rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
            ++mStats.diagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted;
            acceptDraw(packet.program);
            return true;
        }

        const std::array<float, 16> modelViewProjection
            = multiply(packet.projection, packet.modelView);
        constexpr float Zero[4] = { 0.f, 0.f, 0.f, 0.f };
        // WorldLit always normalizes slot zero as the directional-light vector.
        // Keep that input finite when the scene has no lights; its zero color
        // still makes the placeholder contribute nothing.
        constexpr float SafeZeroDirection[4] = { 0.f, 0.f, 1.f, 0.f };
        const bool lightsChanged = !mHaveConstantState
            || packet.lightCount != mLastConstantState.lightCount
            || std::memcmp(packet.lights.data(), mLastConstantState.lights.data(),
                sizeof(packet.lights)) != 0;
        if (lightsChanged)
        {
            for (std::size_t index = 0; index < packet.lights.size(); ++index)
            {
                const Renderer::NativeWorldLight* light
                    = index < packet.lightCount ? &packet.lights[index] : nullptr;
                rsxSetVertexProgramParameter(mContext, mVertexProgram,
                    mLightPosition[index], light != nullptr ? light->position.data()
                        : (index == 0 ? SafeZeroDirection : Zero));
                if (mLightAmbient[index] != nullptr)
                {
                    rsxSetVertexProgramParameter(mContext, mVertexProgram,
                        mLightAmbient[index],
                        light != nullptr ? light->ambient.data() : Zero);
                }
                rsxSetVertexProgramParameter(mContext, mVertexProgram,
                    mLightDiffuse[index], light != nullptr ? light->diffuse.data() : Zero);
                if (mLightSpecular[index] != nullptr)
                {
                    rsxSetVertexProgramParameter(mContext, mVertexProgram,
                        mLightSpecular[index],
                        light != nullptr ? light->specular.data() : Zero);
                }
                if (mLightAttenuation[index] != nullptr)
                {
                    rsxSetVertexProgramParameter(mContext, mVertexProgram,
                        mLightAttenuation[index],
                        light != nullptr ? light->attenuation.data() : Zero);
                }
            }
            const float lightCount[4] = {
                static_cast<float>(packet.lightCount), 0.f, 0.f, 0.f
            };
            rsxSetVertexProgramParameter(mContext, mVertexProgram, mPointLightCount, lightCount);
            mLastConstantState.lights = packet.lights;
            mLastConstantState.lightCount = packet.lightCount;
        }

        if (!mHaveConstantState
            || packet.emissiveMultiplier != mLastConstantState.emissiveMultiplier)
        {
            const float value[4] = { packet.emissiveMultiplier, 0.f, 0.f, 0.f };
            rsxSetVertexProgramParameter(mContext, mVertexProgram, mEmissiveMultiplier, value);
            mLastConstantState.emissiveMultiplier = packet.emissiveMultiplier;
        }
        if (!mHaveConstantState
            || packet.specularStrength != mLastConstantState.specularStrength)
        {
            const float value[4] = { packet.specularStrength, 0.f, 0.f, 0.f };
            rsxSetVertexProgramParameter(mContext, mVertexProgram, mSpecularStrength, value);
            mLastConstantState.specularStrength = packet.specularStrength;
        }
        if (!mHaveConstantState || packet.projection != mLastConstantState.projection
            || packet.modelView != mLastConstantState.modelView)
        {
            rsxSetVertexProgramParameter(mContext, mVertexProgram,
                mModelViewProjection, modelViewProjection.data());
        }
        traceWp984RsxMatrixConventionAnchor(packet, modelViewProjection,
            mVertexProgram, mModelViewProjection, mPositionAttribute);
        if (!mHaveConstantState || packet.modelView != mLastConstantState.modelView)
        {
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mModelView, packet.modelView.data());
        }
        if (!mHaveConstantState || packet.textureMatrix != mLastConstantState.textureMatrix)
        {
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mTextureMatrix, packet.textureMatrix.data());
        }
        for (std::size_t index = 0; index < mShadowMatrices.size(); ++index)
        {
            static constexpr std::array<float, 16> DisabledShadowMatrix = {
                0.f, 0.f, 0.f, 2.f,
                0.f, 0.f, 0.f, 2.f,
                0.f, 0.f, 0.f, 0.f,
                0.f, 0.f, 0.f, 1.f,
            };
            if (!mHaveConstantState || (mShadowSamplingEnabled
                    && packet.shadowMatrices[index] != mLastConstantState.shadowMatrices[index]))
            {
                const auto& matrix = mShadowSamplingEnabled
                    ? packet.shadowMatrices[index] : DisabledShadowMatrix;
                rsxSetVertexProgramParameter(mContext, mVertexProgram,
                    mShadowMatrices[index], matrix.data());
            }
        }
        if (!mHaveConstantState
            || std::memcmp(&packet.material, &mLastConstantState.material,
                sizeof(packet.material)) != 0)
        {
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mMaterialAmbient, packet.material.ambient.data());
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mMaterialDiffuse, packet.material.diffuse.data());
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mMaterialEmission, packet.material.emission.data());
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mMaterialSpecular, packet.material.specular.data());
            const float shininess[4] = { packet.material.shininess, 0.f, 0.f, 0.f };
            rsxSetVertexProgramParameter(
                mContext, mVertexProgram, mMaterialShininess, shininess);
        }
        const bool diagnosticHardcodedGreenFragment
            = singlePlayerWorldDiagnosticHardcodedGreenFragmentEnabled();
        if (packet.diagnosticWorldVertexConstantFragment)
        {
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            if (packet.diagnosticWp986IdentityOverlay)
            {
                if (packet.diagnosticWp986IdentityPaletteIndex
                    >= mDiagnosticIdentityFragmentVariants.size())
                {
                    rejectDraw();
                    return false;
                }
                const DiagnosticIdentityFragmentVariant& variant
                    = mDiagnosticIdentityFragmentVariants[
                        packet.diagnosticWp986IdentityPaletteIndex];
                if (variant.microcode == nullptr)
                {
                    rejectDraw();
                    return false;
                }
                rsxLoadFragmentProgramLocation(mContext,
                    mDiagnosticConstantColorFragmentProgram,
                    variant.offset, GCM_LOCATION_RSX);
            }
            else
            {
                rsxLoadFragmentProgramLocation(mContext,
                    mDiagnosticConstantMagentaFragmentProgram,
                    mDiagnosticConstantMagentaFragmentMicrocodeOffset,
                    GCM_LOCATION_RSX);
            }
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        }
        else if (packet.diagnosticWorldVertexLightingFragment)
        {
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext, mUiFragmentProgram,
                mUiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        }
        else if (diagnosticHardcodedGreenFragment)
        {
            rsxSetAlphaTestEnable(mContext, GCM_FALSE);
            rsxSetBlendEnable(mContext, GCM_FALSE);
            rsxLoadFragmentProgramLocation(mContext,
                mDiagnosticConstantGreenFragmentProgram,
                mDiagnosticConstantGreenFragmentMicrocodeOffset,
                GCM_LOCATION_RSX);
            mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
            static bool reported = false;
            if (!reported)
            {
                std::printf(
                    "OPENMW_PS3_WORLDLIT_FRAGMENT_BINDING schema=1 "
                    "program=diagnostic_constant_green constants=0 "
                    "expected_color=green\n");
                std::fflush(stdout);
                reported = true;
            }
        }
        else if (!selectWorldFragmentVariant(packet))
        {
            rejectDraw();
            return false;
        }
        if (mHaveConstantState)
            ++mStats.constantStateReuses;
        else
            ++mStats.constantStateUpdates;
        mLastConstantState.projection = packet.projection;
        mLastConstantState.modelView = packet.modelView;
        mLastConstantState.textureMatrix = packet.textureMatrix;
        mLastConstantState.shadowMatrices = packet.shadowMatrices;
        mLastConstantState.material = packet.material;
        mLastConstantState.alphaRef = packet.alphaRef;
        mLastConstantState.alphaTest = packet.alphaTest;
        mHaveConstantState = true;

        if (packet.diagnosticWorldVertexLightingFragment)
        {
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mUiDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
        }
        else if (!packet.diagnosticWorldVertexConstantFragment
            && !diagnosticHardcodedGreenFragment)
        {
            rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
            if (!bindTexture(mDiffuseSampler, *textureResource,
                    packet.wrapS, packet.wrapT, packet.minFilter,
                    packet.magFilter, packet.maxAnisotropy, packet.lodBias))
            {
                rejectDraw();
                return false;
            }
            for (std::size_t index = 0; index < mShadowSamplers.size(); ++index)
            {
                if (!bindTexture(mShadowSamplers[index], *shadowResources[index],
                        Renderer::NativeWrapMode::ClampToEdge,
                        Renderer::NativeWrapMode::ClampToEdge,
                        Renderer::NativeFilterMode::Nearest,
                        Renderer::NativeFilterMode::Nearest, 1.f, 0.f))
                {
                    rejectDraw();
                    return false;
                }
            }
        }

        const std::uint32_t vertexOffset = geometryResource->vertexOffset;
        constexpr std::uint32_t VertexStride = sizeof(Renderer::NativeWorldVertex);
        rsxBindVertexArrayAttrib(mContext, mPositionAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, position), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mNormalAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, normal), VertexStride, 3,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mTexcoordAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord), VertexStride, 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mColorAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, color), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        if (packet.indexed)
        {
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                geometryResource->indexOffset + packet.first * sizeof(std::uint16_t),
                packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
        else
            rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, packet.first, packet.count);
        traceWp985ContributionAtlas(
            packet, mPositionAttribute, mModelViewProjection);
        traceWp986IdentityOverlay(
            packet, mPositionAttribute, mModelViewProjection);
        traceWp972RsxWorldDraw(packet);
        traceWp971RsxGeometryBoundary(packet.geometry,
            geometryResource->vertexOffset, geometryResource->indexOffset,
            geometryResource->vertexCount, geometryResource->indexCount,
            geometryResource->bytes, packet);
        rsxSetScissor(mContext, 0, 0, mFrameWidth, mFrameHeight);
        if (packet.diagnosticWorldVertexConstantFragment)
            ++mStats.diagnosticWorldVertexConstantFragmentDrawsSubmitted;
        if (packet.diagnosticWorldVertexLightingFragment)
            ++mStats.diagnosticWorldVertexLightingFragmentDrawsSubmitted;
        acceptDraw(packet.program);
        return true;
    }

    bool RsxNativeWorldBackend::submitShadowCaster(
        const Renderer::NativeDrawPacket& packet)
    {
        const GeometryResource* geometryResource = geometry(packet.geometry);
        const TextureResource* textureResource = texture(packet.texture);
        if (!mInitialized || !mFrameActive || !mShadowCascadeActive
            || geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned || packet.count == 0 || packet.count % 3U != 0
            || packet.depthNear < 0.f || packet.depthFar > 1.f
            || packet.depthNear > packet.depthFar || packet.shadowTextureCount != 0
            || !packet.alphaTest || !std::isfinite(packet.alphaRef)
            || std::fabs(packet.alphaRef - 0.5f) > 0.0001f
            || (packet.indexed && (geometryResource->indices == nullptr
                || packet.first > geometryResource->indexCount
                || packet.count > geometryResource->indexCount - packet.first))
            || (!packet.indexed && (packet.first > geometryResource->vertexCount
                || packet.count > geometryResource->vertexCount - packet.first)))
        {
            rejectDraw();
            return false;
        }

        // Restore every packet's channels, including after a depth-only draw.
        rsxSetColorMask(mContext, Renderer::colorWriteMaskWord(packet.colorWriteMask,
            GCM_COLOR_MASK_R, GCM_COLOR_MASK_G, GCM_COLOR_MASK_B, GCM_COLOR_MASK_A));

        const auto remainingWords = static_cast<std::uint32_t>(
            std::max<std::ptrdiff_t>(0, mContext->end - mContext->current));
        if (remainingWords < SubmissionPacketHeadroomWords)
        {
            if (rsxContextCallback(mContext, SubmissionPacketHeadroomWords) != 0)
            {
                rejectDraw();
                return false;
            }
            ++mStats.packetBoundaryRotations;
        }

        const float viewportScale[4] = {
            static_cast<float>(mFrameWidth) * 0.5f,
            static_cast<float>(mFrameHeight) * -0.5f,
            (packet.depthFar - packet.depthNear) * 0.5f,
            0.f,
        };
        const float viewportOffset[4] = {
            static_cast<float>(mFrameWidth) * 0.5f,
            static_cast<float>(mFrameHeight) * 0.5f,
            (packet.depthFar + packet.depthNear) * 0.5f,
            0.f,
        };
        rsxSetViewport(mContext, 0, 0, mFrameWidth, mFrameHeight,
            packet.depthNear, packet.depthFar, viewportScale, viewportOffset);
        // Shadow depth is encoded in the color target and reduced with MIN
        // blending. The ShadowAlpha program maps rejected coverage to 1.0,
        // making it a no-op without relying on fragment-kill ordering.
        rsxSetDepthTestEnable(mContext, GCM_FALSE);
        rsxSetDepthWriteEnable(mContext, GCM_FALSE);
        rsxSetFrontFace(mContext, packet.frontWinding == Renderer::FrontWinding::Clockwise
                ? GCM_FRONTFACE_CW : GCM_FRONTFACE_CCW);
        if (packet.cullMode == Renderer::CullMode::FrontAndBack)
        {
            acceptDraw(packet.program);
            return true;
        }
        if (packet.cullMode == Renderer::CullMode::None)
            rsxSetCullFaceEnable(mContext, GCM_FALSE);
        else
        {
            rsxSetCullFace(mContext, packet.cullMode == Renderer::CullMode::Front
                    ? GCM_CULL_FRONT : GCM_CULL_BACK);
            rsxSetCullFaceEnable(mContext, GCM_TRUE);
        }

        const std::array<float, 16> modelViewProjection
            = multiply(packet.projection, packet.modelView);
        rsxSetVertexProgramParameter(mContext, mShadowVertexProgram,
            mShadowModelViewProjection, modelViewProjection.data());
        rsxSetVertexProgramParameter(mContext, mShadowVertexProgram,
            mShadowTextureMatrix, packet.textureMatrix.data());
        const float materialAlpha[4] = { packet.material.diffuse[3], 0.f, 0.f, 0.f };
        rsxSetVertexProgramParameter(mContext, mShadowVertexProgram,
            mShadowMaterialAlpha, materialAlpha);

        rsxInvalidateTextureCache(mContext, GCM_INVALIDATE_TEXTURE);
        if (!bindTexture(mShadowDiffuseSampler, *textureResource,
                packet.wrapS, packet.wrapT, packet.minFilter, packet.magFilter,
                packet.maxAnisotropy, packet.lodBias))
        {
            rejectDraw();
            return false;
        }

        const std::uint32_t vertexOffset = geometryResource->vertexOffset;
        constexpr std::uint32_t VertexStride = sizeof(Renderer::NativeWorldVertex);
        rsxBindVertexArrayAttrib(mContext, mShadowPositionAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, position), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mShadowTexcoordAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, texCoord), VertexStride, 2,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        rsxBindVertexArrayAttrib(mContext, mShadowColorAttribute->index, 0,
            vertexOffset + offsetof(Renderer::NativeWorldVertex, color), VertexStride, 4,
            GCM_VERTEX_DATA_TYPE_F32, GCM_LOCATION_RSX);
        if (packet.indexed)
        {
            rsxDrawIndexArray(mContext, GCM_TYPE_TRIANGLES,
                geometryResource->indexOffset + packet.first * sizeof(std::uint16_t),
                packet.count, GCM_INDEX_TYPE_16B, GCM_LOCATION_RSX);
        }
        else
            rsxDrawVertexArray(mContext, GCM_TYPE_TRIANGLES, packet.first, packet.count);
        acceptDraw(packet.program);
        return true;
    }

    void RsxNativeWorldBackend::releaseGeometry(Renderer::NativeResourceHandle handle)
    {
        GeometryResource* resource = geometry(handle);
        if (resource == nullptr)
            return;
        const std::uint16_t generation = resource->generation;
        const std::size_t bytes = resource->bytes;
        const Renderer::NativeResourceClass resourceClass = resource->resourceClass;
        const RetiredAllocation retirement { resource->vertices, resource->indices, bytes, 0 };
        *resource = {};
        resource->generation = generation;
        mStats.residentGeometryBytes -= std::min(mStats.residentGeometryBytes, bytes);
        if (resourceClass == Renderer::NativeResourceClass::World
            && mWorldGeometryResources != 0)
            --mWorldGeometryResources;
        ++mStats.geometryReleases;
        queueRetirement(retirement);
    }

    void RsxNativeWorldBackend::releaseTexture(Renderer::NativeResourceHandle handle)
    {
        TextureResource* resource = texture(handle);
        if (resource == nullptr)
            return;
        const std::uint16_t generation = resource->generation;
        const std::size_t bytes = resource->bytes;
        const bool owned = resource->owned;
        const Renderer::NativeResourceClass resourceClass = resource->resourceClass;
        const RetiredAllocation retirement { resource->pixels, nullptr, 0, bytes };
        *resource = {};
        resource->generation = generation;
        if (owned)
        {
            mStats.residentTextureBytes -= std::min(mStats.residentTextureBytes, bytes);
            if (resourceClass == Renderer::NativeResourceClass::World
                && mWorldTextureResources != 0)
                --mWorldTextureResources;
            ++mStats.textureReleases;
            queueRetirement(retirement);
        }
    }

    void RsxNativeWorldBackend::clearFrameTextures()
    {
        for (FrameTextureEntry& entry : mFrameTextures)
        {
            if (entry.valid)
                releaseTexture(entry.handle);
            entry = {};
        }
    }

    void RsxNativeWorldBackend::shutdown()
    {
        sunQuery = {};
        Renderer::sunVisibleRatio.store(0.f, std::memory_order_relaxed);
        endDepthSurfaceOverride();
        mShadowCascadeActive = false;
        mFrameActive = false;
        clearFrameTextures();
        if (mContext != nullptr && (mAllocatedGeometryBytes != 0 || mAllocatedTextureBytes != 0))
            rsxFinish(mContext, mRetirementFinishReference++);
        for (GeometryResource& resource : mGeometry)
        {
            if (resource.indices != nullptr)
                rsxFree(resource.indices);
            if (resource.vertices != nullptr)
                rsxFree(resource.vertices);
            resource = {};
        }
        for (TextureResource& resource : mTextures)
        {
            if (resource.owned && resource.pixels != nullptr)
                rsxFree(resource.pixels);
            resource = {};
        }
        for (RetirementEpoch& epoch : mRetirementEpochs)
        {
            for (std::size_t index = 0; index < epoch.count; ++index)
            {
                const RetiredAllocation& allocation = epoch.allocations[index];
                if (allocation.secondary != nullptr)
                    rsxFree(allocation.secondary);
                if (allocation.primary != nullptr)
                    rsxFree(allocation.primary);
            }
            epoch = {};
        }
        for (TerrainFragmentEpoch& epoch : mTerrainFragmentEpochs)
        {
            if (epoch.microcode != nullptr)
                rsxFree(epoch.microcode);
            epoch = {};
        }
        mTerrainFragmentMicrocodeBytes = 0;
        for (TerrainFragmentEpoch& epoch : mTerrainBlendFragmentEpochs)
        {
            if (epoch.microcode != nullptr)
                rsxFree(epoch.microcode);
            epoch = {};
        }
        mTerrainBlendFragmentMicrocodeBytes = 0;
        if (mSkyFragmentMicrocode != nullptr)
            rsxFree(mSkyFragmentMicrocode);
        if (mDiagnosticWposDepthFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticWposDepthFragmentMicrocode);
        if (mDiagnosticWposDepthCenteredFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticWposDepthCenteredFragmentMicrocode);
        for (std::uint32_t*& microcode
            : mDiagnosticCloudFragmentInputsMicrocodes)
        {
            if (microcode != nullptr)
                rsxFree(microcode);
            microcode = nullptr;
        }
        if (mDiagnosticCloudFinalOutputMicrocode != nullptr)
            rsxFree(mDiagnosticCloudFinalOutputMicrocode);
        releaseWorldFragmentVariants();
        if (mShadowFragmentMicrocode != nullptr)
            rsxFree(mShadowFragmentMicrocode);
        if (mUiFragmentMicrocode != nullptr)
            rsxFree(mUiFragmentMicrocode);
        if (mUiStereoMrtFragmentMicrocode != nullptr)
            rsxFree(mUiStereoMrtFragmentMicrocode);
        for (DiagnosticIdentityFragmentVariant& variant
            : mDiagnosticIdentityFragmentVariants)
        {
            if (variant.microcode != nullptr)
                rsxFree(variant.microcode);
            variant = {};
        }
        if (mDiagnosticConstantMagentaFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticConstantMagentaFragmentMicrocode);
        if (mDiagnosticTerrainFixedUvFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticTerrainFixedUvFragmentMicrocode);
        if (mDiagnosticTerrainInterpolatedUvFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticTerrainInterpolatedUvFragmentMicrocode);
        if (mDiagnosticConstantGreenFragmentMicrocode != nullptr)
            rsxFree(mDiagnosticConstantGreenFragmentMicrocode);
        mContext = nullptr;
        mVertexProgram = nullptr;
        mFragmentProgram = nullptr;
        mVertexMicrocode = nullptr;
        mTerrainVertexProgram = nullptr;
        mTerrainFragmentProgram = nullptr;
        mTerrainVertexMicrocode = nullptr;
        mTerrainPositionAttribute = nullptr;
        mTerrainNormalAttribute = nullptr;
        mTerrainTexcoordAttribute = nullptr;
        mTerrainColorAttribute = nullptr;
        mTerrainDiffuseSampler = nullptr;
        mTerrainModelViewProjection = nullptr;
        mTerrainModelView = nullptr;
        mTerrainTextureMatrix = nullptr;
        mTerrainLightPosition = {};
        mTerrainLightAmbient = {};
        mTerrainLightDiffuse = {};
        mTerrainLightSpecular = {};
        mTerrainLightAttenuation = {};
        mTerrainPointLightCount = nullptr;
        mTerrainMaterialEmission = nullptr;
        mTerrainMaterialSpecular = nullptr;
        mTerrainMaterialShininess = nullptr;
        mTerrainGlobalAmbient = nullptr;
        mTerrainFogColor = nullptr;
        mTerrainFogStart = nullptr;
        mTerrainFogScale = nullptr;
        mTerrainBlendVertexProgram = nullptr;
        mTerrainBlendFragmentProgram = nullptr;
        mTerrainBlendVertexMicrocode = nullptr;
        mTerrainBlendPositionAttribute = nullptr;
        mTerrainBlendNormalAttribute = nullptr;
        mTerrainBlendTexcoordAttribute = nullptr;
        mTerrainBlendColorAttribute = nullptr;
        mTerrainBlendDiffuseSampler = nullptr;
        mTerrainBlendMapSampler = nullptr;
        mTerrainBlendModelViewProjection = nullptr;
        mTerrainBlendModelView = nullptr;
        mTerrainBlendTextureMatrix = nullptr;
        mTerrainBlendMapTextureMatrix = nullptr;
        mTerrainBlendLightPosition = {};
        mTerrainBlendLightAmbient = {};
        mTerrainBlendLightDiffuse = {};
        mTerrainBlendLightSpecular = {};
        mTerrainBlendLightAttenuation = {};
        mTerrainBlendPointLightCount = nullptr;
        mTerrainBlendMaterialEmission = nullptr;
        mTerrainBlendMaterialSpecular = nullptr;
        mTerrainBlendMaterialShininess = nullptr;
        mTerrainBlendGlobalAmbient = nullptr;
        mTerrainBlendFogColor = nullptr;
        mTerrainBlendFogStart = nullptr;
        mTerrainBlendFogScale = nullptr;
        mSkyVertexProgram = nullptr;
        mSkyFragmentProgram = nullptr;
        mSkyVertexMicrocode = nullptr;
        mSkyFragmentMicrocode = nullptr;
        mSkyFragmentMicrocodeOffset = 0;
        mDiagnosticWposDepthFragmentProgram = nullptr;
        mDiagnosticWposDepthFragmentMicrocode = nullptr;
        mDiagnosticWposDepthFragmentMicrocodeOffset = 0;
        mDiagnosticWposDepthCenteredFragmentProgram = nullptr;
        mDiagnosticWposDepthCenteredFragmentMicrocode = nullptr;
        mDiagnosticWposDepthCenteredFragmentMicrocodeOffset = 0;
        mDiagnosticCloudFragmentInputsProgram = nullptr;
        mDiagnosticCloudFragmentInputsMicrocodes = {};
        mDiagnosticCloudFragmentInputsMicrocodeOffsets = {};
        mDiagnosticCloudFragmentInputsMicrocodeBytes = 0;
        mDiagnosticCloudFragmentInputsDiffuseSampler = nullptr;
        mDiagnosticCloudFragmentInputsSelector = nullptr;
        mDiagnosticCloudFinalOutputProgram = nullptr;
        mDiagnosticCloudFinalOutputMicrocode = nullptr;
        mDiagnosticCloudFinalOutputMicrocodeOffset = 0;
        mDiagnosticCloudFinalOutputDiffuseSampler = nullptr;
        mSkyPositionAttribute = nullptr;
        mSkyTexcoordAttribute = nullptr;
        mSkyColorAttribute = nullptr;
        mSkyDiffuseSampler = nullptr;
        mSkyModelViewProjection = nullptr;
        mSkyTextureMatrix = nullptr;
        mSkyMaterialEmission = nullptr;
        mSkyFogColor = nullptr;
        mSkyParameters = nullptr;
        mShadowVertexProgram = nullptr;
        mShadowFragmentProgram = nullptr;
        mShadowVertexMicrocode = nullptr;
        mShadowFragmentMicrocode = nullptr;
        mShadowFragmentMicrocodeOffset = 0;
        mUiVertexProgram = nullptr;
        mUiFragmentProgram = nullptr;
        mUiStereoMrtFragmentProgram = nullptr;
        mUiVertexMicrocode = nullptr;
        mUiFragmentMicrocode = nullptr;
        mUiFragmentMicrocodeOffset = 0;
        mUiStereoMrtFragmentMicrocode = nullptr;
        mUiStereoMrtFragmentMicrocodeOffset = 0;
        mUiPositionAttribute = nullptr;
        mUiTexcoordAttribute = nullptr;
        mUiColorAttribute = nullptr;
        mUiDiffuseSampler = nullptr;
        mUiStereoMrtDiffuseSampler = nullptr;
        mUiTextureMatrix = nullptr;
        mDiagnosticWorldPositionConstantColorVertexProgram = nullptr;
        mDiagnosticWorldPositionConstantColorVertexMicrocode = nullptr;
        mDiagnosticWorldPositionConstantColorPositionAttribute = nullptr;
        mDiagnosticWorldPositionConstantColorTexcoordAttribute = nullptr;
        mDiagnosticWorldPositionConstantColorModelViewProjection = nullptr;
        mDiagnosticWorldPositionConstantColorTextureMatrix = nullptr;
        mDiagnosticWorldPositionVertexColorVertexProgram = nullptr;
        mDiagnosticWorldPositionVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldPositionVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldPositionVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldPositionVertexColorColorAttribute = nullptr;
        mDiagnosticWorldPositionVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldPositionVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldSignatureVertexColorVertexProgram = nullptr;
        mDiagnosticWorldSignatureVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldSignatureVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldSignatureVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldSignatureVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldSignatureVertexColorColorAttribute = nullptr;
        mDiagnosticWorldSignatureVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldSignatureVertexColorModelView = nullptr;
        mDiagnosticWorldSignatureVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldSignatureVertexColorShadowMatrices = {};
        mDiagnosticWorldInputVertexColorVertexProgram = nullptr;
        mDiagnosticWorldInputVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldInputVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldInputVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldInputVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldInputVertexColorColorAttribute = nullptr;
        mDiagnosticWorldInputVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldInputVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldViewPositionVertexColorVertexProgram = nullptr;
        mDiagnosticWorldViewPositionVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldViewPositionVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldViewPositionVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldViewPositionVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldViewPositionVertexColorColorAttribute = nullptr;
        mDiagnosticWorldViewPositionVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldViewPositionVertexColorModelView = nullptr;
        mDiagnosticWorldViewPositionVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldShadow0VertexColorVertexProgram = nullptr;
        mDiagnosticWorldShadow0VertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldShadow0VertexColorPositionAttribute = nullptr;
        mDiagnosticWorldShadow0VertexColorNormalAttribute = nullptr;
        mDiagnosticWorldShadow0VertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldShadow0VertexColorColorAttribute = nullptr;
        mDiagnosticWorldShadow0VertexColorModelViewProjection = nullptr;
        mDiagnosticWorldShadow0VertexColorModelView = nullptr;
        mDiagnosticWorldShadow0VertexColorTextureMatrix = nullptr;
        mDiagnosticWorldShadow0VertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldShadow1VertexColorVertexProgram = nullptr;
        mDiagnosticWorldShadow1VertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldShadow1VertexColorPositionAttribute = nullptr;
        mDiagnosticWorldShadow1VertexColorNormalAttribute = nullptr;
        mDiagnosticWorldShadow1VertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldShadow1VertexColorColorAttribute = nullptr;
        mDiagnosticWorldShadow1VertexColorModelViewProjection = nullptr;
        mDiagnosticWorldShadow1VertexColorModelView = nullptr;
        mDiagnosticWorldShadow1VertexColorTextureMatrix = nullptr;
        mDiagnosticWorldShadow1VertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldShadow1VertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldShadow2VertexColorVertexProgram = nullptr;
        mDiagnosticWorldShadow2VertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldShadow2VertexColorPositionAttribute = nullptr;
        mDiagnosticWorldShadow2VertexColorNormalAttribute = nullptr;
        mDiagnosticWorldShadow2VertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldShadow2VertexColorColorAttribute = nullptr;
        mDiagnosticWorldShadow2VertexColorModelViewProjection = nullptr;
        mDiagnosticWorldShadow2VertexColorModelView = nullptr;
        mDiagnosticWorldShadow2VertexColorTextureMatrix = nullptr;
        mDiagnosticWorldShadow2VertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldShadow2VertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldShadow2VertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldSecondaryVertexColorVertexProgram = nullptr;
        mDiagnosticWorldSecondaryVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldSecondaryVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldSecondaryVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldSecondaryVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldSecondaryVertexColorColorAttribute = nullptr;
        mDiagnosticWorldSecondaryVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldSecondaryVertexColorModelView = nullptr;
        mDiagnosticWorldSecondaryVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldSecondaryVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldSecondaryVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldSecondaryVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldViewShadowsVertexColorVertexProgram = nullptr;
        mDiagnosticWorldViewShadowsVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldViewShadowsVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldViewShadowsVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldViewShadowsVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldViewShadowsVertexColorColorAttribute = nullptr;
        mDiagnosticWorldViewShadowsVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldViewShadowsVertexColorModelView = nullptr;
        mDiagnosticWorldViewShadowsVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldViewShadowsVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorVertexProgram = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorColorAttribute = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorModelView = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldGlobalAmbientVertexColorGlobalAmbient = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorVertexProgram = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorColorAttribute = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorModelView = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorGlobalAmbient = nullptr;
        mDiagnosticWorldMaterialAmbientVertexColorMaterialAmbient = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorVertexProgram = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorColorAttribute = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorModelView = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorGlobalAmbient = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorMaterialAmbient = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorMaterialEmission = nullptr;
        mDiagnosticWorldAmbientEmissionVertexColorEmissiveMultiplier = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorVertexProgram = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorColorAttribute = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorModelView = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorLightPosition0 = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorLightDiffuse0 = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorGlobalAmbient = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialAmbient = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialDiffuse = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorMaterialEmission = nullptr;
        mDiagnosticWorldDirectionalDiffuseVertexColorEmissiveMultiplier = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorVertexProgram = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorVertexMicrocode = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorPositionAttribute = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorNormalAttribute = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorTexcoordAttribute = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorColorAttribute = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorModelViewProjection = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorModelView = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorTextureMatrix = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix0 = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix1 = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorShadowMatrix2 = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorLightPosition = {};
        mDiagnosticWorldPointLightPrimaryVertexColorLightAmbient = {};
        mDiagnosticWorldPointLightPrimaryVertexColorLightDiffuse = {};
        mDiagnosticWorldPointLightPrimaryVertexColorLightAttenuation = {};
        mDiagnosticWorldPointLightPrimaryVertexColorPointLightCount = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorGlobalAmbient = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialAmbient = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialDiffuse = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorMaterialEmission = nullptr;
        mDiagnosticWorldPointLightPrimaryVertexColorEmissiveMultiplier = nullptr;
        mDiagnosticConstantMagentaFragmentProgram = nullptr;
        mDiagnosticConstantMagentaFragmentMicrocode = nullptr;
        mDiagnosticConstantMagentaFragmentMicrocodeOffset = 0;
        mDiagnosticTerrainFixedUvFragmentProgram = nullptr;
        mDiagnosticTerrainFixedUvFragmentMicrocode = nullptr;
        mDiagnosticTerrainFixedUvFragmentMicrocodeOffset = 0;
        mDiagnosticTerrainFixedUvDiffuseSampler = nullptr;
        mDiagnosticTerrainInterpolatedUvFragmentProgram = nullptr;
        mDiagnosticTerrainInterpolatedUvFragmentMicrocode = nullptr;
        mDiagnosticTerrainInterpolatedUvFragmentMicrocodeOffset = 0;
        mDiagnosticTerrainInterpolatedUvDiffuseSampler = nullptr;
        mDiagnosticConstantGreenFragmentProgram = nullptr;
        mDiagnosticConstantGreenFragmentMicrocode = nullptr;
        mDiagnosticConstantGreenFragmentMicrocodeOffset = 0;
        mDiagnosticConstantColorFragmentProgram = nullptr;
        mDiagnosticConstantColor = nullptr;
        mStats = {};
        mAllocatedGeometryBytes = 0;
        mAllocatedTextureBytes = 0;
        mWorldGeometryResources = 0;
        mWorldTextureResources = 0;
        mLastRejectReason = Renderer::NativeBackendRejectReason::None;
        mCurrentRetirementEpoch = 0;
        mLastSealedRetirementEpoch = 0;
        mRetirementFinishReference = 0x13080001U;
        mLastConstantState = {};
        mWorldFrameState = {};
        mSkyAtmosphereBackground = {};
        mHaveConstantState = false;
        mHaveSkyAtmosphereBackground = false;
        mHaveSealedRetirementEpoch = false;
        mShadowSamplingEnabled = true;
        mInitialized = false;
        mFrameWidth = 0;
        mFrameHeight = 0;
        mWorldFrameWidth = 0;
        mWorldFrameHeight = 0;
        mActiveShadowCascade = 0;
        mEyeSurfaces = {};
        mStereoLogicalWidth = 0;
        mStereoLogicalHeight = 0;
        mStereoEyeWidth = 0;
        mStereoEyeHeight = 0;
        mBoundDrawTarget = Renderer::NativeDrawTarget::Current;
        mStereoRoutingEnabled = false;
    }
}
