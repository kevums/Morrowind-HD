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
        throw "WP-1062 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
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
$wp1099Stage = $stage.work_package -eq 'WP-1099'
$singlePlayerImageStage = $wp1063Stage -or $wp1064Stage -or $wp1067Stage `
    -or $wp1068Stage -or $wp1069Stage -or $wp1070Stage -or $wp1071Stage `
    -or $wp1072Stage -or $wp1073Stage -or $wp1074Stage -or $wp1075Stage -or $wp1076Stage -or $wp1077Stage -or $wp1078Stage -or $wp1079Stage -or $wp1080Stage -or $wp1081Stage -or $wp1082Stage -or $wp1083Stage -or $wp1084Stage -or $wp1085Stage -or $wp1086Stage -or $wp1088Stage -or $wp1089Stage -or $wp1090Stage -or $wp1091Stage -or $wp1092Stage -or $wp1093Stage -or $wp1094Stage -or $wp1095Stage -or $wp1096Stage -or $wp1097Stage -or $wp1098Stage -or $wp1099Stage
$stageMatched = ($stage.work_package -eq 'WP-1062' -or $singlePlayerImageStage) `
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
    } else {
        'WP-1061'
    }) `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.diagnostic_class_choice_enabled `
    -and [bool]$stage.interior_transition_reclaim_enabled `
    -and [bool]$stage.interior_transition_native_cache_clear `
    -and [bool]$stage.interior_transition_terrain_view_clear `
    -and [bool]$stage.interior_transition_unref_flush `
    -and [bool]$stage.interior_transition_resource_cache_clear `
    -and [bool]$stage.interior_transition_allocator_trim `
    -and [bool]$stage.interior_transition_music_suspension `
    -and -not [bool]$stage.interior_geometry_suppressed `
    -and -not [bool]$stage.interior_textures_suppressed `
    -and -not [bool]$stage.interior_npcs_suppressed `
    -and -not [bool]$stage.known_exterior_world_streaming_complete `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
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
            -and -not [bool]$stage.terrain_blend_first_layer_enabled)))) `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $(if ($wp1099Stage) {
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
        } else {
            '035048512143e029573d6f6d93512cdac8b905f2492570a31e84a174a298996c'
        }) `
    -and (-not $singlePlayerImageStage -or ( `
        [bool]$stage.single_player_first_image `
        -and -not [bool]$stage.tes3mp_session_layer_compiled `
        -and -not [bool]$stage.tes3mp_symbols_present `
        -and [bool]$stage.legacy_diagnostic_program_caches_lazy `
        -and [int]$stage.legacy_diagnostic_program_cache_eager_instances -eq 0 `
        -and -not [bool]$stage.world_content_suppressed_for_optimization))
if (-not $stageMatched) {
    throw 'WP-1062 interior-transition-reclaim stage identity drifted'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1'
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
        throw "WP-1062 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$officeReclaimMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_INTERIOR_TRANSITION_RECLAIM schema=1 destination=Seyda Neen, Census and Excise Office music_playing=(?<music_playing>[01]) music_suspended=(?<music_suspended>[01]) native_sink=1 geometry_residents=(?<geometry>[0-9]+) texture_residents=(?<textures>[0-9]+) geometry_native_bytes=(?<geometry_bytes>[0-9]+) texture_native_bytes=(?<texture_bytes>[0-9]+) readback_bytes=(?<readback_bytes>[0-9]+) readback_released=(?<readback_released>[01]) view_entries=(?<view_entries>[0-9]+) unrefs_flushed=(?<unrefs>[0-9]+) allocator_trim_result=(?<trim>[01]) before_result=0 before_available=(?<before>[0-9]+) after_result=0 after_available=(?<after>[0-9]+) released=(?<released>[0-9]+)$'
)
$initialReclaimCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_INTERIOR_TRANSITION_RECLAIM schema=1 destination=Imperial Prison Ship .*$'
).Count
$musicResumeCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_INTERIOR_MUSIC_RESUME schema=1 queued=[01] before_result=0 before_available=[0-9]+ after_result=0 after_available=[0-9]+$'
).Count
$beforeAvailable = 0
$afterAvailable = 0
$released = 0
$geometryResidents = 0
$textureResidents = 0
$geometryNativeBytes = [uint64]0
$textureNativeBytes = [uint64]0
$viewEntries = 0
$unrefsFlushed = 0
$allocatorTrimResult = 0
if ($officeReclaimMatches.Count -eq 1) {
    $match = $officeReclaimMatches[0]
    $beforeAvailable = [int64]$match.Groups['before'].Value
    $afterAvailable = [int64]$match.Groups['after'].Value
    $released = [int64]$match.Groups['released'].Value
    $geometryResidents = [int]$match.Groups['geometry'].Value
    $textureResidents = [int]$match.Groups['textures'].Value
    $geometryNativeBytes = [uint64]$match.Groups['geometry_bytes'].Value
    $textureNativeBytes = [uint64]$match.Groups['texture_bytes'].Value
    $viewEntries = [int]$match.Groups['view_entries'].Value
    $unrefsFlushed = [int]$match.Groups['unrefs'].Value
    $allocatorTrimResult = [int]$match.Groups['trim'].Value
}
$reclaimPrecedesDestinationLoad = $false
$reclaimPosition = $tty.IndexOf(
    'OPENMW_PS3_INTERIOR_TRANSITION_RECLAIM schema=1 destination=Seyda Neen, Census and Excise Office',
    [StringComparison]::Ordinal
)
$loadPosition = $tty.IndexOf(
    'Loading cell Seyda Neen, Census and Excise Office',
    [StringComparison]::Ordinal
)
if ($reclaimPosition -ge 0 -and $loadPosition -gt $reclaimPosition) {
    $reclaimPrecedesDestinationLoad = $true
}

$reclaimGate = $officeReclaimMatches.Count -eq 1 `
    -and $initialReclaimCount -eq 1 `
    -and $afterAvailable -gt $beforeAvailable `
    -and $released -eq ($afterAvailable - $beforeAvailable) `
    -and $geometryResidents -gt 0 -and $textureResidents -gt 0 `
    -and ($geometryNativeBytes + $textureNativeBytes) -gt 0 `
    -and $allocatorTrimResult -in @(0, 1) `
    -and $reclaimPrecedesDestinationLoad
$gatePassed = $stageMatched -and $baseExitCode -eq 0 `
    -and [bool]$result.wp1061_gate_passed `
    -and [bool]$result.wp1061_class_choice_reached `
    -and -not [bool]$result.wp1061_class_selected `
    -and $reclaimGate `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1062'
$fields = [ordered]@{
    wp1062_base_runner_exit_code = $baseExitCode
    wp1062_stage_matched = $stageMatched
    wp1062_office_reclaim_count = $officeReclaimMatches.Count
    wp1062_initial_reclaim_count = $initialReclaimCount
    wp1062_music_resume_count = $musicResumeCount
    wp1062_before_available = $beforeAvailable
    wp1062_after_available = $afterAvailable
    wp1062_released_bytes = $released
    wp1062_geometry_residents_cleared = $geometryResidents
    wp1062_texture_residents_cleared = $textureResidents
    wp1062_geometry_native_bytes_cleared = $geometryNativeBytes
    wp1062_texture_native_bytes_cleared = $textureNativeBytes
    wp1062_terrain_view_entries_cleared = $viewEntries
    wp1062_unrefs_flushed = $unrefsFlushed
    wp1062_allocator_trim_result = $allocatorTrimResult
    wp1062_reclaim_precedes_destination_load = $reclaimPrecedesDestinationLoad
    wp1062_reclaim_gate_passed = $reclaimGate
    wp1062_interior_geometry_suppressed = $false
    wp1062_interior_textures_suppressed = $false
    wp1062_interior_npcs_suppressed = $false
    wp1062_exterior_world_streaming_complete = $false
    wp1062_exterior_world_blank_beyond_retained_corridor = $true
    wp1062_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1062_gate_passed = $gatePassed
    wp1062_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP1062_INTERIOR_TRANSITION_RECLAIM stage={0} base={1} ' +
    'traces={2}/{3} memory={4}->{5} released={6} native={7}/{8} ' +
    'view={9} unrefs={10} ordered={11} gate={12}') -f
    [int]$stageMatched,
    [int]([bool]$result.wp1061_gate_passed),
    $initialReclaimCount,
    $officeReclaimMatches.Count,
    $beforeAvailable,
    $afterAvailable,
    $released,
    $geometryResidents,
    $textureResidents,
    $viewEntries,
    $unrefsFlushed,
    [int]$reclaimPrecedesDestinationLoad,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
