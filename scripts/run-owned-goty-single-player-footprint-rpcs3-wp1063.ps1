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
        throw "WP-1063 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1063' `
    -and $stage.source_work_package -eq 'WP-1062' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.legacy_diagnostic_program_caches_lazy `
    -and [int]$stage.legacy_diagnostic_program_cache_eager_instances -eq 0 `
    -and [int64]$stage.baseline_loaded_image_bytes -eq 59072412 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57762944 `
    -and [int64]$stage.loaded_image_bytes_recovered -eq 1309468 `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and -not [bool]$stage.known_exterior_world_streaming_complete `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'f258491ec95664e05af4cbc2e75dc3d5f21cc336fe185401d1cfa1e2f7cefd98'
if (-not $stageMatched) {
    throw 'WP-1063 single-player-footprint stage identity drifted'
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
        throw "WP-1063 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json

$baselineOfficeAvailable = [int64]2203648
$officeAvailable = [int64]$result.wp1062_before_available
$officeAvailableGain = $officeAvailable - $baselineOfficeAvailable
$minimumExpectedRuntimeGain = [int64]524288
$routePreserved = [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$runtimeMemoryObserved = [int]$result.wp1062_office_reclaim_count -eq 1 `
    -and [bool]$result.wp1062_reclaim_precedes_destination_load `
    -and $officeAvailable -gt 0
$footprintGate = $stageMatched -and $routePreserved `
    -and $runtimeMemoryObserved `
    -and $officeAvailableGain -ge $minimumExpectedRuntimeGain
$officeGate = [bool]$result.wp1061_office_reached_count `
    -and [bool]$result.wp1061_class_choice_reached `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$singlePlayerWorldComplete = $false

$result.work_package = 'WP-1063'
$fields = [ordered]@{
    wp1063_base_runner_exit_code = $baseExitCode
    wp1063_stage_matched = $stageMatched
    wp1063_single_player_first_image = $true
    wp1063_tes3mp_session_layer_compiled = $false
    wp1063_tes3mp_symbols_present = $false
    wp1063_linked_imports = 585
    wp1063_baseline_loaded_image_bytes = [int64]59072412
    wp1063_optimized_loaded_image_bytes = [int64]57762944
    wp1063_loaded_image_bytes_recovered = [int64]1309468
    wp1063_legacy_diagnostic_program_caches_lazy = $true
    wp1063_legacy_diagnostic_program_cache_eager_instances = 0
    wp1063_baseline_office_available = $baselineOfficeAvailable
    wp1063_office_available = $officeAvailable
    wp1063_office_available_gain = $officeAvailableGain
    wp1063_minimum_expected_runtime_gain = $minimumExpectedRuntimeGain
    wp1063_route_preserved = $routePreserved
    wp1063_runtime_memory_observed = $runtimeMemoryObserved
    wp1063_footprint_gate_passed = $footprintGate
    wp1063_office_gate_passed = $officeGate
    wp1063_world_content_suppressed = $false
    wp1063_exterior_world_streaming_complete = $singlePlayerWorldComplete
    wp1063_exterior_world_blank_beyond_retained_corridor = $true
    wp1063_single_player_product_gate_passed = $false
    wp1063_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1063_gate_passed = $footprintGate
    wp1063_gate_exit_code = $(if ($footprintGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $footprintGate
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1063_SINGLE_PLAYER_FOOTPRINT stage={0} route={1} ' +
    'image={2}->{3} recovered={4} office_memory={5}->{6} gain={7} ' +
    'office={8} blank_beyond_corridor=1 footprint_gate={9}') -f
    [int]$stageMatched,
    [int]$routePreserved,
    59072412,
    57762944,
    1309468,
    $baselineOfficeAvailable,
    $officeAvailable,
    $officeAvailableGain,
    [int]$officeGate,
    [int]$footprintGate)
exit $(if ($footprintGate) { 0 } else { 1 })
