[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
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
        throw "WP-1068 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1068' `
    -and $stage.source_work_package -eq 'WP-1067' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.selective_cold_size `
    -and [bool]$stage.selective_cold_size_stage2 `
    -and -not [bool]$stage.whole_engine_minsizerel `
    -and -not [bool]$stage.minsizerel_engine_image `
    -and [int]$stage.stage1_translation_units -eq 57 `
    -and [int]$stage.stage2_translation_units -eq 310 `
    -and [int]$stage.total_size_optimized_translation_units -eq 367 `
    -and [bool]$stage.hot_renderer_world_input_lua_scheduler_release_o3 `
    -and [bool]$stage.patched_gcc_13_2_os_inline_savres `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.stage1_loaded_image_bytes -eq 60110920 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57404792 `
    -and [int64]$stage.loaded_image_bytes_recovered_from_stage1 -eq 2706128 `
    -and [int64]$stage.required_stage2_recovery_bytes -eq 2621440 `
    -and [int64]$stage.stage2_static_safety_margin_bytes -eq 84688 `
    -and [int64]$stage.wp1063_loaded_image_bytes -eq 57762944 `
    -and [int64]$stage.loaded_image_reduction_vs_wp1063_bytes -eq 358152 `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and -not [bool]$stage.known_exterior_world_streaming_complete `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '3f4a5c23e16474efc5b3bd175b999d026709b7f32e688fa16ddc7369b0676ff5'
if (-not $stageMatched) {
    throw 'WP-1068 stage-two selective cold-size stage identity drifted'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1'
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
        throw "WP-1068 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw

$residencyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 activation_radius=[0-9.]+ retirement_radius=[0-9.]+ activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) memory_blocked=(?<blocked>[01]) before_activation_available=(?<available>[0-9]+) .*$'
)
$maximumActivated = 0
$maximumResidents = 0
$minimumDormant = [int]::MaxValue
$memoryBlockedCount = 0
$maximumExteriorAvailable = [int64]0
foreach ($match in $residencyMatches) {
    $maximumActivated = [Math]::Max(
        $maximumActivated, [int]$match.Groups['activated'].Value
    )
    $maximumResidents = [Math]::Max(
        $maximumResidents, [int]$match.Groups['residents'].Value
    )
    $minimumDormant = [Math]::Min(
        $minimumDormant, [int]$match.Groups['dormant'].Value
    )
    $memoryBlockedCount += [int]$match.Groups['blocked'].Value
    $maximumExteriorAvailable = [Math]::Max(
        $maximumExteriorAvailable,
        [int64]$match.Groups['available'].Value
    )
}
if ($residencyMatches.Count -eq 0) {
    $minimumDormant = 0
}

$routePreserved = [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$runtimeSafe = [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$staticMemoryGate = [int64]$stage.loaded_image_bytes_recovered_from_stage1 `
    -ge [int64]$stage.required_stage2_recovery_bytes `
    -and [int64]$stage.optimized_loaded_image_bytes `
        -lt [int64]$stage.wp1063_loaded_image_bytes
$officeAvailable = [int64]$result.wp1062_before_available
$simulationFps = [double]$result.wp1055_sim_fps_average
$wp1063SimulationFps = [double]43.4968
$wp1064SimulationFps = [double]32.482093333333324
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$performanceRecoveryPercent = $(if ($wp1064SimulationFps -gt 0.0) {
    (($simulationFps / $wp1064SimulationFps) - 1.0) * 100.0
} else {
    0.0
})
$performanceChangeVsWp1063Percent = $(if ($wp1063SimulationFps -gt 0.0) {
    (($simulationFps / $wp1063SimulationFps) - 1.0) * 100.0
} else {
    0.0
})
$exteriorGate = $maximumActivated -gt 0 `
    -and $maximumResidents -gt 20 `
    -and $minimumDormant -lt 296
$officeTransitionGate = [int]$result.wp1061_office_reached_count -eq 1 `
    -and $runtimeSafe
$classChoiceGate = $officeTransitionGate `
    -and [bool]$result.wp1061_class_choice_reached
$optimizationGate = $stageMatched -and $staticMemoryGate `
    -and $routePreserved -and $runtimeSafe -and $performanceGate `
    -and [bool]$result.engine_loop_observed -and $officeTransitionGate
$singlePlayerProductGate = $exteriorGate -and $classChoiceGate

$result.work_package = 'WP-1068'
$fields = [ordered]@{
    wp1068_base_runner_exit_code = $baseExitCode
    wp1068_stage_matched = $stageMatched
    wp1068_single_player_first_image = $true
    wp1068_selective_cold_size_stage2 = $true
    wp1068_whole_engine_minsizerel = $false
    wp1068_hot_renderer_world_input_lua_scheduler_release_o3 = $true
    wp1068_linked_imports = 585
    wp1068_inline_savres_branch_count = 0
    wp1068_stage1_loaded_image_bytes = [int64]60110920
    wp1068_stage2_loaded_image_bytes = [int64]57404792
    wp1068_loaded_image_bytes_recovered = [int64]2706128
    wp1068_static_safety_margin_bytes = [int64]84688
    wp1068_static_memory_gate_passed = $staticMemoryGate
    wp1068_route_preserved = $routePreserved
    wp1068_runtime_safe = $runtimeSafe
    wp1068_office_available = $officeAvailable
    wp1068_residency_update_count = $residencyMatches.Count
    wp1068_maximum_exterior_available = $maximumExteriorAvailable
    wp1068_maximum_activated = $maximumActivated
    wp1068_maximum_residents = $maximumResidents
    wp1068_minimum_dormant = $minimumDormant
    wp1068_memory_blocked_count = $memoryBlockedCount
    wp1068_sim_fps_average = $simulationFps
    wp1068_wp1063_sim_fps_average = $wp1063SimulationFps
    wp1068_wp1064_sim_fps_average = $wp1064SimulationFps
    wp1068_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1068_performance_recovery_vs_wp1064_percent = $performanceRecoveryPercent
    wp1068_performance_change_vs_wp1063_percent = $performanceChangeVsWp1063Percent
    wp1068_performance_gate_passed = $performanceGate
    wp1068_exterior_world_gate_passed = $exteriorGate
    wp1068_office_transition_gate_passed = $officeTransitionGate
    wp1068_class_choice_gate_passed = $classChoiceGate
    wp1068_single_player_product_gate_passed = $singlePlayerProductGate
    wp1068_world_content_suppressed = $false
    wp1068_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1068_gate_passed = $optimizationGate
    wp1068_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $optimizationGate
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1068_STAGE2_COLD_SIZE stage={0} route={1} image={2}->{3} ' +
    'office_available={4} activated={5} residents={6} dormant={7} blocked={8} ' +
    'fps={9:F3} performance={10} office={11} optimization={12} product={13}') -f
    [int]$stageMatched,
    [int]$routePreserved,
    60110920,
    57404792,
    $officeAvailable,
    $maximumActivated,
    $maximumResidents,
    $minimumDormant,
    $memoryBlockedCount,
    $simulationFps,
    [int]$performanceGate,
    [int]$officeTransitionGate,
    [int]$optimizationGate,
    [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
