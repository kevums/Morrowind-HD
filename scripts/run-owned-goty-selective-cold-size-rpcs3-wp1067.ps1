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
        throw "WP-1067 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1067' `
    -and $stage.source_work_package -eq 'WP-1064' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.selective_cold_size `
    -and -not [bool]$stage.whole_engine_minsizerel `
    -and -not [bool]$stage.minsizerel_engine_image `
    -and [bool]$stage.hot_renderer_world_release_o3 `
    -and [bool]$stage.patched_gcc_13_2_os_inline_savres `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.same_source_off_loaded_image_bytes -eq 65876952 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 60110920 `
    -and [int64]$stage.loaded_image_bytes_recovered -eq 5766032 `
    -and [int64]$stage.prior_exterior_activation_shortfall_bytes -eq 4546560 `
    -and [int64]$stage.static_recovery_margin_over_prior_shortfall_bytes -eq 1219472 `
    -and [bool]$stage.save_load_trace_empty_record_null_safe `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and -not [bool]$stage.known_exterior_world_streaming_complete `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'd193ee4d0438c81cfe311f51878d4e4148c78a05c45256cb0a2f22bad88f000d'
if (-not $stageMatched) {
    throw 'WP-1067 selective cold-size stage identity drifted'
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
        throw "WP-1067 evidence is incomplete: $required"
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
$staticMemoryGate = [int64]$stage.loaded_image_bytes_recovered `
    -gt [int64]$stage.prior_exterior_activation_shortfall_bytes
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
$officeGate = [int]$result.wp1061_office_reached_count -eq 1 `
    -and [bool]$result.wp1061_class_choice_reached `
    -and $runtimeSafe
$optimizationGate = $stageMatched -and $staticMemoryGate `
    -and $routePreserved -and $runtimeSafe -and $performanceGate `
    -and [bool]$result.engine_loop_observed
$singlePlayerProductGate = $exteriorGate -and $officeGate

$result.work_package = 'WP-1067'
$fields = [ordered]@{
    wp1067_base_runner_exit_code = $baseExitCode
    wp1067_stage_matched = $stageMatched
    wp1067_single_player_first_image = $true
    wp1067_selective_cold_size = $true
    wp1067_whole_engine_minsizerel = $false
    wp1067_hot_renderer_world_release_o3 = $true
    wp1067_linked_imports = 585
    wp1067_inline_savres_branch_count = 0
    wp1067_same_source_off_loaded_image_bytes = [int64]65876952
    wp1067_selective_on_loaded_image_bytes = [int64]60110920
    wp1067_loaded_image_bytes_recovered = [int64]5766032
    wp1067_prior_exterior_shortfall_bytes = [int64]4546560
    wp1067_static_recovery_margin_bytes = [int64]1219472
    wp1067_static_memory_gate_passed = $staticMemoryGate
    wp1067_route_preserved = $routePreserved
    wp1067_runtime_safe = $runtimeSafe
    wp1067_office_available = $officeAvailable
    wp1067_residency_update_count = $residencyMatches.Count
    wp1067_maximum_exterior_available = $maximumExteriorAvailable
    wp1067_maximum_activated = $maximumActivated
    wp1067_maximum_residents = $maximumResidents
    wp1067_minimum_dormant = $minimumDormant
    wp1067_memory_blocked_count = $memoryBlockedCount
    wp1067_sim_fps_average = $simulationFps
    wp1067_wp1063_sim_fps_average = $wp1063SimulationFps
    wp1067_wp1064_sim_fps_average = $wp1064SimulationFps
    wp1067_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1067_performance_recovery_vs_wp1064_percent = $performanceRecoveryPercent
    wp1067_performance_change_vs_wp1063_percent = $performanceChangeVsWp1063Percent
    wp1067_performance_gate_passed = $performanceGate
    wp1067_exterior_world_gate_passed = $exteriorGate
    wp1067_office_gate_passed = $officeGate
    wp1067_single_player_product_gate_passed = $singlePlayerProductGate
    wp1067_world_content_suppressed = $false
    wp1067_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1067_gate_passed = $optimizationGate
    wp1067_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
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

Write-Output (('WP1067_SELECTIVE_COLD_SIZE stage={0} route={1} image={2}->{3} ' +
    'office_available={4} activated={5} residents={6} dormant={7} blocked={8} ' +
    'fps={9:F3} performance={10} optimization={11} product={12}') -f
    [int]$stageMatched,
    [int]$routePreserved,
    65876952,
    60110920,
    $officeAvailable,
    $maximumActivated,
    $maximumResidents,
    $minimumDormant,
    $memoryBlockedCount,
    $simulationFps,
    [int]$performanceGate,
    [int]$optimizationGate,
    [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
