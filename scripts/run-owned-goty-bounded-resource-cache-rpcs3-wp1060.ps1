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
        throw "WP-1060 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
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
$wp1103Stage = $stage.work_package -eq 'WP-1103' -or $wp1104Stage -or $wp1105Stage -or $wp1106Stage -or $wp1107Stage -or $wp1108Stage -or $wp1109Stage -or $wp1110Stage -or $wp1111Stage -or $wp1112Stage -or $wp1113Stage -or $wp1114Stage -or $wp1115Stage -or $wp1116Stage -or $wp1117Stage -or $wp1118Stage -or $wp1119Stage -or $wp1120Stage -or $wp1121Stage -or $wp1122Stage -or $wp1123Stage -or $wp1125Stage
$wp1099Stage = $stage.work_package -eq 'WP-1099' -or $wp1100Stage -or $wp1101Stage -or $wp1102Stage -or $wp1103Stage
$classChoiceStage = $wp1061Stage -or $wp1062Stage -or $wp1063Stage `
    -or $wp1064Stage -or $wp1067Stage -or $wp1068Stage -or $wp1069Stage `
    -or $wp1070Stage -or $wp1071Stage -or $wp1072Stage -or $wp1073Stage `
    -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage
$stageMatched = ($stage.work_package -eq 'WP-1060' -or $classChoiceStage) `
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
    } elseif ($wp1061Stage) {
        'WP-1060'
    } else {
        'WP-1059'
    }) `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.normal_new_game_sequence `
    -and [bool]$stage.diagnostic_race_traversal_enabled `
    -and [bool]$stage.diagnostic_race_selection_enabled `
    -and [bool]$stage.bounded_resource_cache_lookup_enabled `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and [bool]$stage.geometry_lookup_bounded_to_populated_prefix `
    -and [bool]$stage.texture_lookup_bounded_to_populated_prefix `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and -not [bool]$stage.world_geometry_suppressed_by_optimization `
    -and -not [bool]$stage.world_textures_suppressed_by_optimization `
    -and [bool]$stage.chargen_collision_skeleton_preserved `
    -and [bool]$stage.low_memory_cloud_suppression_enabled `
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
                -eq '31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1')))) `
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
        } elseif ($wp1061Stage) {
            '1060155fca9cfa126d216105b5951278bb0a78967a3ebe483ab06f2d2e50e687'
        } else {
            '00f1e72b904737dfbd0c7d5ffd962794de4fb63e1064fc2e46ba67d18f174c17'
        }) `
    -and (-not $classChoiceStage -or ( `
        [bool]$stage.diagnostic_class_choice_enabled `
        -and [bool]$stage.customs_door_priority_enabled `
        -and [bool]$stage.customs_door_preserved_during_chargen_preview `
        -and $stage.expected_terminal_cell `
            -eq 'Seyda Neen, Census and Excise Office' `
        -and $stage.expected_terminal_gui_mode -eq 'GM_Class' `
        -and -not [bool]$stage.character_class_selection_expected `
        -and -not [bool]$stage.direct_gui_callback))
if (-not $stageMatched) {
    throw 'WP-1060 bounded-resource-cache stage identity or contract drifted'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1'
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
        throw "WP-1060 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$cacheMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_NATIVE_RESOURCE_CACHE schema=1 geometry_capacity=(?<geometry_capacity>[0-9]+) geometry_span=(?<geometry_span>[0-9]+) geometry_lookup_slots=(?<geometry_slots>[0-9]+) geometry_residents=(?<geometry_residents>[0-9]+) texture_capacity=(?<texture_capacity>[0-9]+) texture_span=(?<texture_span>[0-9]+) texture_lookup_slots=(?<texture_slots>[0-9]+) texture_residents=(?<texture_residents>[0-9]+) bounded_prefix=1$'
)
$geometryCapacity = 0
$geometrySpan = 0
$geometrySlots = [uint64]0
$geometryResidents = 0
$textureCapacity = 0
$textureSpan = 0
$textureSlots = [uint64]0
$textureResidents = 0
if ($cacheMatches.Count -eq 1) {
    $match = $cacheMatches[0]
    $geometryCapacity = [int]$match.Groups['geometry_capacity'].Value
    $geometrySpan = [int]$match.Groups['geometry_span'].Value
    $geometrySlots = [uint64]$match.Groups['geometry_slots'].Value
    $geometryResidents = [int]$match.Groups['geometry_residents'].Value
    $textureCapacity = [int]$match.Groups['texture_capacity'].Value
    $textureSpan = [int]$match.Groups['texture_span'].Value
    $textureSlots = [uint64]$match.Groups['texture_slots'].Value
    $textureResidents = [int]$match.Groups['texture_residents'].Value
}

$legacyGeometryMissFloor = [uint64]$geometrySpan * [uint64]$geometryCapacity
$legacyTextureMissFloor = [uint64]$textureSpan * [uint64]$textureCapacity
$geometrySlotsAvoidedFloor = if ($legacyGeometryMissFloor -gt $geometrySlots) {
    $legacyGeometryMissFloor - $geometrySlots
} else {
    [uint64]0
}
$textureSlotsAvoidedFloor = if ($legacyTextureMissFloor -gt $textureSlots) {
    $legacyTextureMissFloor - $textureSlots
} else {
    [uint64]0
}
$cacheGate = $cacheMatches.Count -eq 1 `
    -and $geometryCapacity -eq 4096 `
    -and $textureCapacity -eq 2048 `
    -and $geometrySpan -gt 0 -and $geometrySpan -le $geometryCapacity `
    -and $textureSpan -gt 0 -and $textureSpan -le $textureCapacity `
    -and $geometryResidents -gt 0 -and $textureResidents -gt 0 `
    -and $geometrySlots -lt $legacyGeometryMissFloor `
    -and $textureSlots -lt $legacyTextureMissFloor

$gatePassed = $stageMatched -and $baseExitCode -eq 0 `
    -and [bool]$result.wp1059_gate_passed `
    -and [bool]$result.wp1057_dock_collision_continuity `
    -and [bool]$result.wp1059_race_selected `
    -and [double]$result.wp1059_terminal_player_z -ge 50.0 `
    -and $cacheGate `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1060'
$fields = [ordered]@{
    wp1060_base_runner_exit_code = $baseExitCode
    wp1060_stage_matched = $stageMatched
    wp1060_cache_trace_count = $cacheMatches.Count
    wp1060_geometry_capacity = $geometryCapacity
    wp1060_geometry_span = $geometrySpan
    wp1060_geometry_lookup_slots = $geometrySlots
    wp1060_geometry_residents = $geometryResidents
    wp1060_geometry_legacy_miss_slots_floor = $legacyGeometryMissFloor
    wp1060_geometry_slots_avoided_floor = $geometrySlotsAvoidedFloor
    wp1060_texture_capacity = $textureCapacity
    wp1060_texture_span = $textureSpan
    wp1060_texture_lookup_slots = $textureSlots
    wp1060_texture_residents = $textureResidents
    wp1060_texture_legacy_miss_slots_floor = $legacyTextureMissFloor
    wp1060_texture_slots_avoided_floor = $textureSlotsAvoidedFloor
    wp1060_cache_gate_passed = $cacheGate
    wp1060_geometry_suppressed = $false
    wp1060_textures_suppressed = $false
    wp1060_physical_ps3_performance_claimed = $false
    wp1060_gate_passed = $gatePassed
    wp1060_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
    physical_ps3_evidence = $false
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

Write-Output (('WP1060_BOUNDED_RESOURCE_CACHE stage={0} base={1} ' +
    'geometry={2}/{3}/{4} texture={5}/{6}/{7} avoided={8}/{9} gate={10}') -f
    [int]$stageMatched,
    [int]([bool]$result.wp1059_gate_passed),
    $geometrySpan,
    $geometryCapacity,
    $geometrySlots,
    $textureSpan,
    $textureCapacity,
    $textureSlots,
    $geometrySlotsAvoidedFloor,
    $textureSlotsAvoidedFloor,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
