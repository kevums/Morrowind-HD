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

    [switch] $ReuseExistingEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$wp903Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-ab-rpcs3-wp903.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_repaired_frames_wp933.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $wp903Runner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$expectedEbootSha256 =
    'ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf'
$actualEbootSha256 = (Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant()
$exactEboot = $actualEbootSha256 -eq $expectedEbootSha256
if (-not $exactEboot) {
    throw "WP-933 requires the exact repaired WP-932 EBOOT"
}

$usrdirRoot = Split-Path -Parent $Eboot
$sentinelRoot = Join-Path $usrdirRoot 'openmw'
$expectedSentinels = @(
    'wp800-native-world-readback.enabled',
    'wp810-content-memory.enabled',
    'wp894-single-player.enabled',
    'wp903-single-player-world-ab.enabled'
)
$enabledSentinels = @(
    Get-ChildItem -LiteralPath $sentinelRoot -File -Filter '*.enabled' |
        Select-Object -ExpandProperty Name |
        Sort-Object
)
$sentinelSetExact = $enabledSentinels.Count -eq $expectedSentinels.Count
if ($sentinelSetExact) {
    for ($index = 0; $index -lt $expectedSentinels.Count; ++$index) {
        if ($enabledSentinels[$index] -ne $expectedSentinels[$index]) {
            $sentinelSetExact = $false
            break
        }
    }
}
if (-not $sentinelSetExact) {
    throw "WP-933 stage contains an unexpected diagnostic sentinel"
}

$wp903ExitCode = 1
if (-not $ReuseExistingEvidence) {
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $wp903Runner,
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
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp903ExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-933 inherited WP-903 evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$legacyClassification = [string]$result.single_player_world_classification
$presentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-repaired-ab-verification.json'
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
$ordinaryVisible = $classification -eq `
    'ordinary_single_player_owner_world_visible'
$captureControlsPassed = [bool]$result.wp903_infrastructure_passed `
    -and [bool]$result.single_player_world_identity_stable `
    -and [bool]$result.single_player_world_draw_controls_passed `
    -and [bool]$result.single_player_world_readbacks_passed `
    -and [bool]$result.single_player_world_ab_result_passed `
    -and [bool]$result.single_player_world_present_tty_passed `
    -and [bool]$result.single_player_world_suppressed_tty_passed `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $exactEboot -and $sentinelSetExact -and $captureControlsPassed `
    -and $verifierExitCode -eq 0 -and $ordinaryVisible

$result.work_package = 'WP-933'
$fields = [ordered]@{
    source_checkpoint = '1ffbf0c'
    repaired_fragment_constant_path = 'epoch_cpu_patch'
    wp903_protocol_runner_exit_code = $wp903ExitCode
    wp903_legacy_classification = $legacyClassification
    wp903_capture_controls_passed = $captureControlsPassed
    wp933_exact_eboot_passed = $exactEboot
    wp933_eboot_sha256 = $actualEbootSha256
    wp933_enabled_sentinels = $enabledSentinels
    wp933_diagnostic_draw_or_shader_sentinel_present = $false
    wp933_scene_filling_world_difference_allowed = $true
    wp933_verifier_exit_code = $verifierExitCode
    single_player_world_classification = $classification
    single_player_world_classified = $classification -ne 'inconclusive'
    single_player_world_verifier_exit_code = $verifierExitCode
    ordinary_single_player_owner_world_visible = $ordinaryVisible
    wp933_gate_passed = $gatePassed
    wp933_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
    physical_ps3_evidence = $false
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

Write-Output (('WP933_REPAIRED_SINGLE_PLAYER_WORLD_AB exact_eboot={0} ' +
    'sentinels={1} controls={2} classification={3} differing={4} gate={5}') -f
    [int]$exactEboot,
    [int]$sentinelSetExact,
    [int]$captureControlsPassed,
    $classification,
    [uint64]$result.single_player_world_differing_pixels,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
