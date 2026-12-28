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
        throw "WP-1072 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1072' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57406872 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 2080 `
    -and -not [bool]$stage.lazy_native_resource_cache_storage `
    -and $stage.native_resource_cache_container -eq 'embedded std::array' `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.interior_preloader_retirement_enabled `
    -and [bool]$stage.interior_preloader_work_items_waited `
    -and [bool]$stage.interior_preloader_cell_entries_cleared `
    -and [bool]$stage.interior_preloader_terrain_views_released `
    -and [bool]$stage.interior_preloader_position_storage_released `
    -and [bool]$stage.interior_preloader_memory_trace_enabled `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'f893a8e7e7f874fcfc3b964da5fa2954624dce2284594e3afe2ea62bf9132a75'
if (-not $stageMatched) {
    throw 'WP-1072 interior-preloader-retirement stage identity drifted'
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
        throw "WP-1072 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw

$preloaderPattern = '(?m)^OPENMW_PS3_INTERIOR_PRELOADER_RETIRE schema=1 ' +
    'destination=Seyda Neen, Census and Excise Office ' +
    'cell_preloads=(?<cells>[0-9]+) terrain_views=(?<views>[0-9]+) ' +
    'terrain_positions=(?<positions>[0-9]+) ' +
    'loaded_terrain_positions=(?<loaded>[0-9]+) ' +
    'terrain_work_item=(?<terrain_item>[01]) cache_work_item=(?<cache_item>[01]) ' +
    'before_used=(?<before_used>[0-9]+) after_used=(?<after_used>[0-9]+) ' +
    'reclaimed_used=(?<reclaimed>[0-9]+) before_result=0 ' +
    'before_available=(?<before_available>[0-9]+) after_result=0 ' +
    'after_available=(?<after_available>[0-9]+) released=(?<released>[0-9]+)$'
$preloaderMatches = [regex]::Matches($tty, $preloaderPattern)
$cellPreloads = 0
$terrainViews = 0
$terrainPositions = 0
$loadedTerrainPositions = 0
$terrainWorkItem = 0
$cacheWorkItem = 0
$preloaderBeforeUsed = 0L
$preloaderAfterUsed = 0L
$preloaderReclaimedUsed = 0L
$preloaderBeforeAvailable = 0L
$preloaderAfterAvailable = 0L
$preloaderReleased = 0L
if ($preloaderMatches.Count -eq 1) {
    $match = $preloaderMatches[0]
    $cellPreloads = [int]$match.Groups['cells'].Value
    $terrainViews = [int]$match.Groups['views'].Value
    $terrainPositions = [int]$match.Groups['positions'].Value
    $loadedTerrainPositions = [int]$match.Groups['loaded'].Value
    $terrainWorkItem = [int]$match.Groups['terrain_item'].Value
    $cacheWorkItem = [int]$match.Groups['cache_item'].Value
    $preloaderBeforeUsed = [int64]$match.Groups['before_used'].Value
    $preloaderAfterUsed = [int64]$match.Groups['after_used'].Value
    $preloaderReclaimedUsed = [int64]$match.Groups['reclaimed'].Value
    $preloaderBeforeAvailable = [int64]$match.Groups['before_available'].Value
    $preloaderAfterAvailable = [int64]$match.Groups['after_available'].Value
    $preloaderReleased = [int64]$match.Groups['released'].Value
}
$preloaderRetirementGate = $preloaderMatches.Count -eq 1 `
    -and $terrainViews -gt 0 `
    -and $preloaderBeforeUsed -ge $preloaderAfterUsed `
    -and $preloaderReclaimedUsed -eq ($preloaderBeforeUsed - $preloaderAfterUsed)

$residencyMatches = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 activation_radius=[0-9.]+ retirement_radius=[0-9.]+ activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) memory_blocked=(?<blocked>[01]) before_activation_available=(?<available>[0-9]+) .*$'
)
$maximumActivated = 0
$maximumResidents = 0
$minimumDormant = [int]::MaxValue
foreach ($match in $residencyMatches) {
    $maximumActivated = [Math]::Max($maximumActivated, [int]$match.Groups['activated'].Value)
    $maximumResidents = [Math]::Max($maximumResidents, [int]$match.Groups['residents'].Value)
    $minimumDormant = [Math]::Min($minimumDormant, [int]$match.Groups['dormant'].Value)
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
    -and $preloaderRetirementGate -and $heapRecoveryGate `
    -and $routePreserved -and $runtimeSafe -and $performanceGate `
    -and [bool]$result.engine_loop_observed -and $officeTransitionGate
$singlePlayerProductGate = $exteriorGate -and $classChoiceGate

$result.work_package = 'WP-1072'
$fields = [ordered]@{
    wp1072_base_runner_exit_code = $baseExitCode
    wp1072_stage_matched = $stageMatched
    wp1072_single_player_first_image = $true
    wp1072_preloader_trace_count = $preloaderMatches.Count
    wp1072_cell_preloads_retired = $cellPreloads
    wp1072_terrain_views_retired = $terrainViews
    wp1072_terrain_positions_retired = $terrainPositions
    wp1072_loaded_terrain_positions_retired = $loadedTerrainPositions
    wp1072_terrain_work_item_retired = $terrainWorkItem
    wp1072_cache_work_item_retired = $cacheWorkItem
    wp1072_preloader_before_used = $preloaderBeforeUsed
    wp1072_preloader_after_used = $preloaderAfterUsed
    wp1072_preloader_reclaimed_used = $preloaderReclaimedUsed
    wp1072_preloader_before_available = $preloaderBeforeAvailable
    wp1072_preloader_after_available = $preloaderAfterAvailable
    wp1072_preloader_released = $preloaderReleased
    wp1072_preloader_retirement_gate_passed = $preloaderRetirementGate
    wp1072_capacity_preserved = $capacityPreserved
    wp1072_route_preserved = $routePreserved
    wp1072_runtime_safe = $runtimeSafe
    wp1072_office_available = $officeAvailable
    wp1072_wp1068_office_available = $wp1068OfficeAvailable
    wp1072_office_available_delta = $officeAvailableDelta
    wp1072_heap_recovery_gate_passed = $heapRecoveryGate
    wp1072_sim_fps_average = $simulationFps
    wp1072_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1072_performance_gate_passed = $performanceGate
    wp1072_office_transition_gate_passed = $officeTransitionGate
    wp1072_class_choice_gate_passed = $classChoiceGate
    wp1072_exterior_world_gate_passed = $exteriorGate
    wp1072_single_player_product_gate_passed = $singlePlayerProductGate
    wp1072_world_content_suppressed = $false
    wp1072_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1072_gate_passed = $optimizationGate
    wp1072_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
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

Write-Output (('WP1072_INTERIOR_PRELOADER_RETIRE stage={0} route={1} capacity={2} ' +
    'views={3} reclaimed_used={4} office_available={5} delta={6} ' +
    'bad_alloc={7} enomem={8} fatal={9} fps={10:F3} performance={11} ' +
    'office={12} optimization={13} product={14}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $terrainViews, $preloaderReclaimedUsed, $officeAvailable,
    $officeAvailableDelta, [int]$result.wp1055_std_bad_alloc_count,
    [int]$result.cell_enomem_lines, [int]$result.fatal_lines,
    $simulationFps, [int]$performanceGate, [int]$officeTransitionGate,
    [int]$optimizationGate, [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
