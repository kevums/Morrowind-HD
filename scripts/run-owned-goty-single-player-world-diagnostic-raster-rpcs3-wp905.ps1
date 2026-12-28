[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$wp904Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-rpcs3-wp904.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_diagnostic_raster_frames_wp905.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $wp904Runner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $wp904Runner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-PythonExe', $PythonExe,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
$wp904ExitCode = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp904ExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-905 inherited WP-904 evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$inheritedClassification = [string]$result.single_player_world_classification
$markerPath = Join-Path $EvidenceDirectory `
    'guest-single-player-world-diagnostic-material.txt'
$markerText = if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $markerPath -Raw)
} else { '' }
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$markerPattern = [regex]::new(
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_MATERIAL schema=1 ' +
    'draws=(?<draws>[0-9]+) raster_preserved=(?<raster>[0-9]+) ' +
    'source_texture_preserved=(?<source>[0-9]+) ' +
    'material_preserved=(?<material>[0-9]+) ' +
    'texture_uploads=(?<textures>[0-9]+) passed=1')
$markerMatch = $markerPattern.Match($markerText)
$ttyMatch = $markerPattern.Match($ttyText)
$diagnosticControlsPassed = $markerMatch.Success -and $ttyMatch.Success `
    -and [uint64]$markerMatch.Groups['draws'].Value -gt 0 `
    -and [uint64]$markerMatch.Groups['raster'].Value -eq 0 `
    -and [uint64]$markerMatch.Groups['source'].Value -eq 0 `
    -and [uint64]$markerMatch.Groups['material'].Value -eq 0 `
    -and [uint64]$markerMatch.Groups['textures'].Value -gt 0

$presentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-diagnostic-raster-verification.json'
$verifierExitCode = 1
if ((Test-Path -LiteralPath $presentImage -PathType Leaf) `
    -and (Test-Path -LiteralPath $absentImage -PathType Leaf)) {
    & $PythonExe $verifier --present $presentImage --absent $absentImage `
        --output $verificationPath
    $verifierExitCode = $LASTEXITCODE
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }
$classification = if ($null -ne $verification) {
    [string]$verification.classification
} else { 'inconclusive' }
$visible = $classification -eq `
    'visible_with_diagnostic_single_player_material_and_raster'
$expectedDepthProbeBypass = [bool]$result.wp795_gate_passed `
    -and [bool]$result.native_world_readback_marker_observed `
    -and [bool]$result.native_world_readback_image_observed `
    -and [bool]$result.native_world_draw_trace_observed `
    -and [bool]$result.native_world_readback_ppm_valid `
    -and [bool]$result.native_world_readback_independent_passed `
    -and [uint64]$result.native_world_readback_depth_different_pixels -eq 0 `
    -and -not [bool]$result.wp800_gate_passed
$infrastructurePassed = $expectedDepthProbeBypass `
    -and [string]$result.expected_session_mode -eq 'SinglePlayer' `
    -and [uint32]$result.session_mode -eq 0 `
    -and [bool]$result.session_finished `
    -and [bool]$result.session_ready `
    -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.single_player_skipped_network `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.new_game_start_observed `
    -and -not [bool]$result.new_game_start_failed `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.native_world_active_observed `
    -and [bool]$result.native_world_marker_file_observed `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.single_player_world_identity_stable `
    -and [bool]$result.single_player_world_draw_controls_passed `
    -and [bool]$result.single_player_world_readbacks_passed `
    -and [bool]$result.single_player_world_ab_result_passed `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed -and $diagnosticControlsPassed `
    -and $verifierExitCode -eq 0 -and $visible

$result.work_package = 'WP-905'
$fields = [ordered]@{
    wp904_capture_runner_exit_code = $wp904ExitCode
    wp904_capture_classification = $inheritedClassification
    wp905_expected_depth_probe_bypass = $expectedDepthProbeBypass
    wp905_infrastructure_passed = $infrastructurePassed
    single_player_world_diagnostic_raster_controls_passed = `
        $diagnosticControlsPassed
    single_player_world_diagnostic_draws = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['draws'].Value } else { 0 })
    single_player_world_diagnostic_raster_preserved_draws = $(
        if ($markerMatch.Success) {
            [uint64]$markerMatch.Groups['raster'].Value } else { 0 })
    single_player_world_diagnostic_texture_uploads = $(
        if ($markerMatch.Success) {
            [uint64]$markerMatch.Groups['textures'].Value } else { 0 })
    single_player_world_diagnostic_raster_verifier_exit_code = $verifierExitCode
    single_player_world_classification = $classification
    visible_with_diagnostic_single_player_material = $false
    visible_with_diagnostic_single_player_material_and_raster = $visible
    ordinary_single_player_owner_world_visible = $false
    wp904_gate_passed = $false
    wp905_gate_passed = $gatePassed
    wp905_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP905_SINGLE_PLAYER_WORLD_DIAGNOSTIC_RASTER ' +
    'infrastructure={0} controls={1} classification={2} ' +
    'differing={3} gate={4}') -f
    [int]$infrastructurePassed,
    [int]$diagnosticControlsPassed,
    $classification,
    [uint64]$(if ($null -ne $verification) {
        $verification.differing_pixels } else { 0 }),
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
