[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string] $ExpectedEbootSha256 = `
        '6b6fc1620f9044956aba95e91bc0ef8978bc02f82dc8f57d3c2287ed664d8c76',

    [ValidateSet('WP-961', 'WP-965', 'WP-966', 'WP-967', 'WP-968', 'WP-969', 'WP-970', 'WP-971', 'WP-972', 'WP-973', 'WP-974', 'WP-975', 'WP-976', 'WP-977', 'WP-978', 'WP-979', 'WP-980', 'WP-981', 'WP-982', 'WP-983', 'WP-984', 'WP-985', 'WP-986', 'WP-987', 'WP-990', 'WP-992', 'WP-993', 'WP-994', 'WP-995', 'WP-996', 'WP-997', 'WP-998', 'WP-999', 'WP-1000', 'WP-1001', 'WP-1002', 'WP-1003', 'WP-1004', 'WP-1005', 'WP-1006', 'WP-1007', 'WP-1008', 'WP-1010', 'WP-1011', 'WP-1012', 'WP-1013', 'WP-1014', 'WP-1015', 'WP-1016', 'WP-1017', 'WP-1019', 'WP-1020', 'WP-1021', 'WP-1022', 'WP-1023', 'WP-1024', 'WP-1025', 'WP-1026', 'WP-1027', 'WP-1028', 'WP-1029', 'WP-1030')]
    [string] $ExpectedStageWorkPackage = 'WP-961',

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = $ExpectedEbootSha256.ToLowerInvariant()
$initialCell = 'Unknown Shipwreck, Cabin'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-graphics-quality-rpcs3-wp957.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_native_world_frame_readback.py'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $baseRunner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_ready.txt'
$guestReadback = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_readback.txt'
$guestImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_frame.ppm'
$capturedReady = Join-Path $EvidenceDirectory 'guest-door-transition-ready.txt'
$capturedReadback = Join-Path $EvidenceDirectory `
    'guest-door-transition-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory 'guest-door-transition-frame.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'door-transition-frame-verification.json'
$guestWp977DeepCensus = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp977_terrain_blend_deep_census.txt'
$capturedWp977DeepCensus = Join-Path $EvidenceDirectory `
    'terrain-blend-deep-census.txt'
$guestWp979EnvironmentTransform = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp979_environment_transform_census.txt'
$capturedWp979EnvironmentTransform = Join-Path $EvidenceDirectory `
    'environment-transform-census.txt'
$guestWp980OrthographicTerrainGuard = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp980_orthographic_terrain_guard.txt'
$capturedWp980OrthographicTerrainGuard = Join-Path $EvidenceDirectory `
    'orthographic-terrain-guard.txt'
$guestWp981PerspectiveWorldLitCensus = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp981_perspective_worldlit_census.txt'
$capturedWp981PerspectiveWorldLitCensus = Join-Path $EvidenceDirectory `
    'perspective-worldlit-census.txt'
$guestWp982PostDoorMixedWGuard = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp982_post_door_mixed_w_guard.txt'
$capturedWp982PostDoorMixedWGuard = Join-Path $EvidenceDirectory `
    'post-door-mixed-w-guard.txt'
$guestWp982PostDoorMixedWArmed = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp982_post_door_mixed_w_guard_armed.txt'
$capturedWp982PostDoorMixedWArmed = Join-Path $EvidenceDirectory `
    'post-door-mixed-w-guard-armed.txt'
$guestWp983PostDoorAllNegativeWGuard = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp983_post_door_all_negative_w_guard.txt'
$capturedWp983PostDoorAllNegativeWGuard = Join-Path $EvidenceDirectory `
    'post-door-all-negative-w-guard.txt'
$guestWp983PostDoorAllNegativeWArmed = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp983_post_door_all_negative_w_guard_armed.txt'
$capturedWp983PostDoorAllNegativeWArmed = Join-Path $EvidenceDirectory `
    'post-door-all-negative-w-guard-armed.txt'
$guestWp983CameraToggleComplete = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp983_camera_toggle_complete.txt'
$capturedWp983CameraToggleComplete = Join-Path $EvidenceDirectory `
    'wp983-camera-toggle-complete.txt'
$guestWp984MatrixConventionAnchor = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp984_matrix_convention_anchor.txt'
$capturedWp984MatrixConventionAnchor = Join-Path $EvidenceDirectory `
    'matrix-convention-anchor.txt'
$guestWp985ContributionAtlas = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp985_contribution_atlas.txt'
$capturedWp985ContributionAtlas = Join-Path $EvidenceDirectory `
    'contribution-atlas.txt'
$guestWp985ContributionAtlasReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp985_contribution_atlas_ready.txt'
$capturedWp985ContributionAtlasReady = Join-Path $EvidenceDirectory `
    'contribution-atlas-ready.txt'
$guestWp986IdentityOverlay = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp986_identity_overlay.txt'
$capturedWp986IdentityOverlay = Join-Path $EvidenceDirectory `
    'identity-overlay.txt'
$guestWp986IdentityOverlayReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp986_identity_overlay_ready.txt'
$capturedWp986IdentityOverlayReady = Join-Path $EvidenceDirectory `
    'identity-overlay-ready.txt'
$guestWp987DominantShapeSuppression = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp987_dominant_shape_suppression.txt'
$capturedWp987DominantShapeSuppression = Join-Path $EvidenceDirectory `
    'dominant-shape-suppression.txt'
$guestWp987DominantShapeSuppressionReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp987_dominant_shape_suppression_ready.txt'
$capturedWp987DominantShapeSuppressionReady = Join-Path $EvidenceDirectory `
    'dominant-shape-suppression-ready.txt'
$guestWp996SkyLifecycle = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp996_sky_lifecycle.txt'
$capturedWp996SkyLifecycle = Join-Path $EvidenceDirectory `
    'sky-lifecycle.txt'
$guestWp997RenderBinInvocations = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp997_render_bin_invocations.txt'
$capturedWp997RenderBinInvocations = Join-Path $EvidenceDirectory `
    'render-bin-invocations.txt'
$guestWp998SkyRejections = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp998_sky_rejections.txt'
$capturedWp998SkyRejections = Join-Path $EvidenceDirectory `
    'sky-rejections.txt'
$guestWp999SkyLeafContract = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp999_sky_leaf_contract.txt'
$capturedWp999SkyLeafContract = Join-Path $EvidenceDirectory `
    'sky-leaf-contract.txt'
$guestWp1000SkyNative = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1000_sky_native.txt'
$capturedWp1000SkyNative = Join-Path $EvidenceDirectory `
    'sky-native-submission.txt'
$guestWp1003CloudContract = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1003_cloud_contract.txt'
$capturedWp1003CloudContract = Join-Path $EvidenceDirectory `
    'cloud-contract.txt'
$guestWp1004CloudRasterCandidates = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1004_cloud_raster_candidates.txt'
$capturedWp1004CloudRasterCandidates = Join-Path $EvidenceDirectory `
    'cloud-raster-candidates.txt'
$guestWp1005CloudFrontFace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1005_cloud_front_face.txt'
$capturedWp1005CloudFrontFace = Join-Path $EvidenceDirectory `
    'cloud-front-face.txt'
$guestWp1006CloudFrozenAb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1006_cloud_frozen_ab.txt'
$capturedWp1006CloudFrozenAb = Join-Path $EvidenceDirectory `
    'cloud-frozen-ab.txt'
$guestWp1006CloudFrozenControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1006_cloud_frozen_control.ppm'
$capturedWp1006CloudFrozenControl = Join-Path $EvidenceDirectory `
    'cloud-frozen-control.ppm'
$guestWp1006CloudFrozenCompensated = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1006_cloud_frozen_compensated.ppm'
$capturedWp1006CloudFrozenCompensated = Join-Path $EvidenceDirectory `
    'cloud-frozen-compensated.ppm'
$guestWp1007CloudCullDisabledAb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1007_cloud_cull_disabled_ab.txt'
$capturedWp1007CloudCullDisabledAb = Join-Path $EvidenceDirectory `
    'cloud-cull-disabled-ab.txt'
$guestWp1007CloudCullControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1007_cloud_cull_control.ppm'
$capturedWp1007CloudCullControl = Join-Path $EvidenceDirectory `
    'cloud-cull-control.ppm'
$guestWp1007CloudCullDisabled = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1007_cloud_cull_disabled.ppm'
$capturedWp1007CloudCullDisabled = Join-Path $EvidenceDirectory `
    'cloud-cull-disabled.ppm'
$guestWp1008CloudDepthDisabledAb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1008_cloud_depth_disabled_ab.txt'
$capturedWp1008CloudDepthDisabledAb = Join-Path $EvidenceDirectory `
    'cloud-depth-disabled-ab.txt'
$guestWp1008CloudDepthControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1008_cloud_depth_control.ppm'
$capturedWp1008CloudDepthControl = Join-Path $EvidenceDirectory `
    'cloud-depth-control.ppm'
$guestWp1008CloudDepthDisabled = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1008_cloud_depth_disabled.ppm'
$capturedWp1008CloudDepthDisabled = Join-Path $EvidenceDirectory `
    'cloud-depth-disabled.ppm'
$guestWp1010CloudDepthCensus = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1010_cloud_depth_census.txt'
$capturedWp1010CloudDepthCensus = Join-Path $EvidenceDirectory `
    'cloud-depth-census.txt'
$guestWp1011CloudWposDepth = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1011_cloud_wpos_depth.txt'
$capturedWp1011CloudWposDepth = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth.txt'
$guestWp1011CloudWposDepthControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1011_cloud_wpos_depth_control.ppm'
$capturedWp1011CloudWposDepthControl = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth-control.ppm'
$guestWp1011CloudWposDepthEncoded = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1011_cloud_wpos_depth_encoded.ppm'
$capturedWp1011CloudWposDepthEncoded = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth-encoded.ppm'
$guestWp1012CloudWposDepthCentered = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1012_cloud_wpos_depth_centered.txt'
$capturedWp1012CloudWposDepthCentered = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth-centered.txt'
$guestWp1012CloudWposDepthCenteredControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1012_cloud_wpos_depth_centered_control.ppm'
$capturedWp1012CloudWposDepthCenteredControl = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth-centered-control.ppm'
$guestWp1012CloudWposDepthCenteredEncoded = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1012_cloud_wpos_depth_centered_encoded.ppm'
$capturedWp1012CloudWposDepthCenteredEncoded = Join-Path $EvidenceDirectory `
    'cloud-wpos-depth-centered-encoded.ppm'
$guestWp1013CloudDepthCompareAtlas = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1013_cloud_depth_compare_atlas.txt'
$capturedWp1013CloudDepthCompareAtlas = Join-Path $EvidenceDirectory `
    'cloud-depth-compare-atlas.txt'
$guestWp1013CloudDepthCompareControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1013_cloud_depth_compare_control.ppm'
$capturedWp1013CloudDepthCompareControl = Join-Path $EvidenceDirectory `
    'cloud-depth-compare-control.ppm'
$guestWp1013CloudDepthCompareImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1013_cloud_depth_compare_atlas.ppm'
$capturedWp1013CloudDepthCompareImage = Join-Path $EvidenceDirectory `
    'cloud-depth-compare-atlas.ppm'
$guestWp1014CloudFragmentDepthBlendAtlas = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1014_cloud_fragment_depth_blend_atlas.txt'
$capturedWp1014CloudFragmentDepthBlendAtlas = Join-Path $EvidenceDirectory `
    'cloud-fragment-depth-blend-atlas.txt'
$guestWp1014CloudFragmentDepthBlendControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1014_cloud_fragment_depth_blend_control.ppm'
$capturedWp1014CloudFragmentDepthBlendControl = Join-Path $EvidenceDirectory `
    'cloud-fragment-depth-blend-control.ppm'
$guestWp1014CloudFragmentDepthBlendImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1014_cloud_fragment_depth_blend_atlas.ppm'
$capturedWp1014CloudFragmentDepthBlendImage = Join-Path $EvidenceDirectory `
    'cloud-fragment-depth-blend-atlas.ppm'
$guestWp1015CloudLateDepthReassert = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1015_cloud_late_depth_reassert.txt'
$capturedWp1015CloudLateDepthReassert = Join-Path $EvidenceDirectory `
    'cloud-late-depth-reassert.txt'
$guestWp1015CloudLateDepthControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1015_cloud_late_depth_control.ppm'
$capturedWp1015CloudLateDepthControl = Join-Path $EvidenceDirectory `
    'cloud-late-depth-control.ppm'
$guestWp1015CloudLateDepthReasserted = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1015_cloud_late_depth_reasserted.ppm'
$capturedWp1015CloudLateDepthReasserted = Join-Path $EvidenceDirectory `
    'cloud-late-depth-reasserted.ppm'
$guestWp1017CloudPassiveContribution = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1017_cloud_passive_contribution.txt'
$capturedWp1017CloudPassiveContribution = Join-Path $EvidenceDirectory `
    'cloud-passive-contribution.txt'
$guestWp1017CloudPassivePre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1017_cloud_passive_pre.ppm'
$capturedWp1017CloudPassivePre = Join-Path $EvidenceDirectory `
    'cloud-passive-pre.ppm'
$guestWp1017CloudPassivePost = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1017_cloud_passive_post.ppm'
$capturedWp1017CloudPassivePost = Join-Path $EvidenceDirectory `
    'cloud-passive-post.ppm'
$guestWp1019CloudFragmentInputs = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_fragment_inputs.txt'
$capturedWp1019CloudFragmentInputs = Join-Path $EvidenceDirectory `
    'cloud-fragment-inputs.txt'
$guestWp1019CloudFragmentInputsPre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_fragment_inputs_pre.ppm'
$capturedWp1019CloudFragmentInputsPre = Join-Path $EvidenceDirectory `
    'cloud-fragment-inputs-pre.ppm'
$guestWp1019CloudSampledRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_sampled_rgb.ppm'
$capturedWp1019CloudSampledRgb = Join-Path $EvidenceDirectory `
    'cloud-sampled-rgb.ppm'
$guestWp1019CloudSampledAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_sampled_alpha.ppm'
$capturedWp1019CloudSampledAlpha = Join-Path $EvidenceDirectory `
    'cloud-sampled-alpha.ppm'
$guestWp1019CloudVertexAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_vertex_alpha.ppm'
$capturedWp1019CloudVertexAlpha = Join-Path $EvidenceDirectory `
    'cloud-vertex-alpha.ppm'
$guestWp1019CloudProductionRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1019_cloud_production_rgb.ppm'
$capturedWp1019CloudProductionRgb = Join-Path $EvidenceDirectory `
    'cloud-production-rgb.ppm'
$guestWp1020CloudFinalOutput = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1020_cloud_final_output.txt'
$capturedWp1020CloudFinalOutput = Join-Path $EvidenceDirectory `
    'cloud-final-output.txt'
$guestWp1020CloudFinalOutputPre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1020_cloud_final_output_pre.ppm'
$capturedWp1020CloudFinalOutputPre = Join-Path $EvidenceDirectory `
    'cloud-final-output-pre.ppm'
$guestWp1020CloudBlendedProduction = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1020_cloud_blended_production.ppm'
$capturedWp1020CloudBlendedProduction = Join-Path $EvidenceDirectory `
    'cloud-blended-production.ppm'
$guestWp1020CloudParametersAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1020_cloud_parameters_alpha.ppm'
$capturedWp1020CloudParametersAlpha = Join-Path $EvidenceDirectory `
    'cloud-parameters-alpha.ppm'
$guestWp1020CloudExactProductionRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1020_cloud_exact_production_rgb.ppm'
$capturedWp1020CloudExactProductionRgb = Join-Path $EvidenceDirectory `
    'cloud-exact-production-rgb.ppm'
$guestWp1021CloudLateBlendReassert = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1021_cloud_late_blend_reassert.txt'
$capturedWp1021CloudLateBlendReassert = Join-Path $EvidenceDirectory `
    'cloud-late-blend-reassert.txt'
$guestWp1021CloudLateBlendPre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1021_cloud_late_blend_pre.ppm'
$capturedWp1021CloudLateBlendPre = Join-Path $EvidenceDirectory `
    'cloud-late-blend-pre.ppm'
$guestWp1021CloudLateBlendControl = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1021_cloud_late_blend_control.ppm'
$capturedWp1021CloudLateBlendControl = Join-Path $EvidenceDirectory `
    'cloud-late-blend-control.ppm'
$guestWp1021CloudLateBlendReasserted = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1021_cloud_late_blend_reasserted.ppm'
$capturedWp1021CloudLateBlendReasserted = Join-Path $EvidenceDirectory `
    'cloud-late-blend-reasserted.ppm'
$guestWp1022CloudProductionAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_alpha.txt'
$capturedWp1022CloudProductionAlpha = Join-Path $EvidenceDirectory `
    'cloud-production-alpha.txt'
$guestWp1022CloudProductionPreRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_pre_rgb.ppm'
$capturedWp1022CloudProductionPreRgb = Join-Path $EvidenceDirectory `
    'cloud-production-pre-rgb.ppm'
$guestWp1022CloudProductionPreAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_pre_alpha.ppm'
$capturedWp1022CloudProductionPreAlpha = Join-Path $EvidenceDirectory `
    'cloud-production-pre-alpha.ppm'
$guestWp1022CloudProductionZeroRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_zero_rgb.ppm'
$capturedWp1022CloudProductionZeroRgb = Join-Path $EvidenceDirectory `
    'cloud-production-zero-rgb.ppm'
$guestWp1022CloudProductionZeroAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_zero_alpha.ppm'
$capturedWp1022CloudProductionZeroAlpha = Join-Path $EvidenceDirectory `
    'cloud-production-zero-alpha.ppm'
$guestWp1022CloudProductionPostRgb = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_post_rgb.ppm'
$capturedWp1022CloudProductionPostRgb = Join-Path $EvidenceDirectory `
    'cloud-production-post-rgb.ppm'
$guestWp1022CloudProductionPostAlpha = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1022_cloud_production_post_alpha.ppm'
$capturedWp1022CloudProductionPostAlpha = Join-Path $EvidenceDirectory `
    'cloud-production-post-alpha.ppm'
$guestWp1023CloudA8Blend = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend.txt'
$capturedWp1023CloudA8Blend = Join-Path $EvidenceDirectory `
    'cloud-a8-blend.txt'
$guestWp1023CloudA8BlendPre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend_pre.ppm'
$capturedWp1023CloudA8BlendPre = Join-Path $EvidenceDirectory `
    'cloud-a8-blend-pre.ppm'
$guestWp1023CloudA8BlendX8First = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend_x8_first.ppm'
$capturedWp1023CloudA8BlendX8First = Join-Path $EvidenceDirectory `
    'cloud-a8-blend-x8-first.ppm'
$guestWp1023CloudA8BlendX8Repeat = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend_x8_repeat.ppm'
$capturedWp1023CloudA8BlendX8Repeat = Join-Path $EvidenceDirectory `
    'cloud-a8-blend-x8-repeat.ppm'
$guestWp1023CloudA8BlendA8First = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend_a8_first.ppm'
$capturedWp1023CloudA8BlendA8First = Join-Path $EvidenceDirectory `
    'cloud-a8-blend-a8-first.ppm'
$guestWp1023CloudA8BlendA8Repeat = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1023_cloud_a8_blend_a8_repeat.ppm'
$capturedWp1023CloudA8BlendA8Repeat = Join-Path $EvidenceDirectory `
    'cloud-a8-blend-a8-repeat.ppm'
$guestWp1024CloudA8Rebind = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_a8_rebind.txt'
$capturedWp1024CloudA8Rebind = Join-Path $EvidenceDirectory `
    'cloud-a8-rebind.txt'
$guestWp1024CloudA8RebindPre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_a8_rebind_pre.ppm'
$capturedWp1024CloudA8RebindPre = Join-Path $EvidenceDirectory `
    'cloud-a8-rebind-pre.ppm'
$guestWp1024CloudA8RebindOnly = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_a8_rebind_only.ppm'
$capturedWp1024CloudA8RebindOnly = Join-Path $EvidenceDirectory `
    'cloud-a8-rebind-only.ppm'
$guestWp1024CloudA8FirstDraw = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_a8_first_draw.ppm'
$capturedWp1024CloudA8FirstDraw = Join-Path $EvidenceDirectory `
    'cloud-a8-first-draw.ppm'
$guestWp1024CloudA8RepeatDraw = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_a8_repeat_draw.ppm'
$capturedWp1024CloudA8RepeatDraw = Join-Path $EvidenceDirectory `
    'cloud-a8-repeat-draw.ppm'
$guestWp1024CloudX8RebindOnly = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1024_cloud_x8_rebind_only.ppm'
$capturedWp1024CloudX8RebindOnly = Join-Path $EvidenceDirectory `
    'cloud-x8-rebind-only.ppm'
$guestWp1025MainDisplayA8 = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1025_main_display_a8.txt'
$capturedWp1025MainDisplayA8 = Join-Path $EvidenceDirectory `
    'main-display-a8.txt'
$guestWp1026CloudPassiveA8 = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1026_cloud_passive_a8.txt'
$capturedWp1026CloudPassiveA8 = Join-Path $EvidenceDirectory `
    'cloud-passive-a8.txt'
$guestWp1026CloudPassiveA8Pre = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1026_cloud_passive_a8_pre.ppm'
$capturedWp1026CloudPassiveA8Pre = Join-Path $EvidenceDirectory `
    'cloud-passive-a8-pre.ppm'
$guestWp1026CloudPassiveA8Post = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1026_cloud_passive_a8_post.ppm'
$capturedWp1026CloudPassiveA8Post = Join-Path $EvidenceDirectory `
    'cloud-passive-a8-post.ppm'
$guestWp1027CloudFinishOnlyA8 = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1027_cloud_finish_only_a8.txt'
$capturedWp1027CloudFinishOnlyA8 = Join-Path $EvidenceDirectory `
    'cloud-finish-only-a8.txt'
$guestWp1029CloudFinishMatched = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1029_cloud_finish_matched.txt'
$capturedWp1029CloudFinishMatched = Join-Path $EvidenceDirectory `
    'cloud-finish-matched.txt'

if (-not $ReuseEvidence) {
    foreach ($stale in @(
        $guestReady,
        $guestReadback,
        $guestImage,
        $capturedReady,
        $capturedReadback,
        $capturedImage,
        $verificationPath,
        $guestWp977DeepCensus,
        $capturedWp977DeepCensus,
        $guestWp979EnvironmentTransform,
        $capturedWp979EnvironmentTransform,
        $guestWp980OrthographicTerrainGuard,
        $capturedWp980OrthographicTerrainGuard,
        $guestWp981PerspectiveWorldLitCensus,
        $capturedWp981PerspectiveWorldLitCensus,
        $guestWp982PostDoorMixedWGuard,
        $capturedWp982PostDoorMixedWGuard,
        $guestWp982PostDoorMixedWArmed,
        $capturedWp982PostDoorMixedWArmed,
        $guestWp983PostDoorAllNegativeWGuard,
        $capturedWp983PostDoorAllNegativeWGuard,
        $guestWp983PostDoorAllNegativeWArmed,
        $capturedWp983PostDoorAllNegativeWArmed,
        $guestWp983CameraToggleComplete,
        $capturedWp983CameraToggleComplete,
        $guestWp984MatrixConventionAnchor,
        $capturedWp984MatrixConventionAnchor,
        $guestWp985ContributionAtlas,
        $capturedWp985ContributionAtlas,
        $guestWp985ContributionAtlasReady,
        $capturedWp985ContributionAtlasReady,
        $guestWp986IdentityOverlay,
        $capturedWp986IdentityOverlay,
        $guestWp986IdentityOverlayReady,
        $capturedWp986IdentityOverlayReady,
        $guestWp987DominantShapeSuppression,
        $capturedWp987DominantShapeSuppression,
        $guestWp987DominantShapeSuppressionReady,
        $capturedWp987DominantShapeSuppressionReady,
        $guestWp996SkyLifecycle,
        $capturedWp996SkyLifecycle,
        $guestWp997RenderBinInvocations,
        $capturedWp997RenderBinInvocations,
        $guestWp998SkyRejections,
        $capturedWp998SkyRejections,
        $guestWp999SkyLeafContract,
        $capturedWp999SkyLeafContract,
        $guestWp1000SkyNative,
        $capturedWp1000SkyNative,
        $guestWp1003CloudContract,
        $capturedWp1003CloudContract,
        $guestWp1004CloudRasterCandidates,
        $capturedWp1004CloudRasterCandidates,
        $guestWp1005CloudFrontFace,
        $capturedWp1005CloudFrontFace,
        $guestWp1006CloudFrozenAb,
        $capturedWp1006CloudFrozenAb,
        $guestWp1006CloudFrozenControl,
        $capturedWp1006CloudFrozenControl,
        $guestWp1006CloudFrozenCompensated,
        $capturedWp1006CloudFrozenCompensated,
        $guestWp1007CloudCullDisabledAb,
        $capturedWp1007CloudCullDisabledAb,
        $guestWp1007CloudCullControl,
        $capturedWp1007CloudCullControl,
        $guestWp1007CloudCullDisabled,
        $capturedWp1007CloudCullDisabled,
        $guestWp1008CloudDepthDisabledAb,
        $capturedWp1008CloudDepthDisabledAb,
        $guestWp1008CloudDepthControl,
        $capturedWp1008CloudDepthControl,
        $guestWp1008CloudDepthDisabled,
        $capturedWp1008CloudDepthDisabled,
        $guestWp1010CloudDepthCensus,
        $capturedWp1010CloudDepthCensus,
        $guestWp1011CloudWposDepth,
        $capturedWp1011CloudWposDepth,
        $guestWp1011CloudWposDepthControl,
        $capturedWp1011CloudWposDepthControl,
        $guestWp1011CloudWposDepthEncoded,
        $capturedWp1011CloudWposDepthEncoded,
        $guestWp1012CloudWposDepthCentered,
        $capturedWp1012CloudWposDepthCentered,
        $guestWp1012CloudWposDepthCenteredControl,
        $capturedWp1012CloudWposDepthCenteredControl,
        $guestWp1012CloudWposDepthCenteredEncoded,
        $capturedWp1012CloudWposDepthCenteredEncoded,
        $guestWp1013CloudDepthCompareAtlas,
        $capturedWp1013CloudDepthCompareAtlas,
        $guestWp1013CloudDepthCompareControl,
        $capturedWp1013CloudDepthCompareControl,
        $guestWp1013CloudDepthCompareImage,
        $capturedWp1013CloudDepthCompareImage,
        $guestWp1014CloudFragmentDepthBlendAtlas,
        $capturedWp1014CloudFragmentDepthBlendAtlas,
        $guestWp1014CloudFragmentDepthBlendControl,
        $capturedWp1014CloudFragmentDepthBlendControl,
        $guestWp1014CloudFragmentDepthBlendImage,
        $capturedWp1014CloudFragmentDepthBlendImage,
        $guestWp1015CloudLateDepthReassert,
        $capturedWp1015CloudLateDepthReassert,
        $guestWp1015CloudLateDepthControl,
        $capturedWp1015CloudLateDepthControl,
        $guestWp1015CloudLateDepthReasserted,
        $capturedWp1015CloudLateDepthReasserted,
        $guestWp1017CloudPassiveContribution,
        $capturedWp1017CloudPassiveContribution,
        $guestWp1017CloudPassivePre,
        $capturedWp1017CloudPassivePre,
        $guestWp1017CloudPassivePost,
        $capturedWp1017CloudPassivePost,
        $guestWp1019CloudFragmentInputs,
        $capturedWp1019CloudFragmentInputs,
        $guestWp1019CloudFragmentInputsPre,
        $capturedWp1019CloudFragmentInputsPre,
        $guestWp1019CloudSampledRgb,
        $capturedWp1019CloudSampledRgb,
        $guestWp1019CloudSampledAlpha,
        $capturedWp1019CloudSampledAlpha,
        $guestWp1019CloudVertexAlpha,
        $capturedWp1019CloudVertexAlpha,
        $guestWp1019CloudProductionRgb,
        $capturedWp1019CloudProductionRgb,
        $guestWp1020CloudFinalOutput,
        $capturedWp1020CloudFinalOutput,
        $guestWp1020CloudFinalOutputPre,
        $capturedWp1020CloudFinalOutputPre,
        $guestWp1020CloudBlendedProduction,
        $capturedWp1020CloudBlendedProduction,
        $guestWp1020CloudParametersAlpha,
        $capturedWp1020CloudParametersAlpha,
        $guestWp1020CloudExactProductionRgb,
        $capturedWp1020CloudExactProductionRgb,
        $guestWp1021CloudLateBlendReassert,
        $capturedWp1021CloudLateBlendReassert,
        $guestWp1021CloudLateBlendPre,
        $capturedWp1021CloudLateBlendPre,
        $guestWp1021CloudLateBlendControl,
        $capturedWp1021CloudLateBlendControl,
        $guestWp1021CloudLateBlendReasserted,
        $capturedWp1021CloudLateBlendReasserted,
        $guestWp1022CloudProductionAlpha,
        $capturedWp1022CloudProductionAlpha,
        $guestWp1022CloudProductionPreRgb,
        $capturedWp1022CloudProductionPreRgb,
        $guestWp1022CloudProductionPreAlpha,
        $capturedWp1022CloudProductionPreAlpha,
        $guestWp1022CloudProductionZeroRgb,
        $capturedWp1022CloudProductionZeroRgb,
        $guestWp1022CloudProductionZeroAlpha,
        $capturedWp1022CloudProductionZeroAlpha,
        $guestWp1022CloudProductionPostRgb,
        $capturedWp1022CloudProductionPostRgb,
        $guestWp1022CloudProductionPostAlpha,
        $capturedWp1022CloudProductionPostAlpha,
        $guestWp1023CloudA8Blend,
        $capturedWp1023CloudA8Blend,
        $guestWp1023CloudA8BlendPre,
        $capturedWp1023CloudA8BlendPre,
        $guestWp1023CloudA8BlendX8First,
        $capturedWp1023CloudA8BlendX8First,
        $guestWp1023CloudA8BlendX8Repeat,
        $capturedWp1023CloudA8BlendX8Repeat,
        $guestWp1023CloudA8BlendA8First,
        $capturedWp1023CloudA8BlendA8First,
        $guestWp1023CloudA8BlendA8Repeat,
        $capturedWp1023CloudA8BlendA8Repeat,
        $guestWp1024CloudA8Rebind,
        $capturedWp1024CloudA8Rebind,
        $guestWp1024CloudA8RebindPre,
        $capturedWp1024CloudA8RebindPre,
        $guestWp1024CloudA8RebindOnly,
        $capturedWp1024CloudA8RebindOnly,
        $guestWp1024CloudA8FirstDraw,
        $capturedWp1024CloudA8FirstDraw,
        $guestWp1024CloudA8RepeatDraw,
        $capturedWp1024CloudA8RepeatDraw,
        $guestWp1024CloudX8RebindOnly,
        $capturedWp1024CloudX8RebindOnly,
        $guestWp1025MainDisplayA8,
        $capturedWp1025MainDisplayA8,
        $guestWp1026CloudPassiveA8,
        $capturedWp1026CloudPassiveA8,
        $guestWp1026CloudPassiveA8Pre,
        $capturedWp1026CloudPassiveA8Pre,
        $guestWp1026CloudPassiveA8Post,
        $capturedWp1026CloudPassiveA8Post,
        $guestWp1027CloudFinishOnlyA8,
        $capturedWp1027CloudFinishOnlyA8,
        $guestWp1029CloudFinishMatched,
        $capturedWp1029CloudFinishMatched
    )) {
        Remove-Item -LiteralPath $stale -Force -ErrorAction SilentlyContinue
    }
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($ReuseEvidence) {
    $arguments += '-ReuseEvidence'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-961 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-961 stage metadata is missing: $stageResultPath"
}

foreach ($capture in @(
    @($guestReady, $capturedReady),
    @($guestReadback, $capturedReadback),
    @($guestImage, $capturedImage),
    @($guestWp977DeepCensus, $capturedWp977DeepCensus),
    @($guestWp979EnvironmentTransform, $capturedWp979EnvironmentTransform),
    @($guestWp980OrthographicTerrainGuard, $capturedWp980OrthographicTerrainGuard),
    @($guestWp981PerspectiveWorldLitCensus, $capturedWp981PerspectiveWorldLitCensus),
    @($guestWp982PostDoorMixedWGuard, $capturedWp982PostDoorMixedWGuard),
    @($guestWp982PostDoorMixedWArmed, $capturedWp982PostDoorMixedWArmed),
    @($guestWp983PostDoorAllNegativeWGuard, $capturedWp983PostDoorAllNegativeWGuard),
    @($guestWp983PostDoorAllNegativeWArmed, $capturedWp983PostDoorAllNegativeWArmed),
    @($guestWp983CameraToggleComplete, $capturedWp983CameraToggleComplete),
    @($guestWp984MatrixConventionAnchor, $capturedWp984MatrixConventionAnchor),
    @($guestWp985ContributionAtlas, $capturedWp985ContributionAtlas),
    @($guestWp985ContributionAtlasReady, $capturedWp985ContributionAtlasReady),
    @($guestWp986IdentityOverlay, $capturedWp986IdentityOverlay),
    @($guestWp986IdentityOverlayReady, $capturedWp986IdentityOverlayReady),
    @($guestWp987DominantShapeSuppression, $capturedWp987DominantShapeSuppression),
    @($guestWp987DominantShapeSuppressionReady, $capturedWp987DominantShapeSuppressionReady),
    @($guestWp996SkyLifecycle, $capturedWp996SkyLifecycle),
    @($guestWp997RenderBinInvocations, $capturedWp997RenderBinInvocations),
    @($guestWp998SkyRejections, $capturedWp998SkyRejections),
    @($guestWp999SkyLeafContract, $capturedWp999SkyLeafContract),
    @($guestWp1000SkyNative, $capturedWp1000SkyNative),
    @($guestWp1003CloudContract, $capturedWp1003CloudContract),
    @($guestWp1004CloudRasterCandidates, $capturedWp1004CloudRasterCandidates),
    @($guestWp1005CloudFrontFace, $capturedWp1005CloudFrontFace),
    @($guestWp1006CloudFrozenAb, $capturedWp1006CloudFrozenAb),
    @($guestWp1006CloudFrozenControl, $capturedWp1006CloudFrozenControl),
    @($guestWp1006CloudFrozenCompensated, $capturedWp1006CloudFrozenCompensated),
    @($guestWp1007CloudCullDisabledAb, $capturedWp1007CloudCullDisabledAb),
    @($guestWp1007CloudCullControl, $capturedWp1007CloudCullControl),
    @($guestWp1007CloudCullDisabled, $capturedWp1007CloudCullDisabled),
    @($guestWp1008CloudDepthDisabledAb, $capturedWp1008CloudDepthDisabledAb),
    @($guestWp1008CloudDepthControl, $capturedWp1008CloudDepthControl),
    @($guestWp1008CloudDepthDisabled, $capturedWp1008CloudDepthDisabled),
    @($guestWp1010CloudDepthCensus, $capturedWp1010CloudDepthCensus),
    @($guestWp1011CloudWposDepth, $capturedWp1011CloudWposDepth),
    @($guestWp1011CloudWposDepthControl, $capturedWp1011CloudWposDepthControl),
    @($guestWp1011CloudWposDepthEncoded, $capturedWp1011CloudWposDepthEncoded),
    @($guestWp1012CloudWposDepthCentered, $capturedWp1012CloudWposDepthCentered),
    @($guestWp1012CloudWposDepthCenteredControl, $capturedWp1012CloudWposDepthCenteredControl),
    @($guestWp1012CloudWposDepthCenteredEncoded, $capturedWp1012CloudWposDepthCenteredEncoded),
    @($guestWp1013CloudDepthCompareAtlas, $capturedWp1013CloudDepthCompareAtlas),
    @($guestWp1013CloudDepthCompareControl, $capturedWp1013CloudDepthCompareControl),
    @($guestWp1013CloudDepthCompareImage, $capturedWp1013CloudDepthCompareImage),
    @($guestWp1014CloudFragmentDepthBlendAtlas, $capturedWp1014CloudFragmentDepthBlendAtlas),
    @($guestWp1014CloudFragmentDepthBlendControl, $capturedWp1014CloudFragmentDepthBlendControl),
    @($guestWp1014CloudFragmentDepthBlendImage, $capturedWp1014CloudFragmentDepthBlendImage),
    @($guestWp1015CloudLateDepthReassert, $capturedWp1015CloudLateDepthReassert),
    @($guestWp1015CloudLateDepthControl, $capturedWp1015CloudLateDepthControl),
    @($guestWp1015CloudLateDepthReasserted, $capturedWp1015CloudLateDepthReasserted),
    @($guestWp1017CloudPassiveContribution, $capturedWp1017CloudPassiveContribution),
    @($guestWp1017CloudPassivePre, $capturedWp1017CloudPassivePre),
    @($guestWp1017CloudPassivePost, $capturedWp1017CloudPassivePost),
    @($guestWp1019CloudFragmentInputs, $capturedWp1019CloudFragmentInputs),
    @($guestWp1019CloudFragmentInputsPre, $capturedWp1019CloudFragmentInputsPre),
    @($guestWp1019CloudSampledRgb, $capturedWp1019CloudSampledRgb),
    @($guestWp1019CloudSampledAlpha, $capturedWp1019CloudSampledAlpha),
    @($guestWp1019CloudVertexAlpha, $capturedWp1019CloudVertexAlpha),
    @($guestWp1019CloudProductionRgb, $capturedWp1019CloudProductionRgb),
    @($guestWp1020CloudFinalOutput, $capturedWp1020CloudFinalOutput),
    @($guestWp1020CloudFinalOutputPre, $capturedWp1020CloudFinalOutputPre),
    @($guestWp1020CloudBlendedProduction, $capturedWp1020CloudBlendedProduction),
    @($guestWp1020CloudParametersAlpha, $capturedWp1020CloudParametersAlpha),
    @($guestWp1020CloudExactProductionRgb, $capturedWp1020CloudExactProductionRgb),
    @($guestWp1021CloudLateBlendReassert, $capturedWp1021CloudLateBlendReassert),
    @($guestWp1021CloudLateBlendPre, $capturedWp1021CloudLateBlendPre),
    @($guestWp1021CloudLateBlendControl, $capturedWp1021CloudLateBlendControl),
    @($guestWp1021CloudLateBlendReasserted, $capturedWp1021CloudLateBlendReasserted),
    @($guestWp1022CloudProductionAlpha, $capturedWp1022CloudProductionAlpha),
    @($guestWp1022CloudProductionPreRgb, $capturedWp1022CloudProductionPreRgb),
    @($guestWp1022CloudProductionPreAlpha, $capturedWp1022CloudProductionPreAlpha),
    @($guestWp1022CloudProductionZeroRgb, $capturedWp1022CloudProductionZeroRgb),
    @($guestWp1022CloudProductionZeroAlpha, $capturedWp1022CloudProductionZeroAlpha),
    @($guestWp1022CloudProductionPostRgb, $capturedWp1022CloudProductionPostRgb),
    @($guestWp1022CloudProductionPostAlpha, $capturedWp1022CloudProductionPostAlpha),
    @($guestWp1023CloudA8Blend, $capturedWp1023CloudA8Blend),
    @($guestWp1023CloudA8BlendPre, $capturedWp1023CloudA8BlendPre),
    @($guestWp1023CloudA8BlendX8First, $capturedWp1023CloudA8BlendX8First),
    @($guestWp1023CloudA8BlendX8Repeat, $capturedWp1023CloudA8BlendX8Repeat),
    @($guestWp1023CloudA8BlendA8First, $capturedWp1023CloudA8BlendA8First),
    @($guestWp1023CloudA8BlendA8Repeat, $capturedWp1023CloudA8BlendA8Repeat),
    @($guestWp1024CloudA8Rebind, $capturedWp1024CloudA8Rebind),
    @($guestWp1024CloudA8RebindPre, $capturedWp1024CloudA8RebindPre),
    @($guestWp1024CloudA8RebindOnly, $capturedWp1024CloudA8RebindOnly),
    @($guestWp1024CloudA8FirstDraw, $capturedWp1024CloudA8FirstDraw),
    @($guestWp1024CloudA8RepeatDraw, $capturedWp1024CloudA8RepeatDraw),
    @($guestWp1024CloudX8RebindOnly, $capturedWp1024CloudX8RebindOnly),
    @($guestWp1025MainDisplayA8, $capturedWp1025MainDisplayA8),
    @($guestWp1026CloudPassiveA8, $capturedWp1026CloudPassiveA8),
    @($guestWp1026CloudPassiveA8Pre, $capturedWp1026CloudPassiveA8Pre),
    @($guestWp1026CloudPassiveA8Post, $capturedWp1026CloudPassiveA8Post),
    @($guestWp1027CloudFinishOnlyA8, $capturedWp1027CloudFinishOnlyA8),
    @($guestWp1029CloudFinishMatched, $capturedWp1029CloudFinishMatched)
)) {
    if (Test-Path -LiteralPath $capture[0] -PathType Leaf) {
        Copy-Item -LiteralPath $capture[0] -Destination $capture[1] -Force
    }
}

$verifierExitCode = 1
if (Test-Path -LiteralPath $capturedImage -PathType Leaf) {
    $verificationJson = & $PythonExe $verifier --image $capturedImage
    $verifierExitCode = $LASTEXITCODE
    $verificationJson | Set-Content -LiteralPath $verificationPath -Encoding utf8
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq $ExpectedStageWorkPackage -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.initial_cell -eq $initialCell -and
    $stage.initial_cell_flags -eq 1 -and
    $stage.initial_cell_reference_count -eq 7 -and
    $stage.input_device -eq 'DualShock3' -and
    $stage.input_button -eq 'a' -and
    $stage.openmw_action -eq 'A_Activate' -and
    $stage.openmw_action_id -eq 9 -and
    [bool]$stage.focused_object_must_be_teleport_door -and
    [bool]$stage.destination_must_be_exterior -and
    $stage.ps3_exterior_active_grid_radius -eq 0 -and
    [bool]$stage.departed_interior_resource_cache_trim -and
    [bool]$stage.desktop_exterior_active_grid_unchanged -and
    [bool]$stage.low_memory_exterior_preload_suppression -and
    $stage.low_memory_exterior_preload_reserve_bytes -eq 25165824 -and
    [bool]$stage.low_memory_region_sound_suppression -and
    $stage.low_memory_region_sound_reserve_bytes -eq 25165824 -and
    [bool]$stage.exploration_music_remains_enabled -and
    [bool]$stage.native_readback_retained_for_transition -and
    $stage.native_readback_retained_bytes -eq 1048576 -and
    -not [bool]$stage.direct_player_position_write -and
    -not [bool]$stage.direct_teleport -and
    -not [bool]$stage.engine_console_used -and
    [bool]$stage.gameplay_presentation_trace_enabled -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content -and
    -not [bool]$stage.physical_ps3_evidence
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else { '' }
$configEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP961_DOOR_CONFIG schema=1 enabled=1 ' +
    'device=1 button=a action=9 source=Unknown_Shipwreck_Cabin ' +
    'direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$readbackConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 enabled=1' +
    '(?: wait_for_wp982=[01])?(?: wait_for_wp983=[01])?' +
    '(?: wait_for_wp985=[01])?(?: wait_for_wp986=[01])?' +
    '(?: wait_for_wp987=[01])?\r?$'
))
$presentationConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_GAMEPLAY_PRESENT_CONFIG schema=1 enabled=1 interval=120\r?$'
))
$gridPolicyPattern = [regex]::new(
    '(?m)^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=0 ' +
    'player_x=(?<player_x>-?[0-9]+) player_y=(?<player_y>-?[0-9]+) ' +
    'departing_interior=1 cache_trimmed=1 before_result=(?<before_result>-?[0-9]+) ' +
    'before_available=(?<before_available>[0-9]+) ' +
    'after_result=(?<after_result>-?[0-9]+) ' +
    'after_available=(?<after_available>[0-9]+)\r?$'
)
$gridPolicyMatch = $gridPolicyPattern.Match($ttyText)
$exteriorPreloadPolicyMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_PRELOAD_MEMORY_POLICY schema=1 ' +
    'result=suppress available=(?<available>[0-9]+) reserve=25165824\r?$'
))
$readbackRetainObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK_RETAIN schema=1 ' +
    'bytes=1048576 reason=wp961_door_transition\r?$'
))
$regionSoundPolicyMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_REGION_SOUND_MEMORY_POLICY schema=1 ' +
    'result=suppress available=(?<available>[0-9]+) reserve=25165824\r?$'
))
$pressPattern = [regex]::new(
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=press ' +
    'route=sdl_controller_button device=1 button=a action=9 ' +
    'source=Unknown_Shipwreck_Cabin focus=(?<focus>\S+) teleport=1 ' +
    'dest_cell=(?<dest>\S+) dest_x=(?<x>[-+0-9.]+) ' +
    'dest_y=(?<y>[-+0-9.]+) dest_z=(?<z>[-+0-9.]+)\r?$'
)
$releasePattern = [regex]::new(
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=release ' +
    'route=sdl_controller_button device=1 button=a action=9\r?$'
)
$completePattern = [regex]::new(
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=complete ' +
    'route=sdl_controller_to_openmw_activate destination_type=exterior ' +
    'grid_x=(?<grid_x>-?[0-9]+) grid_y=(?<grid_y>-?[0-9]+) ' +
    'name=(?<name>.*) ready_written=1\r?$'
)
$pressMatch = $pressPattern.Match($ttyText)
$releaseMatch = $releasePattern.Match($ttyText)
$completeMatch = $completePattern.Match($ttyText)
$orderedActions = $pressMatch.Success -and $releaseMatch.Success -and `
    $completeMatch.Success -and $pressMatch.Index -lt $releaseMatch.Index -and `
    $releaseMatch.Index -lt $completeMatch.Index
$failObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP961_DOOR_FAIL schema=1 .*$'
))

$readyText = if (Test-Path -LiteralPath $capturedReady -PathType Leaf) {
    Get-Content -LiteralPath $capturedReady -Raw
} else { '' }
$readyMatch = [regex]::Match($readyText, (
    '(?m)^OPENMW_PS3_WP961_DOOR_TRANSITION_READY schema=1 ' +
    'destination_type=exterior grid_x=(?<grid_x>-?[0-9]+) ' +
    'grid_y=(?<grid_y>-?[0-9]+) name=.*\r?$'
))
$destinationGridMatched = $completeMatch.Success -and $readyMatch.Success -and `
    $completeMatch.Groups['grid_x'].Value -eq `
        $readyMatch.Groups['grid_x'].Value -and `
    $completeMatch.Groups['grid_y'].Value -eq `
        $readyMatch.Groups['grid_y'].Value

$readbackText = if (Test-Path -LiteralPath $capturedReadback -PathType Leaf) {
    Get-Content -LiteralPath $capturedReadback -Raw
} else { '' }
$readbackMarkerPassed = [bool]($readbackText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=1280 height=720 .* image_written=1 passed=1 .*$'
))
$readbackCaptureLogged = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=[01] captured=1\r?$'
))

$postCompleteText = if ($completeMatch.Success) {
    $ttyText.Substring($completeMatch.Index + $completeMatch.Length)
} else { '' }
$presentPattern = [regex]::new(
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=(?<presents>[0-9]+) ' +
    'frame_world_draws=(?<frame_world_draws>[0-9]+) ' +
    'world_draws=(?<world_draws>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'geometry_uploads=(?<geometry_uploads>[0-9]+) rejected=(?<rejected>[0-9]+)'
)
$postCompletePresent = $presentPattern.Match($postCompleteText)
$postCompleteFrameWorldDraws = if ($postCompletePresent.Success) {
    [uint64]$postCompletePresent.Groups['frame_world_draws'].Value
} else { 0 }

$initialLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' + [regex]::Escape($initialCell) + '\r?$'
)).Count
$targetExteriorLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell Azura''s Coast Region \(16, 4\)\r?$'
)).Count
$otherExteriorLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell Azura''s Coast Region ' +
    '\((?!16, 4\))[0-9-]+, [0-9-]+\)\r?$'
)).Count
$descendantRoamingRoute = $ExpectedStageWorkPackage -eq 'WP-965'
$expectedTargetExteriorLoadCount = $(if ($descendantRoamingRoute) { 2 } else { 1 })
$expectedOtherExteriorLoadCount = $(if ($descendantRoamingRoute) { 1 } else { 0 })
$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$fatalDiagnosticObserved = [bool]($ttyText -match (
    '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)'
))

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp957_gate_passed
$verificationPassed = $null -ne $verification -and `
    $verifierExitCode -eq 0 -and [bool]$verification.passed -and `
    $verification.width -eq 1280 -and $verification.height -eq 720 -and `
    $verification.world_region_nonblack_pixels -gt 0
$gatePassed = (
    $basePassed -and $stageMatched -and $configEnabled -and
    $readbackConfigEnabled -and $presentationConfigEnabled -and
    $orderedActions -and $gridPolicyMatch.Success -and
    $regionSoundPolicyMatch.Success -and $readbackRetainObserved -and
    -not $failObserved -and
    $destinationGridMatched -and
    $readbackCaptureLogged -and $readbackMarkerPassed -and
    $verificationPassed -and $postCompletePresent.Success -and
    $postCompleteFrameWorldDraws -gt 0 -and $initialLoadCount -ge 1 -and
    $targetExteriorLoadCount -eq $expectedTargetExteriorLoadCount -and
    $otherExteriorLoadCount -eq $expectedOtherExteriorLoadCount -and
    [bool]$result.native_world_active_observed -and
    [bool]$result.native_world_readback_independent_passed -and
    -not $stdBadAllocObserved -and -not $fatalDiagnosticObserved -and
    $result.cell_enomem_lines -eq 0
)

$result.work_package = 'WP-961'
$fields = [ordered]@{
    wp957_runner_exit_code = $baseExitCode
    wp957_gate_passed_for_door_activation = $basePassed
    wp961_stage_metadata_matched = $stageMatched
    wp961_initial_cell = $initialCell
    wp961_door_config_enabled = $configEnabled
    wp961_door_readback_config_enabled = $readbackConfigEnabled
    wp961_gameplay_presentation_trace_enabled = $presentationConfigEnabled
    wp961_exterior_grid_policy_observed = $gridPolicyMatch.Success
    wp961_exterior_active_grid_radius = $(if ($gridPolicyMatch.Success) {
        0 } else { -1 })
    wp961_departed_interior_cache_trimmed = $gridPolicyMatch.Success
    wp961_exterior_transition_memory_before_trim = $(
        if ($gridPolicyMatch.Success) {
            [uint64]$gridPolicyMatch.Groups['before_available'].Value } else { 0 })
    wp961_exterior_transition_memory_after_trim = $(
        if ($gridPolicyMatch.Success) {
            [uint64]$gridPolicyMatch.Groups['after_available'].Value } else { 0 })
    wp961_exterior_preload_suppressed = $exteriorPreloadPolicyMatch.Success
    wp961_exterior_preload_available_bytes = $(
        if ($exteriorPreloadPolicyMatch.Success) {
            [uint64]$exteriorPreloadPolicyMatch.Groups['available'].Value } else { 0 })
    wp961_exterior_preload_reserve_bytes = 25165824
    wp961_region_sound_suppressed = $regionSoundPolicyMatch.Success
    wp961_region_sound_available_bytes = $(
        if ($regionSoundPolicyMatch.Success) {
            [uint64]$regionSoundPolicyMatch.Groups['available'].Value } else { 0 })
    wp961_region_sound_reserve_bytes = 25165824
    wp961_readback_retained_for_transition = $readbackRetainObserved
    wp961_press_observed = $pressMatch.Success
    wp961_release_observed = $releaseMatch.Success
    wp961_transition_complete_observed = $completeMatch.Success
    wp961_action_sequence_ordered = $orderedActions
    wp961_fail_marker_observed = $failObserved
    wp961_focus_ref_id = $(if ($pressMatch.Success) {
        $pressMatch.Groups['focus'].Value } else { '' })
    wp961_door_destination_token = $(if ($pressMatch.Success) {
        $pressMatch.Groups['dest'].Value } else { '' })
    wp961_destination_type = $(if ($completeMatch.Success) {
        'exterior' } else { '' })
    wp961_destination_grid_x = $(if ($completeMatch.Success) {
        [int]$completeMatch.Groups['grid_x'].Value } else { 0 })
    wp961_destination_grid_y = $(if ($completeMatch.Success) {
        [int]$completeMatch.Groups['grid_y'].Value } else { 0 })
    wp961_ready_marker_observed = $readyMatch.Success
    wp961_destination_grid_matched = $destinationGridMatched
    wp961_readback_capture_logged = $readbackCaptureLogged
    wp961_readback_marker_passed = $readbackMarkerPassed
    wp961_readback_verifier_exit_code = $verifierExitCode
    wp961_readback_independent_passed = $verificationPassed
    wp961_readback_width = $(if ($null -ne $verification) {
        [int]$verification.width } else { 0 })
    wp961_readback_height = $(if ($null -ne $verification) {
        [int]$verification.height } else { 0 })
    wp961_readback_world_region_nonblack_pixels = $(
        if ($null -ne $verification) {
            [uint64]$verification.world_region_nonblack_pixels } else { 0 })
    wp961_post_transition_presentation_observed = $postCompletePresent.Success
    wp961_post_transition_presented_frame = $(if ($postCompletePresent.Success) {
        [uint64]$postCompletePresent.Groups['frames'].Value } else { 0 })
    wp961_post_transition_frame_world_draws = $postCompleteFrameWorldDraws
    wp961_initial_cell_load_count = $initialLoadCount
    wp961_target_exterior_cell_load_count = $targetExteriorLoadCount
    wp961_other_exterior_cell_load_count = $otherExteriorLoadCount
    wp961_expected_target_exterior_cell_load_count = $expectedTargetExteriorLoadCount
    wp961_expected_other_exterior_cell_load_count = $expectedOtherExteriorLoadCount
    wp961_direct_player_position_write = $false
    wp961_direct_teleport = $false
    wp961_engine_console_used = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp961_gate_passed = $gatePassed
    wp961_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP961_DOOR_ACTIVATION base={0} stage={1} config={2} ' +
    'press={3} release={4} complete={5} ordered={6} grid={7},{8} ' +
    'grid_policy={9} readback={10} verified={11} post_present={12} ' +
    'frame_draws={13} bad_alloc={14} fatal={15} gate={16}') -f
    [int]$basePassed,
    [int]$stageMatched,
    [int]$configEnabled,
    [int]$pressMatch.Success,
    [int]$releaseMatch.Success,
    [int]$completeMatch.Success,
    [int]$orderedActions,
    $(if ($completeMatch.Success) { $completeMatch.Groups['grid_x'].Value } else { '?' }),
    $(if ($completeMatch.Success) { $completeMatch.Groups['grid_y'].Value } else { '?' }),
    [int]$gridPolicyMatch.Success,
    [int]$readbackCaptureLogged,
    [int]$verificationPassed,
    [int]$postCompletePresent.Success,
    $postCompleteFrameWorldDraws,
    [int]$stdBadAllocObserved,
    [int]$fatalDiagnosticObserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
