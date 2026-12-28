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
        throw "WP-1064 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1064' `
    -and $stage.source_work_package -eq 'WP-1063' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.minsizerel_engine_image `
    -and [bool]$stage.patched_gcc_13_2_os_inline_savres `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [bool]$stage.abi_return_address_corruption_repaired `
    -and [int]$stage.filesystem_translation_units_o2 -eq 6 `
    -and [bool]$stage.static_values_translation_unit_o2 `
    -and [bool]$stage.enum_sanitizer_translation_unit_o2 `
    -and -not [bool]$stage.main_stack_bias_enabled `
    -and [int64]$stage.main_stack_bias_bytes -eq 0 `
    -and [int64]$stage.baseline_main_frame_bytes -eq 160 `
    -and [int64]$stage.optimized_main_frame_bytes -eq 160 `
    -and [int64]$stage.main_stack_allocation_bytes_added -eq 0 `
    -and [bool]$stage.default_values_trace_enabled `
    -and [bool]$stage.default_values_category_trace_enabled `
    -and [int64]$stage.baseline_loaded_image_bytes -eq 57762944 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 53539032 `
    -and [int64]$stage.loaded_image_bytes_recovered -eq 4223912 `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and -not [bool]$stage.known_exterior_world_streaming_complete `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'fa790e734c7e37ffab76edc032d1c722342e3464a9cc1c9f64188e9a088d6b5f'
if (-not $stageMatched) {
    throw 'WP-1064 MinSizeRel stage identity drifted'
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
        throw "WP-1064 evidence is incomplete: $required"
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

$baselineOfficeAvailable = [int64]2859008
$officeAvailable = [int64]$result.wp1062_before_available
$officeAvailableGain = $officeAvailable - $baselineOfficeAvailable
$minimumExpectedRuntimeGain = [int64]2097152
$routePreserved = [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$optimizationGate = $stageMatched -and $routePreserved `
    -and $officeAvailableGain -ge $minimumExpectedRuntimeGain
$exteriorGate = $maximumActivated -gt 0 `
    -and $maximumResidents -gt 20 `
    -and $minimumDormant -lt 296
$officeGate = [bool]$result.wp1061_office_reached_count `
    -and [bool]$result.wp1061_class_choice_reached `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$singlePlayerProductGate = $exteriorGate -and $officeGate

$result.work_package = 'WP-1064'
$fields = [ordered]@{
    wp1064_base_runner_exit_code = $baseExitCode
    wp1064_stage_matched = $stageMatched
    wp1064_single_player_first_image = $true
    wp1064_minsizerel_engine_image = $true
    wp1064_tes3mp_session_layer_compiled = $false
    wp1064_linked_imports = 585
    wp1064_baseline_loaded_image_bytes = [int64]57762944
    wp1064_optimized_loaded_image_bytes = [int64]53539032
    wp1064_loaded_image_bytes_recovered = [int64]4223912
    wp1064_inline_savres_branch_count = 0
    wp1064_abi_return_address_corruption_repaired = $true
    wp1064_main_stack_bias_bytes = [int64]0
    wp1064_baseline_main_frame_bytes = [int64]160
    wp1064_optimized_main_frame_bytes = [int64]160
    wp1064_baseline_office_available = $baselineOfficeAvailable
    wp1064_office_available = $officeAvailable
    wp1064_office_available_gain = $officeAvailableGain
    wp1064_minimum_expected_runtime_gain = $minimumExpectedRuntimeGain
    wp1064_route_preserved = $routePreserved
    wp1064_residency_update_count = $residencyMatches.Count
    wp1064_maximum_exterior_available = $maximumExteriorAvailable
    wp1064_maximum_activated = $maximumActivated
    wp1064_maximum_residents = $maximumResidents
    wp1064_minimum_dormant = $minimumDormant
    wp1064_memory_blocked_count = $memoryBlockedCount
    wp1064_optimization_gate_passed = $optimizationGate
    wp1064_exterior_world_gate_passed = $exteriorGate
    wp1064_office_gate_passed = $officeGate
    wp1064_world_content_suppressed = $false
    wp1064_exterior_world_streaming_complete = $exteriorGate
    wp1064_exterior_world_blank_beyond_retained_corridor = (-not $exteriorGate)
    wp1064_single_player_product_gate_passed = $singlePlayerProductGate
    wp1064_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1064_gate_passed = $optimizationGate
    wp1064_gate_exit_code = $(if ($optimizationGate) { 0 } else { 1 })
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

Write-Output (('WP1064_MINSIZEREL stage={0} route={1} image={2}->{3} ' +
    'office_memory={4}->{5} activated={6} residents={7} dormant={8} ' +
    'blocked={9} office={10} optimization_gate={11} product_gate={12}') -f
    [int]$stageMatched,
    [int]$routePreserved,
    57762944,
    53539032,
    $baselineOfficeAvailable,
    $officeAvailable,
    $maximumActivated,
    $maximumResidents,
    $minimumDormant,
    $memoryBlockedCount,
    [int]$officeGate,
    [int]$optimizationGate,
    [int]$singlePlayerProductGate)
exit $(if ($optimizationGate) { 0 } else { 1 })
