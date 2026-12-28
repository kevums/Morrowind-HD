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
        throw "WP-1073 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1073' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57406272 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 1480 `
    -and -not [bool]$stage.lazy_native_resource_cache_storage `
    -and $stage.native_resource_cache_container -eq 'embedded std::array' `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.chargen_script_precompile_enabled `
    -and $stage.chargen_script_prefix -eq 'chargen' `
    -and $stage.chargen_script_precompile_cell -eq 'Imperial Prison Ship' `
    -and [bool]$stage.chargen_script_precompile_initial_entry_only `
    -and [bool]$stage.chargen_script_precompile_one_time `
    -and [bool]$stage.chargen_script_compilation_semantics_preserved `
    -and -not [bool]$stage.chargen_script_content_suppressed `
    -and [bool]$stage.chargen_compiled_programs_retained_by_script_manager `
    -and [bool]$stage.chargen_script_precompile_memory_trace_enabled `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '0ba728fa8e2b65d882d5c063c06f3bc24525ab2f8f4c1154d30a56489a6bb3de'
if (-not $stageMatched) {
    throw 'WP-1073 CharGen-script-precompile stage identity drifted'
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
        throw "WP-1073 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw

$precompilePattern = '(?m)^OPENMW_PS3_CHARGEN_PRECOMPILE schema=1 ' +
    'cell=Imperial Prison Ship matched=(?<matched>[0-9]+) ' +
    'succeeded=(?<succeeded>[0-9]+) failed=(?<failed>[0-9]+) ' +
    'before_used=(?<before_used>[0-9]+) after_used=(?<after_used>[0-9]+) ' +
    'retained_used=(?<retained>[0-9]+) before_result=0 ' +
    'before_available=(?<before_available>[0-9]+) after_result=0 ' +
    'after_available=(?<after_available>[0-9]+) ' +
    'available_consumed=(?<consumed>[0-9]+)$'
$precompileMatches = [regex]::Matches($tty, $precompilePattern)
$scriptsMatched = 0
$scriptsSucceeded = 0
$scriptsFailed = 0
$precompileBeforeUsed = 0L
$precompileAfterUsed = 0L
$precompileRetainedUsed = 0L
$precompileBeforeAvailable = 0L
$precompileAfterAvailable = 0L
$precompileAvailableConsumed = 0L
if ($precompileMatches.Count -eq 1) {
    $match = $precompileMatches[0]
    $scriptsMatched = [int]$match.Groups['matched'].Value
    $scriptsSucceeded = [int]$match.Groups['succeeded'].Value
    $scriptsFailed = [int]$match.Groups['failed'].Value
    $precompileBeforeUsed = [int64]$match.Groups['before_used'].Value
    $precompileAfterUsed = [int64]$match.Groups['after_used'].Value
    $precompileRetainedUsed = [int64]$match.Groups['retained'].Value
    $precompileBeforeAvailable = [int64]$match.Groups['before_available'].Value
    $precompileAfterAvailable = [int64]$match.Groups['after_available'].Value
    $precompileAvailableConsumed = [int64]$match.Groups['consumed'].Value
}
$precompileGate = $precompileMatches.Count -eq 1 `
    -and $scriptsMatched -gt 0 `
    -and $scriptsSucceeded -eq $scriptsMatched `
    -and $scriptsFailed -eq 0 `
    -and $precompileAfterUsed -ge $precompileBeforeUsed `
    -and $precompileRetainedUsed -eq ($precompileAfterUsed - $precompileBeforeUsed)
$chargenCompileFailureLines = [regex]::Matches(
    $tty,
    '(?im)^\[[^\r\n]*\].*(?:script compiling failed:.*CharGen|' +
        'CharGen[^\r\n]*compil(?:ation|ing)[^\r\n]*(?:bad_alloc|failed)).*$'
).Count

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
    -and [int]$result.fatal_lines -eq 0 `
    -and $chargenCompileFailureLines -eq 0
$capacityPreserved = [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$officeAvailable = [int64]$result.wp1062_before_available
$wp1068OfficeAvailable = [int64]3710976
$officeAvailableDelta = $officeAvailable - $wp1068OfficeAvailable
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
    -and $precompileGate -and $routePreserved -and $runtimeSafe `
    -and $performanceGate -and [bool]$result.engine_loop_observed `
    -and $officeTransitionGate
$singlePlayerProductGate = $exteriorGate -and $classChoiceGate

$result.work_package = 'WP-1073'
$fields = [ordered]@{
    wp1073_base_runner_exit_code = $baseExitCode
    wp1073_stage_matched = $stageMatched
    wp1073_single_player_first_image = $true
    wp1073_precompile_trace_count = $precompileMatches.Count
    wp1073_scripts_matched = $scriptsMatched
    wp1073_scripts_succeeded = $scriptsSucceeded
    wp1073_scripts_failed = $scriptsFailed
    wp1073_precompile_before_used = $precompileBeforeUsed
    wp1073_precompile_after_used = $precompileAfterUsed
    wp1073_precompile_retained_used = $precompileRetainedUsed
    wp1073_precompile_before_available = $precompileBeforeAvailable
    wp1073_precompile_after_available = $precompileAfterAvailable
    wp1073_precompile_available_consumed = $precompileAvailableConsumed
    wp1073_precompile_gate_passed = $precompileGate
    wp1073_chargen_compile_failure_lines = $chargenCompileFailureLines
    wp1073_capacity_preserved = $capacityPreserved
    wp1073_route_preserved = $routePreserved
    wp1073_runtime_safe = $runtimeSafe
    wp1073_office_available = $officeAvailable
    wp1073_wp1068_office_available = $wp1068OfficeAvailable
    wp1073_office_available_delta = $officeAvailableDelta
    wp1073_sim_fps_average = $simulationFps
    wp1073_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1073_performance_gate_passed = $performanceGate
    wp1073_office_transition_gate_passed = $officeTransitionGate
    wp1073_class_choice_gate_passed = $classChoiceGate
    wp1073_exterior_world_gate_passed = $exteriorGate
    wp1073_single_player_product_gate_passed = $singlePlayerProductGate
    wp1073_world_content_suppressed = $false
    wp1073_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1073_gate_passed = $optimizationGate
    wp1073_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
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

Write-Output (('WP1073_CHARGEN_PRECOMPILE stage={0} route={1} capacity={2} ' +
    'matched={3} succeeded={4} failed={5} retained_used={6} consumed={7} ' +
    'office_available={8} delta={9} bad_alloc={10} enomem={11} fatal={12} ' +
    'fps={13:F3} performance={14} office={15} optimization={16} product={17}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $scriptsMatched, $scriptsSucceeded, $scriptsFailed, $precompileRetainedUsed,
    $precompileAvailableConsumed, $officeAvailable, $officeAvailableDelta,
    [int]$result.wp1055_std_bad_alloc_count, [int]$result.cell_enomem_lines,
    [int]$result.fatal_lines, $simulationFps, [int]$performanceGate,
    [int]$officeTransitionGate, [int]$optimizationGate,
    [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
