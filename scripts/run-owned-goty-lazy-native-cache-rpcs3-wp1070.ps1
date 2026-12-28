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
        throw "WP-1070 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1070' `
    -and $stage.source_work_package -eq 'WP-1068' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.selective_cold_size_stage2 `
    -and -not [bool]$stage.selective_cold_size_stage3 `
    -and -not [bool]$stage.whole_engine_minsizerel `
    -and [int]$stage.total_size_optimized_translation_units -eq 367 `
    -and [bool]$stage.hot_renderer_world_input_lua_scheduler_release_o3 `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.wp1068_loaded_image_bytes -eq 57404792 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57414328 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 9536 `
    -and [bool]$stage.lazy_native_resource_cache_storage `
    -and $stage.native_resource_cache_container -eq 'std::deque' `
    -and [int]$stage.native_resource_sink_host_size_bytes -eq 89976 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.cache_storage_allocation_failure_contained `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '80d969aca42cab4c63e40c8c192d7a016dab4979910702286f83682c8765d66a'
if (-not $stageMatched) {
    throw 'WP-1070 lazy native-cache stage identity drifted'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1'
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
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
        throw "WP-1070 evidence is incomplete: $required"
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
foreach ($match in $residencyMatches) {
    $maximumActivated = [Math]::Max($maximumActivated, [int]$match.Groups['activated'].Value)
    $maximumResidents = [Math]::Max($maximumResidents, [int]$match.Groups['residents'].Value)
    $minimumDormant = [Math]::Min($minimumDormant, [int]$match.Groups['dormant'].Value)
    $memoryBlockedCount += [int]$match.Groups['blocked'].Value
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
$capacityPreserved = [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$officeAvailable = [int64]$result.wp1062_before_available
$wp1068OfficeAvailable = [int64]3710976
$officeAvailableDelta = $officeAvailable - $wp1068OfficeAvailable
$heapRecoveryGate = $officeAvailableDelta -ge 262144
$simulationFps = [double]$result.wp1055_sim_fps_average
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$officeTransitionGate = [int]$result.wp1061_office_reached_count -eq 1 `
    -and $runtimeSafe
$classChoiceGate = $officeTransitionGate `
    -and [bool]$result.wp1061_class_choice_reached
$exteriorGate = $maximumActivated -gt 0 `
    -and $maximumResidents -gt 20 `
    -and $minimumDormant -lt 296
$optimizationGate = $stageMatched -and $capacityPreserved `
    -and $heapRecoveryGate -and $routePreserved -and $runtimeSafe `
    -and $performanceGate -and [bool]$result.engine_loop_observed `
    -and $officeTransitionGate
$singlePlayerProductGate = $exteriorGate -and $classChoiceGate

$result.work_package = 'WP-1070'
$fields = [ordered]@{
    wp1070_base_runner_exit_code = $baseExitCode
    wp1070_stage_matched = $stageMatched
    wp1070_single_player_first_image = $true
    wp1070_lazy_native_resource_cache_storage = $true
    wp1070_cache_container = 'std::deque'
    wp1070_native_resource_sink_host_size_bytes = 89976
    wp1070_geometry_capacity = 4096
    wp1070_texture_capacity = 2048
    wp1070_capacity_preserved = $capacityPreserved
    wp1070_route_preserved = $routePreserved
    wp1070_runtime_safe = $runtimeSafe
    wp1070_office_available = $officeAvailable
    wp1070_wp1068_office_available = $wp1068OfficeAvailable
    wp1070_office_available_delta = $officeAvailableDelta
    wp1070_heap_recovery_gate_passed = $heapRecoveryGate
    wp1070_residency_update_count = $residencyMatches.Count
    wp1070_maximum_activated = $maximumActivated
    wp1070_maximum_residents = $maximumResidents
    wp1070_minimum_dormant = $minimumDormant
    wp1070_memory_blocked_count = $memoryBlockedCount
    wp1070_sim_fps_average = $simulationFps
    wp1070_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1070_performance_gate_passed = $performanceGate
    wp1070_exterior_world_gate_passed = $exteriorGate
    wp1070_office_transition_gate_passed = $officeTransitionGate
    wp1070_class_choice_gate_passed = $classChoiceGate
    wp1070_single_player_product_gate_passed = $singlePlayerProductGate
    wp1070_world_content_suppressed = $false
    wp1070_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1070_gate_passed = $optimizationGate
    wp1070_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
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

Write-Output (('WP1070_LAZY_NATIVE_CACHE stage={0} route={1} capacity={2} ' +
    'office_available={3} delta={4} bad_alloc={5} enomem={6} fatal={7} ' +
    'fps={8:F3} performance={9} office={10} optimization={11} product={12}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $officeAvailable, $officeAvailableDelta,
    [int]$result.wp1055_std_bad_alloc_count, [int]$result.cell_enomem_lines,
    [int]$result.fatal_lines, $simulationFps, [int]$performanceGate,
    [int]$officeTransitionGate, [int]$optimizationGate,
    [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
