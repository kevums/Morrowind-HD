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

$wp905Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-raster-rpcs3-wp905.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_diagnostic_bounds_frames_wp906.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $wp905Runner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp906_single_player_world_diagnostic_bounds.txt'
if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $wp905Runner,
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
$wp905ExitCode = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp905ExitCode = $LASTEXITCODE
}

$markerName = 'guest-single-player-world-diagnostic-bounds.txt'
if ((Test-Path -LiteralPath $EvidenceDirectory -PathType Container) `
    -and (Test-Path -LiteralPath $guestMarker -PathType Leaf)) {
    Copy-Item -LiteralPath $guestMarker `
        -Destination (Join-Path $EvidenceDirectory $markerName) -Force
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-906 inherited WP-905 evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$inheritedClassification = [string]$result.single_player_world_classification
$markerPath = Join-Path $EvidenceDirectory $markerName
$markerText = if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $markerPath -Raw)
} else { '' }
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$markerPattern = [regex]::new(
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_BOUNDS schema=1 ' +
    'draws=(?<draws>[0-9]+) transformed=(?<transformed>[0-9]+) ' +
    'indexed=(?<indexed>[0-9]+) vertices=(?<vertices>[0-9]+) ' +
    'elements=(?<elements>[0-9]+) passed=1')
$markerMatch = $markerPattern.Match($markerText)
$ttyMatch = $markerPattern.Match($ttyText)
$boundsControlsPassed = $markerMatch.Success -and $ttyMatch.Success `
    -and [uint64]$markerMatch.Groups['draws'].Value -gt 0 `
    -and [uint64]$markerMatch.Groups['transformed'].Value -eq `
        [uint64]$markerMatch.Groups['draws'].Value `
    -and [uint64]$markerMatch.Groups['indexed'].Value -gt 0 `
    -and [uint64]$markerMatch.Groups['vertices'].Value -ge 3 `
    -and [uint64]$markerMatch.Groups['elements'].Value -ge `
        3 * [uint64]$markerMatch.Groups['draws'].Value `
    -and [uint64]$markerMatch.Groups['draws'].Value -eq `
        [uint64]$result.single_player_world_diagnostic_draws

$presentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-diagnostic-bounds-verification.json'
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
    'visible_with_diagnostic_single_player_bounds_transform'
$infrastructurePassed = [bool]$result.wp905_infrastructure_passed `
    -and [bool]$result.single_player_world_diagnostic_raster_controls_passed `
    -and [string]$result.expected_session_mode -eq 'SinglePlayer' `
    -and [uint32]$result.session_mode -eq 0 `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed -and $boundsControlsPassed `
    -and $verifierExitCode -eq 0 -and $visible

$result.work_package = 'WP-906'
$fields = [ordered]@{
    wp905_capture_runner_exit_code = $wp905ExitCode
    wp905_capture_classification = $inheritedClassification
    wp906_infrastructure_passed = $infrastructurePassed
    single_player_world_diagnostic_bounds_controls_passed = `
        $boundsControlsPassed
    single_player_world_diagnostic_bounds_draws = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['draws'].Value } else { 0 })
    single_player_world_diagnostic_bounds_transformed_draws = $(
        if ($markerMatch.Success) {
            [uint64]$markerMatch.Groups['transformed'].Value } else { 0 })
    single_player_world_diagnostic_bounds_indexed_draws = $(
        if ($markerMatch.Success) {
            [uint64]$markerMatch.Groups['indexed'].Value } else { 0 })
    single_player_world_diagnostic_bounds_vertices = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['vertices'].Value } else { 0 })
    single_player_world_diagnostic_bounds_elements = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['elements'].Value } else { 0 })
    single_player_world_diagnostic_bounds_verifier_exit_code = $verifierExitCode
    single_player_world_classification = $classification
    visible_with_diagnostic_single_player_material_and_raster = $false
    visible_with_diagnostic_single_player_bounds_transform = $visible
    ordinary_single_player_owner_world_visible = $false
    wp905_gate_passed = $false
    wp906_gate_passed = $gatePassed
    wp906_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP906_SINGLE_PLAYER_WORLD_DIAGNOSTIC_BOUNDS ' +
    'infrastructure={0} controls={1} classification={2} ' +
    'differing={3} gate={4}') -f
    [int]$infrastructurePassed,
    [int]$boundsControlsPassed,
    $classification,
    [uint64]$(if ($null -ne $verification) {
        $verification.differing_pixels } else { 0 }),
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
