[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $Eboot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory = $true)] [string] $PythonExe,
    [ValidateRange(60, 900)] [int] $TimeoutSeconds = 900,
    [ValidateRange(30, 300)] [int] $PostSessionGraceSeconds = 300,
    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$wp917Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-shadow1-color-rpcs3-wp917.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_diagnostic_shadow2_color_frames_wp918.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $wp917Runner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp918_single_player_world_diagnostic_shadow2_color.txt'
if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
}
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $wp917Runner,
    '-Rpcs3Exe', $Rpcs3Exe, '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory, '-PythonExe', $PythonExe,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
$wp917ExitCode = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp917ExitCode = $LASTEXITCODE
}
$markerName = 'guest-single-player-world-diagnostic-shadow2-color.txt'
if ((Test-Path -LiteralPath $EvidenceDirectory -PathType Container) `
    -and (Test-Path -LiteralPath $guestMarker -PathType Leaf)) {
    Copy-Item -LiteralPath $guestMarker `
        -Destination (Join-Path $EvidenceDirectory $markerName) -Force
}
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-918 inherited WP-917 evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$inheritedClassification = if (
    $result.PSObject.Properties.Name -contains 'wp918_capture_classification') {
    [string]$result.wp918_capture_classification
} else { [string]$result.single_player_world_classification }
$markerPath = Join-Path $EvidenceDirectory $markerName
$markerText = if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $markerPath -Raw)
} else { '' }
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$markerPattern = [regex]::new(
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW2_COLOR schema=1 ' +
    'draws=(?<draws>[0-9]+) submitted=(?<submitted>[0-9]+) ' +
    'uploads=(?<uploads>[0-9]+) vertices=(?<vertices>[0-9]+) ' +
    'elements=(?<elements>[0-9]+) indexed=(?<indexed>[0-9]+) ' +
    'vertex_program=diagnostic_world_shadow2_vertex_color ' +
    'fragment_program=ui_textured input_indices=0,1,2,3 ' +
    'signature_match=1 ' +
    'outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0 ' +
    'shadow_outputs=3 normal_factor=1 input_color=white varying=COLOR0 ' +
    'output_mask=magenta texture=white passed=1')
$markerMatch = $markerPattern.Match($markerText)
$ttyMatch = $markerPattern.Match($ttyText)
$shadow2ControlsPassed = $markerMatch.Success -and $ttyMatch.Success `
    -and [uint64]$markerMatch.Groups['draws'].Value -gt 0 `
    -and [uint64]$markerMatch.Groups['submitted'].Value -eq `
        [uint64]$markerMatch.Groups['draws'].Value `
    -and [uint64]$markerMatch.Groups['uploads'].Value -eq 1 `
    -and [uint64]$markerMatch.Groups['vertices'].Value -eq 3 `
    -and [uint64]$markerMatch.Groups['elements'].Value -eq 3 `
    -and [uint64]$markerMatch.Groups['indexed'].Value -eq 1 `
    -and [uint64]$markerMatch.Groups['draws'].Value -eq `
        [uint64]$result.single_player_world_diagnostic_bounds_draws
$presentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-diagnostic-shadow2-color-verification.json'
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
$visible = $classification -eq 'visible_with_worldlit_shadow2_vertex_color'
$rasterizedBlack = $classification -eq `
    'worldlit_shadow2_vertex_color_rasterized_black'
$rasterized = $visible -or $rasterizedBlack
$infrastructurePassed = [bool]$result.wp917_infrastructure_passed `
    -and [bool]$result.single_player_world_diagnostic_bounds_controls_passed `
    -and [string]$result.expected_session_mode -eq 'SinglePlayer' `
    -and [uint32]$result.session_mode -eq 0 `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed -and $shadow2ControlsPassed `
    -and $verifierExitCode -eq 0 -and $rasterized
$result.work_package = 'WP-918'
$fields = [ordered]@{
    wp917_capture_runner_exit_code = $wp917ExitCode
    wp918_capture_classification = $inheritedClassification
    wp918_infrastructure_passed = $infrastructurePassed
    single_player_world_diagnostic_shadow2_color_controls_passed = `
        $shadow2ControlsPassed
    single_player_world_diagnostic_shadow2_color_draws = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['draws'].Value } else { 0 })
    single_player_world_diagnostic_shadow2_color_submitted_draws = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['submitted'].Value } else { 0 })
    single_player_world_diagnostic_shadow2_color_uploads = $(if ($markerMatch.Success) {
        [uint64]$markerMatch.Groups['uploads'].Value } else { 0 })
    single_player_world_diagnostic_shadow2_color_verifier_exit_code = $verifierExitCode
    single_player_world_classification = $classification
    visible_with_known_single_player_diagnostic_triangle = $false
    visible_with_unlit_single_player_diagnostic_triangle = $false
    visible_with_worldlit_vertex_constant_fragment = $false
    visible_with_worldlit_vertex_lighting_varying = $false
    visible_with_constant_color0_world_position = $false
    visible_with_world_position_vertex_color = $false
    visible_with_worldlit_signature_vertex_color = $false
    visible_with_worldlit_input_vertex_color = $false
    visible_with_worldlit_view_position_vertex_color = $false
    visible_with_worldlit_shadow0_vertex_color = $false
    visible_with_worldlit_shadow1_vertex_color = $false
    visible_with_worldlit_shadow2_vertex_color = $visible
    worldlit_shadow2_vertex_color_rasterized = $rasterized
    worldlit_shadow2_vertex_color_rasterized_black = $rasterizedBlack
    ordinary_single_player_owner_world_visible = $false
    wp907_gate_passed = $false
    wp908_gate_passed = $false
    wp909_gate_passed = $false
    wp910_gate_passed = $false
    wp911_gate_passed = $false
    wp912_gate_passed = $false
    wp913_gate_passed = $false
    wp914_gate_passed = $false
    wp915_gate_passed = $false
    wp916_gate_passed = $false
    wp917_gate_passed = $false
    wp918_gate_passed = $gatePassed
    wp918_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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
Write-Output (('WP918_SINGLE_PLAYER_WORLD_DIAGNOSTIC_SHADOW2_COLOR ' +
    'infrastructure={0} controls={1} classification={2} target={3} gate={4}') -f
    [int]$infrastructurePassed, [int]$shadow2ControlsPassed, $classification,
    [uint64]$(if ($null -ne $verification) {
        $verification.diagnostic_target_differing_pixels } else { 0 }),
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
