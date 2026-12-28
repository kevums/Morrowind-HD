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
        throw "WP-1061 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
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
$wp1103Stage = $stage.work_package -eq 'WP-1103' -or $wp1104Stage -or $wp1105Stage -or $wp1106Stage -or $wp1107Stage -or $wp1108Stage -or $wp1109Stage -or $wp1110Stage -or $wp1111Stage -or $wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage
$wp1099Stage = $stage.work_package -eq 'WP-1099' -or $wp1100Stage -or $wp1101Stage -or $wp1102Stage -or $wp1103Stage
$reclaimStage = $wp1062Stage -or $wp1063Stage -or $wp1064Stage -or $wp1067Stage `
    -or $wp1068Stage -or $wp1069Stage -or $wp1070Stage -or $wp1071Stage `
    -or $wp1072Stage -or $wp1073Stage -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage
$stageMatched = ($stage.work_package -eq 'WP-1061' -or $reclaimStage) `
    -and $stage.source_work_package -eq $(if ($wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) {
        'WP-1068'
    } elseif ($wp1075Stage) {
        'WP-1068'
    } elseif ($wp1074Stage) {
        'WP-1068'
    } elseif ($wp1073Stage) {
        'WP-1068'
    } elseif ($wp1072Stage) {
        'WP-1068'
    } elseif ($wp1071Stage) {
        'WP-1068'
    } elseif ($wp1070Stage) {
        'WP-1068'
    } elseif ($wp1069Stage) {
        'WP-1068'
    } elseif ($wp1068Stage) {
        'WP-1067'
    } elseif ($wp1067Stage) {
        'WP-1064'
    } elseif ($wp1064Stage) {
        'WP-1063'
    } elseif ($wp1063Stage) {
        'WP-1062'
    } elseif ($wp1062Stage) {
        'WP-1061'
    } else {
        'WP-1060'
    }) `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.normal_new_game_sequence `
    -and [bool]$stage.diagnostic_race_traversal_enabled `
    -and [bool]$stage.diagnostic_race_selection_enabled `
    -and [bool]$stage.bounded_resource_cache_lookup_enabled `
    -and [bool]$stage.diagnostic_class_choice_enabled `
    -and [bool]$stage.customs_door_priority_enabled `
    -and [bool]$stage.customs_door_preserved_during_chargen_preview `
    -and [int]$stage.expected_exterior_residents_during_preview -eq 20 `
    -and [int]$stage.expected_collision_skeleton_residents -eq 17 `
    -and $stage.expected_customs_door_ref_id -eq 'chargen customs door' `
    -and $stage.expected_class_npc_ref_id -eq 'chargen class' `
    -and $stage.expected_terminal_cell `
        -eq 'Seyda Neen, Census and Excise Office' `
    -and $stage.expected_terminal_gui_mode -eq 'GM_Class' `
    -and [int]$stage.expected_character_creation_stage -eq 2 `
    -and -not [bool]$stage.character_class_selection_expected `
    -and -not [bool]$stage.character_creation_completion_expected `
    -and -not [bool]$stage.direct_player_position_write `
    -and -not [bool]$stage.direct_teleport `
    -and -not [bool]$stage.direct_gui_callback `
    -and -not [bool]$stage.engine_console_used `
    -and $stage.morrowind_esm_sha256 `
        -eq '5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647' `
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
            -and -not [bool]$stage.terrain_blend_first_layer_enabled)) `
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
                -eq '31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1')) `
        -and (-not $wp1108Stage -or ( `
            [bool]$stage.atmosphere_cull_shader_atlas_enabled `
            -and [bool]$stage.panorama_camera_armed `
            -and [bool]$stage.passive_control_capture `
            -and [int]$stage.same_packet_condition_draws -eq 4 `
            -and [bool]$stage.cull_disabled_for_atlas `
            -and [bool]$stage.production_and_constant_fragment_compared `
            -and [bool]$stage.source_state_restored `
            -and -not [bool]$stage.cloud_pass_affected `
            -and -not [bool]$stage.production_repair_enabled `
            -and $stage.wp1108_eboot_sha256 `
                -eq '14afdccc0344cfcf1f94e56448851c95717f37807a20102fa66fd0996abe48a5')) `
        -and (-not $wp1109Stage -or ( `
            [bool]$stage.atmosphere_cull_repair_release_default `
            -and $stage.atmosphere_pass0_source_cull_mode -eq 'back' `
            -and $stage.atmosphere_pass0_applied_cull_mode -eq 'none' `
            -and [bool]$stage.cloud_pass2_cull_mode_preserved `
            -and [bool]$stage.non_sky_cull_mode_preserved `
            -and -not [bool]$stage.sky_routing_changed `
            -and -not [bool]$stage.sky_shader_changed `
            -and [bool]$stage.production_repair_enabled `
            -and $stage.wp1109_eboot_sha256 `
                -eq '20cfa80fbe491736d86d76424f5bbbab1f354f39d4bb54f0443ea01b16e0b87c')) `
        -and (-not $wp1110Stage -or ( `
            [bool]$stage.atmosphere_opaque_repair_release_default `
            -and $stage.atmosphere_pass0_source_cull_mode -eq 'back' `
            -and $stage.atmosphere_pass0_applied_cull_mode -eq 'none' `
            -and $stage.atmosphere_pass0_source_blend_mode -eq 'alpha' `
            -and $stage.atmosphere_pass0_applied_blend_mode -eq 'disabled' `
            -and [bool]$stage.cloud_pass2_cull_mode_preserved `
            -and [bool]$stage.cloud_pass2_blend_mode_preserved `
            -and [bool]$stage.non_sky_cull_mode_preserved `
            -and [bool]$stage.non_sky_blend_mode_preserved `
            -and -not [bool]$stage.sky_routing_changed `
            -and -not [bool]$stage.sky_shader_changed `
            -and [bool]$stage.production_repair_enabled `
            -and $stage.wp1110_eboot_sha256 `
                -eq 'af82b04af50eaf639a8498e40a80299e3af0e632709924c6b49e20ac56f4645c')) `
        -and (-not $wp1111Stage -or ( `
            [bool]$stage.atmosphere_late_reassert_release_default `
            -and $stage.atmosphere_pass0_source_cull_mode -eq 'back' `
            -and $stage.atmosphere_pass0_applied_cull_mode -eq 'none' `
            -and $stage.atmosphere_pass0_source_blend_mode -eq 'alpha' `
            -and $stage.atmosphere_pass0_applied_blend_mode -eq 'disabled' `
            -and $stage.atmosphere_pass0_fragment_program_reasserted -eq 'sky' `
            -and [bool]$stage.atmosphere_pass0_reassert_after_texture_binding `
            -and [bool]$stage.atmosphere_pass0_depth_test_reasserted `
            -and $stage.atmosphere_pass0_depth_compare_reasserted -eq 'less_or_equal' `
            -and -not [bool]$stage.atmosphere_pass0_depth_write_reasserted `
            -and [bool]$stage.cloud_pass2_late_path_preserved `
            -and [bool]$stage.non_sky_path_preserved `
            -and -not [bool]$stage.sky_routing_changed `
            -and -not [bool]$stage.sky_shader_changed `
            -and [bool]$stage.production_repair_enabled `
            -and $stage.wp1111_eboot_sha256 `
                -eq '297eb559c7bd410f8982878a66d2129592c8346d96a63adb90b3b912928f7c22')) `
        -and (-not ($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
            [bool]$stage.bounded_terrain_ring_release_default `
            -and [int]$stage.exterior_active_grid_radius -eq 1 `
            -and [int]$stage.exterior_active_cell_capacity -eq 9 `
            -and [int]$stage.player_cell_initial_reference_minimum -eq 8 `
            -and [int]$stage.player_cell_initial_reference_maximum -eq 20 `
            -and [int]$stage.neighbor_cell_initial_references -eq 0 `
            -and [bool]$stage.neighbor_land_enabled `
            -and [bool]$stage.neighbor_reference_registration_enabled `
            -and [double]$stage.dynamic_reference_activation_radius -eq 2048.0 `
            -and [int]$stage.dynamic_reference_activation_budget -eq 8 `
            -and [int]$stage.dynamic_reference_activation_memory_floor_bytes -eq 8388608 `
            -and [bool]$stage.atmosphere_late_reassert_preserved `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed `
            -and $(if ($wp1125Stage) { $stage.wp1125_eboot_sha256 } elseif ($wp1123Stage) { $stage.wp1123_eboot_sha256 } elseif ($wp1121Stage) { $stage.wp1121_eboot_sha256 } elseif ($wp1120Stage) { $stage.wp1120_eboot_sha256 } elseif ($wp1119Stage) { $stage.wp1119_eboot_sha256 } elseif ($wp1118Stage) { $stage.wp1118_eboot_sha256 } elseif ($wp1117Stage) { $stage.wp1117_eboot_sha256 } elseif ($wp1116Stage) { $stage.wp1116_eboot_sha256 } elseif ($wp1115Stage) { $stage.wp1115_eboot_sha256 } elseif ($wp1114Stage) { $stage.wp1114_eboot_sha256 } elseif ($wp1113Stage) { $stage.wp1113_eboot_sha256 } else { $stage.wp1112_eboot_sha256 }) `
                -eq $(if ($wp1125Stage) { '3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3' } elseif ($wp1123Stage) { '4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185' } elseif ($wp1121Stage) { '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' } elseif ($wp1120Stage) { '411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5' } elseif ($wp1119Stage) { '2657b8baf96adb68b79e817bc29928a8c6a58b9144196e9aa6d6975d6fa186ff' } elseif ($wp1118Stage) { '0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15' } elseif ($wp1117Stage) { '4c0b6a6d3cff1d8e8185f4abccf15b2dbb95a019cc884187f6953adbfc16986e' } elseif ($wp1116Stage) { 'ecca18063a13cb4bf5285155a5edc4afac693a396a751c75e4a79baa5cc5afe4' } elseif ($wp1115Stage) { '6cc630fa7feb698907b618e5d9afbc146a76d23a387f47bfc87a8262fa51a088' } elseif ($wp1114Stage) { 'e571e40a21196b51b7064bba59cc399c889ec457fdaeb87b03ccc48097747874' } elseif ($wp1113Stage) { 'c93dfb15b503f4e0977d3154cf3ec90a18dc8f97ba1a2a4a6718879029dd8f81' } else { 'd8f3f971536f3b952ea6262501222f08e628b2f24ca4e83d93bd590c5e1ec8e0' }))) `
        -and (-not ($wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
            [bool]$stage.bounded_simple_water_release_default `
            -and -not [bool]$stage.simple_water_shader_enabled `
            -and -not [bool]$stage.water_reflection_enabled `
            -and -not [bool]$stage.water_refraction_enabled `
            -and -not [bool]$stage.water_ripples_enabled `
            -and $stage.water_geometry_primitive -eq 'triangles' `
            -and [int]$stage.water_geometry_vertices -eq 6400 `
            -and [int]$stage.water_geometry_indices -eq 9600 `
            -and $stage.water_normals_binding -eq 'per_vertex' `
            -and [bool]$stage.water_draw_callback_removed `
            -and $stage.water_native_render_bin -eq 'OpenMWPS3WorldBin' `
            -and $stage.water_native_blend_mode -eq 'alpha' `
            -and -not [bool]$stage.water_native_depth_write `
            -and [bool]$stage.bounded_terrain_ring_preserved `
            -and -not [bool]$stage.correct_water_rendering_claimed)) `
        -and (-not ($wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
            [bool]$stage.stationary_local_settling_release_default `
            -and [int]$stage.stationary_local_resident_target -eq 96 `
            -and [double]$stage.stationary_local_activation_radius -eq 2048.0 `
            -and [int]$stage.stationary_local_activation_budget -eq 8 `
            -and [int]$stage.stationary_local_memory_floor_bytes -eq 8388608 `
            -and [bool]$stage.stationary_movement_gate_bypassed `
            -and [bool]$stage.stationary_candidate_required `
            -and [bool]$stage.stationary_settling_armed_after_chargen_resume `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.bounded_terrain_ring_preserved)) `
        -and (-not $wp1115Stage -or ( `
            $stage.water_coverage_mode -in @('control', 'probe') `
            -and [bool]$stage.water_coverage_probe_enabled `
                -eq ($stage.water_coverage_mode -eq 'probe') `
            -and $stage.water_coverage_fragment `
                -eq $(if ($stage.water_coverage_mode -eq 'probe') { 'constant_magenta' } else { 'production_world_lit' }) `
            -and $stage.water_coverage_source_blend -eq 'alpha' `
            -and [bool]$stage.water_coverage_depth_test_preserved `
            -and -not [bool]$stage.water_coverage_depth_write_preserved `
            -and [bool]$stage.same_eboot_pair `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.production_behavior_changed `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $stage.wp1115_eboot_sha256 `
                -eq '6cc630fa7feb698907b618e5d9afbc146a76d23a387f47bfc87a8262fa51a088' `
            -and -not [bool]$stage.correct_water_rendering_claimed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not $wp1116Stage -or ( `
            $stage.water_depth_mode -in @('control', 'depth-bypass') `
            -and [bool]$stage.water_depth_bypass_enabled `
                -eq ($stage.water_depth_mode -eq 'depth-bypass') `
            -and $stage.water_depth_fragment `
                -eq $(if ($stage.water_depth_mode -eq 'depth-bypass') { 'constant_magenta' } else { 'production_world_lit' }) `
            -and [bool]$stage.water_depth_test_source `
            -and [bool]$stage.water_depth_test_applied `
                -eq ($stage.water_depth_mode -eq 'control') `
            -and -not [bool]$stage.water_depth_write_applied `
            -and [bool]$stage.same_eboot_pair `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.production_behavior_changed `
            -and [bool]$stage.wp1115_visible_water_coverage_absent `
            -and [bool]$stage.wp1115_pale_gap_persisted `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $stage.wp1116_eboot_sha256 `
                -eq 'ecca18063a13cb4bf5285155a5edc4afac693a396a751c75e4a79baa5cc5afe4' `
            -and -not [bool]$stage.water_depth_failure_classified `
            -and -not [bool]$stage.correct_water_rendering_claimed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not $wp1117Stage -or ( `
            $stage.wide_horizon_visible_scenery_mode -in @('control', 'expanded') `
            -and [bool]$stage.wide_horizon_visible_scenery_enabled `
                -eq ($stage.wide_horizon_visible_scenery_mode -eq 'expanded') `
            -and [int]$stage.wide_horizon_activation_radius `
                -eq $(if ($stage.wide_horizon_visible_scenery_mode -eq 'expanded') { 4096 } else { 2048 }) `
            -and [int]$stage.wide_horizon_retirement_radius `
                -eq $(if ($stage.wide_horizon_visible_scenery_mode -eq 'expanded') { 4608 } else { 2560 }) `
            -and [int]$stage.wide_horizon_resident_target `
                -eq $(if ($stage.wide_horizon_visible_scenery_mode -eq 'expanded') { 160 } else { 96 }) `
            -and [int]$stage.wide_horizon_base_radius -eq 2048 `
            -and [bool]$stage.wide_horizon_extended_visible_only `
                -eq ($stage.wide_horizon_visible_scenery_mode -eq 'expanded') `
            -and [int]$stage.wide_horizon_activation_budget -eq 8 `
            -and [int]$stage.wide_horizon_memory_floor_bytes -eq 8388608 `
            -and [bool]$stage.wide_horizon_armed_after_chargen_resume `
            -and [bool]$stage.same_eboot_pair `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.production_behavior_changed `
            -and [bool]$stage.wp1116_water_transform_and_rasterization_valid `
            -and [bool]$stage.wp1116_pale_gap_outside_water_projection `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $stage.wp1117_eboot_sha256 `
                -eq '4c0b6a6d3cff1d8e8185f4abccf15b2dbb95a019cc884187f6953adbfc16986e' `
            -and -not [bool]$stage.wide_horizon_gap_closed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not $wp1118Stage -or ( `
            $stage.distant_structure_tier_mode -in @('control', 'structure-tier') `
            -and [bool]$stage.distant_structure_tier_enabled `
                -eq ($stage.distant_structure_tier_mode -eq 'structure-tier') `
            -and [int]$stage.distant_structure_activation_radius `
                -eq $(if ($stage.distant_structure_tier_mode -eq 'structure-tier') { 4096 } else { 2048 }) `
            -and [int]$stage.distant_structure_retirement_radius `
                -eq $(if ($stage.distant_structure_tier_mode -eq 'structure-tier') { 4608 } else { 2560 }) `
            -and [int]$stage.distant_structure_resident_target `
                -eq $(if ($stage.distant_structure_tier_mode -eq 'structure-tier') { 152 } else { 96 }) `
            -and [int]$stage.distant_structure_base_radius -eq 2048 `
            -and [bool]$stage.distant_structure_far_structure_only `
                -eq ($stage.distant_structure_tier_mode -eq 'structure-tier') `
            -and [int]$stage.distant_structure_far_memory_floor_bytes -eq 12582912 `
            -and [int]$stage.distant_structure_near_memory_floor_bytes -eq 8388608 `
            -and [int]$stage.distant_structure_activation_budget -eq 8 `
            -and [bool]$stage.distant_structure_armed_after_chargen_resume `
            -and [bool]$stage.same_eboot_pair `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.production_behavior_changed `
            -and [bool]$stage.wp1117_distant_scenery_gap_owner_confirmed `
            -and -not [bool]$stage.wp1117_broad_4096_policy_production_ready `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $stage.wp1118_eboot_sha256 `
                -eq '0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15' `
            -and -not [bool]$stage.distant_structure_gap_closed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not $wp1119Stage -or ( `
            $stage.distant_natural_landmark_mode -in @('structure-control', 'natural-landmarks') `
            -and [bool]$stage.distant_natural_landmark_enabled `
                -eq ($stage.distant_natural_landmark_mode -eq 'natural-landmarks') `
            -and [bool]$stage.distant_structure_control_enabled `
                -eq ($stage.distant_natural_landmark_mode -eq 'structure-control') `
            -and [int]$stage.distant_activation_radius -eq 4096 `
            -and [int]$stage.distant_retirement_radius -eq 4608 `
            -and [int]$stage.distant_resident_target `
                -eq $(if ($stage.distant_natural_landmark_mode -eq 'natural-landmarks') { 160 } else { 152 }) `
            -and [int]$stage.distant_base_radius -eq 2048 `
            -and [int]$stage.distant_far_memory_floor_bytes `
                -eq $(if ($stage.distant_natural_landmark_mode -eq 'natural-landmarks') { 8388608 } else { 12582912 }) `
            -and [int]$stage.distant_near_memory_floor_bytes -eq 8388608 `
            -and [int]$stage.distant_activation_budget -eq 8 `
            -and [bool]$stage.distant_armed_after_chargen_resume `
            -and @($stage.natural_landmark_allowed_id_prefixes).Count -eq 2 `
            -and $stage.natural_landmark_allowed_id_prefixes[0] -eq 'flora_bc_tree_' `
            -and $stage.natural_landmark_allowed_id_prefixes[1] -eq 'terrain_rock_' `
            -and [bool]$stage.natural_landmark_structure_policy_preserved `
            -and $stage.natural_landmark_record_type -eq 'STAT' `
            -and [bool]$stage.natural_landmark_record_type_verified_from_owned_morrowind_esm `
            -and [bool]$stage.wp1119_v1_container_assumption_rejected `
            -and [bool]$stage.natural_landmark_small_flora_excluded `
            -and [bool]$stage.natural_landmark_clutter_lights_actors_excluded `
            -and [bool]$stage.same_eboot_pair `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.production_behavior_changed `
            -and [bool]$stage.wp1118_structure_result_preserved_as_control `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $stage.wp1119_eboot_sha256 `
                -eq '2657b8baf96adb68b79e817bc29928a8c6a58b9144196e9aa6d6975d6fa186ff' `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.natural_landmark_gap_closed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not ($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
            $stage.distant_ground_cover_mode -in @('natural-control', 'ground-cover') `
            -and [bool]$stage.distant_ground_cover_enabled `
                -eq ($stage.distant_ground_cover_mode -eq 'ground-cover') `
            -and [bool]$stage.distant_natural_control_enabled `
                -eq ($stage.distant_ground_cover_mode -eq 'natural-control') `
            -and [int]$stage.distant_activation_radius -eq 4096 `
            -and [int]$stage.distant_retirement_radius -eq 4608 `
            -and [int]$stage.distant_resident_target `
                -eq $(if ($stage.distant_ground_cover_mode -eq 'ground-cover') { 160 } else { 152 }) `
            -and [int]$stage.distant_base_radius -eq 2048 `
            -and [int]$stage.distant_far_memory_floor_bytes `
                -eq $(if ($stage.distant_ground_cover_mode -eq 'ground-cover') { 8388608 } else { 12582912 }) `
            -and [int]$stage.distant_near_memory_floor_bytes -eq 8388608 `
            -and [int]$stage.distant_activation_budget -eq 8 `
            -and [bool]$stage.distant_armed_after_chargen_resume `
            -and @($stage.natural_landmark_allowed_id_prefixes).Count -eq 2 `
            -and @($stage.ground_cover_allowed_id_prefixes).Count -eq 4 `
            -and $stage.ground_cover_allowed_id_prefixes[0] -eq 'ex_nord_rock_' `
            -and $stage.ground_cover_allowed_id_prefixes[1] -eq 'flora_bc_fern_' `
            -and $stage.ground_cover_allowed_id_prefixes[2] -eq 'flora_bc_grass_' `
            -and $stage.ground_cover_allowed_id_prefixes[3] -eq 'flora_bc_knee_' `
            -and $stage.ground_cover_record_type -eq 'STAT' `
            -and [bool]$stage.ground_cover_record_types_verified_from_owned_morrowind_esm `
            -and [bool]$stage.ground_cover_container_mushrooms_excluded `
            -and [bool]$stage.ground_cover_mushroom_light_excluded `
            -and [bool]$stage.ground_cover_furniture_actors_excluded `
            -and [bool]$stage.same_eboot_pair -eq (-not ($wp1122Stage -or $wp1123Stage)) `
            -and [bool]$stage.diagnostic_only -eq (-not $wp1125Stage) `
            -and [bool]$stage.production_behavior_changed -eq $wp1125Stage `
            -and [bool]$stage.wp1119_natural_result_preserved_as_control `
            -and [bool]$stage.bounded_simple_water_preserved `
            -and [bool]$stage.stationary_local_settling_preserved `
            -and $(if ($wp1125Stage) { $stage.wp1125_eboot_sha256 } elseif ($wp1123Stage) { $stage.wp1123_eboot_sha256 } elseif ($wp1122Stage) { $stage.wp1122_eboot_sha256 } elseif ($wp1121Stage) { $stage.wp1121_eboot_sha256 } else { $stage.wp1120_eboot_sha256 }) `
                -eq $(if ($wp1125Stage) { '3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3' } elseif ($wp1123Stage) { '4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185' } elseif ($wp1122Stage) { '9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064' } elseif ($wp1121Stage) { '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' } else { '411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5' }) `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.ground_cover_visual_gap_closed `
            -and -not [bool]$stage.correct_broad_world_rendering_claimed `
            -and -not [bool]$stage.full_exterior_streaming_claimed)) `
        -and (-not ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
            $stage.wide_exterior_view_mode -in @('town-control', 'marsh-view') `
            -and [bool]$stage.wide_exterior_marsh_view_enabled `
                -eq ($stage.wide_exterior_view_mode -eq 'marsh-view') `
            -and [double]$stage.wide_exterior_target_x `
                -eq $(if ($stage.wide_exterior_view_mode -eq 'marsh-view') { -10050.0 } else { -10453.0 }) `
            -and [double]$stage.wide_exterior_target_y `
                -eq $(if ($stage.wide_exterior_view_mode -eq 'marsh-view') { -75850.0 } else { -71858.0 }) `
            -and [bool]$stage.same_panorama_route `
            -and [bool]$stage.same_ground_cover_residency_policy `
            -and [bool]$stage.same_eboot_pair -eq (-not ($wp1122Stage -or $wp1123Stage)) `
            -and [bool]$stage.diagnostic_only -eq (-not $wp1125Stage) `
            -and [bool]$stage.production_behavior_changed -eq $wp1125Stage `
            -and [bool]$stage.wp1120_ground_cover_result_preserved `
            -and $(if ($wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $stage.control_wp1121_eboot_sha256 } else { $stage.wp1121_eboot_sha256 }) `
                -eq '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.broad_world_complete `
            -and -not [bool]$stage.single_player_start_to_visible_world_gate_complete `
            -and -not [bool]$stage.tes3mp_start_to_visible_world_gate_complete)) `
        -and (-not $wp1122Stage -or ( `
            $stage.terrain_ring_mode -eq 'extended-5x5' `
            -and [int]$stage.exterior_active_grid_radius -eq 2 `
            -and [int]$stage.exterior_active_cell_capacity -eq 25 `
            -and [int]$stage.neighbor_cell_initial_references -eq 0 `
            -and [bool]$stage.land_only_extension `
            -and [bool]$stage.same_ground_cover_residency_policy `
            -and [bool]$stage.same_open_marsh_view `
            -and [bool]$stage.single_compile_time_constant_source_delta `
            -and -not [bool]$stage.same_eboot_pair `
            -and [bool]$stage.wp1121_marsh_result_preserved_as_control `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.release_behavior_promoted `
            -and -not [bool]$stage.production_behavior_changed `
            -and $stage.control_wp1121_eboot_sha256 `
                -eq '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' `
            -and $stage.wp1122_eboot_sha256 `
                -eq '9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064' `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.extended_terrain_ring_safe `
            -and -not [bool]$stage.broad_world_complete `
            -and -not [bool]$stage.single_player_start_to_visible_world_gate_complete `
            -and -not [bool]$stage.tes3mp_start_to_visible_world_gate_complete)) `
        -and (-not $wp1123Stage -or ( `
            $stage.background_clear_mode -eq 'constant-magenta' `
            -and [bool]$stage.clear_background_probe_enabled `
            -and @($stage.clear_background_probe_rgb).Count -eq 3 `
            -and [int]$stage.clear_background_probe_rgb[0] -eq 255 `
            -and [int]$stage.clear_background_probe_rgb[1] -eq 0 `
            -and [int]$stage.clear_background_probe_rgb[2] -eq 255 `
            -and [bool]$stage.original_fog_color_preserved_for_fog_state `
            -and [bool]$stage.atmosphere_state_preserved `
            -and [int]$stage.exterior_active_grid_radius -eq 1 `
            -and [bool]$stage.same_ground_cover_residency_policy `
            -and [bool]$stage.same_open_marsh_view `
            -and -not [bool]$stage.same_eboot_pair `
            -and [bool]$stage.wp1121_marsh_result_preserved_as_control `
            -and [bool]$stage.diagnostic_only `
            -and -not [bool]$stage.release_behavior_promoted `
            -and -not [bool]$stage.production_behavior_changed `
            -and $stage.control_wp1121_eboot_sha256 `
                -eq '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' `
            -and $stage.wp1123_eboot_sha256 `
                -eq '4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185' `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.pale_horizon_clear_buffer_owned `
            -and -not [bool]$stage.fog_or_atmosphere_geometry_owner `
            -and -not [bool]$stage.broad_world_complete `
            -and -not [bool]$stage.single_player_start_to_visible_world_gate_complete `
            -and -not [bool]$stage.tes3mp_start_to_visible_world_gate_complete)) `
        -and (-not $wp1125Stage -or ( `
            -not [bool]$stage.diagnostic_only `
            -and [bool]$stage.production_behavior_changed `
            -and [bool]$stage.production_repair_enabled `
            -and [bool]$stage.near_mixed_detail_priority_release_default `
            -and [bool]$stage.near_mixed_detail_first `
            -and [bool]$stage.far_visible_scenery_second `
            -and [bool]$stage.candidate_distance_order_within_tier `
            -and [double]$stage.near_mixed_detail_radius -eq 2048.0 `
            -and [int]$stage.stationary_resident_target -eq 160 `
            -and [int]$stage.activation_budget -eq 8 `
            -and [int]$stage.activation_memory_floor_bytes -eq 8388608 `
            -and [bool]$stage.retirement_policy_preserved `
            -and [int]$stage.exterior_active_grid_radius -eq 1 `
            -and [bool]$stage.same_ground_cover_residency_policy `
            -and [bool]$stage.same_open_marsh_view `
            -and @($stage.only_payload_changes_from_wp1121_marsh_source).Count -eq 1 `
            -and $stage.only_payload_changes_from_wp1121_marsh_source[0] -eq 'USRDIR/EBOOT.BIN' `
            -and [int]$stage.expected_final_camera_near_reference_count -eq 121 `
            -and $stage.expected_near_reference_id -eq 'flora_bc_fern_01' `
            -and $stage.expected_near_reference_record_type -eq 'CONT' `
            -and [double]$stage.expected_near_reference_distance -eq 1625.644388 `
            -and [int]$stage.expected_near_reference_previous_activation_count -eq 0 `
            -and $stage.control_wp1121_eboot_sha256 `
                -eq '7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325' `
            -and $stage.wp1125_eboot_sha256 `
                -eq '3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3' `
            -and $stage.ps3_opd_size_hex -eq '0x280578' `
            -and [int]$stage.unsafe_extra_function_descriptors -eq 0 `
            -and -not [bool]$stage.broad_world_complete `
            -and -not [bool]$stage.single_player_start_to_visible_world_gate_complete `
            -and -not [bool]$stage.tes3mp_start_to_visible_world_gate_complete `
            -and -not [bool]$stage.physical_ps3_evidence)))) `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $(if ($wp1125Stage) {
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
        } else {
            '1060155fca9cfa126d216105b5951278bb0a78967a3ebe483ab06f2d2e50e687'
        }) `
    -and (-not $reclaimStage -or ( `
        [bool]$stage.interior_transition_reclaim_enabled `
        -and [bool]$stage.interior_transition_native_cache_clear `
        -and [bool]$stage.interior_transition_unref_flush `
        -and [bool]$stage.interior_transition_allocator_trim `
        -and -not [bool]$stage.interior_geometry_suppressed `
        -and -not [bool]$stage.interior_textures_suppressed `
        -and -not [bool]$stage.interior_npcs_suppressed))
if ($wp1104Stage -and -not ( `
    [bool]$stage.late_sky_census_enabled `
    -and [bool]$stage.late_sky_census_trace_only `
    -and -not [bool]$stage.sky_routing_changed `
    -and -not [bool]$stage.sky_shader_changed `
    -and -not [bool]$stage.sky_depth_blend_cull_changed `
    -and -not [bool]$stage.cloud_front_face_compensation_enabled `
    -and -not [bool]$stage.environment_route_census_enabled `
    -and [bool]$stage.eboot_reused_from_wp1103 `
    -and $stage.wp1104_eboot_sha256 `
        -eq '31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1')) {
    throw 'WP-1104 late-sky census stage contract drifted'
}
if ($wp1105Stage -and -not ( `
    [bool]$stage.atmosphere_raster_candidates_enabled `
    -and [bool]$stage.atmosphere_passive_contribution_enabled `
    -and [bool]$stage.panorama_camera_armed `
    -and [bool]$stage.ordinary_production_draw `
    -and -not [bool]$stage.render_state_changed `
    -and -not [bool]$stage.duplicate_draw `
    -and -not [bool]$stage.sky_routing_changed `
    -and -not [bool]$stage.sky_shader_changed `
    -and -not [bool]$stage.sky_depth_blend_cull_changed `
    -and [bool]$stage.eboot_replaced_from_wp1103 `
    -and $stage.wp1105_eboot_sha256 `
        -eq '842bfedae333945557b6983b28921854c5946208ede427e66c5d51cff2024928')) {
    throw 'WP-1105 atmosphere raster/passive stage contract drifted'
}
if ($wp1106Stage -and -not ( `
    [bool]$stage.atmosphere_front_face_ab_enabled `
    -and [bool]$stage.panorama_camera_armed `
    -and [bool]$stage.ordinary_control_draw `
    -and [bool]$stage.same_packet_variant_draw `
    -and [bool]$stage.variant_front_winding_only `
    -and [bool]$stage.late_depth_reassert_before_each_draw `
    -and $stage.source_front_winding -eq 'counter_clockwise' `
    -and $stage.variant_front_winding -eq 'clockwise' `
    -and [bool]$stage.source_state_restored `
    -and -not [bool]$stage.cloud_pass_affected `
    -and -not [bool]$stage.sky_routing_changed `
    -and -not [bool]$stage.sky_shader_changed `
    -and -not [bool]$stage.sky_depth_blend_changed `
    -and -not [bool]$stage.production_repair_enabled `
    -and [bool]$stage.eboot_replaced_from_wp1103 `
    -and $stage.wp1106_eboot_sha256 `
        -eq 'e82ee4a6f5fcfec8d43f2173ed1ac7af40ced5fe0c6478b810e8b83463a2a415')) {
    throw 'WP-1106 atmosphere front-face A/B stage contract drifted'
}
if ($wp1107Stage -and -not ( `
    [bool]$stage.atmosphere_depth_blend_atlas_enabled `
    -and [bool]$stage.panorama_camera_armed `
    -and [bool]$stage.passive_control_capture `
    -and [int]$stage.same_packet_condition_draws -eq 4 `
    -and $stage.atlas_front_winding -eq 'clockwise' `
    -and [bool]$stage.source_state_restored `
    -and -not [bool]$stage.cloud_pass_affected `
    -and -not [bool]$stage.sky_routing_changed `
    -and -not [bool]$stage.sky_shader_changed `
    -and -not [bool]$stage.production_repair_enabled `
    -and [bool]$stage.eboot_replaced_from_wp1103 `
    -and $stage.wp1107_eboot_sha256 `
        -eq '7a2bb6a877f067add14f49d897a2ee887ec5aae448612c1148747dff47ad94c4')) {
    throw 'WP-1107 atmosphere depth/blend atlas stage contract drifted'
}
if (-not $stageMatched) {
    throw 'WP-1061 canonical class-choice stage identity or contract drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$wp1105AtmosphereRasterGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1105_atmosphere_raster_candidates.txt'
$wp1105AtmospherePassiveGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1105_atmosphere_passive_contribution.txt'
$wp1105AtmospherePreGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1105_atmosphere_passive_pre.ppm'
$wp1105AtmospherePostGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1105_atmosphere_passive_post.ppm'
$wp1105AtmosphereRasterCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1105-atmosphere-raster-candidates.txt'
$wp1105AtmospherePassiveCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1105-atmosphere-passive-contribution.txt'
$wp1105AtmospherePreCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1105-atmosphere-passive-pre.ppm'
$wp1105AtmospherePostCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1105-atmosphere-passive-post.ppm'
$wp1106AtmosphereFrontFaceGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1106_atmosphere_front_face_ab.txt'
$wp1106AtmosphereControlGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1106_atmosphere_front_face_control.ppm'
$wp1106AtmosphereClockwiseGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1106_atmosphere_front_face_clockwise.ppm'
$wp1106AtmosphereFrontFaceCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1106-atmosphere-front-face-ab.txt'
$wp1106AtmosphereControlCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1106-atmosphere-front-face-control.ppm'
$wp1106AtmosphereClockwiseCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1106-atmosphere-front-face-clockwise.ppm'
$wp1107AtmosphereDepthBlendGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1107_atmosphere_depth_blend_atlas.txt'
$wp1107AtmosphereControlGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1107_atmosphere_depth_blend_control.ppm'
$wp1107AtmosphereAtlasGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1107_atmosphere_depth_blend_atlas.ppm'
$wp1107AtmosphereDepthBlendCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1107-atmosphere-depth-blend-atlas.txt'
$wp1107AtmosphereControlCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1107-atmosphere-depth-blend-control.ppm'
$wp1107AtmosphereAtlasCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1107-atmosphere-depth-blend-atlas.ppm'
$wp1108AtmosphereCullShaderGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1108_atmosphere_cull_shader_atlas.txt'
$wp1108AtmosphereControlGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1108_atmosphere_cull_shader_control.ppm'
$wp1108AtmosphereAtlasGuest = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1108_atmosphere_cull_shader_atlas.ppm'
$wp1108AtmosphereCullShaderCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1108-atmosphere-cull-shader-atlas.txt'
$wp1108AtmosphereControlCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1108-atmosphere-cull-shader-control.ppm'
$wp1108AtmosphereAtlasCaptured = Join-Path $EvidenceDirectory `
    'guest-wp1108-atmosphere-cull-shader-atlas.ppm'
$wp1104TraceNames = @(
    'wp979_environment_transform_census',
    'wp996_sky_lifecycle',
    'wp997_render_bin_invocations',
    'wp998_sky_rejections',
    'wp999_sky_leaf_contract',
    'wp1000_sky_native',
    'wp1003_cloud_contract',
    'wp1004_cloud_raster_candidates',
    'wp1005_cloud_front_face'
)
$wp1104TraceCaptures = @()
foreach ($name in $wp1104TraceNames) {
    $wp1104TraceCaptures += [pscustomobject]@{
        Guest = Join-Path $rpcs3Root "dev_hdd0\tmp\openmw_ps3_$name.txt"
        Captured = Join-Path $EvidenceDirectory "guest-$($name.Replace('_', '-')).txt"
    }
}
$guestOfficeReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_ready.txt'
$guestOfficeReadback = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_readback.txt'
$guestOfficeImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp961_door_transition_frame.ppm'
$guestWp1095TerrainTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1095_terrain_base_output_trace.txt'
$capturedWp1095TerrainTrace = Join-Path $EvidenceDirectory `
    'guest-wp1095-terrain-base-output-trace.txt'
$guestWp1102TerrainTextureTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1102_terrain_texture_path.txt'
$capturedWp1102TerrainTextureTrace = Join-Path $EvidenceDirectory `
    'guest-wp1102-terrain-texture-path.txt'
$capturedOfficeReady = Join-Path $EvidenceDirectory $(if ($wp1107Stage) {
    'guest-atmosphere-depth-blend-panorama-readback-ready.txt'
} elseif ($wp1106Stage) {
    'guest-atmosphere-front-face-panorama-readback-ready.txt'
} elseif ($wp1105Stage) {
    'guest-atmosphere-raster-passive-panorama-readback-ready.txt'
} elseif ($wp1104Stage) {
    'guest-late-sky-census-panorama-readback-ready.txt'
} elseif ($wp1103Stage) {
    'guest-terrain-branch-free-lighting-panorama-readback-ready.txt'
} elseif ($wp1102Stage) {
    "guest-terrain-$($stage.terrain_texture_path_mode)-panorama-readback-ready.txt"
} elseif ($wp1101Stage) {
    'guest-terrain-constant-magenta-panorama-readback-ready.txt'
} elseif ($wp1100Stage) {
    "guest-terrain-$($stage.terrain_output_ab_mode)-panorama-readback-ready.txt"
} elseif ($wp1099Stage) {
    'guest-per-object-sun-panorama-readback-ready.txt'
} elseif ($wp1098Stage) {
    'guest-leaf-ubo-lighting-panorama-readback-ready.txt'
} elseif ($wp1097Stage) {
    'guest-state-stack-ubo-lighting-panorama-readback-ready.txt'
} elseif ($wp1096Stage) {
    'guest-ubo-lighting-panorama-readback-ready.txt'
} elseif ($wp1095Stage) {
    'guest-terrain-output-panorama-readback-ready.txt'
} elseif ($wp1094Stage) {
    'guest-base-terrain-panorama-readback-ready.txt'
} elseif ($wp1093Stage) {
    'guest-terrain-panorama-readback-ready.txt'
} elseif ($wp1092Stage) {
    'guest-seyda-neen-panorama-readback-ready.txt'
} elseif ($wp1091Stage) {
    'guest-wide-seyda-neen-readback-ready.txt'
} elseif ($wp1090Stage) {
    'guest-populated-exterior-readback-ready.txt'
} else { 'guest-office-readback-ready.txt' })
$capturedOfficeReadback = Join-Path $EvidenceDirectory $(if ($wp1107Stage) {
    'guest-atmosphere-depth-blend-panorama-readback.txt'
} elseif ($wp1106Stage) {
    'guest-atmosphere-front-face-panorama-readback.txt'
} elseif ($wp1105Stage) {
    'guest-atmosphere-raster-passive-panorama-readback.txt'
} elseif ($wp1104Stage) {
    'guest-late-sky-census-panorama-readback.txt'
} elseif ($wp1103Stage) {
    'guest-terrain-branch-free-lighting-panorama-readback.txt'
} elseif ($wp1102Stage) {
    "guest-terrain-$($stage.terrain_texture_path_mode)-panorama-readback.txt"
} elseif ($wp1101Stage) {
    'guest-terrain-constant-magenta-panorama-readback.txt'
} elseif ($wp1100Stage) {
    "guest-terrain-$($stage.terrain_output_ab_mode)-panorama-readback.txt"
} elseif ($wp1099Stage) {
    'guest-per-object-sun-panorama-readback.txt'
} elseif ($wp1098Stage) {
    'guest-leaf-ubo-lighting-panorama-readback.txt'
} elseif ($wp1097Stage) {
    'guest-state-stack-ubo-lighting-panorama-readback.txt'
} elseif ($wp1096Stage) {
    'guest-ubo-lighting-panorama-readback.txt'
} elseif ($wp1095Stage) {
    'guest-terrain-output-panorama-readback.txt'
} elseif ($wp1094Stage) {
    'guest-base-terrain-panorama-readback.txt'
} elseif ($wp1093Stage) {
    'guest-terrain-panorama-readback.txt'
} elseif ($wp1092Stage) {
    'guest-seyda-neen-panorama-readback.txt'
} elseif ($wp1091Stage) {
    'guest-wide-seyda-neen-readback.txt'
} elseif ($wp1090Stage) {
    'guest-populated-exterior-readback.txt'
} else { 'guest-office-readback.txt' })
$capturedOfficeImage = Join-Path $EvidenceDirectory $(if ($wp1107Stage) {
    'guest-atmosphere-depth-blend-panorama-frame.ppm'
} elseif ($wp1106Stage) {
    'guest-atmosphere-front-face-panorama-frame.ppm'
} elseif ($wp1105Stage) {
    'guest-atmosphere-raster-passive-panorama-frame.ppm'
} elseif ($wp1104Stage) {
    'guest-late-sky-census-panorama-frame.ppm'
} elseif ($wp1103Stage) {
    'guest-terrain-branch-free-lighting-panorama-frame.ppm'
} elseif ($wp1102Stage) {
    "guest-terrain-$($stage.terrain_texture_path_mode)-panorama-frame.ppm"
} elseif ($wp1101Stage) {
    'guest-terrain-constant-magenta-panorama-frame.ppm'
} elseif ($wp1100Stage) {
    "guest-terrain-$($stage.terrain_output_ab_mode)-panorama-frame.ppm"
} elseif ($wp1099Stage) {
    'guest-per-object-sun-panorama-frame.ppm'
} elseif ($wp1098Stage) {
    'guest-leaf-ubo-lighting-panorama-frame.ppm'
} elseif ($wp1097Stage) {
    'guest-state-stack-ubo-lighting-panorama-frame.ppm'
} elseif ($wp1096Stage) {
    'guest-ubo-lighting-panorama-frame.ppm'
} elseif ($wp1095Stage) {
    'guest-terrain-output-panorama-frame.ppm'
} elseif ($wp1094Stage) {
    'guest-base-terrain-panorama-frame.ppm'
} elseif ($wp1093Stage) {
    'guest-terrain-panorama-frame.ppm'
} elseif ($wp1092Stage) {
    'guest-seyda-neen-panorama-frame.ppm'
} elseif ($wp1091Stage) {
    'guest-wide-seyda-neen-frame.ppm'
} elseif ($wp1090Stage) {
    'guest-populated-exterior-frame.ppm'
} else { 'guest-office-frame.ppm' })
if (($wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -and -not $ReuseEvidence) {
    foreach ($path in @(
        $guestOfficeReady,
        $guestOfficeReadback,
        $guestOfficeImage,
        $capturedOfficeReady,
        $capturedOfficeReadback,
        $capturedOfficeImage,
        $guestWp1095TerrainTrace,
        $capturedWp1095TerrainTrace,
        $guestWp1102TerrainTextureTrace,
        $capturedWp1102TerrainTextureTrace
    )) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Remove-Item -LiteralPath $path -Force
        }
    }
}
if ($wp1104Stage -and -not $ReuseEvidence) {
    foreach ($capture in $wp1104TraceCaptures) {
        foreach ($path in @($capture.Guest, $capture.Captured)) {
            if (Test-Path -LiteralPath $path -PathType Leaf) {
                Remove-Item -LiteralPath $path -Force
            }
        }
    }
}
if ($wp1105Stage -and -not $ReuseEvidence) {
    foreach ($path in @(
        $wp1105AtmosphereRasterGuest,
        $wp1105AtmospherePassiveGuest,
        $wp1105AtmospherePreGuest,
        $wp1105AtmospherePostGuest,
        $wp1105AtmosphereRasterCaptured,
        $wp1105AtmospherePassiveCaptured,
        $wp1105AtmospherePreCaptured,
        $wp1105AtmospherePostCaptured
    )) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Remove-Item -LiteralPath $path -Force
        }
    }
}
if ($wp1106Stage -and -not $ReuseEvidence) {
    foreach ($path in @(
        $wp1106AtmosphereFrontFaceGuest,
        $wp1106AtmosphereControlGuest,
        $wp1106AtmosphereClockwiseGuest,
        $wp1106AtmosphereFrontFaceCaptured,
        $wp1106AtmosphereControlCaptured,
        $wp1106AtmosphereClockwiseCaptured
    )) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Remove-Item -LiteralPath $path -Force
        }
    }
}
if ($wp1107Stage -and -not $ReuseEvidence) {
    foreach ($path in @(
        $wp1107AtmosphereDepthBlendGuest,
        $wp1107AtmosphereControlGuest,
        $wp1107AtmosphereAtlasGuest,
        $wp1107AtmosphereDepthBlendCaptured,
        $wp1107AtmosphereControlCaptured,
        $wp1107AtmosphereAtlasCaptured
    )) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Remove-Item -LiteralPath $path -Force
        }
    }
}
if ($wp1108Stage -and -not $ReuseEvidence) {
    foreach ($path in @(
        $wp1108AtmosphereCullShaderGuest,
        $wp1108AtmosphereControlGuest,
        $wp1108AtmosphereAtlasGuest,
        $wp1108AtmosphereCullShaderCaptured,
        $wp1108AtmosphereControlCaptured,
        $wp1108AtmosphereAtlasCaptured
    )) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Remove-Item -LiteralPath $path -Force
        }
    }
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1'
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-StageRoot', $StageRoot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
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
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1061 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
if ($wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) {
    foreach ($capture in @(
        @($guestOfficeReady, $capturedOfficeReady),
        @($guestOfficeReadback, $capturedOfficeReadback),
        @($guestOfficeImage, $capturedOfficeImage)
    )) {
        if (Test-Path -LiteralPath $capture[0] -PathType Leaf) {
            Copy-Item -LiteralPath $capture[0] -Destination $capture[1] -Force
        }
    }
}
if (($wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -and (Test-Path -LiteralPath $guestWp1095TerrainTrace -PathType Leaf)) {
    Copy-Item -LiteralPath $guestWp1095TerrainTrace `
        -Destination $capturedWp1095TerrainTrace -Force
}
if ($wp1102Stage -and (Test-Path -LiteralPath $guestWp1102TerrainTextureTrace -PathType Leaf)) {
    Copy-Item -LiteralPath $guestWp1102TerrainTextureTrace `
        -Destination $capturedWp1102TerrainTextureTrace -Force
}
if ($wp1104Stage) {
    foreach ($capture in $wp1104TraceCaptures) {
        if (Test-Path -LiteralPath $capture.Guest -PathType Leaf) {
            Copy-Item -LiteralPath $capture.Guest `
                -Destination $capture.Captured -Force
        }
    }
}
if ($wp1105Stage) {
    foreach ($capture in @(
        [pscustomobject]@{ Guest = $wp1105AtmosphereRasterGuest; Captured = $wp1105AtmosphereRasterCaptured },
        [pscustomobject]@{ Guest = $wp1105AtmospherePassiveGuest; Captured = $wp1105AtmospherePassiveCaptured },
        [pscustomobject]@{ Guest = $wp1105AtmospherePreGuest; Captured = $wp1105AtmospherePreCaptured },
        [pscustomobject]@{ Guest = $wp1105AtmospherePostGuest; Captured = $wp1105AtmospherePostCaptured }
    )) {
        if (Test-Path -LiteralPath $capture.Guest -PathType Leaf) {
            Copy-Item -LiteralPath $capture.Guest -Destination $capture.Captured -Force
        }
    }
}
if ($wp1106Stage) {
    foreach ($capture in @(
        [pscustomobject]@{ Guest = $wp1106AtmosphereFrontFaceGuest; Captured = $wp1106AtmosphereFrontFaceCaptured },
        [pscustomobject]@{ Guest = $wp1106AtmosphereControlGuest; Captured = $wp1106AtmosphereControlCaptured },
        [pscustomobject]@{ Guest = $wp1106AtmosphereClockwiseGuest; Captured = $wp1106AtmosphereClockwiseCaptured }
    )) {
        if (Test-Path -LiteralPath $capture.Guest -PathType Leaf) {
            Copy-Item -LiteralPath $capture.Guest -Destination $capture.Captured -Force
        }
    }
}
if ($wp1107Stage) {
    foreach ($capture in @(
        [pscustomobject]@{ Guest = $wp1107AtmosphereDepthBlendGuest; Captured = $wp1107AtmosphereDepthBlendCaptured },
        [pscustomobject]@{ Guest = $wp1107AtmosphereControlGuest; Captured = $wp1107AtmosphereControlCaptured },
        [pscustomobject]@{ Guest = $wp1107AtmosphereAtlasGuest; Captured = $wp1107AtmosphereAtlasCaptured }
    )) {
        if (Test-Path -LiteralPath $capture.Guest -PathType Leaf) {
            Copy-Item -LiteralPath $capture.Guest -Destination $capture.Captured -Force
        }
    }
}
if ($wp1108Stage) {
    foreach ($capture in @(
        [pscustomobject]@{ Guest = $wp1108AtmosphereCullShaderGuest; Captured = $wp1108AtmosphereCullShaderCaptured },
        [pscustomobject]@{ Guest = $wp1108AtmosphereControlGuest; Captured = $wp1108AtmosphereControlCaptured },
        [pscustomobject]@{ Guest = $wp1108AtmosphereAtlasGuest; Captured = $wp1108AtmosphereAtlasCaptured }
    )) {
        if (Test-Path -LiteralPath $capture.Guest -PathType Leaf) {
            Copy-Item -LiteralPath $capture.Guest -Destination $capture.Captured -Force
        }
    }
}

$configCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_CONFIG schema=1 enabled=1 device=1 route=sdl_controller_axes_and_buttons guard_goal_x=-9944 guard_goal_y=-72481 door_ref=chargen_customs_door destination=Seyda_Neen_Census_and_Excise_Office class_npc_ref=chargen_class trigger_distance=90 class_npc_x=242\.300842 class_npc_y=-111\.058197 direct_position_write=0 direct_teleport=0 direct_gui_callback=0 console=0 physical_payload=0$'
).Count
$guardBeginCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=post_race_guard_follow_begin route=sdl_controller_axes x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$guardGoalCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=guard_goal_reached guard_distance=[0-9]+\.[0-9]+ goal_distance=[0-9]+\.[0-9]+ x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$doorAimCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=customs_door_aim_begin distance=[0-9]+\.[0-9]+ x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$doorPressCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=customs_door_press route=sdl_controller_button device=1 button=a action=[0-9]+ focus=chargen customs door teleport=1$'
).Count
$doorReleaseCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=customs_door_release route=sdl_controller_button device=1 button=a action=[0-9]+$'
).Count
$officeCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=census_office_reached cell=Seyda Neen, Census and Excise Office x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$classHoldCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_ACTION schema=1 stage=class_npc_trigger_hold distance=(?<distance>[0-9]+\.[0-9]+) npc_x=242\.300842 npc_y=-111\.058197 npc_z=211\.015823 x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
)
$chargenClassCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1059_CHARGEN schema=1 stage=class_choice_visible creation_stage=2$'
).Count
$completeMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_COMPLETE schema=1 stage=class_choice_visible cell=Seyda Neen, Census and Excise Office x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) marker_written=1 ordinary_controller_route=1 guard_followed=1 customs_door_activated=1 class_npc_triggered=1 direct_position_write=0 direct_teleport=0 direct_gui_callback=0 console=0$'
)
$failureCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1061_CLASS_CHOICE_FAIL schema=1 .*$'
).Count
$officeReadbackReadyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1089_OFFICE_READBACK_READY schema=1 settle_seconds=2\.0 marker_written=1 x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$wp1090ConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1090_POPULATED_EXTERIOR_CONFIG schema=1 enabled=1 activation_budget=8 visible_scenery_priority=1 activation_radius=2048 memory_floor=8388608 capture=customs_door_focused base_morrowind_only=1 direct_position_write=0 direct_teleport=0 console=0$'
).Count
$wp1090ReadbackReadyCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1090_POPULATED_EXTERIOR_READBACK_READY schema=1 marker_written=1 focus=chargen customs door x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$wp1090ReadbackCompleteCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1090_POPULATED_EXTERIOR_READBACK_COMPLETE schema=1 focus=chargen customs door x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
).Count
$wp1090VisibleActivationMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate id=.* distance=[0-9]+\.[0-9]+ player_x=-?[0-9]+\.[0-9]+ player_y=-?[0-9]+\.[0-9]+ available_before=[0-9]+ visible_scenery=1 populated_exterior=1$'
)
$wp1090MemoryBlockedCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .* memory_blocked=1 .*$'
).Count
$wp1091ConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1091_WIDE_SEYDA_NEEN_CONFIG schema=1 enabled=1 trigger_x=-9690 look_target_x=-10400 look_target_y=-71800 settle_seconds=1\.5 resident_target=76 capture=wide_exterior base_morrowind_only=1 direct_position_write=0 direct_teleport=0 console=0$'
).Count
$wp1091SettleBeginMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1091_WIDE_SEYDA_NEEN_ACTION schema=1 stage=settle_begin x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) resident_target=76$'
)
$wp1091ReadbackReadyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1091_WIDE_SEYDA_NEEN_READBACK_READY schema=1 marker_written=1 x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) yaw=(?<yaw>-?[0-9]+\.[0-9]+) pitch=(?<pitch>-?[0-9]+\.[0-9]+) target_x=-10400\.0 target_y=-71800\.0$'
)
$wp1091ReadbackCompleteMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1091_WIDE_SEYDA_NEEN_READBACK_COMPLETE schema=1 x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) yaw=(?<yaw>-?[0-9]+\.[0-9]+) pitch=(?<pitch>-?[0-9]+\.[0-9]+) ordinary_controller_route=1$'
)
$wp1091ResidencyUpdateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .* residents=(?<residents>[0-9]+) dormant=[0-9]+ memory_blocked=0 .*$'
)
$wp1091MaxResidents = 0
foreach ($match in $wp1091ResidencyUpdateMatches) {
    $wp1091MaxResidents = [math]::Max(
        $wp1091MaxResidents, [int]$match.Groups['residents'].Value)
}
$wp1091CaptureOrdered = $wp1091SettleBeginMatches.Count -eq 1 `
    -and $wp1091ReadbackReadyMatches.Count -eq 1 `
    -and $wp1091ReadbackCompleteMatches.Count -eq 1 `
    -and $wp1091SettleBeginMatches[0].Index `
        -lt $wp1091ReadbackReadyMatches[0].Index `
    -and $wp1091ReadbackReadyMatches[0].Index `
        -lt $wp1091ReadbackCompleteMatches[0].Index
$wp1091CaptureX = if ($wp1091ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1091ReadbackCompleteMatches[0].Groups['x'].Value
} else { $null }
$wp1091CaptureY = if ($wp1091ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1091ReadbackCompleteMatches[0].Groups['y'].Value
} else { $null }
$wp1091CaptureYaw = if ($wp1091ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1091ReadbackCompleteMatches[0].Groups['yaw'].Value
} else { $null }
$wp1092ConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_CONFIG schema=1 enabled=1 trigger_x=-9260 look_target_x=-10453 look_target_y=-71858 settle_seconds=2\.0 resident_target=92 capture=panorama base_morrowind_only=1 direct_position_write=0 direct_teleport=0 console=0$'
).Count
$wp1092SettleBeginMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_ACTION schema=1 stage=settle_begin x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) resident_target=92$'
)
$wp1092ReadbackReadyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1 marker_written=1 x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) yaw=(?<yaw>-?[0-9]+\.[0-9]+) pitch=(?<pitch>-?[0-9]+\.[0-9]+) target_x=-10453\.0 target_y=-71858\.0$'
)
$wp1092ReadbackCompleteMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_COMPLETE schema=1 x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) yaw=(?<yaw>-?[0-9]+\.[0-9]+) pitch=(?<pitch>-?[0-9]+\.[0-9]+) ordinary_controller_route=1$'
)
$wp1092MaxResidents = $wp1091MaxResidents
$wp1092CaptureOrdered = $wp1092SettleBeginMatches.Count -eq 1 `
    -and $wp1092ReadbackReadyMatches.Count -eq 1 `
    -and $wp1092ReadbackCompleteMatches.Count -eq 1 `
    -and $wp1092SettleBeginMatches[0].Index `
        -lt $wp1092ReadbackReadyMatches[0].Index `
    -and $wp1092ReadbackReadyMatches[0].Index `
        -lt $wp1092ReadbackCompleteMatches[0].Index
$wp1092CaptureX = if ($wp1092ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1092ReadbackCompleteMatches[0].Groups['x'].Value
} else { $null }
$wp1092CaptureY = if ($wp1092ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1092ReadbackCompleteMatches[0].Groups['y'].Value
} else { $null }
$wp1092CaptureYaw = if ($wp1092ReadbackCompleteMatches.Count -eq 1) {
    [double]$wp1092ReadbackCompleteMatches[0].Groups['yaw'].Value
} else { $null }
$wp1093TerrainBaseConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP968_TERRAIN_BASE_OPAQUE_CONFIG schema=1 enabled=1 base_blend=0 base_blendmap=0 blend_layers_unchanged=1$'
).Count
$wp1093TerrainFirstBlendConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE_CONFIG schema=1 enabled=1 selected_layer=1 diffuse_unit=0 blendmap_unit=1 src=src_alpha dst=one depth=equal other_blend_layers_unchanged=1$'
).Count
$wp1093TerrainSecondBlendConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER_CONFIG schema=1 enabled=1 selected_layer=2 deeper_layers_fail_closed=1$'
).Count
$wp1093TerrainThirdBlendConfigCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER_CONFIG schema=1 enabled=1 selected_layer=3 ordinal_four_selected=0$'
).Count
$wp1093TerrainCensusMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP967_ENVIRONMENT_CENSUS schema=1 .* terrain_base_leaves=(?<base_leaves>[0-9]+) terrain_base_rejected=(?<base_rejected>[0-9]+) terrain_base_emitted=(?<base_emitted>[0-9]+) terrain_base_resource_visited=(?<base_visited>[0-9]+) terrain_base_submitted=(?<base_submitted>[0-9]+) terrain_base_last=(?<base_last>[0-9]+) terrain_blend_leaves=(?<blend_leaves>[0-9]+) terrain_blend_rejected=(?<blend_rejected>[0-9]+) terrain_blend_emitted=(?<blend_emitted>[0-9]+) terrain_blend_resource_visited=(?<blend_visited>[0-9]+) terrain_blend_submitted=(?<blend_submitted>[0-9]+) terrain_blend_last=(?<blend_last>[0-9]+)$'
)
$wp1093TerrainBaseLeaves = 0
$wp1093TerrainBaseRejected = 0
$wp1093TerrainBaseSubmitted = 0
$wp1093TerrainBlendLeaves = 0
$wp1093TerrainBlendRejected = 0
$wp1093TerrainBlendSubmitted = 0
if ($wp1093TerrainCensusMatches.Count -eq 1) {
    $terrainCensus = $wp1093TerrainCensusMatches[0]
    $wp1093TerrainBaseLeaves = [int]$terrainCensus.Groups['base_leaves'].Value
    $wp1093TerrainBaseRejected = [int]$terrainCensus.Groups['base_rejected'].Value
    $wp1093TerrainBaseSubmitted = [int]$terrainCensus.Groups['base_submitted'].Value
    $wp1093TerrainBlendLeaves = [int]$terrainCensus.Groups['blend_leaves'].Value
    $wp1093TerrainBlendRejected = [int]$terrainCensus.Groups['blend_rejected'].Value
    $wp1093TerrainBlendSubmitted = [int]$terrainCensus.Groups['blend_submitted'].Value
}
$wp1095OutputMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1095_TERRAIN_BASE_OUTPUT schema=1 ordinal=(?<ordinal>[0-9]+) .*$'
)
$wp1095RangesMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1095_TERRAIN_BASE_RANGES schema=1 ordinal=(?<ordinal>[0-9]+) .*$'
)
$wp1095StateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1095_TERRAIN_BASE_STATE schema=1 ordinal=(?<ordinal>[0-9]+) .*$'
)
$wp1095TextureHeadMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1095_TERRAIN_BASE_TEXTURE_HEAD schema=1 ordinal=(?<ordinal>[0-9]+) bytes=.*$'
)
$wp1095TraceOrdinalsOrdered = $wp1095OutputMatches.Count -gt 0
for ($index = 0; $index -lt $wp1095OutputMatches.Count; ++$index) {
    if ([int]$wp1095OutputMatches[$index].Groups['ordinal'].Value -ne $index + 1) {
        $wp1095TraceOrdinalsOrdered = $false
        break
    }
}
$wp1095TraceFileObserved = Test-Path -LiteralPath `
    $capturedWp1095TerrainTrace -PathType Leaf
$wp1095LightedOutputMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1095_TERRAIN_BASE_OUTPUT schema=1 ordinal=[0-9]+ .* light_count=(?<lights>[1-9][0-9]*) projection_hash=.*$'
)
$wp1095OutputCardinalityPassed = if ($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage) {
    $wp1095OutputMatches.Count -ge $wp1093TerrainBaseSubmitted `
        -and $wp1095OutputMatches.Count -le 32
} else {
    $wp1095OutputMatches.Count -eq $wp1093TerrainBaseSubmitted
}
$wp1095LightedOutputCardinalityPassed = if ($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage) {
    $wp1095LightedOutputMatches.Count -ge $wp1093TerrainBaseSubmitted `
        -and $wp1095LightedOutputMatches.Count -le 32
} else {
    $wp1095LightedOutputMatches.Count -eq $wp1093TerrainBaseSubmitted
}
$wp1096LightBridgeMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1096_UBO_LIGHT_BRIDGE schema=1 binding=0 layout=light_data_3xvec4 buffer_floats=[0-9]+ base_float=[0-9]+ requested_points=(?<points>[0-9]+) retained_points=[0-9]+ total_lights=(?<total>[1-9][0-9]*) .*$'
)
$wp1096TotalLights = if ($wp1096LightBridgeMatches.Count -eq 1) {
    [int]$wp1096LightBridgeMatches[0].Groups['total'].Value
} else { 0 }
$wp1097LookupMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1097_UBO_LIGHT_LOOKUP schema=1 attribute_map=(?<map>[01]) state_stack=(?<stack>[01]) binding=1 index=0 buffer_data=1 float_array=1 offset=[0-9]+ resolved=1$'
)
$wp1097StateStackResolved = $wp1097LookupMatches.Count -eq 1 `
    -and $wp1097LookupMatches[0].Groups['stack'].Value -eq '1'
$wp1098LeafBindingMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1098_LEAF_UBO_BINDING schema=1 stage=generate binding=0 frame=[0-9]+ bytes=(?<bytes>[1-9][0-9]*) enabled=1$'
)
$wp1099SunHandoffMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1099_SUN_HANDOFF schema=1 traversal=[0-9]+ light_count=1 position=(?<position>[^ ]+) ambient=(?<ambient>[^ ]+) diffuse=(?<diffuse>[^ ]+) specular=(?<specular>[^ ]+)$'
)
$wp1100OutputMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1100_TERRAIN_OUTPUT_AB schema=1 mode=(?<mode>ambient_white|emission_white) source_ambient=(?<sourceAmbient>[^ ]+) upload_ambient=(?<uploadAmbient>[^ ]+) source_emission=(?<sourceEmission>[^ ]+) upload_emission=(?<uploadEmission>[^ ]+) light_count=(?<lights>[0-9]+)$'
)
$wp1101ConstantFragmentMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1101_TERRAIN_CONSTANT_FRAGMENT schema=1 program=diagnostic_constant_magenta inputs=0 constants=0 depth_test=1 depth_write=1 depth_compare=(?<compare>[0-9]+) cull_mode=(?<cull>[0-9]+) texture_bound=1 submitted=1$'
)
$wp1102TexturePathMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1102_TERRAIN_TEXTURE_PATH schema=1 mode=(?<mode>fixed_uv_max5|interpolated_uv_raw|production_white_texture) fragment_program=(?<program>diagnostic_terrain_fixed_uv|diagnostic_terrain_interpolated_uv|terrain_base) sampler_index=(?<sampler>[0-9]+) depth_test=1 depth_write=1 depth_compare=(?<compare>[0-9]+) cull_mode=(?<cull>[0-9]+) texture_bound=1 submitted=1$'
)
$wp1102DecodedTextureMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1102_TERRAIN_DECODED_TEXTURE schema=1 ordinal=(?<ordinal>[0-9]+) image=[0-9a-f]+ texture=[0-9a-f]+ source_encoding=(?<encoding>[0-9]+) width=(?<width>[0-9]+) height=(?<height>[0-9]+) pitch=(?<pitch>[0-9]+) pixels=(?<pixels>[0-9]+) a_min=[0-9]+ a_max=[0-9]+ r_min=[0-9]+ r_max=[0-9]+ g_min=[0-9]+ g_max=[0-9]+ b_min=[0-9]+ b_max=[0-9]+ a_avg_milli=[0-9]+ r_avg_milli=[0-9]+ g_avg_milli=[0-9]+ b_avg_milli=[0-9]+ black=(?<black>[0-9]+) nonblack=(?<nonblack>[0-9]+) opaque=(?<opaque>[0-9]+) decoded_hash=[0-9a-f]+$'
)
$wp1102WhiteTextureMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1102_TERRAIN_WHITE_TEXTURE schema=1 argb=ffffffff width=1 height=1 replacement=1 handle=[1-9][0-9]*$'
)
$wp1103BranchFreeLightingMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1103_TERRAIN_BRANCH_FREE_LIGHTING schema=1 vertex_program=terrain_base point_slots=7 dynamic_branch=0 fragment_program=terrain_base release_default=1 submitted=1$'
)
$wp1102DecodedTraceFileObserved = Test-Path -LiteralPath `
    $capturedWp1102TerrainTextureTrace -PathType Leaf
$officeWaypointMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1089_OFFICE_ROUTE_ACTION schema=1 stage=waypoint_reached index=(?<index>[01]) distance=[0-9]+\.[0-9]+ target_x=-?[0-9]+\.[0-9]+ target_y=-?[0-9]+\.[0-9]+ x=-?[0-9]+\.[0-9]+ y=-?[0-9]+\.[0-9]+ z=-?[0-9]+\.[0-9]+$'
)
$officeWaypointsOrdered = $officeWaypointMatches.Count -eq 2 `
    -and $officeWaypointMatches[0].Groups['index'].Value -eq '0' `
    -and $officeWaypointMatches[1].Groups['index'].Value -eq '1' `
    -and $officeWaypointMatches[0].Index -lt $officeWaypointMatches[1].Index
$officeReadbackText = if (
    Test-Path -LiteralPath $capturedOfficeReadback -PathType Leaf
) { Get-Content -LiteralPath $capturedOfficeReadback -Raw } else { '' }
$officeReadbackMarkerPassed = [bool]($officeReadbackText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=1280 height=720 .* world_nonblack=(?<world_nonblack>[0-9]+) ' +
    '.* image_written=1 passed=1 .*$'
))
$officeReadbackCaptureLogged = [bool]($tty -match (
    '(?m)^OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=[01] captured=1$'
))
$officeReadbackImageObserved = Test-Path -LiteralPath $capturedOfficeImage `
    -PathType Leaf
$nativeProximityClassTrigger = $classHoldCount.Count -eq 0 `
    -and $completeMatches.Count -eq 1
$doorResidentCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ id=chargen customs door actor=0 collision_skeleton=0 within_radius=1 .*$'
).Count
$suspensionMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 retired=[0-9]+ collision_skeleton_preserved=(?<preserved>[0-9]+) residents=(?<residents>[0-9]+) dormant=[0-9]+ scene_preloader_skipped=1 .*$'
)
$collisionPreserved = if ($suspensionMatches.Count -eq 1) {
    [int]$suspensionMatches[0].Groups['preserved'].Value
} else { 0 }
$suspendedResidents = if ($suspensionMatches.Count -eq 1) {
    [int]$suspensionMatches[0].Groups['residents'].Value
} else { 0 }
$classDistance = if ($classHoldCount.Count -eq 1) {
    [double]::Parse(
        $classHoldCount[0].Groups['distance'].Value,
        [Globalization.CultureInfo]::InvariantCulture
    )
} else { $null }
$terminalX = if ($completeMatches.Count -eq 1) {
    [double]::Parse(
        $completeMatches[0].Groups['x'].Value,
        [Globalization.CultureInfo]::InvariantCulture
    )
} else { $null }
$terminalY = if ($completeMatches.Count -eq 1) {
    [double]::Parse(
        $completeMatches[0].Groups['y'].Value,
        [Globalization.CultureInfo]::InvariantCulture
    )
} else { $null }
$terminalZ = if ($completeMatches.Count -eq 1) {
    [double]::Parse(
        $completeMatches[0].Groups['z'].Value,
        [Globalization.CultureInfo]::InvariantCulture
    )
} else { $null }

$orderedStages = @(
    'OPENMW_PS3_WP1059_RACE_SELECTION_COMPLETE',
    'stage=post_race_guard_follow_begin',
    'stage=guard_goal_reached',
    'stage=customs_door_aim_begin',
    'stage=customs_door_press',
    'stage=customs_door_release',
    'stage=census_office_reached'
)
if (-not $nativeProximityClassTrigger) {
    $orderedStages += 'stage=class_npc_trigger_hold'
}
$orderedStages += @(
    'OPENMW_PS3_WP1059_CHARGEN schema=1 stage=class_choice_visible',
    'OPENMW_PS3_WP1061_CLASS_CHOICE_COMPLETE'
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

$baseInfrastructurePassed = if ($wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) {
    [bool]$result.engine_entry_observed `
        -and [bool]$result.engine_loop_observed `
        -and [bool]$result.owned_goty_morrowind_loaded `
        -and -not [bool]$result.owned_goty_tribunal_loaded `
        -and -not [bool]$result.owned_goty_bloodmoon_loaded `
        -and [bool]$result.native_world_active_observed `
        -and [bool]$result.native_world_presented `
        -and [bool]$result.native_world_readback_independent_passed `
        -and [bool]$result.wp1060_cache_gate_passed
} else {
    $baseExitCode -eq 0 `
        -and [bool]$result.wp1060_gate_passed `
        -and [bool]$result.wp1059_gate_passed
}
$classTriggerPassed = $classHoldCount.Count -eq 1 `
    -and $null -ne $classDistance -and $classDistance -lt 90.0
if (($wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -and $nativeProximityClassTrigger) {
    $classTriggerPassed = $true
}
$wp1089CapturePassed = -not $wp1089Stage -or ( `
    $officeReadbackReadyCount -eq 1 `
    -and $officeWaypointsOrdered `
    -and $officeReadbackCaptureLogged `
    -and $officeReadbackMarkerPassed `
    -and $officeReadbackImageObserved)
$wp1090CapturePassed = -not $wp1090Stage -or ( `
    $wp1090ConfigCount -eq 1 `
    -and $wp1090ReadbackReadyCount -eq 1 `
    -and $wp1090ReadbackCompleteCount -eq 1 `
    -and $wp1090VisibleActivationMatches.Count -ge 8 `
    -and $wp1090MemoryBlockedCount -eq 0 `
    -and $officeReadbackCaptureLogged `
    -and $officeReadbackMarkerPassed `
    -and $officeReadbackImageObserved)
$wp1091CapturePassed = -not $wp1091Stage -or ( `
    $wp1091ConfigCount -eq 1 `
    -and $wp1091CaptureOrdered `
    -and $wp1091MaxResidents -ge 76 `
    -and $wp1090VisibleActivationMatches.Count -ge 64 `
    -and $wp1090MemoryBlockedCount -eq 0 `
    -and $officeReadbackCaptureLogged `
    -and $officeReadbackMarkerPassed `
    -and $officeReadbackImageObserved)
$wp1092CapturePassed = -not ($wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -or ( `
    $wp1092ConfigCount -eq 1 `
    -and $wp1092CaptureOrdered `
    -and $wp1092MaxResidents -ge 92 `
    -and $wp1090VisibleActivationMatches.Count -ge 80 `
    -and $wp1090MemoryBlockedCount -eq 0 `
    -and $officeReadbackCaptureLogged `
    -and $officeReadbackMarkerPassed `
    -and $officeReadbackImageObserved)
$wp1093TerrainPassed = -not $wp1093Stage -or ( `
    $wp1093TerrainBaseConfigCount -eq 1 `
    -and $wp1093TerrainFirstBlendConfigCount -eq 1 `
    -and $wp1093TerrainSecondBlendConfigCount -eq 1 `
    -and $wp1093TerrainThirdBlendConfigCount -eq 1 `
    -and $wp1093TerrainCensusMatches.Count -eq 1 `
    -and $wp1093TerrainBaseLeaves -ge 16 `
    -and $wp1093TerrainBaseRejected -eq 0 `
    -and $wp1093TerrainBaseSubmitted -eq $wp1093TerrainBaseLeaves `
    -and $wp1093TerrainBlendLeaves -gt 0 `
    -and $wp1093TerrainBlendRejected -eq 0 `
    -and $wp1093TerrainBlendSubmitted -eq $wp1093TerrainBlendLeaves)
$wp1094TerrainPassed = -not $wp1094Stage -or ( `
    $wp1093TerrainBaseConfigCount -eq 1 `
    -and $wp1093TerrainFirstBlendConfigCount -eq 0 `
    -and $wp1093TerrainSecondBlendConfigCount -eq 0 `
    -and $wp1093TerrainThirdBlendConfigCount -eq 0 `
    -and $wp1093TerrainCensusMatches.Count -eq 1 `
    -and $wp1093TerrainBaseLeaves -ge 16 `
    -and $wp1093TerrainBaseRejected -eq 0 `
    -and $wp1093TerrainBaseSubmitted -eq $wp1093TerrainBaseLeaves `
    -and $wp1093TerrainBlendLeaves -gt 0 `
    -and $wp1093TerrainBlendRejected -eq $wp1093TerrainBlendLeaves `
    -and $wp1093TerrainBlendSubmitted -eq 0)
$wp1095TerrainPassed = -not ($wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage) -or ( `
    $wp1093TerrainBaseConfigCount -eq 1 `
    -and $wp1093TerrainFirstBlendConfigCount -eq 0 `
    -and $wp1093TerrainSecondBlendConfigCount -eq 0 `
    -and $wp1093TerrainThirdBlendConfigCount -eq 0 `
    -and $wp1093TerrainCensusMatches.Count -eq 1 `
    -and $wp1093TerrainBaseLeaves -ge 16 `
    -and $wp1093TerrainBaseRejected -eq 0 `
    -and $wp1093TerrainBaseSubmitted -eq $wp1093TerrainBaseLeaves `
    -and $wp1093TerrainBlendLeaves -gt 0 `
    -and $wp1093TerrainBlendRejected -eq $wp1093TerrainBlendLeaves `
    -and $wp1093TerrainBlendSubmitted -eq 0 `
    -and $wp1095OutputCardinalityPassed `
    -and $wp1095RangesMatches.Count -eq $wp1095OutputMatches.Count `
    -and $wp1095StateMatches.Count -eq $wp1095OutputMatches.Count `
    -and $wp1095TextureHeadMatches.Count -eq $wp1095OutputMatches.Count `
    -and $wp1095TraceOrdinalsOrdered `
    -and $wp1095TraceFileObserved)
$wp1096LightingPassed = -not ($wp1096Stage -or $wp1097Stage -or $wp1098Stage) -or ( `
    $wp1096LightBridgeMatches.Count -eq 1 `
    -and $wp1096TotalLights -ge 1 `
    -and $wp1095LightedOutputCardinalityPassed)
$wp1097LookupPassed = -not ($wp1097Stage -or $wp1098Stage) -or $wp1097StateStackResolved
$wp1098BindingPassed = -not $wp1098Stage -or $wp1098LeafBindingMatches.Count -eq 1
$wp1099SunHandoffPassed = -not $wp1099Stage -or ( `
    $wp1099SunHandoffMatches.Count -eq 1 `
    -and $wp1095LightedOutputCardinalityPassed)
$wp1100ExpectedMode = if ($wp1100Stage) {
    ([string]$stage.terrain_output_ab_mode).Replace('-', '_')
} else { '' }
$wp1100OutputPassed = -not $wp1100Stage -or ( `
    $wp1100OutputMatches.Count -eq 1 `
    -and $wp1100OutputMatches[0].Groups['mode'].Value -eq $wp1100ExpectedMode `
    -and [int]$wp1100OutputMatches[0].Groups['lights'].Value -ge 1 `
    -and (($wp1100ExpectedMode -eq 'ambient_white' `
        -and $wp1100OutputMatches[0].Groups['uploadAmbient'].Value `
            -eq '1.000000,1.000000,1.000000,1.000000') `
        -or ($wp1100ExpectedMode -eq 'emission_white' `
        -and $wp1100OutputMatches[0].Groups['uploadEmission'].Value `
            -eq '1.000000,1.000000,1.000000,1.000000')))
$wp1101ConstantFragmentPassed = -not $wp1101Stage `
    -or $wp1101ConstantFragmentMatches.Count -eq 1
$wp1102DecodedTexturesNonblack = $wp1102DecodedTextureMatches.Count -gt 0
foreach ($decoded in $wp1102DecodedTextureMatches) {
    $width = [int64]$decoded.Groups['width'].Value
    $height = [int64]$decoded.Groups['height'].Value
    $pixels = [int64]$decoded.Groups['pixels'].Value
    $nonblack = [int64]$decoded.Groups['nonblack'].Value
    if ([int]$decoded.Groups['encoding'].Value -ne 8 `
        -or $width -le 0 -or $height -le 0 `
        -or $pixels -ne $width * $height -or $nonblack -le 0) {
        $wp1102DecodedTexturesNonblack = $false
        break
    }
}
$wp1102ExpectedMode = if (-not $wp1102Stage) { '' } `
    elseif ($stage.terrain_texture_path_mode -eq 'fixed-uv') { 'fixed_uv_max5' } `
    elseif ($stage.terrain_texture_path_mode -eq 'interpolated-uv') { 'interpolated_uv_raw' } `
    else { 'production_white_texture' }
$wp1102ExpectedProgram = if (-not $wp1102Stage) { '' } `
    elseif ($stage.terrain_texture_path_mode -eq 'fixed-uv') { 'diagnostic_terrain_fixed_uv' } `
    elseif ($stage.terrain_texture_path_mode -eq 'interpolated-uv') { 'diagnostic_terrain_interpolated_uv' } `
    else { 'terrain_base' }
$wp1102ExpectedWhiteTextureCount = if ($wp1102Stage `
    -and $stage.terrain_texture_path_mode -eq 'white-texture') { 1 } else { 0 }
$wp1102TexturePathPassed = -not $wp1102Stage -or ( `
    $wp1102TexturePathMatches.Count -eq 1 `
    -and $wp1102TexturePathMatches[0].Groups['mode'].Value -eq $wp1102ExpectedMode `
    -and $wp1102TexturePathMatches[0].Groups['program'].Value -eq $wp1102ExpectedProgram `
    -and $wp1102DecodedTexturesNonblack `
    -and $wp1102DecodedTraceFileObserved `
    -and $wp1102WhiteTextureMatches.Count -eq $wp1102ExpectedWhiteTextureCount)
$wp1103BranchFreeLightingPassed = -not $wp1103Stage `
    -or $wp1103BranchFreeLightingMatches.Count -eq 1
$wp1104SkyNativeText = if ($wp1104Stage -and (Test-Path -LiteralPath `
    (Join-Path $EvidenceDirectory 'guest-wp1000-sky-native.txt') -PathType Leaf)) {
    Get-Content -LiteralPath `
        (Join-Path $EvidenceDirectory 'guest-wp1000-sky-native.txt') -Raw
} else { '' }
$wp1104SkyLeafText = if ($wp1104Stage -and (Test-Path -LiteralPath `
    (Join-Path $EvidenceDirectory 'guest-wp999-sky-leaf-contract.txt') -PathType Leaf)) {
    Get-Content -LiteralPath `
        (Join-Path $EvidenceDirectory 'guest-wp999-sky-leaf-contract.txt') -Raw
} else { '' }
$wp1104RenderInvocationText = if ($wp1104Stage -and (Test-Path -LiteralPath `
    (Join-Path $EvidenceDirectory 'guest-wp997-render-bin-invocations.txt') -PathType Leaf)) {
    Get-Content -LiteralPath `
        (Join-Path $EvidenceDirectory 'guest-wp997-render-bin-invocations.txt') -Raw
} else { '' }
$wp1104SkyRejectionText = if ($wp1104Stage -and (Test-Path -LiteralPath `
    (Join-Path $EvidenceDirectory 'guest-wp998-sky-rejections.txt') -PathType Leaf)) {
    Get-Content -LiteralPath `
        (Join-Path $EvidenceDirectory 'guest-wp998-sky-rejections.txt') -Raw
} else { '' }
$wp1104SkyNativeMatches = [regex]::Matches(
    $wp1104SkyNativeText,
    '(?m)^OPENMW_PS3_WP1000_SKY_DRAW schema=1 .* sky_pass=(?<pass>[02]) .*$'
)
$wp1104SkyLeafMatches = [regex]::Matches(
    $wp1104SkyLeafText,
    '(?m)^OPENMW_PS3_WP999_SKY_LEAF schema=1 .*$'
)
$wp1104RenderInvocationMatches = [regex]::Matches(
    $wp1104RenderInvocationText,
    '(?m)^OPENMW_PS3_WP997_RENDER_BIN_INVOCATION schema=1 .*$'
)
$wp1104SkyRejectionMatches = [regex]::Matches(
    $wp1104SkyRejectionText,
    '(?m)^OPENMW_PS3_WP998_SKY_REJECTION schema=1 .*$'
)
$wp1104SkyPasses = @($wp1104SkyNativeMatches | ForEach-Object {
    [int]$_.Groups['pass'].Value
} | Sort-Object -Unique)
$wp1104LateSkyTracePassed = -not $wp1104Stage -or ( `
    $wp1104SkyNativeMatches.Count -gt 0 `
    -and $wp1104SkyLeafMatches.Count -gt 0 `
    -and $wp1104RenderInvocationMatches.Count -gt 0)
$wp1105AtmosphereRasterText = if ($wp1105Stage -and (Test-Path -LiteralPath `
    $wp1105AtmosphereRasterCaptured -PathType Leaf)) {
    Get-Content -LiteralPath $wp1105AtmosphereRasterCaptured -Raw
} else { '' }
$wp1105AtmospherePassiveText = if ($wp1105Stage -and (Test-Path -LiteralPath `
    $wp1105AtmospherePassiveCaptured -PathType Leaf)) {
    Get-Content -LiteralPath $wp1105AtmospherePassiveCaptured -Raw
} else { '' }
$wp1105AtmosphereRasterMatches = [regex]::Matches(
    $wp1105AtmosphereRasterText,
    '(?m)^OPENMW_PS3_WP1105_ATMOSPHERE_RASTER_DRAW schema=1 .*$'
)
$wp1105AtmospherePassiveMatches = [regex]::Matches(
    $wp1105AtmospherePassiveText,
    '(?m)^OPENMW_PS3_WP1105_ATMOSPHERE_PASSIVE_RESULT schema=1 .*$'
)
$wp1105AtmosphereCapturePassed = -not $wp1105Stage -or ( `
    $wp1105AtmosphereRasterMatches.Count -eq 1 `
    -and $wp1105AtmospherePassiveMatches.Count -eq 1 `
    -and (Test-Path -LiteralPath $wp1105AtmospherePreCaptured -PathType Leaf) `
    -and (Test-Path -LiteralPath $wp1105AtmospherePostCaptured -PathType Leaf))
$wp1106AtmosphereFrontFaceText = if ($wp1106Stage -and (Test-Path -LiteralPath `
    $wp1106AtmosphereFrontFaceCaptured -PathType Leaf)) {
    Get-Content -LiteralPath $wp1106AtmosphereFrontFaceCaptured -Raw
} else { '' }
$wp1106AtmosphereFrontFaceMatches = [regex]::Matches(
    $wp1106AtmosphereFrontFaceText,
    '(?m)^OPENMW_PS3_WP1106_ATMOSPHERE_FRONT_FACE_AB_RESULT schema=1 .*$'
)
$wp1106AtmosphereFrontFacePassed = -not $wp1106Stage -or ( `
    $wp1106AtmosphereFrontFaceMatches.Count -eq 1 `
    -and (Test-Path -LiteralPath $wp1106AtmosphereControlCaptured -PathType Leaf) `
    -and (Test-Path -LiteralPath $wp1106AtmosphereClockwiseCaptured -PathType Leaf))
$wp1107AtmosphereDepthBlendText = if ($wp1107Stage -and (Test-Path -LiteralPath `
    $wp1107AtmosphereDepthBlendCaptured -PathType Leaf)) {
    Get-Content -LiteralPath $wp1107AtmosphereDepthBlendCaptured -Raw
} else { '' }
$wp1107AtmosphereDepthBlendMatches = [regex]::Matches(
    $wp1107AtmosphereDepthBlendText,
    '(?m)^OPENMW_PS3_WP1107_ATMOSPHERE_DEPTH_BLEND_ATLAS_RESULT schema=1 .*$'
)
$wp1107AtmosphereDepthBlendPassed = -not $wp1107Stage -or ( `
    $wp1107AtmosphereDepthBlendMatches.Count -eq 1 `
    -and (Test-Path -LiteralPath $wp1107AtmosphereControlCaptured -PathType Leaf) `
    -and (Test-Path -LiteralPath $wp1107AtmosphereAtlasCaptured -PathType Leaf))
$wp1108AtmosphereCullShaderText = if ($wp1108Stage -and (Test-Path -LiteralPath `
    $wp1108AtmosphereCullShaderCaptured -PathType Leaf)) {
    Get-Content -LiteralPath $wp1108AtmosphereCullShaderCaptured -Raw
} else { '' }
$wp1108AtmosphereCullShaderMatches = [regex]::Matches(
    $wp1108AtmosphereCullShaderText,
    '(?m)^OPENMW_PS3_WP1108_ATMOSPHERE_CULL_SHADER_ATLAS_RESULT schema=1 .*$'
)
$wp1108AtmosphereCullShaderPassed = -not $wp1108Stage -or ( `
    $wp1108AtmosphereCullShaderMatches.Count -eq 1 `
    -and (Test-Path -LiteralPath $wp1108AtmosphereControlCaptured -PathType Leaf) `
    -and (Test-Path -LiteralPath $wp1108AtmosphereAtlasCaptured -PathType Leaf))
$wp1109AtmosphereCullRepairMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1109_ATMOSPHERE_CULL_REPAIR schema=1 release_default=1 sky_pass=0 source_cull=2 applied_cull=0 cloud_pass_affected=0$'
)
$wp1109AtmosphereCullRepairPassed = -not $wp1109Stage -or ( `
    $wp1109AtmosphereCullRepairMatches.Count -eq 1 `
    -and $officeReadbackImageObserved)
$wp1110AtmosphereOpaqueRepairMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1110_ATMOSPHERE_OPAQUE_REPAIR schema=1 release_default=1 sky_pass=0 source_cull=2 applied_cull=0 source_blend=1 applied_blend=0 cloud_pass_affected=0$'
)
$wp1110AtmosphereOpaqueRepairPassed = -not $wp1110Stage -or ( `
    $wp1110AtmosphereOpaqueRepairMatches.Count -eq 1 `
    -and $officeReadbackImageObserved)
$wp1111AtmospherePacketLoweringMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1111_ATMOSPHERE_PACKET_LOWERING schema=1 release_default=1 sky_pass=0 source_cull=2 applied_cull=0 source_blend=1 applied_blend=0 cloud_pass_affected=0$'
)
$wp1111AtmosphereLateReassertMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT schema=1 release_default=1 sky_pass=0 after_texture_bind=1 fragment_program=sky cull=none alpha_test=disabled blend=disabled depth_test=enabled depth_func=lequal depth_write=disabled cloud_pass_affected=0$'
)
$wp1111AtmosphereLateReassertPassed = -not $wp1111Stage -or ( `
    $wp1111AtmospherePacketLoweringMatches.Count -eq 1 `
    -and $wp1111AtmosphereLateReassertMatches.Count -eq 1 `
    -and $officeReadbackImageObserved)
$wp1112BoundedTerrainRingMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1112_BOUNDED_TERRAIN_RING schema=1 release_default=1 radius=1 active_cells=9 player_cell_initial_min=8 player_cell_initial_max=20 neighbor_initial_refs=0 dynamic_activation_radius=2048 dynamic_activation_budget=8 land_ring=1$'
)
$wp1122ExtendedTerrainRingMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1122_EXTENDED_TERRAIN_RING schema=1 diagnostic=1 radius=2 active_cells=25 player_cell_initial_min=8 player_cell_initial_max=20 neighbor_initial_refs=0 dynamic_activation_radius=2048 dynamic_activation_budget=8 land_only=1 same_ground_cover_policy=1 release_default=0$'
)
$wp1112GridPolicyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=1 player_x=-2 player_y=-9 departing_interior=1 cache_trimmed=1 .*$'
)
$wp1122GridPolicyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=2 player_x=-2 player_y=-9 departing_interior=1 cache_trimmed=1 .*$'
)
$wp1112ResidencyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 cell_x=(?<x>-?[0-9]+) cell_y=(?<y>-?[0-9]+) activation_radius=2048\.0 retirement_radius=2560\.0 residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) dynamic=1 player_x=-8481\.977 player_y=-73626\.828$'
)
$wp1112CenterResidency = @($wp1112ResidencyMatches | Where-Object { `
    $_.Groups['x'].Value -eq '-2' -and $_.Groups['y'].Value -eq '-9' `
    -and $_.Groups['residents'].Value -eq '20' })
$wp1112NeighborResidency = @($wp1112ResidencyMatches | Where-Object { `
    -not ($_.Groups['x'].Value -eq '-2' -and $_.Groups['y'].Value -eq '-9') `
    -and $_.Groups['residents'].Value -eq '0' })
$wp1112BoundedTerrainRingPassed = -not ($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or $(if ($wp1122Stage) {
    $wp1112BoundedTerrainRingMatches.Count -eq 0 `
        -and $wp1122ExtendedTerrainRingMatches.Count -eq 1 `
        -and $wp1112GridPolicyMatches.Count -eq 0 `
        -and $wp1122GridPolicyMatches.Count -eq 1 `
        -and $wp1112ResidencyMatches.Count -eq 25 `
        -and $wp1112CenterResidency.Count -eq 1 `
        -and $wp1112NeighborResidency.Count -eq 24 `
        -and $officeReadbackImageObserved
} else {
    $wp1112BoundedTerrainRingMatches.Count -eq 1 `
        -and $wp1122ExtendedTerrainRingMatches.Count -eq 0 `
        -and $wp1112GridPolicyMatches.Count -eq 1 `
        -and $wp1122GridPolicyMatches.Count -eq 0 `
        -and $wp1112ResidencyMatches.Count -eq 9 `
        -and $wp1112CenterResidency.Count -eq 1 `
        -and $wp1112NeighborResidency.Count -eq 8 `
        -and $officeReadbackImageObserved
})
$wp1113BoundedSimpleWaterMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1113_BOUNDED_SIMPLE_WATER schema=1 release_default=1 prepared=1 shader_water=0 reflection=0 refraction=0 ripples=0 vertices=6400 indices=9600 primitive=triangles normals=per_vertex draw_callback=0$'
)
$wp1113SimpleWaterRouteMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1113_SIMPLE_WATER_ROUTE schema=1 release_default=1 state=OpenMWPS3WaterEnvironment render_bin=OpenMWPS3WorldBin bin=0 override=1 blend=alpha depth_write=0$'
)
$wp1113SimpleWaterProgramMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1113_SIMPLE_WATER_PROGRAM schema=1 status=(?<status>[0-9]+) sha=(?<sha>[0-9a-f]{64}) mapped_program=(?<program>[^ ]+) downstream=(?<downstream>[01])$'
)
$wp1113BoundedSimpleWaterPassed = -not ($wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
    $wp1113BoundedSimpleWaterMatches.Count -eq 1 `
    -and $wp1113SimpleWaterRouteMatches.Count -eq 1 `
    -and $wp1113SimpleWaterProgramMatches.Count -eq 1 `
    -and $officeReadbackImageObserved)
$wp1114StationaryLocalSettlingMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1114_STATIONARY_LOCAL_SETTLING schema=1 release_default=1 resident_target=96 activation_radius=2048 activation_budget=8 movement_gate_bypassed=1 memory_floor=8388608 post_chargen_resume=1$'
)
$wp1114ResidencyUpdateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .* residents=(?<residents>[0-9]+) dormant=[0-9]+ memory_blocked=(?<blocked>[01]) .*$'
)
$wp1114MaxResidents = if ($wp1114ResidencyUpdateMatches.Count -ne 0) {
    ($wp1114ResidencyUpdateMatches | ForEach-Object {
        [int]$_.Groups['residents'].Value
    } | Measure-Object -Maximum).Maximum
} else {
    0
}
$wp1114MemoryBlockedCount = @($wp1114ResidencyUpdateMatches | Where-Object {
    $_.Groups['blocked'].Value -eq '1'
}).Count
$wp1114StationaryLocalSettlingPassed = -not ($wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
    $wp1114StationaryLocalSettlingMatches.Count -eq 1 `
    -and $wp1114MaxResidents -ge 96 `
    -and $officeReadbackImageObserved)
$wp1115WaterCoverageMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1115_WATER_COVERAGE schema=1 diagnostic=1 fragment=constant_magenta source_blend=alpha depth_test=1 depth_write=0 geometry=(?<geometry>[0-9]+) indices=9600$'
)
$wp1115ExpectedWaterCoverageRecords = if ( `
    $wp1115Stage -and $stage.water_coverage_mode -eq 'probe') { 1 } else { 0 }
$wp1115WaterCoveragePassed = -not $wp1115Stage -or ( `
    $wp1115WaterCoverageMatches.Count -eq $wp1115ExpectedWaterCoverageRecords `
    -and $officeReadbackImageObserved)
$wp1116WaterDepthBypassMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1116_WATER_DEPTH_BYPASS schema=1 diagnostic=1 fragment=constant_magenta depth_test_source=1 depth_test_applied=0 depth_write=0 geometry=(?<geometry>[0-9]+) indices=9600$'
)
$wp1116ExpectedWaterDepthBypassRecords = if ( `
    $wp1116Stage -and $stage.water_depth_mode -eq 'depth-bypass') { 1 } else { 0 }
$wp1116WaterDepthBypassPassed = -not $wp1116Stage -or ( `
    $wp1116WaterDepthBypassMatches.Count -eq $wp1116ExpectedWaterDepthBypassRecords `
    -and $officeReadbackImageObserved)
$wp1117WideHorizonMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1117_WIDE_HORIZON_VISIBLE_SCENERY schema=1 diagnostic=1 activation_radius=4096 retirement_radius=4608 resident_target=160 base_radius=2048 extended_visible_only=1 activation_budget=8 memory_floor=8388608 post_chargen_resume=1$'
)
$wp1117ResidencyUpdateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 activation_radius=4096\.0 retirement_radius=4608\.0 activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) residents=(?<residents>[0-9]+) dormant=[0-9]+ memory_blocked=(?<blocked>[01]) .*$'
)
$wp1117MaxResidents = if ($wp1117ResidencyUpdateMatches.Count -ne 0) {
    ($wp1117ResidencyUpdateMatches | ForEach-Object {
        [int]$_.Groups['residents'].Value
    } | Measure-Object -Maximum).Maximum
} else { 0 }
$wp1117MemoryBlockedCount = @($wp1117ResidencyUpdateMatches | Where-Object {
    $_.Groups['blocked'].Value -eq '1'
}).Count
$wp1117Expanded = $wp1117Stage `
    -and $stage.wide_horizon_visible_scenery_mode -eq 'expanded'
$wp1117ExpectedMarkerCount = if ($wp1117Expanded) { 1 } else { 0 }
$wp1117WideHorizonPassed = -not $wp1117Stage -or ( `
    $wp1117WideHorizonMatches.Count -eq $wp1117ExpectedMarkerCount `
    -and (-not $wp1117Expanded -or ( `
        $wp1117ResidencyUpdateMatches.Count -gt 0 `
        -and ($wp1117MaxResidents -gt 128 -or $wp1117MemoryBlockedCount -gt 0))) `
    -and $officeReadbackImageObserved)
$wp1118DistantStructureMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1118_DISTANT_STRUCTURE_TIER schema=1 diagnostic=1 activation_radius=4096 retirement_radius=4608 resident_target=152 base_radius=2048 far_structure_only=1 far_memory_floor=12582912 near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$'
)
$wp1118ResidencyUpdateMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 activation_radius=4096\.0 retirement_radius=4608\.0 activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) residents=(?<residents>[0-9]+) dormant=[0-9]+ memory_blocked=(?<blocked>[01]) .* after_available=(?<available>[0-9]+) .*$'
)
$wp1118ActivationMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate id=(?<id>[^ ]+) distance=(?<distance>[0-9.]+) .*$'
)
$wp1118DistantActivations = @($wp1118ActivationMatches | Where-Object {
    [double]$_.Groups['distance'].Value -gt 2048.0
})
$wp1118ExcludedDistantActivations = @($wp1118DistantActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:flora_|terrain_|furn_|light_|ex_nord_rock_|PrisonMarker$|fargoth$)'
})
$wp1118HouseActivations = @($wp1118DistantActivations | Where-Object {
    $_.Groups['id'].Value -ieq 'ex_nord_house_01'
})
$wp1118MaxResidents = if ($wp1118ResidencyUpdateMatches.Count -ne 0) {
    ($wp1118ResidencyUpdateMatches | ForEach-Object {
        [int]$_.Groups['residents'].Value
    } | Measure-Object -Maximum).Maximum
} else { 0 }
$wp1118MemoryBlockedCount = @($wp1118ResidencyUpdateMatches | Where-Object {
    $_.Groups['blocked'].Value -eq '1'
}).Count
$wp1118AvailableValues = @($wp1118ResidencyUpdateMatches | ForEach-Object {
    [int64]$_.Groups['available'].Value
} | Where-Object { $_ -gt 0 })
$wp1118MinimumAvailable = if ($wp1118AvailableValues.Count -ne 0) {
    ($wp1118AvailableValues | Measure-Object -Minimum).Minimum
} else { 0 }
$wp1118Refined = $wp1118Stage `
    -and $stage.distant_structure_tier_mode -eq 'structure-tier'
$wp1118ExpectedMarkerCount = if ($wp1118Refined) { 1 } else { 0 }
$wp1118DistantStructurePassed = -not $wp1118Stage -or ( `
    $wp1118DistantStructureMatches.Count -eq $wp1118ExpectedMarkerCount `
    -and (-not $wp1118Refined -or ( `
        $wp1118ResidencyUpdateMatches.Count -gt 0 `
        -and $wp1118MaxResidents -gt 128 `
        -and $wp1118DistantActivations.Count -gt 0 `
        -and $wp1118ExcludedDistantActivations.Count -eq 0 `
        -and $wp1118HouseActivations.Count -gt 0)) `
    -and $officeReadbackImageObserved)
$wp1119NaturalLandmarks = $wp1119Stage `
    -and $stage.distant_natural_landmark_mode -eq 'natural-landmarks'
$wp1119ExpectedWideMarkerCount = if ($wp1119NaturalLandmarks) { 1 } else { 0 }
$wp1119ExpectedStructureMarkerCount = if ($wp1119Stage -and -not $wp1119NaturalLandmarks) { 1 } else { 0 }
$wp1119NaturalActivations = @($wp1118DistantActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:flora_bc_tree_|terrain_rock_)'
})
$wp1119TreeActivations = @($wp1119NaturalActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:flora_bc_tree_)'
})
$wp1119TerrainRockActivations = @($wp1119NaturalActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:terrain_rock_)'
})
$wp1119ForbiddenDistantActivations = @($wp1118DistantActivations | Where-Object {
    $id = $_.Groups['id'].Value
    ($id -match '^(?i:flora_)' -and $id -notmatch '^(?i:flora_bc_tree_)') `
        -or ($id -match '^(?i:terrain_)' -and $id -notmatch '^(?i:terrain_rock_)') `
        -or $id -match '^(?i:furn_|light_|misc_|barrel_|ex_nord_rock_|PrisonMarker$|fargoth$|darvame$|imperial$)'
})
$wp1119DistantNaturalLandmarkPassed = -not $wp1119Stage -or ( `
    $wp1117WideHorizonMatches.Count -eq $wp1119ExpectedWideMarkerCount `
    -and $wp1118DistantStructureMatches.Count -eq $wp1119ExpectedStructureMarkerCount `
    -and $wp1118ResidencyUpdateMatches.Count -gt 0 `
    -and $wp1118MaxResidents -gt 128 `
    -and $wp1118DistantActivations.Count -gt 0 `
    -and $wp1118HouseActivations.Count -gt 0 `
    -and $wp1119ForbiddenDistantActivations.Count -eq 0 `
    -and $(if ($wp1119NaturalLandmarks) {
        $wp1119TreeActivations.Count -ge 1 `
            -and $wp1119TerrainRockActivations.Count -ge 10
    } else {
        $wp1119NaturalActivations.Count -eq 0
    }) `
    -and $officeReadbackImageObserved)
$wp1120GroundCoverMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1120_DISTANT_GROUND_COVER_TIER schema=1 diagnostic=1 activation_radius=4096 retirement_radius=4608 resident_target=160 base_radius=2048 far_ground_cover=1 far_memory_floor=8388608 near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$'
)
$wp1120NaturalControlMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL schema=1 diagnostic=1 activation_radius=4096 retirement_radius=4608 resident_target=152 base_radius=2048 far_natural_landmarks_only=1 far_memory_floor=12582912 near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$'
)
$wp1120GroundCover = ($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
    -and $stage.distant_ground_cover_mode -eq 'ground-cover'
$wp1120ExpectedGroundCoverMarkerCount = if ($wp1120GroundCover) { 1 } else { 0 }
$wp1120ExpectedNaturalControlMarkerCount = if (($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -and -not $wp1120GroundCover) { 1 } else { 0 }
$wp1120GroundCoverActivations = @($wp1118DistantActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:ex_nord_rock_|flora_bc_fern_|flora_bc_grass_|flora_bc_knee_)'
})
$wp1120LargeNordicRockActivations = @($wp1120GroundCoverActivations | Where-Object {
    $_.Groups['id'].Value -match '^(?i:ex_nord_rock_)'
})
$wp1120ForbiddenDistantActivations = @($wp1118DistantActivations | Where-Object {
    $id = $_.Groups['id'].Value
    ($id -match '^(?i:flora_)' `
        -and $id -notmatch '^(?i:flora_bc_tree_|flora_bc_fern_|flora_bc_grass_|flora_bc_knee_)') `
        -or ($id -match '^(?i:terrain_)' -and $id -notmatch '^(?i:terrain_rock_)') `
        -or $id -match '^(?i:furn_|light_|misc_|barrel_|bc$|PrisonMarker$|fargoth$|darvame$|imperial$)'
})
$wp1120DistantGroundCoverPassed = -not ($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
    $wp1120GroundCoverMatches.Count -eq $wp1120ExpectedGroundCoverMarkerCount `
    -and $wp1120NaturalControlMatches.Count -eq $wp1120ExpectedNaturalControlMarkerCount `
    -and $wp1118ResidencyUpdateMatches.Count -gt 0 `
    -and $wp1118MaxResidents -gt 128 `
    -and $wp1118DistantActivations.Count -gt 0 `
    -and $wp1118HouseActivations.Count -gt 0 `
    -and $wp1119TreeActivations.Count -ge 1 `
    -and $wp1119TerrainRockActivations.Count -ge 10 `
    -and $wp1120ForbiddenDistantActivations.Count -eq 0 `
    -and $(if ($wp1120GroundCover) {
        $wp1120GroundCoverActivations.Count -ge 10 `
            -and $wp1120LargeNordicRockActivations.Count -ge 1
    } else {
        $wp1120GroundCoverActivations.Count -eq 0
    }) `
    -and $officeReadbackImageObserved)
$wp1121ViewMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW schema=1 mode=(?<mode>town-control|marsh) target_x=(?<target_x>-?[0-9]+\.[0-9]+) target_y=(?<target_y>-?[0-9]+\.[0-9]+) same_route=1 same_residency=1 ordinary_controller_yaw=1 direct_camera_write=0$'
)
$wp1121ReadyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1 marker_written=1 x=(?<x>-?[0-9]+\.[0-9]+) y=(?<y>-?[0-9]+\.[0-9]+) z=(?<z>-?[0-9]+\.[0-9]+) yaw=(?<yaw>-?[0-9]+\.[0-9]+) pitch=(?<pitch>-?[0-9]+\.[0-9]+) target_x=(?<target_x>-?[0-9]+\.[0-9]+) target_y=(?<target_y>-?[0-9]+\.[0-9]+)$'
)
$wp1121ExpectedMarkerMode = if ($stage.wide_exterior_view_mode -eq 'marsh-view') { 'marsh' } else { 'town-control' }
$wp1121ExpectedTargetX = if ($stage.wide_exterior_view_mode -eq 'marsh-view') { -10050.0 } else { -10453.0 }
$wp1121ExpectedTargetY = if ($stage.wide_exterior_view_mode -eq 'marsh-view') { -75850.0 } else { -71858.0 }
$wp1121WideExteriorViewPassed = -not ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) -or ( `
    $wp1121ViewMatches.Count -eq 1 `
    -and $wp1121ReadyMatches.Count -eq 1 `
    -and $wp1121ViewMatches[0].Groups['mode'].Value -eq $wp1121ExpectedMarkerMode `
    -and [double]$wp1121ViewMatches[0].Groups['target_x'].Value -eq $wp1121ExpectedTargetX `
    -and [double]$wp1121ViewMatches[0].Groups['target_y'].Value -eq $wp1121ExpectedTargetY `
    -and [double]$wp1121ReadyMatches[0].Groups['target_x'].Value -eq $wp1121ExpectedTargetX `
    -and [double]$wp1121ReadyMatches[0].Groups['target_y'].Value -eq $wp1121ExpectedTargetY `
    -and $wp1120DistantGroundCoverPassed `
    -and $officeReadbackImageObserved)
$wp1122ExtendedTerrainRingPassed = -not $wp1122Stage -or ( `
    $wp1122ExtendedTerrainRingMatches.Count -eq 1 `
    -and $wp1122GridPolicyMatches.Count -eq 1 `
    -and $wp1112ResidencyMatches.Count -eq 25 `
    -and $wp1112CenterResidency.Count -eq 1 `
    -and $wp1112NeighborResidency.Count -eq 24 `
    -and $wp1121WideExteriorViewPassed `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0 `
    -and $officeReadbackImageObserved)
$wp1123ClearBackgroundMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1123_CLEAR_BACKGROUND_PROBE schema=1 diagnostic=1 clear_rgb=255,0,255 fog_state_preserved=1 atmosphere_state_preserved=1 terrain_radius=1 same_residency=1 release_default=0$'
)
$wp1123ClearBackgroundPassed = -not $wp1123Stage -or ( `
    $wp1123ClearBackgroundMatches.Count -eq 1 `
    -and $wp1112BoundedTerrainRingPassed `
    -and $wp1120DistantGroundCoverPassed `
    -and $wp1121WideExteriorViewPassed `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0 `
    -and $officeReadbackImageObserved)
$wp1125NearPriorityMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1125_NEAR_MIXED_DETAIL_PRIORITY schema=1 release_default=1 near_radius=2048 near_first=1 far_visible_second=1 resident_target=160 activation_budget=8 memory_floor=8388608 terrain_radius=1$'
)
$wp1125ActivationMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate id=(?<id>.*?) distance=(?<distance>[0-9.]+) player_x=(?<player_x>-?[0-9.]+) player_y=(?<player_y>-?[0-9.]+) available_before=(?<available>[0-9]+) visible_scenery=(?<visible>[01]) populated_exterior=[01]$'
)
$wp1125NearActivations = @($wp1125ActivationMatches | Where-Object {
    [double]$_.Groups['distance'].Value -le 2048.0
})
$wp1125FarActivations = @($wp1125ActivationMatches | Where-Object {
    [double]$_.Groups['distance'].Value -gt 2048.0
})
$wp1125NonVisibleNearActivations = @($wp1125NearActivations | Where-Object {
    $_.Groups['visible'].Value -eq '0'
})
$wp1125ExpectedReferenceActivations = @($wp1125NearActivations | Where-Object {
    $_.Groups['id'].Value -ieq 'flora_bc_fern_01'
})
$wp1125FirstFarActivationIndex = -1
$wp1125NearAfterFarCount = 0
$wp1125SeenFarActivation = $false
$wp1125NearAfterFarWithinPositionCount = 0
$wp1125CurrentPositionKey = $null
$wp1125SeenFarAtCurrentPosition = $false
for ($activationIndex = 0; $activationIndex -lt $wp1125ActivationMatches.Count; $activationIndex++) {
    $activation = $wp1125ActivationMatches[$activationIndex]
    $activationDistance = [double]$activation.Groups['distance'].Value
    $activationPositionKey = '{0},{1}' -f `
        $activation.Groups['player_x'].Value, $activation.Groups['player_y'].Value
    if ($activationPositionKey -ne $wp1125CurrentPositionKey) {
        $wp1125CurrentPositionKey = $activationPositionKey
        $wp1125SeenFarAtCurrentPosition = $false
    }
    if ($activationDistance -gt 2048.0) {
        if (-not $wp1125SeenFarActivation) {
            $wp1125FirstFarActivationIndex = $activationIndex
            $wp1125SeenFarActivation = $true
        }
        $wp1125SeenFarAtCurrentPosition = $true
    } elseif ($wp1125SeenFarActivation) {
        $wp1125NearAfterFarCount++
        if ($wp1125SeenFarAtCurrentPosition) {
            $wp1125NearAfterFarWithinPositionCount++
        }
    }
}
$wp1125AvailableBeforeValues = @($wp1125ActivationMatches | ForEach-Object {
    [int64]$_.Groups['available'].Value
})
$wp1125MinimumAvailableBefore = if ($wp1125AvailableBeforeValues.Count -gt 0) {
    ($wp1125AvailableBeforeValues | Measure-Object -Minimum).Minimum
} else { 0 }
$wp1125NearMixedDetailPriorityPassed = -not $wp1125Stage -or ( `
    $wp1125NearPriorityMatches.Count -eq 1 `
    -and $wp1125ActivationMatches.Count -gt 0 `
    -and $wp1125NearActivations.Count -gt 0 `
    -and $wp1125NonVisibleNearActivations.Count -gt 0 `
    -and $wp1125ExpectedReferenceActivations.Count -gt 0 `
    -and $wp1125FarActivations.Count -gt 0 `
    -and $wp1125NearAfterFarWithinPositionCount -eq 0 `
    -and $wp1125MinimumAvailableBefore -ge 8388608 `
    -and $wp1118MaxResidents -ge 160 `
    -and $wp1112BoundedTerrainRingPassed `
    -and $wp1120DistantGroundCoverPassed `
    -and $wp1121WideExteriorViewPassed `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0 `
    -and $officeReadbackImageObserved)
$gatePassed = $stageMatched -and $baseInfrastructurePassed `
    -and [bool]$result.wp1057_dock_collision_continuity `
    -and [bool]$result.wp1059_race_selected `
    -and $configCount -eq 1 -and $guardBeginCount -eq 1 `
    -and $guardGoalCount -eq 1 -and $doorAimCount -eq 1 `
    -and $doorPressCount -eq 1 -and $doorReleaseCount -eq 1 `
    -and $officeCount -eq 1 -and $classTriggerPassed `
    -and $chargenClassCount -eq 1 -and $completeMatches.Count -eq 1 `
    -and $failureCount -eq 0 -and $doorResidentCount -eq 1 `
    -and $suspensionMatches.Count -eq 1 `
    -and $collisionPreserved -eq 17 -and $suspendedResidents -eq 20 `
    -and $ordered -and $wp1089CapturePassed -and $wp1090CapturePassed `
    -and $wp1091CapturePassed -and $wp1092CapturePassed `
    -and $wp1093TerrainPassed -and $wp1094TerrainPassed `
    -and $wp1095TerrainPassed -and $wp1096LightingPassed `
    -and $wp1097LookupPassed -and $wp1098BindingPassed `
    -and $wp1099SunHandoffPassed -and $wp1100OutputPassed `
    -and $wp1101ConstantFragmentPassed -and $wp1102TexturePathPassed `
    -and $wp1103BranchFreeLightingPassed -and $wp1108AtmosphereCullShaderPassed `
    -and $wp1109AtmosphereCullRepairPassed `
    -and $wp1110AtmosphereOpaqueRepairPassed `
    -and $wp1111AtmosphereLateReassertPassed `
    -and $wp1112BoundedTerrainRingPassed `
    -and $wp1113BoundedSimpleWaterPassed `
    -and $wp1114StationaryLocalSettlingPassed `
    -and $wp1115WaterCoveragePassed `
    -and $wp1116WaterDepthBypassPassed `
    -and $wp1117WideHorizonPassed `
    -and $wp1118DistantStructurePassed `
    -and $wp1119DistantNaturalLandmarkPassed `
    -and $wp1120DistantGroundCoverPassed `
    -and $wp1121WideExteriorViewPassed `
    -and $wp1122ExtendedTerrainRingPassed `
    -and $wp1123ClearBackgroundPassed `
    -and $wp1125NearMixedDetailPriorityPassed `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1061'
$fields = [ordered]@{
    wp1061_base_runner_exit_code = $baseExitCode
    wp1061_stage_matched = $stageMatched
    wp1061_config_count = $configCount
    wp1061_guard_follow_begin_count = $guardBeginCount
    wp1061_guard_goal_count = $guardGoalCount
    wp1061_customs_door_resident_count = $doorResidentCount
    wp1061_customs_door_aim_count = $doorAimCount
    wp1061_customs_door_press_count = $doorPressCount
    wp1061_customs_door_release_count = $doorReleaseCount
    wp1061_office_reached_count = $officeCount
    wp1061_class_npc_hold_count = $classHoldCount.Count
    wp1061_class_npc_distance = $classDistance
    wp1061_native_proximity_class_trigger = $nativeProximityClassTrigger
    wp1061_chargen_class_visible_count = $chargenClassCount
    wp1061_complete_count = $completeMatches.Count
    wp1061_failure_count = $failureCount
    wp1061_suspended_residents = $suspendedResidents
    wp1061_collision_skeleton_preserved = $collisionPreserved
    wp1061_terminal_cell = 'Seyda Neen, Census and Excise Office'
    wp1061_terminal_player_x = $terminalX
    wp1061_terminal_player_y = $terminalY
    wp1061_terminal_player_z = $terminalZ
    wp1061_stages_ordered = $ordered
    wp1061_class_choice_reached = $($completeMatches.Count -eq 1)
    wp1061_class_selected = $false
    wp1061_character_creation_completion_claimed = $false
    wp1061_direct_position_write = $false
    wp1061_direct_teleport = $false
    wp1061_direct_gui_callback = $false
    wp1061_console_used = $false
    wp1061_tes3mp_implementation_in_scope = $false
    wp1061_physical_ps3_claimed = $false
    wp1089_base_infrastructure_passed = $baseInfrastructurePassed
    wp1089_office_readback_ready_count = $officeReadbackReadyCount
    wp1089_office_waypoint_count = $officeWaypointMatches.Count
    wp1089_office_waypoints_ordered = $officeWaypointsOrdered
    wp1089_office_readback_capture_logged = $officeReadbackCaptureLogged
    wp1089_office_readback_marker_passed = $officeReadbackMarkerPassed
    wp1089_office_readback_image_observed = $officeReadbackImageObserved
    wp1089_office_visible_in_emulator = $($wp1089Stage -and $wp1089CapturePassed)
    wp1089_physical_ps3_claimed = $false
    wp1090_config_count = $wp1090ConfigCount
    wp1090_readback_ready_count = $wp1090ReadbackReadyCount
    wp1090_readback_complete_count = $wp1090ReadbackCompleteCount
    wp1090_visible_scenery_activation_count = $wp1090VisibleActivationMatches.Count
    wp1090_memory_blocked_count = $wp1090MemoryBlockedCount
    wp1090_readback_capture_logged = $officeReadbackCaptureLogged
    wp1090_readback_marker_passed = $officeReadbackMarkerPassed
    wp1090_readback_image_observed = $officeReadbackImageObserved
    wp1090_populated_exterior_gate_passed = $($wp1090Stage -and $wp1090CapturePassed)
    wp1090_physical_ps3_claimed = $false
    wp1091_config_count = $wp1091ConfigCount
    wp1091_settle_begin_count = $wp1091SettleBeginMatches.Count
    wp1091_readback_ready_count = $wp1091ReadbackReadyMatches.Count
    wp1091_readback_complete_count = $wp1091ReadbackCompleteMatches.Count
    wp1091_capture_ordered = $wp1091CaptureOrdered
    wp1091_max_exterior_residents = $wp1091MaxResidents
    wp1091_visible_scenery_activation_count = $wp1090VisibleActivationMatches.Count
    wp1091_memory_blocked_count = $wp1090MemoryBlockedCount
    wp1091_capture_x = $wp1091CaptureX
    wp1091_capture_y = $wp1091CaptureY
    wp1091_capture_yaw = $wp1091CaptureYaw
    wp1091_readback_capture_logged = $officeReadbackCaptureLogged
    wp1091_readback_marker_passed = $officeReadbackMarkerPassed
    wp1091_readback_image_observed = $officeReadbackImageObserved
    wp1091_wide_seyda_neen_gate_passed = $($wp1091Stage -and $wp1091CapturePassed)
    wp1091_physical_ps3_claimed = $false
    wp1092_config_count = $wp1092ConfigCount
    wp1092_settle_begin_count = $wp1092SettleBeginMatches.Count
    wp1092_readback_ready_count = $wp1092ReadbackReadyMatches.Count
    wp1092_readback_complete_count = $wp1092ReadbackCompleteMatches.Count
    wp1092_capture_ordered = $wp1092CaptureOrdered
    wp1092_max_exterior_residents = $wp1092MaxResidents
    wp1092_visible_scenery_activation_count = $wp1090VisibleActivationMatches.Count
    wp1092_memory_blocked_count = $wp1090MemoryBlockedCount
    wp1092_capture_x = $wp1092CaptureX
    wp1092_capture_y = $wp1092CaptureY
    wp1092_capture_yaw = $wp1092CaptureYaw
    wp1092_readback_capture_logged = $officeReadbackCaptureLogged
    wp1092_readback_marker_passed = $officeReadbackMarkerPassed
    wp1092_readback_image_observed = $officeReadbackImageObserved
    wp1092_seyda_neen_panorama_gate_passed = $($wp1092Stage -and $wp1092CapturePassed)
    wp1092_physical_ps3_claimed = $false
    wp1093_terrain_base_config_count = $wp1093TerrainBaseConfigCount
    wp1093_terrain_first_blend_config_count = $wp1093TerrainFirstBlendConfigCount
    wp1093_terrain_second_blend_config_count = $wp1093TerrainSecondBlendConfigCount
    wp1093_terrain_third_blend_config_count = $wp1093TerrainThirdBlendConfigCount
    wp1093_terrain_census_count = $wp1093TerrainCensusMatches.Count
    wp1093_terrain_base_leaves = $wp1093TerrainBaseLeaves
    wp1093_terrain_base_rejected = $wp1093TerrainBaseRejected
    wp1093_terrain_base_submitted = $wp1093TerrainBaseSubmitted
    wp1093_terrain_blend_leaves = $wp1093TerrainBlendLeaves
    wp1093_terrain_blend_rejected = $wp1093TerrainBlendRejected
    wp1093_terrain_blend_submitted = $wp1093TerrainBlendSubmitted
    wp1093_terrain_gate_passed = $($wp1093Stage -and $wp1093TerrainPassed)
    wp1093_terrain_panorama_gate_passed = $(
        $wp1093Stage -and $wp1092CapturePassed -and $wp1093TerrainPassed)
    wp1093_physical_ps3_claimed = $false
    wp1094_terrain_base_config_count = $wp1093TerrainBaseConfigCount
    wp1094_terrain_base_leaves = $wp1093TerrainBaseLeaves
    wp1094_terrain_base_rejected = $wp1093TerrainBaseRejected
    wp1094_terrain_base_submitted = $wp1093TerrainBaseSubmitted
    wp1094_terrain_blend_leaves = $wp1093TerrainBlendLeaves
    wp1094_terrain_blend_rejected = $wp1093TerrainBlendRejected
    wp1094_terrain_blend_submitted = $wp1093TerrainBlendSubmitted
    wp1094_base_terrain_gate_passed = $($wp1094Stage -and $wp1094TerrainPassed)
    wp1094_base_terrain_panorama_gate_passed = $(
        $wp1094Stage -and $wp1092CapturePassed -and $wp1094TerrainPassed)
    wp1094_physical_ps3_claimed = $false
    wp1095_terrain_base_output_count = $wp1095OutputMatches.Count
    wp1095_terrain_base_ranges_count = $wp1095RangesMatches.Count
    wp1095_terrain_base_state_count = $wp1095StateMatches.Count
    wp1095_terrain_base_texture_head_count = $wp1095TextureHeadMatches.Count
    wp1095_trace_ordinals_ordered = $wp1095TraceOrdinalsOrdered
    wp1095_trace_file_observed = $wp1095TraceFileObserved
    wp1095_terrain_output_gate_passed = $($wp1095Stage -and $wp1095TerrainPassed)
    wp1095_terrain_output_panorama_gate_passed = $(
        $wp1095Stage -and $wp1092CapturePassed -and $wp1095TerrainPassed)
    wp1095_physical_ps3_claimed = $false
    wp1096_ubo_light_bridge_count = $wp1096LightBridgeMatches.Count
    wp1096_ubo_total_lights = $wp1096TotalLights
    wp1096_terrain_lighted_draw_count = $wp1095LightedOutputMatches.Count
    wp1096_ubo_lighting_gate_passed = $($wp1096Stage -and $wp1095TerrainPassed -and $wp1096LightingPassed)
    wp1096_ubo_lighting_panorama_gate_passed = $(
        $wp1096Stage -and $wp1092CapturePassed -and $wp1095TerrainPassed -and $wp1096LightingPassed)
    wp1096_physical_ps3_claimed = $false
    wp1097_ubo_lookup_count = $wp1097LookupMatches.Count
    wp1097_ubo_state_stack_resolved = $wp1097StateStackResolved
    wp1097_ubo_light_bridge_count = $wp1096LightBridgeMatches.Count
    wp1097_ubo_total_lights = $wp1096TotalLights
    wp1097_terrain_lighted_draw_count = $wp1095LightedOutputMatches.Count
    wp1097_ubo_lighting_gate_passed = $(
        $wp1097Stage -and $wp1095TerrainPassed -and $wp1096LightingPassed -and $wp1097LookupPassed)
    wp1097_ubo_lighting_panorama_gate_passed = $(
        $wp1097Stage -and $wp1092CapturePassed -and $wp1095TerrainPassed `
            -and $wp1096LightingPassed -and $wp1097LookupPassed)
    wp1097_physical_ps3_claimed = $false
    wp1098_leaf_ubo_binding_count = $wp1098LeafBindingMatches.Count
    wp1098_ubo_state_stack_resolved = $wp1097StateStackResolved
    wp1098_ubo_light_bridge_count = $wp1096LightBridgeMatches.Count
    wp1098_ubo_total_lights = $wp1096TotalLights
    wp1098_terrain_lighted_draw_count = $wp1095LightedOutputMatches.Count
    wp1098_ubo_lighting_gate_passed = $(
        $wp1098Stage -and $wp1095TerrainPassed -and $wp1096LightingPassed `
            -and $wp1097LookupPassed -and $wp1098BindingPassed)
    wp1098_ubo_lighting_panorama_gate_passed = $(
        $wp1098Stage -and $wp1092CapturePassed -and $wp1095TerrainPassed `
            -and $wp1096LightingPassed -and $wp1097LookupPassed -and $wp1098BindingPassed)
    wp1098_physical_ps3_claimed = $false
    wp1099_sun_handoff_count = $wp1099SunHandoffMatches.Count
    wp1099_sun_position = $(if ($wp1099SunHandoffMatches.Count -eq 1) {
        $wp1099SunHandoffMatches[0].Groups['position'].Value
    } else { '' })
    wp1099_sun_ambient = $(if ($wp1099SunHandoffMatches.Count -eq 1) {
        $wp1099SunHandoffMatches[0].Groups['ambient'].Value
    } else { '' })
    wp1099_sun_diffuse = $(if ($wp1099SunHandoffMatches.Count -eq 1) {
        $wp1099SunHandoffMatches[0].Groups['diffuse'].Value
    } else { '' })
    wp1099_terrain_lighted_draw_count = $wp1095LightedOutputMatches.Count
    wp1099_sun_handoff_gate_passed = $($wp1099Stage -and $wp1095TerrainPassed `
        -and $wp1099SunHandoffPassed)
    wp1099_sun_handoff_panorama_gate_passed = $($wp1099Stage `
        -and $wp1092CapturePassed -and $wp1095TerrainPassed `
        -and $wp1099SunHandoffPassed)
    wp1099_physical_ps3_claimed = $false
    wp1100_terrain_output_ab_count = $wp1100OutputMatches.Count
    wp1100_terrain_output_ab_mode = $(if ($wp1100OutputMatches.Count -eq 1) {
        $wp1100OutputMatches[0].Groups['mode'].Value
    } else { '' })
    wp1100_source_ambient = $(if ($wp1100OutputMatches.Count -eq 1) {
        $wp1100OutputMatches[0].Groups['sourceAmbient'].Value
    } else { '' })
    wp1100_upload_ambient = $(if ($wp1100OutputMatches.Count -eq 1) {
        $wp1100OutputMatches[0].Groups['uploadAmbient'].Value
    } else { '' })
    wp1100_source_emission = $(if ($wp1100OutputMatches.Count -eq 1) {
        $wp1100OutputMatches[0].Groups['sourceEmission'].Value
    } else { '' })
    wp1100_upload_emission = $(if ($wp1100OutputMatches.Count -eq 1) {
        $wp1100OutputMatches[0].Groups['uploadEmission'].Value
    } else { '' })
    wp1100_terrain_output_ab_gate_passed = $($wp1100Stage -and $wp1100OutputPassed)
    wp1100_terrain_output_ab_panorama_gate_passed = $($wp1100Stage `
        -and $wp1092CapturePassed -and $wp1100OutputPassed)
    wp1100_physical_ps3_claimed = $false
    wp1101_terrain_constant_fragment_count = $wp1101ConstantFragmentMatches.Count
    wp1101_terrain_constant_fragment_depth_compare = $(
        if ($wp1101ConstantFragmentMatches.Count -eq 1) {
            [int]$wp1101ConstantFragmentMatches[0].Groups['compare'].Value
        } else { -1 })
    wp1101_terrain_constant_fragment_cull_mode = $(
        if ($wp1101ConstantFragmentMatches.Count -eq 1) {
            [int]$wp1101ConstantFragmentMatches[0].Groups['cull'].Value
        } else { -1 })
    wp1101_terrain_constant_fragment_gate_passed = $($wp1101Stage `
        -and $wp1101ConstantFragmentPassed)
    wp1101_terrain_constant_fragment_panorama_gate_passed = $($wp1101Stage `
        -and $wp1092CapturePassed -and $wp1101ConstantFragmentPassed)
    wp1101_physical_ps3_claimed = $false
    wp1102_terrain_texture_path_count = $wp1102TexturePathMatches.Count
    wp1102_terrain_texture_path_mode = $(
        if ($wp1102TexturePathMatches.Count -eq 1) {
            $wp1102TexturePathMatches[0].Groups['mode'].Value
        } else { '' })
    wp1102_terrain_texture_path_program = $(
        if ($wp1102TexturePathMatches.Count -eq 1) {
            $wp1102TexturePathMatches[0].Groups['program'].Value
        } else { '' })
    wp1102_decoded_texture_count = $wp1102DecodedTextureMatches.Count
    wp1102_decoded_textures_nonblack = $wp1102DecodedTexturesNonblack
    wp1102_decoded_trace_file_observed = $wp1102DecodedTraceFileObserved
    wp1102_white_texture_replacement_count = $wp1102WhiteTextureMatches.Count
    wp1102_terrain_texture_path_gate_passed = $($wp1102Stage `
        -and $wp1102TexturePathPassed)
    wp1102_terrain_texture_path_panorama_gate_passed = $($wp1102Stage `
        -and $wp1092CapturePassed -and $wp1102TexturePathPassed)
    wp1102_physical_ps3_claimed = $false
    wp1103_terrain_branch_free_lighting_count = $wp1103BranchFreeLightingMatches.Count
    wp1103_terrain_branch_free_lighting_gate_passed = $($wp1103Stage `
        -and $wp1103BranchFreeLightingPassed)
    wp1103_terrain_branch_free_lighting_panorama_gate_passed = $($wp1103Stage `
        -and $wp1092CapturePassed -and $wp1103BranchFreeLightingPassed)
    wp1103_physical_ps3_claimed = $false
    wp1104_late_sky_native_draw_count = $wp1104SkyNativeMatches.Count
    wp1104_late_sky_passes = $wp1104SkyPasses
    wp1104_late_sky_leaf_contract_count = $wp1104SkyLeafMatches.Count
    wp1104_render_bin_invocation_count = $wp1104RenderInvocationMatches.Count
    wp1104_sky_rejection_record_count = $wp1104SkyRejectionMatches.Count
    wp1104_late_sky_trace_gate_passed = $($wp1104Stage `
        -and $wp1104LateSkyTracePassed)
    wp1104_late_sky_panorama_gate_passed = $($wp1104Stage `
        -and $wp1092CapturePassed -and $wp1104LateSkyTracePassed)
    wp1104_physical_ps3_claimed = $false
    wp1105_atmosphere_raster_record_count = $wp1105AtmosphereRasterMatches.Count
    wp1105_atmosphere_passive_record_count = $wp1105AtmospherePassiveMatches.Count
    wp1105_atmosphere_pre_image_observed = $(Test-Path -LiteralPath `
        $wp1105AtmospherePreCaptured -PathType Leaf)
    wp1105_atmosphere_post_image_observed = $(Test-Path -LiteralPath `
        $wp1105AtmospherePostCaptured -PathType Leaf)
    wp1105_atmosphere_capture_gate_passed = $($wp1105Stage `
        -and $wp1105AtmosphereCapturePassed)
    wp1105_atmosphere_panorama_gate_passed = $($wp1105Stage `
        -and $wp1092CapturePassed -and $wp1105AtmosphereCapturePassed)
    wp1105_physical_ps3_claimed = $false
    wp1106_atmosphere_front_face_record_count = $wp1106AtmosphereFrontFaceMatches.Count
    wp1106_atmosphere_control_image_observed = $(Test-Path -LiteralPath `
        $wp1106AtmosphereControlCaptured -PathType Leaf)
    wp1106_atmosphere_clockwise_image_observed = $(Test-Path -LiteralPath `
        $wp1106AtmosphereClockwiseCaptured -PathType Leaf)
    wp1106_atmosphere_front_face_gate_passed = $($wp1106Stage `
        -and $wp1106AtmosphereFrontFacePassed)
    wp1106_atmosphere_panorama_gate_passed = $($wp1106Stage `
        -and $wp1092CapturePassed -and $wp1106AtmosphereFrontFacePassed)
    wp1106_physical_ps3_claimed = $false
    wp1107_atmosphere_depth_blend_record_count = $wp1107AtmosphereDepthBlendMatches.Count
    wp1107_atmosphere_control_image_observed = $(Test-Path -LiteralPath `
        $wp1107AtmosphereControlCaptured -PathType Leaf)
    wp1107_atmosphere_atlas_image_observed = $(Test-Path -LiteralPath `
        $wp1107AtmosphereAtlasCaptured -PathType Leaf)
    wp1107_atmosphere_depth_blend_gate_passed = $($wp1107Stage `
        -and $wp1107AtmosphereDepthBlendPassed)
    wp1107_atmosphere_panorama_gate_passed = $($wp1107Stage `
        -and $wp1092CapturePassed -and $wp1107AtmosphereDepthBlendPassed)
    wp1107_physical_ps3_claimed = $false
    wp1108_atmosphere_cull_shader_record_count = $wp1108AtmosphereCullShaderMatches.Count
    wp1108_atmosphere_control_image_observed = $(Test-Path -LiteralPath `
        $wp1108AtmosphereControlCaptured -PathType Leaf)
    wp1108_atmosphere_atlas_image_observed = $(Test-Path -LiteralPath `
        $wp1108AtmosphereAtlasCaptured -PathType Leaf)
    wp1108_atmosphere_cull_shader_gate_passed = $($wp1108Stage `
        -and $wp1108AtmosphereCullShaderPassed)
    wp1108_atmosphere_panorama_gate_passed = $($wp1108Stage `
        -and $wp1092CapturePassed -and $wp1108AtmosphereCullShaderPassed)
    wp1108_physical_ps3_claimed = $false
    wp1109_atmosphere_cull_repair_record_count = $wp1109AtmosphereCullRepairMatches.Count
    wp1109_atmosphere_panorama_image_observed = $($wp1109Stage `
        -and $officeReadbackImageObserved)
    wp1109_atmosphere_cull_repair_gate_passed = $($wp1109Stage `
        -and $wp1109AtmosphereCullRepairPassed)
    wp1109_atmosphere_panorama_gate_passed = $($wp1109Stage `
        -and $wp1092CapturePassed -and $wp1109AtmosphereCullRepairPassed)
    wp1109_physical_ps3_claimed = $false
    wp1110_atmosphere_opaque_repair_record_count = $wp1110AtmosphereOpaqueRepairMatches.Count
    wp1110_atmosphere_panorama_image_observed = $($wp1110Stage `
        -and $officeReadbackImageObserved)
    wp1110_atmosphere_opaque_repair_gate_passed = $($wp1110Stage `
        -and $wp1110AtmosphereOpaqueRepairPassed)
    wp1110_atmosphere_panorama_gate_passed = $($wp1110Stage `
        -and $wp1092CapturePassed -and $wp1110AtmosphereOpaqueRepairPassed)
    wp1110_physical_ps3_claimed = $false
    wp1111_atmosphere_packet_lowering_record_count = $wp1111AtmospherePacketLoweringMatches.Count
    wp1111_atmosphere_late_reassert_record_count = $wp1111AtmosphereLateReassertMatches.Count
    wp1111_atmosphere_panorama_image_observed = $($wp1111Stage `
        -and $officeReadbackImageObserved)
    wp1111_atmosphere_late_reassert_gate_passed = $($wp1111Stage `
        -and $wp1111AtmosphereLateReassertPassed)
    wp1111_atmosphere_panorama_gate_passed = $($wp1111Stage `
        -and $wp1092CapturePassed -and $wp1111AtmosphereLateReassertPassed)
    wp1111_physical_ps3_claimed = $false
    wp1112_bounded_terrain_ring_record_count = $wp1112BoundedTerrainRingMatches.Count
    wp1112_grid_policy_record_count = $wp1112GridPolicyMatches.Count
    wp1112_exterior_residency_registration_count = $wp1112ResidencyMatches.Count
    wp1112_player_cell_residency_registration_count = $wp1112CenterResidency.Count
    wp1112_neighbor_zero_residency_registration_count = $wp1112NeighborResidency.Count
    wp1112_bounded_terrain_ring_gate_passed = $(($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1112BoundedTerrainRingPassed)
    wp1112_panorama_image_observed = $(($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $officeReadbackImageObserved)
    wp1112_panorama_gate_passed = $(($wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1092CapturePassed -and $wp1112BoundedTerrainRingPassed)
    wp1112_physical_ps3_claimed = $false
    wp1113_bounded_simple_water_record_count = $wp1113BoundedSimpleWaterMatches.Count
    wp1113_simple_water_route_record_count = $wp1113SimpleWaterRouteMatches.Count
    wp1113_simple_water_program_record_count = $wp1113SimpleWaterProgramMatches.Count
    wp1113_simple_water_program_status = $(if ($wp1113SimpleWaterProgramMatches.Count -eq 1) { $wp1113SimpleWaterProgramMatches[0].Groups['status'].Value } else { $null })
    wp1113_simple_water_program_sha256 = $(if ($wp1113SimpleWaterProgramMatches.Count -eq 1) { $wp1113SimpleWaterProgramMatches[0].Groups['sha'].Value } else { $null })
    wp1113_simple_water_mapped_program = $(if ($wp1113SimpleWaterProgramMatches.Count -eq 1) { $wp1113SimpleWaterProgramMatches[0].Groups['program'].Value } else { $null })
    wp1113_simple_water_downstream_accepted = $(if ($wp1113SimpleWaterProgramMatches.Count -eq 1) { $wp1113SimpleWaterProgramMatches[0].Groups['downstream'].Value -eq '1' } else { $false })
    wp1113_bounded_simple_water_gate_passed = $(($wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1113BoundedSimpleWaterPassed)
    wp1113_panorama_image_observed = $(($wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $officeReadbackImageObserved)
    wp1113_correct_water_rendering_claimed = $false
    wp1113_physical_ps3_claimed = $false
    wp1114_stationary_local_settling_record_count = $wp1114StationaryLocalSettlingMatches.Count
    wp1114_residency_update_record_count = $wp1114ResidencyUpdateMatches.Count
    wp1114_maximum_exterior_residents = $wp1114MaxResidents
    wp1114_memory_blocked_update_count = $wp1114MemoryBlockedCount
    wp1114_stationary_local_settling_gate_passed = $(($wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1114StationaryLocalSettlingPassed)
    wp1114_panorama_image_observed = $(($wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $officeReadbackImageObserved)
    wp1114_broad_world_complete = $false
    wp1114_physical_ps3_claimed = $false
    wp1115_water_coverage_mode = $(if ($wp1115Stage) { $stage.water_coverage_mode } else { $null })
    wp1115_water_coverage_record_count = $wp1115WaterCoverageMatches.Count
    wp1115_water_coverage_expected_record_count = $wp1115ExpectedWaterCoverageRecords
    wp1115_water_coverage_gate_passed = $($wp1115Stage `
        -and $wp1115WaterCoveragePassed)
    wp1115_panorama_image_observed = $($wp1115Stage `
        -and $officeReadbackImageObserved)
    wp1115_correct_water_coverage_claimed = $false
    wp1115_physical_ps3_claimed = $false
    wp1116_water_depth_mode = $(if ($wp1116Stage) { $stage.water_depth_mode } else { $null })
    wp1116_water_depth_bypass_record_count = $wp1116WaterDepthBypassMatches.Count
    wp1116_water_depth_bypass_expected_record_count = $wp1116ExpectedWaterDepthBypassRecords
    wp1116_water_depth_bypass_gate_passed = $($wp1116Stage `
        -and $wp1116WaterDepthBypassPassed)
    wp1116_panorama_image_observed = $($wp1116Stage `
        -and $officeReadbackImageObserved)
    wp1116_water_depth_failure_classified = $false
    wp1116_physical_ps3_claimed = $false
    wp1117_wide_horizon_visible_scenery_mode = $(if ($wp1117Stage) { $stage.wide_horizon_visible_scenery_mode } else { $null })
    wp1117_wide_horizon_marker_count = $wp1117WideHorizonMatches.Count
    wp1117_wide_horizon_expected_marker_count = $wp1117ExpectedMarkerCount
    wp1117_residency_update_record_count = $wp1117ResidencyUpdateMatches.Count
    wp1117_maximum_exterior_residents = $wp1117MaxResidents
    wp1117_memory_blocked_update_count = $wp1117MemoryBlockedCount
    wp1117_wide_horizon_gate_passed = $($wp1117Stage `
        -and $wp1117WideHorizonPassed)
    wp1117_panorama_image_observed = $($wp1117Stage `
        -and $officeReadbackImageObserved)
    wp1117_wide_horizon_gap_closed = $false
    wp1117_physical_ps3_claimed = $false
    wp1118_distant_structure_tier_mode = $(if ($wp1118Stage) { $stage.distant_structure_tier_mode } else { $null })
    wp1118_distant_structure_marker_count = $wp1118DistantStructureMatches.Count
    wp1118_distant_structure_expected_marker_count = $wp1118ExpectedMarkerCount
    wp1118_residency_update_record_count = $wp1118ResidencyUpdateMatches.Count
    wp1118_maximum_exterior_residents = $wp1118MaxResidents
    wp1118_memory_blocked_update_count = $wp1118MemoryBlockedCount
    wp1118_minimum_available_bytes = $wp1118MinimumAvailable
    wp1118_distant_activation_count = $wp1118DistantActivations.Count
    wp1118_excluded_distant_activation_count = $wp1118ExcludedDistantActivations.Count
    wp1118_distant_house_activation_count = $wp1118HouseActivations.Count
    wp1118_distant_structure_gate_passed = $($wp1118Stage `
        -and $wp1118DistantStructurePassed)
    wp1118_panorama_image_observed = $($wp1118Stage `
        -and $officeReadbackImageObserved)
    wp1118_distant_structure_gap_closed = $false
    wp1118_physical_ps3_claimed = $false
    wp1119_distant_natural_landmark_mode = $(if ($wp1119Stage) { $stage.distant_natural_landmark_mode } else { $null })
    wp1119_wide_horizon_marker_count = $wp1117WideHorizonMatches.Count
    wp1119_wide_horizon_expected_marker_count = $wp1119ExpectedWideMarkerCount
    wp1119_distant_structure_marker_count = $wp1118DistantStructureMatches.Count
    wp1119_distant_structure_expected_marker_count = $wp1119ExpectedStructureMarkerCount
    wp1119_residency_update_record_count = $wp1118ResidencyUpdateMatches.Count
    wp1119_maximum_exterior_residents = $wp1118MaxResidents
    wp1119_memory_blocked_update_count = $wp1118MemoryBlockedCount
    wp1119_minimum_available_bytes = $wp1118MinimumAvailable
    wp1119_distant_activation_count = $wp1118DistantActivations.Count
    wp1119_distant_house_activation_count = $wp1118HouseActivations.Count
    wp1119_natural_landmark_activation_count = $wp1119NaturalActivations.Count
    wp1119_bitter_coast_tree_activation_count = $wp1119TreeActivations.Count
    wp1119_terrain_rock_activation_count = $wp1119TerrainRockActivations.Count
    wp1119_forbidden_distant_activation_count = $wp1119ForbiddenDistantActivations.Count
    wp1119_distant_natural_landmark_gate_passed = $($wp1119Stage `
        -and $wp1119DistantNaturalLandmarkPassed)
    wp1119_panorama_image_observed = $($wp1119Stage `
        -and $officeReadbackImageObserved)
    wp1119_natural_landmark_gap_closed = $false
    wp1119_correct_broad_world_rendering_claimed = $false
    wp1119_physical_ps3_claimed = $false
    wp1120_distant_ground_cover_mode = $(if ($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $stage.distant_ground_cover_mode } else { $null })
    wp1120_ground_cover_marker_count = $wp1120GroundCoverMatches.Count
    wp1120_ground_cover_expected_marker_count = $wp1120ExpectedGroundCoverMarkerCount
    wp1120_natural_control_marker_count = $wp1120NaturalControlMatches.Count
    wp1120_natural_control_expected_marker_count = $wp1120ExpectedNaturalControlMarkerCount
    wp1120_residency_update_record_count = $wp1118ResidencyUpdateMatches.Count
    wp1120_maximum_exterior_residents = $wp1118MaxResidents
    wp1120_memory_blocked_update_count = $wp1118MemoryBlockedCount
    wp1120_minimum_available_bytes = $wp1118MinimumAvailable
    wp1120_distant_activation_count = $wp1118DistantActivations.Count
    wp1120_distant_house_activation_count = $wp1118HouseActivations.Count
    wp1120_natural_landmark_activation_count = $wp1119NaturalActivations.Count
    wp1120_bitter_coast_tree_activation_count = $wp1119TreeActivations.Count
    wp1120_terrain_rock_activation_count = $wp1119TerrainRockActivations.Count
    wp1120_ground_cover_activation_count = $wp1120GroundCoverActivations.Count
    wp1120_large_nordic_rock_activation_count = $wp1120LargeNordicRockActivations.Count
    wp1120_forbidden_distant_activation_count = $wp1120ForbiddenDistantActivations.Count
    wp1120_distant_ground_cover_gate_passed = $(($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1120DistantGroundCoverPassed)
    wp1120_panorama_image_observed = $(($wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $officeReadbackImageObserved)
    wp1120_ground_cover_visual_gap_closed = $false
    wp1120_correct_broad_world_rendering_claimed = $false
    wp1120_physical_ps3_claimed = $false
    wp1121_wide_exterior_view_mode = $(if ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $stage.wide_exterior_view_mode } else { $null })
    wp1121_view_marker_count = $wp1121ViewMatches.Count
    wp1121_ready_marker_count = $wp1121ReadyMatches.Count
    wp1121_expected_marker_mode = $(if ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $wp1121ExpectedMarkerMode } else { $null })
    wp1121_expected_target_x = $(if ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $wp1121ExpectedTargetX } else { $null })
    wp1121_expected_target_y = $(if ($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) { $wp1121ExpectedTargetY } else { $null })
    wp1121_effective_target_x = $(if ($wp1121ViewMatches.Count -eq 1) { [double]$wp1121ViewMatches[0].Groups['target_x'].Value } else { $null })
    wp1121_effective_target_y = $(if ($wp1121ViewMatches.Count -eq 1) { [double]$wp1121ViewMatches[0].Groups['target_y'].Value } else { $null })
    wp1121_readback_yaw = $(if ($wp1121ReadyMatches.Count -eq 1) { [double]$wp1121ReadyMatches[0].Groups['yaw'].Value } else { $null })
    wp1121_ground_cover_activation_count = $wp1120GroundCoverActivations.Count
    wp1121_forbidden_distant_activation_count = $wp1120ForbiddenDistantActivations.Count
    wp1121_wide_exterior_view_gate_passed = $(($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $wp1121WideExteriorViewPassed)
    wp1121_panorama_image_observed = $(($wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage) `
        -and $officeReadbackImageObserved)
    wp1121_open_marsh_land_visible_claimed = $false
    wp1121_open_marsh_foliage_visible_claimed = $false
    wp1121_broad_world_complete = $false
    wp1121_physical_ps3_claimed = $false
    wp1122_extended_terrain_ring_marker_count = $wp1122ExtendedTerrainRingMatches.Count
    wp1122_grid_policy_record_count = $wp1122GridPolicyMatches.Count
    wp1122_exterior_residency_registration_count = $(if ($wp1122Stage) { $wp1112ResidencyMatches.Count } else { 0 })
    wp1122_player_cell_residency_registration_count = $(if ($wp1122Stage) { $wp1112CenterResidency.Count } else { 0 })
    wp1122_neighbor_zero_residency_registration_count = $(if ($wp1122Stage) { $wp1112NeighborResidency.Count } else { 0 })
    wp1122_extended_terrain_ring_gate_passed = $($wp1122Stage `
        -and $wp1122ExtendedTerrainRingPassed)
    wp1122_panorama_image_observed = $($wp1122Stage `
        -and $officeReadbackImageObserved)
    wp1122_rpcs3_no_enomem_observed = $($wp1122Stage `
        -and $wp1122ExtendedTerrainRingPassed)
    wp1122_extended_terrain_ring_safe = $false
    wp1122_pale_horizon_gap_closed = $false
    wp1122_broad_world_complete = $false
    wp1122_physical_ps3_claimed = $false
    wp1123_clear_background_marker_count = $wp1123ClearBackgroundMatches.Count
    wp1123_clear_background_probe_gate_passed = $($wp1123Stage `
        -and $wp1123ClearBackgroundPassed)
    wp1123_panorama_image_observed = $($wp1123Stage `
        -and $officeReadbackImageObserved)
    wp1123_fog_state_preserved = $($wp1123Stage `
        -and $wp1123ClearBackgroundPassed)
    wp1123_atmosphere_state_preserved = $($wp1123Stage `
        -and $wp1123ClearBackgroundPassed)
    wp1123_pale_horizon_clear_buffer_owned = $false
    wp1123_fog_or_atmosphere_geometry_owner = $false
    wp1123_broad_world_complete = $false
    wp1123_physical_ps3_claimed = $false
    wp1125_near_priority_marker_count = $wp1125NearPriorityMatches.Count
    wp1125_activation_record_count = $wp1125ActivationMatches.Count
    wp1125_static_final_camera_near_reference_count = $(if ($wp1125Stage) {
        [int]$stage.expected_final_camera_near_reference_count
    } else { 0 })
    wp1125_near_activation_count = $wp1125NearActivations.Count
    wp1125_nonvisible_near_activation_count = $wp1125NonVisibleNearActivations.Count
    wp1125_expected_reference_id = 'flora_bc_fern_01'
    wp1125_expected_reference_activation_count = $wp1125ExpectedReferenceActivations.Count
    wp1125_far_activation_count = $wp1125FarActivations.Count
    wp1125_first_far_activation_index = $wp1125FirstFarActivationIndex
    wp1125_near_after_far_activation_count = $wp1125NearAfterFarCount
    wp1125_near_after_far_within_position_count = $wp1125NearAfterFarWithinPositionCount
    wp1125_minimum_available_before_activation_bytes = $wp1125MinimumAvailableBefore
    wp1125_maximum_exterior_residents = $wp1118MaxResidents
    wp1125_near_mixed_detail_priority_gate_passed = $($wp1125Stage `
        -and $wp1125NearMixedDetailPriorityPassed)
    wp1125_panorama_image_observed = $($wp1125Stage `
        -and $officeReadbackImageObserved)
    wp1125_production_behavior_changed = $($wp1125Stage `
        -and [bool]$stage.production_behavior_changed)
    wp1125_diagnostic_only = $($wp1125Stage `
        -and [bool]$stage.diagnostic_only)
    wp1125_single_player_start_to_visible_world_gate_complete = $false
    wp1125_tes3mp_start_to_visible_world_gate_complete = $false
    wp1125_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1061_gate_passed = $gatePassed
    wp1061_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP1061_CANONICAL_CLASS_CHOICE stage={0} base={1} ' +
    'guard={2}/{3} door={4}/{5}/{6}/{7} office={8} class={9}/{10} ' +
    'residents={11}/{12} complete={13} ordered={14} failures={15} ' +
    'office_readback={16}/{17} gate={18}') -f
    [int]$stageMatched,
    [int]([bool]$result.wp1060_gate_passed),
    $guardBeginCount,
    $guardGoalCount,
    $doorResidentCount,
    $doorAimCount,
    $doorPressCount,
    $doorReleaseCount,
    $officeCount,
    $classHoldCount.Count,
    $chargenClassCount,
    $suspendedResidents,
    $collisionPreserved,
    $completeMatches.Count,
    [int]$ordered,
    $failureCount,
    [int]$officeReadbackMarkerPassed,
    [int]$officeReadbackImageObserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
