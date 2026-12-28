[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Rpcs3Exe,
    [Parameter(Mandatory=$true)][string]$Eboot,
    [Parameter(Mandatory=$true)][string]$EvidenceDirectory,
    [Parameter(Mandatory=$true)][string]$PythonExe,
    [ValidateRange(60,900)][int]$TimeoutSeconds=900,
    [ValidateRange(30,300)][int]$PostSessionGraceSeconds=300,
    [switch]$UsePpuInterpreter,
    [switch]$ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$base = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-directional-diffuse-rpcs3-wp925.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_diagnostic_point_light_primary_frames_wp926.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $base, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$guestMarker = Join-Path (Split-Path -Parent $Rpcs3Exe) `
    'dev_hdd0\tmp\openmw_ps3_wp926_single_player_world_diagnostic_point_light_primary.txt'
if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
}
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $base,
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
$baseExit = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExit = $LASTEXITCODE
}

$markerName = 'guest-single-player-world-diagnostic-point-light-primary.txt'
if ((Test-Path -LiteralPath $EvidenceDirectory -PathType Container) -and
    (Test-Path -LiteralPath $guestMarker -PathType Leaf)) {
    Copy-Item -LiteralPath $guestMarker `
        -Destination (Join-Path $EvidenceDirectory $markerName) -Force
}
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-926 inherited evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$inherited = [string]$result.single_player_world_classification
$markerPath = Join-Path $EvidenceDirectory $markerName
$markerText = if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $markerPath -Raw)
} else { '' }
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$pattern = [regex]::new(
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_DIAGNOSTIC_POINT_LIGHT_PRIMARY ' +
    'schema=1 draws=(?<draws>[0-9]+) submitted=(?<submitted>[0-9]+) ' +
    'uploads=(?<uploads>[0-9]+) vertices=(?<vertices>[0-9]+) ' +
    'elements=(?<elements>[0-9]+) indexed=(?<indexed>[0-9]+) ' +
    'vertex_program=diagnostic_world_point_light_primary_vertex_color ' +
    'fragment_program=ui_textured input_indices=0,1,2,3 signature_match=1 ' +
    'outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 ' +
    'global_ambient=0,0,0 material_ambient=1,1,1 ' +
    'material_emission=0,0,1 emissive_mult=1 ' +
    'material_diffuse=1,1,1 point_light_count=2 ' +
    'light_diffuse0=0,0,0 light_position1=0,0,1 ' +
    'light_ambient1=0,1,0 light_diffuse1=1,0,0 ' +
    'light_attenuation1=1,0,0,100 index1_active=1 ' +
    'indices2_7_active=0 loop=literal_indices_1_7 ' +
    'active=saturate\(pointLightCount-index\) ' +
    'point_dot_min_gt=0.94 influence=1 ' +
    'expression=pointDiffuse\+pointAmbient\+materialEmission\*emissiveMult ' +
    'expected=white varying=COLOR0 input_color=white texture=white passed=1'
)
$markerMatch = $pattern.Match($markerText)
$ttyMatch = $pattern.Match($ttyText)
$controls = $markerMatch.Success -and $ttyMatch.Success -and
    [uint64]$markerMatch.Groups['draws'].Value -gt 0 -and
    [uint64]$markerMatch.Groups['submitted'].Value -eq
        [uint64]$markerMatch.Groups['draws'].Value -and
    [uint64]$markerMatch.Groups['uploads'].Value -eq 1 -and
    [uint64]$markerMatch.Groups['vertices'].Value -eq 3 -and
    [uint64]$markerMatch.Groups['elements'].Value -eq 3 -and
    [uint64]$markerMatch.Groups['indexed'].Value -eq 1 -and
    [uint64]$markerMatch.Groups['draws'].Value -eq
        [uint64]$result.single_player_world_diagnostic_bounds_draws

$present = Join-Path $EvidenceDirectory 'guest-single-player-world-present.ppm'
$absent = Join-Path $EvidenceDirectory 'guest-single-player-world-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-diagnostic-point-light-primary-verification.json'
$verifierExit = 1
if ((Test-Path -LiteralPath $present -PathType Leaf) -and
    (Test-Path -LiteralPath $absent -PathType Leaf)) {
    & $PythonExe $verifier --present $present --absent $absent `
        --output $verificationPath
    $verifierExit = $LASTEXITCODE
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }
$classification = if ($null -ne $verification) {
    [string]$verification.classification
} else { 'inconclusive' }
$visible = $classification -eq `
    'visible_with_worldlit_point_light_primary_vertex_color'
$black = $classification -eq `
    'worldlit_point_light_primary_vertex_color_rasterized_black'
$rasterized = $visible -or $black
$infrastructure = [bool]$result.wp925_infrastructure_passed -and
    [bool]$result.single_player_world_diagnostic_bounds_controls_passed -and
    [string]$result.expected_session_mode -eq 'SinglePlayer' -and
    [uint32]$result.session_mode -eq 0 -and
    [bool]$result.process_alive_after_grace -and [uint32]$result.fatal_lines -eq 0
$gate = $infrastructure -and $controls -and $verifierExit -eq 0 -and $visible

$result.work_package = 'WP-926'
$fields = [ordered]@{
    wp925_capture_runner_exit_code = $baseExit
    wp926_capture_classification = $inherited
    wp926_infrastructure_passed = $infrastructure
    single_player_world_diagnostic_point_light_primary_controls_passed = $controls
    single_player_world_diagnostic_point_light_primary_draws = $(if ($markerMatch.Success) { [uint64]$markerMatch.Groups['draws'].Value } else { 0 })
    single_player_world_diagnostic_point_light_primary_submitted_draws = $(if ($markerMatch.Success) { [uint64]$markerMatch.Groups['submitted'].Value } else { 0 })
    single_player_world_diagnostic_point_light_primary_uploads = $(if ($markerMatch.Success) { [uint64]$markerMatch.Groups['uploads'].Value } else { 0 })
    single_player_world_diagnostic_point_light_primary_verifier_exit_code = $verifierExit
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
    visible_with_worldlit_shadow2_vertex_color = $false
    visible_with_worldlit_secondary_vertex_color = $false
    visible_with_worldlit_view_shadows_vertex_color = $false
    visible_with_worldlit_normal_factor_removed_vertex_color = $false
    visible_with_worldlit_global_ambient_vertex_color = $false
    visible_with_worldlit_material_ambient_vertex_color = $false
    visible_with_worldlit_ambient_emission_vertex_color = $false
    visible_with_worldlit_directional_diffuse_vertex_color = $false
    worldlit_directional_diffuse_vertex_color_rasterized = $false
    worldlit_directional_diffuse_vertex_color_rasterized_black = $false
    visible_with_worldlit_point_light_primary_vertex_color = $visible
    worldlit_point_light_primary_vertex_color_rasterized = $rasterized
    worldlit_point_light_primary_vertex_color_rasterized_black = $black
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
    wp918_gate_passed = $false
    wp919_gate_passed = $false
    wp920_gate_passed = $false
    wp921_gate_passed = $false
    wp922_gate_passed = $false
    wp923_gate_passed = $false
    wp924_gate_passed = $false
    wp925_gate_passed = $false
    wp926_gate_passed = $gate
    wp926_gate_exit_code = $(if ($gate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gate
$result | ConvertTo-Json -Depth 5 |
    Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (
    'WP926_SINGLE_PLAYER_WORLD_DIAGNOSTIC_POINT_LIGHT_PRIMARY ' +
    'infrastructure={0} controls={1} classification={2} gate={3}' -f
        [int]$infrastructure, [int]$controls, $classification, [int]$gate
)
exit $(if ($gate) { 0 } else { 1 })
