[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $AnchorExe,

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

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-remote-actor-material-rpcs3-wp902.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_clean_exterior_actor_frames_wp1050.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @(
        $Rpcs3Exe, $Eboot, $AnchorExe, $PythonExe, $baseRunner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

function Get-Sha256([string] $Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

$expectedEbootSha256 = `
    '6b78e5c84385c3a808338cab5995792b4bc33f2477cf1615a1610fefb5a27d1e'
$expectedStageResultSha256 = `
    '557951d5e4c2dc06b39b97328845850df811274f14d628ea8457ddd9f2f330bc'
$expectedStageManifestSha256 = `
    '82521a0a5012b7d1130e2ee7be3f636c9c38d08643c90c336ede08eba5286ec6'
if ((Get-Sha256 $Eboot) -ne $expectedEbootSha256) {
    throw 'WP-1050 requires the exact clean compact-key EBOOT.'
}
$stageRoot = Split-Path (Split-Path $Eboot -Parent) -Parent
$artifactRoot = Split-Path $stageRoot -Parent
$stageResultPath = Join-Path $artifactRoot 'result.json'
$stageManifestPath = Join-Path $artifactRoot 'PAYLOAD-SHA256SUMS'
if ((Get-Sha256 $stageResultPath) -ne $expectedStageResultSha256 `
        -or (Get-Sha256 $stageManifestPath) -ne $expectedStageManifestSha256) {
    throw 'WP-1050 staged payload drifted.'
}
$stageResult = Get-Content -LiteralPath $stageResultPath -Raw `
    | ConvertFrom-Json
if ($stageResult.work_package -ne 'WP-1050' `
        -or -not [bool]$stageResult.exact_clean_wp1049_eboot_reused `
        -or -not [bool]$stageResult.compact_quaternion_keys_retained `
        -or [bool]$stageResult.deep_trace_sentinels_present `
        -or $stageResult.explicit_session_selector -ne 'tes3mp' `
        -or -not [bool]$stageResult.exterior_confirmed_anchor_required) {
    throw 'WP-1050 staged payload metadata is inconsistent.'
}

$legacyExitCode = 1
if (-not $ReuseEvidence) {
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $Eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-AnchorExe', $AnchorExe,
        '-PythonExe', $PythonExe,
        '-AnchorMode', '--stock-world-lifecycle-exterior-confirmed',
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $legacyExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$presentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-absent.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'clean-exterior-actor-verification.json'
foreach ($required in @($resultPath, $ttyPath, $presentImage, $absentImage)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1050 base evidence is incomplete: $required"
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($ReuseEvidence) {
    $legacyExitCode = [int]$result.wp902_gate_exit_code
}
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$verification = Get-Content -LiteralPath $verificationPath -Raw `
    | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath $ttyPath -Raw
$badAllocCount = [regex]::Matches($ttyText, 'std::bad_alloc').Count
$deepTraceCount = [regex]::Matches(
    $ttyText, 'OPENMW_PS3_WP10(?:38|39|40|41|42|43|44|45|46|47)_').Count
$failedRenderCount = [regex]::Matches(
    $ttyText, 'OPENMW_PS3_TES3MP_REMOTE_ACTOR_FAILED_RENDER').Count

$infrastructurePassed = [bool]$result.wp902_infrastructure_passed `
    -and [bool]$result.wp897_base_gate_passed `
    -and [bool]$result.remote_actor_ab_projection_stable `
    -and [bool]$result.remote_actor_ab_readbacks_passed `
    -and [bool]$result.remote_actor_ab_result_passed `
    -and [bool]$result.stock_server_preserved
$exteriorActorPassed = $result.stock_world_anchor_cell -eq '16,4' `
    -and [bool]$result.remote_actor_scene_marker_passed `
    -and [bool]$result.remote_actor_updated_render_marker_passed `
    -and [uint64]$result.remote_actor_updated_draws_submitted -gt 0 `
    -and [bool]$result.remote_actor_disconnect_marker_passed
$ordinaryStatePassed = `
    [uint64]$result.remote_actor_diagnostic_draws -gt 0 `
    -and [uint64]$result.remote_actor_diagnostic_texture_uploads -eq 0 `
    -and [uint64]$result.remote_actor_diagnostic_raster_preserved_draws -gt 0 `
    -and [uint64]$result.remote_actor_diagnostic_source_texture_draws -gt 0 `
    -and [uint64]$result.remote_actor_diagnostic_material_preserved_draws -gt 0
$cleanRuntimePassed = [uint32]$result.fatal_lines -eq 0 `
    -and $badAllocCount -eq 0 -and $deepTraceCount -eq 0 `
    -and $failedRenderCount -eq 0
$pixelProofPassed = $verifierExitCode -eq 0 `
    -and [bool]$verification.passed `
    -and [bool]$verification.actor_contribution_isolated `
    -and $verification.classification -eq `
        'ordinary_exterior_actor_visible_with_low_level_background_drift'
$legacyClassifierExpectedInconclusive = $legacyExitCode -eq 1 `
    -and -not [bool]$result.wp902_gate_passed `
    -and $result.remote_actor_material_classification -eq 'inconclusive'
$gatePassed = $infrastructurePassed -and $exteriorActorPassed `
    -and $ordinaryStatePassed -and $cleanRuntimePassed `
    -and $pixelProofPassed -and $legacyClassifierExpectedInconclusive

$result.work_package = 'WP-1050'
$fields = [ordered]@{
    wp1050_exact_stage_result_sha256 = $expectedStageResultSha256
    wp1050_exact_stage_manifest_sha256 = $expectedStageManifestSha256
    wp1050_exact_clean_wp1049_eboot_reused = $true
    wp1050_compact_quaternion_keys_retained = $true
    wp1050_anchor_mode = '--stock-world-lifecycle-exterior-confirmed'
    wp1050_infrastructure_passed = $infrastructurePassed
    wp1050_exterior_actor_lifecycle_passed = $exteriorActorPassed
    wp1050_ordinary_actor_state_passed = $ordinaryStatePassed
    wp1050_clean_runtime_passed = $cleanRuntimePassed
    wp1050_std_bad_alloc_count = $badAllocCount
    wp1050_deep_trace_record_count = $deepTraceCount
    wp1050_remote_actor_failed_render_count = $failedRenderCount
    wp1050_legacy_wp902_exit_code = $legacyExitCode
    wp1050_legacy_classifier_expected_inconclusive = `
        $legacyClassifierExpectedInconclusive
    wp1050_background_drift_observed = `
        [bool]$verification.background_drift_observed
    wp1050_substantial_rgb_delta_threshold = `
        [uint32]$verification.substantial_rgb_delta_threshold
    wp1050_substantial_differing_pixels = `
        [uint64]$verification.substantial_differing_pixels
    wp1050_substantial_rgb_absolute_delta_fraction = `
        [double]$verification.substantial_rgb_absolute_delta_fraction
    wp1050_largest_component_pixels = `
        [uint64]$verification.largest_substantial_component.pixels
    wp1050_largest_component_fraction = `
        [double]$verification.largest_substantial_component.fraction_of_substantial
    wp1050_actor_pixel_classification = [string]$verification.classification
    wp1050_actor_pixel_proof_passed = $pixelProofPassed
    wp1050_ordinary_exterior_actor_visible_in_rpcs3 = $pixelProofPassed
    wp1050_physical_ps3_evidence = $false
    wp1050_gate_passed = $gatePassed
    wp1050_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 6 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1050_CLEAN_EXTERIOR_ACTOR_AB infrastructure={0} ' +
    'exterior={1} ordinary={2} clean={3} pixels={4} substantial={5} ' +
    'component={6} server_preserved={7} gate={8}') -f
    [int]$infrastructurePassed,
    [int]$exteriorActorPassed,
    [int]$ordinaryStatePassed,
    [int]$cleanRuntimePassed,
    [int]$pixelProofPassed,
    [uint64]$verification.substantial_differing_pixels,
    [uint64]$verification.largest_substantial_component.pixels,
    [int][bool]$result.stock_server_preserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
