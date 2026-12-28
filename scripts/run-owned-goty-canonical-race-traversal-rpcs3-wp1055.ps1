[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)',
        'Interpreter (dynamic)')]
    [string] $PpuDecoder = '',

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $stageResultPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1055 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$wp1059Stage = $stage.work_package -eq 'WP-1059'
$wp1060Stage = $stage.work_package -eq 'WP-1060'
$wp1061Stage = $stage.work_package -eq 'WP-1061'
$wp1062Stage = $stage.work_package -eq 'WP-1062'
$wp1063Stage = $stage.work_package -eq 'WP-1063'
$wp1064Stage = $stage.work_package -eq 'WP-1064'
$wp1067Stage = $stage.work_package -eq 'WP-1067'
$wp1068Stage = $stage.work_package -eq 'WP-1068'
$wp1069Stage = $stage.work_package -eq 'WP-1069'
$wp1070Stage = $stage.work_package -eq 'WP-1070'
$wp1071Stage = $stage.work_package -eq 'WP-1071'
$wp1072Stage = $stage.work_package -eq 'WP-1072'
$wp1073Stage = $stage.work_package -eq 'WP-1073'
$wp1074Stage = $stage.work_package -eq 'WP-1074'
$wp1075Stage = $stage.work_package -eq 'WP-1075'
$wp1076Stage = $stage.work_package -eq 'WP-1076'
$wp1077Stage = $stage.work_package -eq 'WP-1077'
$wp1078Stage = $stage.work_package -eq 'WP-1078'
$wp1079Stage = $stage.work_package -eq 'WP-1079'
$wp1080Stage = $stage.work_package -eq 'WP-1080'
$wp1081Stage = $stage.work_package -eq 'WP-1081'
$wp1082Stage = $stage.work_package -eq 'WP-1082'
$wp1083Stage = $stage.work_package -eq 'WP-1083'
$wp1084Stage = $stage.work_package -eq 'WP-1084'
$wp1085Stage = $stage.work_package -eq 'WP-1085'
$wp1086Stage = $stage.work_package -eq 'WP-1086'
$wp1088Stage = $stage.work_package -eq 'WP-1088'
$wp1089Stage = $stage.work_package -eq 'WP-1089'
$wp1090Stage = $stage.work_package -eq 'WP-1090'
$wp1091Stage = $stage.work_package -eq 'WP-1091'
$wp1092Stage = $stage.work_package -eq 'WP-1092'
$wp1093Stage = $stage.work_package -eq 'WP-1093'
$wp1094Stage = $stage.work_package -eq 'WP-1094'
$wp1095Stage = $stage.work_package -eq 'WP-1095'
$wp1096Stage = $stage.work_package -eq 'WP-1096'
$wp1097Stage = $stage.work_package -eq 'WP-1097'
$wp1098Stage = $stage.work_package -eq 'WP-1098'
$wp1100Stage = $stage.work_package -eq 'WP-1100'
$wp1101Stage = $stage.work_package -eq 'WP-1101'
$wp1102Stage = $stage.work_package -eq 'WP-1102'
$wp1104Stage = $stage.work_package -eq 'WP-1104'
$wp1105Stage = $stage.work_package -eq 'WP-1105'
$wp1106Stage = $stage.work_package -eq 'WP-1106'
$wp1107Stage = $stage.work_package -eq 'WP-1107'
$wp1108Stage = $stage.work_package -eq 'WP-1108'
$wp1109Stage = $stage.work_package -eq 'WP-1109'
$wp1110Stage = $stage.work_package -eq 'WP-1110'
$wp1111Stage = $stage.work_package -eq 'WP-1111'
$wp1112Stage = $stage.work_package -eq 'WP-1112'
$wp1113Stage = $stage.work_package -eq 'WP-1113'
$wp1114Stage = $stage.work_package -eq 'WP-1114'
$wp1115Stage = $stage.work_package -eq 'WP-1115'
$wp1116Stage = $stage.work_package -eq 'WP-1116'
$wp1117Stage = $stage.work_package -eq 'WP-1117'
$wp1118Stage = $stage.work_package -eq 'WP-1118'
$wp1119Stage = $stage.work_package -eq 'WP-1119'
$wp1120Stage = $stage.work_package -eq 'WP-1120'
$wp1121Stage = $stage.work_package -eq 'WP-1121'
$wp1122Stage = $stage.work_package -eq 'WP-1122'
$wp1123Stage = $stage.work_package -eq 'WP-1123'
$wp1125Stage = $stage.work_package -eq 'WP-1125'
$wp1127Stage = $stage.work_package -eq 'WP-1127'
$wp1128Stage = $stage.work_package -eq 'WP-1128'
$wp1129Stage = $stage.work_package -eq 'WP-1129'
$wp1130Stage = $stage.work_package -eq 'WP-1130' `
    -and ($stage.PSObject.Properties.Name `
        -contains 'compressed_texture_residency_enabled') `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1131Stage = $stage.work_package -eq 'WP-1131' `
    -and ($stage.PSObject.Properties.Name `
        -contains 'terrain_blend_first_layer_enabled') `
    -and [bool]$stage.terrain_blend_first_layer_enabled `
    -and -not [bool]$stage.terrain_blend_second_layer_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1132Stage = $stage.work_package -eq 'WP-1132' `
    -and [bool]$stage.terrain_blend_first_layer_enabled `
    -and [bool]$stage.terrain_blend_second_layer_enabled `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_fourth_layer_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1133Stage = $stage.work_package -eq 'WP-1133' `
    -and [bool]$stage.terrain_blend_first_layer_enabled `
    -and [bool]$stage.terrain_blend_second_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_enabled `
    -and [bool]$stage.terrain_blend_deep_census_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1134Stage = $stage.work_package -eq 'WP-1134' `
    -and [bool]$stage.terrain_blend_first_layer_enabled `
    -and [bool]$stage.terrain_blend_second_layer_enabled `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and [bool]$stage.terrain_blend_deep_census_enabled `
    -and [bool]$stage.wp1134_same_eboot_comparison `
    -and $stage.wp1134_third_layer_program_class -eq 'exact' `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1135Stage = $stage.work_package -eq 'WP-1135' `
    -and [bool]$stage.terrain_blend_first_layer_enabled `
    -and [bool]$stage.terrain_blend_second_layer_enabled `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and [bool]$stage.terrain_blend_deep_census_enabled `
    -and [bool]$stage.wp1134_same_eboot_comparison `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1136Stage = $stage.work_package -eq 'WP-1136' `
    -and [bool]$stage.same_eboot_as_wp1135 `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'town-control' `
    -and -not [bool]$stage.wide_exterior_marsh_view_enabled `
    -and [double]$stage.wide_exterior_target_x -eq -10453.0 `
    -and [double]$stage.wide_exterior_target_y -eq -71858.0 `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1137Stage = $stage.work_package -eq 'WP-1137' `
    -and [bool]$stage.same_eboot_as_wp1135 `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and $stage.wp1137_cloud_pass_variant -eq 'suppressed' `
    -and [int]$stage.wp1137_cloud_pass -eq 2 `
    -and [bool]$stage.wp1137_atmosphere_pass_unchanged `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1138Stage = $stage.work_package -eq 'WP-1138' `
    -and [bool]$stage.same_eboot_as_wp1138_pair `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and @('control', 'manual-atmosphere') -contains $stage.wp1138_cloud_composite_variant `
    -and [bool]$stage.wp1138_world_depth_occlusion_preserved `
    -and (($stage.wp1138_cloud_composite_variant -eq 'control' `
            -and -not [bool]$stage.wp1138_manual_cloud_composite_enabled) `
        -or ($stage.wp1138_cloud_composite_variant -eq 'manual-atmosphere' `
            -and [bool]$stage.wp1138_manual_cloud_composite_enabled)) `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1139Stage = $stage.work_package -eq 'WP-1139' `
    -and [bool]$stage.same_eboot_as_wp1139_pair `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and @('control', 'manual-fade') -contains $stage.wp1139_atmosphere_fade_variant `
    -and [bool]$stage.wp1139_fog_clear_background_preserved `
    -and [bool]$stage.wp1139_world_depth_occlusion_preserved `
    -and (($stage.wp1139_atmosphere_fade_variant -eq 'control' `
            -and -not [bool]$stage.wp1139_manual_atmosphere_fade_enabled) `
        -or ($stage.wp1139_atmosphere_fade_variant -eq 'manual-fade' `
            -and [bool]$stage.wp1139_manual_atmosphere_fade_enabled)) `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1140Stage = $stage.work_package -eq 'WP-1140' `
    -and [bool]$stage.wp1140_atmosphere_fade_release_candidate `
    -and [bool]$stage.wp1140_exact_openmw_atmosphere_alpha `
    -and [bool]$stage.wp1140_enable_sentinel_absent `
    -and [bool]$stage.wp1140_fog_clear_background_preserved `
    -and [bool]$stage.wp1140_world_depth_occlusion_preserved `
    -and [bool]$stage.wp1140_release_candidate_rejected `
    -and -not [bool]$stage.release_behavior_promoted `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1141Stage = $stage.work_package -eq 'WP-1141' `
    -and [bool]$stage.wp1141_atmosphere_fade_release_default `
    -and [bool]$stage.wp1141_atmosphere_emission_alpha_normalized `
    -and [bool]$stage.wp1141_vertex_pass_color_alpha_preserved `
    -and [bool]$stage.wp1141_enable_sentinel_absent `
    -and [bool]$stage.wp1141_fog_clear_background_preserved `
    -and [bool]$stage.wp1141_world_depth_occlusion_preserved `
    -and [bool]$stage.release_behavior_promoted `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1180Stage = $stage.work_package -eq 'WP-1180' `
    -and [bool]$stage.same_eboot_as_wp1180_pair `
    -and @('control', 'candidate') -contains $stage.wp1180_cloud_gradient_variant `
    -and [bool]$stage.wp1180_world_depth_occlusion_preserved `
    -and (($stage.wp1180_cloud_gradient_variant -eq 'control' `
            -and -not [bool]$stage.wp1180_cloud_gradient_composite_enabled) `
        -or ($stage.wp1180_cloud_gradient_variant -eq 'candidate' `
            -and [bool]$stage.wp1180_cloud_gradient_composite_enabled `
            -and [bool]$stage.wp1180_hardware_cloud_blend_disabled `
            -and [bool]$stage.wp1180_per_fragment_wp1141_background)) `
    -and -not [bool]$stage.release_behavior_promoted `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and -not [bool]$stage.hardware_test_requested `
    -and $stage.wp1134_third_layer_program_class -eq 'write-normals' `
    -and [bool]$stage.terrain_blend_third_layer_enabled `
    -and -not [bool]$stage.terrain_blend_third_layer_complete `
    -and $stage.wide_exterior_view_mode -eq 'marsh-view' `
    -and [bool]$stage.wide_exterior_marsh_view_enabled `
    -and [bool]$stage.compressed_texture_residency_enabled `
    -and [int]$stage.candidate_viewing_distance -eq 4096
$wp1129UiFixStage = $wp1129Stage `
    -and ($stage.PSObject.Properties.Name `
        -contains 'mygui_compressed_source_argb_fallback') `
    -and [bool]$stage.mygui_compressed_source_argb_fallback
$wp1129FallbackStage = $wp1129UiFixStage `
    -and ($stage.PSObject.Properties.Name `
        -contains 'compressed_upload_argb_retry_enabled') `
    -and [bool]$stage.compressed_upload_argb_retry_enabled
$wp1103Stage = $stage.work_package -eq 'WP-1103' -or $wp1104Stage -or $wp1105Stage -or $wp1106Stage -or $wp1107Stage -or $wp1108Stage -or $wp1109Stage -or $wp1110Stage -or $wp1111Stage -or $wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage -or $wp1127Stage -or $wp1128Stage -or $wp1129Stage -or $wp1130Stage -or $wp1131Stage -or $wp1132Stage -or $wp1133Stage -or $wp1134Stage -or $wp1135Stage -or $wp1136Stage -or $wp1137Stage -or $wp1138Stage -or $wp1139Stage -or $wp1140Stage -or $wp1141Stage -or $wp1180Stage
$wp1099Stage = $stage.work_package -eq 'WP-1099' -or $wp1100Stage -or $wp1101Stage -or $wp1102Stage -or $wp1103Stage
$selectionStage = $wp1059Stage -or $wp1060Stage -or $wp1061Stage `
    -or $wp1062Stage -or $wp1063Stage -or $wp1064Stage -or $wp1067Stage `
    -or $wp1068Stage -or $wp1069Stage -or $wp1070Stage -or $wp1071Stage `
    -or $wp1072Stage -or $wp1073Stage -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage
$boundedCacheStage = $wp1060Stage -or $wp1061Stage -or $wp1062Stage `
    -or $wp1063Stage -or $wp1064Stage -or $wp1067Stage -or $wp1068Stage `
    -or $wp1069Stage -or $wp1070Stage -or $wp1071Stage -or $wp1072Stage `
    -or $wp1073Stage -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage
$wp1060StageMatched = -not $boundedCacheStage -or ( `
    [bool]$stage.bounded_resource_cache_lookup_enabled `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and [bool]$stage.geometry_lookup_bounded_to_populated_prefix `
    -and [bool]$stage.texture_lookup_bounded_to_populated_prefix `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and -not [bool]$stage.world_geometry_suppressed_by_optimization `
    -and -not [bool]$stage.world_textures_suppressed_by_optimization)
$wp1059StageMatched = $selectionStage -and $wp1060StageMatched `
    -and [bool]$stage.diagnostic_race_selection_enabled `
    -and $stage.race_selection_controller_button -eq 'SDL_CONTROLLER_BUTTON_X' `
    -and -not [bool]$stage.race_selection_direct_race_setter `
    -and -not [bool]$stage.race_selection_direct_gui_callback `
    -and -not [bool]$stage.race_selection_console_used `
    -and [bool]$stage.canonical_first_time_race_returns_to_world `
    -and [bool]$stage.chargen_collision_skeleton_preserved `
    -and [bool]$stage.chargen_scene_preloader_skipped `
    -and [bool]$stage.low_memory_cloud_suppression_enabled `
    -and [int]$stage.low_memory_cloud_floor_bytes -eq 2097152 `
    -and [int]$stage.cloud_texture_allocation_bytes -eq 1048576 `
    -and [bool]$stage.repeated_cloud_allocation_attempt_prevented `
    -and [bool]$stage.inherited_collision_gate_passed `
    -and $stage.inherited_collision_result_sha256 `
        -eq '2dcc1c196195d9ed350702418c75f8a5915f0dffcdec40d8098de7ed1dc63ca7' `
    -and $stage.inherited_collision_tty_sha256 `
        -eq '10cb454a4198381fcf36e28213474b724e8f38107a8e4592edd8f435130b20b6'
$expectedEbootSha256 = if ($wp1180Stage) {
    '05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33'
} elseif ($wp1141Stage) {
    'e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709'
} elseif ($wp1140Stage) {
    'e07c3fefea4d41afbc8084f1bd8fddce931158fa2efba657dd99790b4540bbeb'
} elseif ($wp1139Stage) {
    'f5004ed665738cc866c895fdc4f61c1c3cc0fcc015374046b1f91b67c421b6e1'
} elseif ($wp1138Stage) {
    '5a4bc21d01c816d2b06c561c7480e4f97fc7bf6d7d77daf90e47d384fa17f476'
} elseif ($wp1134Stage -or $wp1135Stage -or $wp1136Stage -or $wp1137Stage) {
    '2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d'
} elseif ($wp1133Stage -or $wp1132Stage -or $wp1131Stage -or $wp1130Stage -or $wp1129FallbackStage) {
    '33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d'
} elseif ($wp1129UiFixStage) {
    'bb44a6269ebb7902ed874b526019bc15019346bcdc4328e61789e356fee90117'
} elseif ($wp1129Stage) {
    '9922c8fd94c6215b38bc6d35db86c7876577324db6cdadaf1eb2aabd089b4d3e'
} elseif ($wp1128Stage) {
    'a8572b84a57912f174525cc7464d67feada19621292234426912efffb9d98f52'
} elseif ($wp1127Stage) {
    '8e114a6e3f22a663fcc6b4d69fdfdd8abfdf8267ed077689f6fdb278c3d185ef'
} elseif ($wp1125Stage) {
    '3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3'
} elseif ($wp1123Stage) {
    '4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185'
} elseif ($wp1122Stage) {
    '9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064'
} elseif ($wp1121Stage) {
    '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325'
} elseif ($wp1120Stage) {
    '411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5'
} elseif ($wp1119Stage) {
    '2657b8baf96adb68b79e817bc29928a8c6a58b9144196e9aa6d6975d6fa186ff'
} elseif ($wp1118Stage) {
    '0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15'
} elseif ($wp1117Stage) {
    '4c0b6a6d3cff1d8e8185f4abccf15b2dbb95a019cc884187f6953adbfc16986e'
} elseif ($wp1116Stage) {
    'ecca18063a13cb4bf5285155a5edc4afac693a396a751c75e4a79baa5cc5afe4'
} elseif ($wp1115Stage) {
    '6cc630fa7feb698907b618e5d9afbc146a76d23a387f47bfc87a8262fa51a088'
} elseif ($wp1114Stage) {
    'e571e40a21196b51b7064bba59cc399c889ec457fdaeb87b03ccc48097747874'
} elseif ($wp1113Stage) {
    'c93dfb15b503f4e0977d3154cf3ec90a18dc8f97ba1a2a4a6718879029dd8f81'
} elseif ($wp1112Stage) {
    'd8f3f971536f3b952ea6262501222f08e628b2f24ca4e83d93bd590c5e1ec8e0'
} elseif ($wp1111Stage) {
    '297eb559c7bd410f8982878a66d2129592c8346d96a63adb90b3b912928f7c22'
} elseif ($wp1110Stage) {
    'af82b04af50eaf639a8498e40a80299e3af0e632709924c6b49e20ac56f4645c'
} elseif ($wp1109Stage) {
    '20cfa80fbe491736d86d76424f5bbbab1f354f39d4bb54f0443ea01b16e0b87c'
} elseif ($wp1108Stage) {
    '14afdccc0344cfcf1f94e56448851c95717f37807a20102fa66fd0996abe48a5'
} elseif ($wp1107Stage) {
    '7a2bb6a877f067add14f49d897a2ee887ec5aae448612c1148747dff47ad94c4'
} elseif ($wp1106Stage) {
    'e82ee4a6f5fcfec8d43f2173ed1ac7af40ced5fe0c6478b810e8b83463a2a415'
} elseif ($wp1105Stage) {
    '842bfedae333945557b6983b28921854c5946208ede427e66c5d51cff2024928'
} elseif ($wp1103Stage) {
    '31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1'
} elseif ($wp1102Stage) {
    'cf81649b2179bb8a882fe68c827d71c15c6aea5e321344fabfa35f79e89437d8'
} elseif ($wp1101Stage) {
    '507e4df883fc35b0e286980fbc31577a2118661d3f3473fde1e7eb3698cbe4b5'
} elseif ($wp1100Stage) {
    'dffc38496dca0a34426fada52bc7f2f15b1471672d938500f1c49a67774ad2ff'
} elseif ($wp1099Stage) {
    '4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc'
} elseif ($wp1098Stage) {
    'f0dedf81c1b528fbd917e8c4a6344f2632619b8ec6fcb0d0220ddff0e4680e4f'
} elseif ($wp1097Stage) {
    '8dc1160bc1801b3b1d425582892e82d73183af40682d697a3d2f2d1139fffe21'
} elseif ($wp1096Stage) {
    'b9a6abe6e24e1b7b52c3503da4232db79d80297cc5939048cc44b16cefec97d6'
} elseif ($wp1095Stage) {
    '33df39672f31c652f323a97bd95804994b00da49303aa2a1f25f53e9e09e9022'
} elseif ($wp1092Stage -or $wp1093Stage -or $wp1094Stage) {
    'c6a609b513db77b31400064a8c43c96defda8a97266240280f81207adb13bdf8'
} elseif ($wp1091Stage) {
    'ee032e66b4fc3dadaf34fbc0adfb31edad667fdb7db934b09d153477bcf51216'
} elseif ($wp1090Stage) {
    '139d36fd19370371e403c83a5dcd755a3941109a15e456014017f522fb1b2395'
} elseif ($wp1089Stage) {
    'b61b619f7c15a2e90b05dd64c3552c070966af1720fe187e79cf8fdc2094a389'
} elseif ($wp1086Stage -or $wp1088Stage) {
    'ee87646bf2b798c469bf99364c03cd255df9cca48f555b769342dfa4aaf34266'
} elseif ($wp1085Stage) {
    '259fcd65a7c89be5b1951af7f98b3699efff6700a0055ab196a8d6c2f1b115cc'
} elseif ($wp1084Stage) {
    '0a15d4bb8687f6db916c2e10d712098f347458fd35b7283e644821d2ffd76b9c'
} elseif ($wp1083Stage) {
    'aa5e2284e9b53dcb525f1b50329dfdeeed458648b7ec61b22597a3225acd00db'
} elseif ($wp1082Stage) {
    'cd2b55ee57218685804ee0a4b195c46c8e0cd94ea669d0b32d45750e67ee6188'
} elseif ($wp1081Stage) {
    '09f4056d8125a68cb3fb04fa3354dd0471ac61e34f8ca32b2fbc395b841bffd6'
} elseif ($wp1080Stage) {
    'f0ad39dc0ec089c30bc8c779c2870d43bfd70804747911c5c5aebee3d51cd66c'
} elseif ($wp1079Stage) {
    '29d412a1a72a8954eea412f6e6f2a70138e425ce924b22e43934d4b775358501'
} elseif ($wp1078Stage) {
    '76caee515fcfc5f4133c49f8d2c6aef0d6ee00317c014ed2b89dd42e2c4e6ab6'
} elseif ($wp1077Stage) {
    'ea0d7d573a13a0e6ce4ea8efd495cf35ef73a14ed718163d6436f33a4adf9829'
} elseif ($wp1076Stage) {
    '9a2ddb7a8a8d0f106cb792da787b13b5bfc0e0ae20b0123ad840bffd0e0a5467'
} elseif ($wp1075Stage) {
    'fdb27b1b8a40d41ad365bcceaee41d5855d0fb7aca97d78111d01e36d1002a1f'
} elseif ($wp1074Stage) {
    'c946589a7eb2e10f593a07b3c7c7ea4cb2eea68c9c0ca39afb612be94f0c5050'
} elseif ($wp1073Stage) {
    '0ba728fa8e2b65d882d5c063c06f3bc24525ab2f8f4c1154d30a56489a6bb3de'
} elseif ($wp1072Stage) {
    'f893a8e7e7f874fcfc3b964da5fa2954624dce2284594e3afe2ea62bf9132a75'
} elseif ($wp1071Stage) {
    '8337bf37da6c76d19f6f759af85211e963415954b06da49596b7955a3ab96d20'
} elseif ($wp1070Stage) {
    '80d969aca42cab4c63e40c8c192d7a016dab4979910702286f83682c8765d66a'
} elseif ($wp1069Stage) {
    'fb5c47e2030e33558bef1a00f4b6e0cb98ea5224bca9bcd2619031d1b576caeb'
} elseif ($wp1068Stage) {
    '3f4a5c23e16474efc5b3bd175b999d026709b7f32e688fa16ddc7369b0676ff5'
} elseif ($wp1067Stage) {
    'd193ee4d0438c81cfe311f51878d4e4148c78a05c45256cb0a2f22bad88f000d'
} elseif ($wp1064Stage) {
    'fa790e734c7e37ffab76edc032d1c722342e3464a9cc1c9f64188e9a088d6b5f'
} elseif ($wp1063Stage) {
    'f258491ec95664e05af4cbc2e75dc3d5f21cc336fe185401d1cfa1e2f7cefd98'
} elseif ($wp1062Stage) {
    '035048512143e029573d6f6d93512cdac8b905f2492570a31e84a174a298996c'
} elseif ($wp1061Stage) {
    '1060155fca9cfa126d216105b5951278bb0a78967a3ebe483ab06f2d2e50e687'
} elseif ($wp1060Stage) {
    '00f1e72b904737dfbd0c7d5ffd962794de4fb63e1064fc2e46ba67d18f174c17'
} elseif ($wp1059Stage) {
    '1c499adc41195efbdbb32ff62f8677a587191e01c963cb9e96855cd081b16260'
} else {
    '2fc13361b19aafc79c70e18efcc79e02933abf8077295d2f4e5449f3e1ddd7ea'
}
$stageMatched = ($stage.work_package -eq 'WP-1055' -or $wp1059StageMatched) `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and -not [bool]$stage.forced_start_cell_present `
    -and [bool]$stage.normal_new_game_sequence `
    -and [bool]$stage.diagnostic_name_commit_enabled `
    -and [bool]$stage.diagnostic_race_traversal_enabled `
    -and [bool]$stage.osk_container_post_use_release_enabled `
    -and [bool]$stage.later_osk_container_recreated_on_demand `
    -and [int]$stage.osk_container_early_reserve_bytes -eq 2097152 `
    -and [bool]$stage.native_sun_disc_enabled `
    -and -not [bool]$stage.legacy_sun_occlusion_queries_enabled `
    -and -not [bool]$stage.legacy_sun_flash_enabled `
    -and -not [bool]$stage.legacy_sun_glare_enabled `
    -and [int]$stage.music_start_minimum_available_bytes -eq 8388608 `
    -and [double]$stage.low_memory_music_retry_seconds -eq 2.0 `
    -and [bool]$stage.repeated_music_request_deduplicated `
    -and [int]$stage.exterior_initial_reference_minimum -eq 8 `
    -and [int]$stage.exterior_initial_reference_maximum -eq 20 `
    -and [int]$stage.exterior_activation_memory_floor_bytes -eq 8388608 `
    -and [bool]$stage.exterior_nearby_actor_priority `
    -and -not [bool]$stage.exterior_actor_corridor_priority `
    -and -not [bool]$stage.exterior_static_radial_priority `
    -and [bool]$stage.exterior_collision_skeleton_priority `
    -and [bool]$stage.exterior_collision_skeleton_route_priority `
    -and [bool]$stage.exterior_radial_fallback `
    -and $stage.exterior_collision_skeleton_base_ids.Count -eq 6 `
    -and [bool]$stage.exterior_initial_reference_trace_enabled `
    -and [double]$stage.dock_collision_minimum_player_z -eq 50.0 `
    -and [bool]$stage.dock_collision_continuity_expected `
    -and [int]$stage.spatial_sound_load_minimum_available_bytes -eq 8388608 `
    -and [double]$stage.low_memory_spatial_sound_retry_seconds -eq 2.0 `
    -and [bool]$stage.spatial_sound_load_deferral_enabled `
    -and [int]$stage.race_selection_preview_width -eq 256 `
    -and [int]$stage.race_selection_preview_height -eq 256 `
    -and [int]$stage.race_selection_preview_baseline_width -eq 512 `
    -and [int]$stage.race_selection_preview_baseline_height -eq 512 `
    -and [bool]$stage.chargen_world_suspension_enabled `
    -and [bool]$stage.chargen_world_suspension_preserves_actors `
    -and [bool]$stage.character_preview_memory_stages_instrumented `
    -and [bool]$stage.race_selection_preview_low_memory_fallback_enabled `
    -and [int]$stage.race_selection_preview_minimum_available_bytes -eq 6291456 `
    -and -not [bool]$stage.race_selection_preview_model_expected `
    -and [bool]$stage.race_selection_controls_expected `
    -and [bool]$stage.inherited_name_gate_passed `
    -and $stage.inherited_name_result_sha256 `
        -eq '0963d473238655b50b7c6f15742008a3a22cc027b661e131b936bfaa59ed31ac' `
    -and $stage.inherited_name_tty_sha256 `
        -eq '8a8ae62eacea65cc703d2db27c6e5f35fd2f21a488cf07e1c96ff7b45db5161f' `
    -and -not [bool]$stage.direct_player_position_write `
    -and -not [bool]$stage.direct_teleport `
    -and -not [bool]$stage.engine_console_used `
    -and ([bool]$stage.race_selection_only -or $wp1059StageMatched) `
    -and -not [bool]$stage.character_creation_completion_expected `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and (-not ($wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -or ( `
        [bool]$stage.base_morrowind_only `
        -and @($stage.registered_content).Count -eq 1 `
        -and $stage.registered_content[0] -eq 'Morrowind.esm' `
        -and -not [bool]$stage.final_expansion_support_claimed `
        -and (-not $wp1088Stage -or [bool]$stage.same_eboot_as_wp1086) `
        -and (-not $wp1089Stage -or ( `
            -not [bool]$stage.same_eboot_as_wp1086 `
            -and [bool]$stage.office_readback_enabled `
            -and @($stage.office_route_waypoints).Count -eq 2)) `
        -and (-not $wp1090Stage -or ( `
            -not [bool]$stage.office_readback_enabled `
            -and [bool]$stage.populated_exterior_enabled `
            -and [int]$stage.populated_exterior_activation_budget -eq 8 `
            -and [bool]$stage.populated_exterior_visible_scenery_priority `
            -and [bool]$stage.populated_exterior_readback_enabled)) `
        -and (-not $wp1091Stage -or ( `
            -not [bool]$stage.office_readback_enabled `
            -and [bool]$stage.populated_exterior_enabled `
            -and [int]$stage.populated_exterior_activation_budget -eq 8 `
            -and [bool]$stage.populated_exterior_visible_scenery_priority `
            -and -not [bool]$stage.populated_exterior_readback_enabled `
            -and [bool]$stage.wide_seyda_neen_readback_enabled `
            -and [int]$stage.wide_seyda_neen_resident_target -eq 76)) `
        -and (-not $wp1092Stage -or ( `
            -not [bool]$stage.office_readback_enabled `
            -and [bool]$stage.populated_exterior_enabled `
            -and [int]$stage.populated_exterior_activation_budget -eq 8 `
            -and [bool]$stage.populated_exterior_visible_scenery_priority `
            -and -not [bool]$stage.populated_exterior_readback_enabled `
            -and -not [bool]$stage.wide_seyda_neen_readback_enabled `
            -and [bool]$stage.seyda_neen_panorama_enabled `
            -and [int]$stage.seyda_neen_panorama_resident_target -eq 92)) `
        -and (-not $wp1093Stage -or ( `
            [bool]$stage.eboot_unchanged_from_wp1092 `
            -and [bool]$stage.terrain_base_opaque_enabled `
            -and [bool]$stage.terrain_blend_first_layer_enabled `
            -and [bool]$stage.terrain_blend_write_normals_evidence_enabled `
            -and [bool]$stage.terrain_blend_second_layer_enabled `
            -and [bool]$stage.terrain_blend_third_layer_enabled `
            -and -not [bool]$stage.terrain_blend_fourth_layer_enabled)) `
        -and (-not $wp1094Stage -or ( `
            [bool]$stage.eboot_unchanged_from_wp1092 `
            -and [bool]$stage.terrain_base_opaque_enabled `
            -and -not [bool]$stage.terrain_blend_first_layer_enabled `
            -and -not [bool]$stage.terrain_blend_second_layer_enabled `
            -and -not [bool]$stage.terrain_blend_third_layer_enabled `
            -and -not [bool]$stage.terrain_blend_fourth_layer_enabled)) `
        -and (-not $wp1095Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1094 `
            -and [bool]$stage.terrain_base_opaque_enabled `
            -and [bool]$stage.terrain_base_output_trace_enabled `
            -and [int]$stage.terrain_base_output_trace_maximum_unique_draws -eq 32 `
            -and -not [bool]$stage.terrain_blend_first_layer_enabled `
            -and -not [bool]$stage.terrain_blend_second_layer_enabled `
            -and -not [bool]$stage.terrain_blend_third_layer_enabled `
            -and -not [bool]$stage.terrain_blend_fourth_layer_enabled)) `
        -and (-not $wp1096Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1095 `
            -and [bool]$stage.terrain_base_opaque_enabled `
            -and [bool]$stage.terrain_base_output_trace_enabled `
            -and [int]$stage.terrain_base_output_trace_maximum_unique_draws -eq 32 `
            -and [bool]$stage.ubo_light_bridge_enabled `
            -and [int]$stage.ubo_light_binding -eq 0 `
            -and [int]$stage.ubo_light_sun_index -eq 0 `
            -and -not [bool]$stage.ubo_light_release_default `
            -and -not [bool]$stage.terrain_blend_first_layer_enabled `
            -and -not [bool]$stage.terrain_blend_second_layer_enabled `
            -and -not [bool]$stage.terrain_blend_third_layer_enabled `
            -and -not [bool]$stage.terrain_blend_fourth_layer_enabled)) `
        -and (-not $wp1097Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1096 `
            -and [bool]$stage.ubo_light_bridge_enabled `
            -and [bool]$stage.ubo_light_attribute_map_lookup_enabled `
            -and [bool]$stage.ubo_light_state_stack_fallback_enabled `
            -and [bool]$stage.ubo_light_state_stack_override_semantics `
            -and [bool]$stage.ubo_light_lookup_trace_enabled `
            -and -not [bool]$stage.ubo_light_release_default `
            -and [bool]$stage.terrain_base_output_trace_enabled `
            -and -not [bool]$stage.terrain_blend_first_layer_enabled)) `
        -and (-not $wp1098Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1097 `
            -and [bool]$stage.leaf_ubo_light_binding_enabled `
            -and [bool]$stage.leaf_ubo_light_binding_refreshed_per_frame `
            -and [int]$stage.leaf_ubo_light_binding_index -eq 0 `
            -and -not [bool]$stage.leaf_ubo_light_binding_release_default `
            -and [bool]$stage.terrain_base_output_trace_enabled `
            -and -not [bool]$stage.terrain_blend_first_layer_enabled)) `
        -and (-not $wp1099Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1098 `
            -and [bool]$stage.per_object_sun_handoff_enabled `
            -and -not [bool]$stage.per_object_sun_handoff_release_default `
            -and -not [bool]$stage.per_object_sun_handoff_overwrites_resolved_lights `
            -and [bool]$stage.terrain_base_output_trace_enabled `
            -and ($wp1131Stage -or $wp1132Stage -or $wp1133Stage `
                -or $wp1134Stage -or $wp1135Stage -or $wp1136Stage -or $wp1137Stage -or $wp1138Stage -or $wp1139Stage -or $wp1140Stage -or $wp1141Stage -or $wp1180Stage `
                -or -not [bool]$stage.terrain_blend_first_layer_enabled))) `
        -and (-not $wp1100Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1099 `
            -and [bool]$stage.terrain_output_ab_enabled `
            -and -not [bool]$stage.terrain_output_ab_release_default `
            -and [bool]$stage.terrain_output_ab_same_executable `
            -and $stage.terrain_output_ab_mode -in @('ambient-white', 'emission-white') `
            -and $stage.wp1100_eboot_sha256 `
                -eq 'dffc38496dca0a34426fada52bc7f2f15b1471672d938500f1c49a67774ad2ff')) `
        -and (-not $wp1101Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1099 `
            -and [bool]$stage.terrain_constant_fragment_enabled `
            -and $stage.terrain_constant_fragment_program -eq 'diagnostic_constant_magenta' `
            -and [int]$stage.terrain_constant_fragment_inputs -eq 0 `
            -and [int]$stage.terrain_constant_fragment_constants -eq 0 `
            -and -not [bool]$stage.terrain_constant_fragment_release_default `
            -and [bool]$stage.terrain_depth_state_preserved `
            -and [bool]$stage.terrain_cull_state_preserved `
            -and [bool]$stage.terrain_vertex_program_preserved `
            -and $stage.wp1101_eboot_sha256 `
                -eq '507e4df883fc35b0e286980fbc31577a2118661d3f3473fde1e7eb3698cbe4b5')) `
        -and (-not $wp1102Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1099 `
            -and [bool]$stage.terrain_decoded_pixel_trace_enabled `
            -and $stage.terrain_texture_path_mode `
                -in @('fixed-uv', 'interpolated-uv', 'white-texture') `
            -and $stage.terrain_texture_path_program `
                -in @('diagnostic_terrain_fixed_uv', 'diagnostic_terrain_interpolated_uv', 'terrain_base') `
            -and -not [bool]$stage.terrain_texture_path_release_default `
            -and [bool]$stage.terrain_depth_state_preserved `
            -and [bool]$stage.terrain_cull_state_preserved `
            -and [bool]$stage.terrain_vertex_program_preserved `
            -and $stage.wp1102_eboot_sha256 `
                -eq 'cf81649b2179bb8a882fe68c827d71c15c6aea5e321344fabfa35f79e89437d8')) `
        -and (-not $wp1103Stage -or ( `
            [bool]$stage.eboot_replaced_from_wp1099 `
            -and [bool]$stage.terrain_branch_free_lighting_enabled `
            -and [bool]$stage.terrain_branch_free_lighting_release_default `
            -and [int]$stage.terrain_dynamic_lighting_branch_count -eq 0 `
            -and [int]$stage.terrain_literal_point_light_slots -eq 7 `
            -and $stage.terrain_vertex_program -eq 'terrain_base' `
            -and $stage.terrain_fragment_program -eq 'terrain_base' `
            -and $stage.wp1103_eboot_sha256 `
                -eq '31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1')))) `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedEbootSha256
if (-not $stageMatched) {
    throw 'WP-1055 canonical race-traversal stage identity or contract drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = Join-Path $PSScriptRoot `
        'run-owned-goty-session-visible-world-rpcs3-wp895.ps1'
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-ExpectedSessionMode', 'SinglePlayer'
    )
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    if ($PpuDecoder) {
        $arguments += @('-PpuDecoder', $PpuDecoder)
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1055 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($ReuseEvidence) {
    $baseExitCode = [int]$result.wp895_gate_exit_code
}
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$configCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_CONFIG schema=1 enabled=1 .*$'
).Count
$diagnosticCommitCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_OSK_AUTOCOMMIT schema=1 stage=queued bytes=7 source=diagnostic_sentinel$'
).Count
$nameCommitCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_committed bytes=7$'
).Count
$nameAdvanceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=1$'
).Count
$raceTraceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=race_dialog_visible creation_stage=1$'
).Count
$completeMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_COMPLETE schema=1 stage=race_dialog_visible cell_type=exterior cell=Seyda Neen x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=(?<z>-?[0-9]+\.[0-9]+) marker_written=1 ordinary_controller_route=1 direct_position_write=0 direct_teleport=0 console=0$'
)
$completeCount = $completeMatches.Count
$terminalPlayerZ = if ($completeCount -eq 1) {
    [double]::Parse(
        $completeMatches[0].Groups['z'].Value,
        [Globalization.CultureInfo]::InvariantCulture
    )
} else {
    $null
}
$dockCollisionContinuity = $null -ne $terminalPlayerZ `
    -and $terminalPlayerZ -ge [double]$stage.dock_collision_minimum_player_z
$failureCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_FAIL schema=1 .*$'
).Count
$dockTriggerHoldCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_ACTION schema=1 stage=dock_trigger_hold distance=[0-9]+(?:\.[0-9]+)? x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+ guard_x=-?[0-9]+\.[0-9]+ guard_y=-?[0-9]+\.[0-9]+ guard_z=-?[0-9]+\.[0-9]+$'
).Count
$dockGuardAcquiredCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_ACTION schema=1 stage=dock_guard_acquired guard_x=-?[0-9]+\.[0-9]+ guard_y=-?[0-9]+\.[0-9]+ guard_z=-?[0-9]+\.[0-9]+$'
).Count
$dockGuardStateCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 stage=5 .* guide=1 guide_x=-?[0-9]+\.[0-9]+ guide_y=-?[0-9]+\.[0-9]+ guide_z=-?[0-9]+\.[0-9]+ .*$'
).Count
$stateCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 .*$'
).Count
$performanceStateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 .* updates=(?<updates>[0-9]+) sim_fps=(?<fps>[0-9]+(?:\.[0-9]+)?) .*$'
)
$simulationFps = @(
    $performanceStateMatches | ForEach-Object {
        [double]::Parse(
            $_.Groups['fps'].Value,
            [Globalization.CultureInfo]::InvariantCulture
        )
    }
)
$simulationFpsSummary = if ($simulationFps.Count -gt 0) {
    $simulationFps | Measure-Object -Minimum -Maximum -Average
} else {
    $null
}
$sentinelCacheCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_STARTUP_SENTINEL_CACHE schema=1 immutable_paths=32 cached_flags=28 dynamic_paths=3$'
).Count
$oskContainerReserveCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 stage=reserved bytes=2097152$'
).Count
$oskContainerDestroyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 stage=destroyed rc=00000000$'
).Count
$postUseOskReleaseCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE schema=1 stage=post_use valid=0$'
).Count
$nativeSunPolicyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_SUN_OCCLUSION_POLICY schema=1 queries=0 flash=0 glare=0 reason=native_rsx$'
).Count
$exteriorInitialReferenceCapCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_FLOOR schema=1 minimum=8 maximum=20 nearby_actors=2 collision_skeleton=[1-9][0-9]* skeleton_priority=1 route_priority=1 radial_fallback=1 radial=[0-9]+ retained=20 promoted=0 capped=32$'
).Count
$exteriorInitialReferenceTraceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ id=.* actor=[01] collision_skeleton=[01] within_radius=1 x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ route_distance_squared=[0-9]+\.[0-9]+ radial_distance_squared=[0-9]+\.[0-9]+$'
).Count
$collisionSkeletonTraceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ id=.* actor=0 collision_skeleton=1 .*$'
).Count
$dockCenterTraceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ id=ex_de_docks_center actor=0 collision_skeleton=1 .*$'
).Count
$dockEndTraceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ id=ex_de_docks_end actor=0 collision_skeleton=1 .*$'
).Count
$spatialSoundMemorySuppressCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_SPATIAL_SOUND_MEMORY_POLICY schema=1 result=suppress available=[0-9]+ reserve=8388608 retry_seconds=2\.0$'
).Count
$racePreviewConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_RACE_PREVIEW_CONFIG schema=1 width=256 height=256 baseline_width=512 baseline_height=512$'
).Count
$chargenWorldSuspendPattern = if ($selectionStage) {
    if ($wp1061Stage -or $wp1062Stage -or $wp1063Stage -or $wp1064Stage `
            -or $wp1067Stage -or $wp1068Stage -or $wp1069Stage `
            -or $wp1070Stage -or $wp1071Stage -or $wp1072Stage `
            -or $wp1073Stage -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) {
        '(?m)^OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 retired=[0-9]+ collision_skeleton_preserved=17 residents=20 dormant=[0-9]+ scene_preloader_skipped=1 before_result=0 before_available=[0-9]+ after_result=0 after_available=[0-9]+ released=[0-9]+ native_geometry_cleared=[0-9]+ native_textures_cleared=[0-9]+ unrefs_flushed=[0-9]+ allocator_trim_result=[01]$'
    } else {
        '(?m)^OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 retired=[0-9]+ collision_skeleton_preserved=17 residents=19 dormant=[0-9]+ scene_preloader_skipped=1 before_result=0 before_available=[0-9]+ after_result=0 after_available=[0-9]+ released=[0-9]+ native_geometry_cleared=[0-9]+ native_textures_cleared=[0-9]+ unrefs_flushed=[0-9]+ allocator_trim_result=[01]$'
    }
} else {
    '(?m)^OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 retired=[1-9][0-9]* residents=2 dormant=[0-9]+ before_result=0 before_available=[0-9]+ after_result=0 after_available=[0-9]+ released=[0-9]+ native_geometry_cleared=[0-9]+ native_textures_cleared=[0-9]+ unrefs_flushed=[0-9]+ allocator_trim_result=[01]$'
}
$chargenWorldSuspendCount = [regex]::Matches(
    $tty,
    $chargenWorldSuspendPattern
).Count
$previewBeforeAnimationCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=before_animation result=0 total=[0-9]+ available=[0-9]+$'
).Count
$previewAnimationReadyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=animation_ready result=0 total=[0-9]+ available=[0-9]+$'
).Count
$previewSetupReadyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=setup_ready result=0 total=[0-9]+ available=[0-9]+$'
).Count
$previewRedrawReadyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=redraw_ready result=0 total=[0-9]+ available=[0-9]+$'
).Count
$previewFailureCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=(?:animation|setup|redraw)_failed .*$'
).Count
$previewDeferredCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1 stage=animation_deferred result=0 total=[0-9]+ available=[0-9]+ reserve=6291456$'
).Count
$previewFallbackCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_RACE_PREVIEW_FALLBACK schema=1 result=active reason=low_memory model=disabled selection=enabled$'
).Count
$musicMemoryDeferCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_MUSIC_MEMORY_POLICY schema=1 result=defer available=[0-9]+ reserve=8388608 retry_seconds=2\.0$'
).Count
$musicMemoryStartCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_MUSIC_MEMORY_POLICY schema=1 result=start query_result=0 available=[0-9]+ reserve=8388608$'
).Count
$musicStartQueuedCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_MUSIC_START schema=1 stage=queued$'
).Count
$badAllocCount = [regex]::Matches($tty, 'std::bad_alloc').Count
$canonicalCell = $tty -like '*Loading cell Imperial Prison Ship*'
$normalNewGame = $tty -like '*Starting a new game*'

$orderedStages = @(
    'stage=cabin_movement_begin',
    'stage=stairs_reached',
    'stage=hatch_aim_begin',
    'stage=hatch_press',
    'stage=hatch_release',
    'stage=exterior_reached',
    'stage=dock_guard_acquired',
    'stage=race_dialog_visible'
)
$ordered = $true
$cursor = -1
foreach ($marker in $orderedStages) {
    $next = $tty.IndexOf($marker, $cursor + 1, [StringComparison]::Ordinal)
    if ($next -lt 0) {
        $ordered = $false
        break
    }
    $cursor = $next
}

$currentWorldPresentationGate = [bool]$result.wp795_gate_passed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.automation_target_observed `
    -and [bool]$result.session_handoff_observed `
    -and [bool]$result.session_shell_observed `
    -and [bool]$result.single_player_skipped_network
$routeGate = $configCount -eq 1 -and $stateCount -gt 0 `
    -and $performanceStateMatches.Count -eq $stateCount `
    -and $sentinelCacheCount -eq 1 `
    -and $oskContainerReserveCount -ge 1 `
    -and $oskContainerDestroyCount -ge 1 `
    -and $postUseOskReleaseCount -eq 1 `
    -and $nativeSunPolicyCount -eq 1 `
    -and $exteriorInitialReferenceCapCount -eq 1 `
    -and $exteriorInitialReferenceTraceCount -eq 20 `
    -and $collisionSkeletonTraceCount -ge 6 `
    -and $dockCenterTraceCount -eq 3 -and $dockEndTraceCount -eq 2 `
    -and $spatialSoundMemorySuppressCount -ge 1 `
    -and $racePreviewConfigCount -eq 1 `
    -and $chargenWorldSuspendCount -eq 1 `
    -and $previewBeforeAnimationCount -eq 1 `
    -and $previewAnimationReadyCount -eq 0 `
    -and $previewSetupReadyCount -eq 0 `
    -and $previewRedrawReadyCount -eq 0 `
    -and $previewFailureCount -eq 0 `
    -and $previewDeferredCount -eq 1 `
    -and $previewFallbackCount -eq 1 `
    -and $musicMemoryDeferCount -ge 1 `
    -and $musicStartQueuedCount -ge 1 -and $musicStartQueuedCount -le 2 `
    -and $musicMemoryDeferCount -le $musicStartQueuedCount `
    -and $dockGuardAcquiredCount -eq 1 -and $dockGuardStateCount -ge 1 `
    -and $dockTriggerHoldCount -le 1 `
    -and $dockCollisionContinuity `
    -and $ordered -and $completeCount -eq 1 -and $failureCount -eq 0
$gatePassed = $stageMatched -and $currentWorldPresentationGate `
    -and [bool]$stage.inherited_name_gate_passed `
    -and $diagnosticCommitCount -eq 1 -and $nameCommitCount -eq 1 `
    -and $nameAdvanceCount -eq 1 -and $raceTraceCount -eq 1 `
    -and $routeGate -and $badAllocCount -eq 0 `
    -and $canonicalCell -and $normalNewGame -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1055'
$fields = [ordered]@{
    wp1055_base_runner_exit_code = $baseExitCode
    wp1055_stage_matched = $stageMatched
    wp1055_current_world_presentation_gate = $currentWorldPresentationGate
    wp1055_inherited_name_gate = [bool]$stage.inherited_name_gate_passed
    wp1055_config_count = $configCount
    wp1055_state_count = $stateCount
    wp1055_performance_state_count = $performanceStateMatches.Count
    wp1055_sim_fps_min = $(if ($null -ne $simulationFpsSummary) {
        [double]$simulationFpsSummary.Minimum
    } else { 0.0 })
    wp1055_sim_fps_max = $(if ($null -ne $simulationFpsSummary) {
        [double]$simulationFpsSummary.Maximum
    } else { 0.0 })
    wp1055_sim_fps_average = $(if ($null -ne $simulationFpsSummary) {
        [double]$simulationFpsSummary.Average
    } else { 0.0 })
    wp1055_startup_sentinel_cache_count = $sentinelCacheCount
    wp1055_startup_sentinel_paths_cached = 32
    wp1055_per_draw_fragment_sentinel_checks_cached = 3
    wp1055_osk_container_reserve_count = $oskContainerReserveCount
    wp1055_osk_container_destroy_count = $oskContainerDestroyCount
    wp1055_post_use_osk_release_count = $postUseOskReleaseCount
    wp1055_native_sun_policy_count = $nativeSunPolicyCount
    wp1055_exterior_initial_reference_cap_count = $exteriorInitialReferenceCapCount
    wp1055_exterior_initial_reference_trace_count = $exteriorInitialReferenceTraceCount
    wp1058_collision_skeleton_trace_count = $collisionSkeletonTraceCount
    wp1058_dock_center_trace_count = $dockCenterTraceCount
    wp1058_dock_end_trace_count = $dockEndTraceCount
    wp1055_spatial_sound_memory_suppress_count = $spatialSoundMemorySuppressCount
    wp1055_race_preview_config_count = $racePreviewConfigCount
    wp1055_chargen_world_suspend_count = $chargenWorldSuspendCount
    wp1055_preview_before_animation_count = $previewBeforeAnimationCount
    wp1055_preview_animation_ready_count = $previewAnimationReadyCount
    wp1055_preview_setup_ready_count = $previewSetupReadyCount
    wp1055_preview_redraw_ready_count = $previewRedrawReadyCount
    wp1055_preview_failure_count = $previewFailureCount
    wp1055_preview_deferred_count = $previewDeferredCount
    wp1055_preview_fallback_count = $previewFallbackCount
    wp1055_race_selection_controls_functional = $($raceTraceCount -eq 1)
    wp1055_race_preview_model_rendered = $false
    wp1055_music_memory_defer_count = $musicMemoryDeferCount
    wp1055_music_memory_start_count = $musicMemoryStartCount
    wp1055_music_start_queued_count = $musicStartQueuedCount
    wp1055_music_request_deduplication_gate = $($musicStartQueuedCount -ge 1 `
        -and $musicStartQueuedCount -le 2 `
        -and $musicMemoryDeferCount -le $musicStartQueuedCount)
    wp1055_diagnostic_commit_count = $diagnosticCommitCount
    wp1055_name_commit_count = $nameCommitCount
    wp1055_name_stage_advance_count = $nameAdvanceCount
    wp1055_race_trace_count = $raceTraceCount
    wp1055_complete_count = $completeCount
    wp1055_failure_count = $failureCount
    wp1055_dock_guard_acquired_count = $dockGuardAcquiredCount
    wp1055_dock_guard_state_count = $dockGuardStateCount
    wp1055_dock_trigger_hold_count = $dockTriggerHoldCount
    wp1057_terminal_player_z = $terminalPlayerZ
    wp1057_dock_collision_minimum_player_z = [double]$stage.dock_collision_minimum_player_z
    wp1057_dock_collision_continuity = $dockCollisionContinuity
    wp1057_exterior_static_radial_priority = $false
    wp1057_exterior_actor_corridor_priority = $false
    wp1058_exterior_collision_skeleton_priority = $true
    wp1058_exterior_collision_skeleton_route_priority = $true
    wp1058_exterior_radial_fallback = $true
    wp1055_route_stages_ordered = $ordered
    wp1055_route_gate_passed = $routeGate
    wp1055_std_bad_alloc_count = $badAllocCount
    wp1055_normal_new_game_observed = $normalNewGame
    wp1055_canonical_cell_observed = $canonicalCell
    wp1055_race_selection_reached = $($completeCount -eq 1)
    wp1055_race_selected = $false
    wp1055_character_creation_completion_claimed = $false
    wp1055_tes3mp_implementation_in_scope = $false
    physical_ps3_evidence = $false
    wp1055_gate_passed = $gatePassed
    wp1055_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1055_CANONICAL_RACE_TRAVERSAL stage={0} world={1} ' +
    'name={2}/{3}/{4} config={5} states={6} ordered={7} race={8}/{9} ' +
    'cache={10} sim_fps_avg={11:F3} failures={12} bad_alloc={13} gate={14}') -f
    [int]$stageMatched,
    [int]$currentWorldPresentationGate,
    $diagnosticCommitCount,
    $nameCommitCount,
    $nameAdvanceCount,
    $configCount,
    $stateCount,
    [int]$ordered,
    $raceTraceCount,
    $completeCount,
    $sentinelCacheCount,
    $(if ($null -ne $simulationFpsSummary) {
        [double]$simulationFpsSummary.Average
    } else { 0.0 }),
    $failureCount,
    $badAllocCount,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
