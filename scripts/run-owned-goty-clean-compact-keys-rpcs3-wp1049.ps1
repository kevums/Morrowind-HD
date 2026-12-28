[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [ValidateSet('tes3mp', 'single-player')]
    [string] $Session,

    [string] $AnchorExe = '',

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 120,

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$stageManifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$sessionExpected = if ($Session -eq 'tes3mp') {
    [ordered]@{
        StageResult = '76b9da6d92f148108360983bda4ff436c7c1c782b7df1396d55e7b9b94334acc'
        StageManifest = 'd3195703d30d956c49e32480388554b90acf2f7b5db7d7f0dac30b7d0350df01'
        Source = 'WP-1035'
        Files = 384
    }
} else {
    [ordered]@{
        StageResult = '19302828d3fe1f8ddc37339a6efe2d1a56fd83a22ddfe2a63154eb36ac8999cd'
        StageManifest = '78f967dab074f62d554e7d4b0be3095d6b4c255a4391597acb5b75de9873508f'
        Source = 'WP-1028'
        Files = 385
    }
}
foreach ($required in @($Rpcs3Exe, $stageResultPath, $stageManifestPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1049 required file is missing: $required"
    }
}
if ($Session -eq 'tes3mp') {
    if ([string]::IsNullOrWhiteSpace($AnchorExe)) {
        throw 'WP-1049 TES3MP requires -AnchorExe'
    }
    $AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
    if (-not (Test-Path -LiteralPath $AnchorExe -PathType Leaf)) {
        throw "WP-1049 anchor executable is missing: $AnchorExe"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1049' `
    -and $stage.session -eq $Session `
    -and $stage.source_work_package -eq $sessionExpected.Source `
    -and [int]$stage.source_files -eq $sessionExpected.Files `
    -and [int]$stage.stage_files -eq $sessionExpected.Files `
    -and $stage.only_payload_change_from_source -eq 'replace USRDIR/EBOOT.BIN' `
    -and [bool]$stage.compact_quaternion_keys_retained `
    -and [int]$stage.quaternion_key_element_bytes -eq 20 `
    -and -not [bool]$stage.deep_trace_sentinels_present `
    -and [int]$stage.removed_deep_observer_count -eq 10 `
    -and (Get-FileHash -LiteralPath $stageResultPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $sessionExpected.StageResult `
    -and (Get-FileHash -LiteralPath $stageManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $sessionExpected.StageManifest `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '6b78e5c84385c3a808338cab5995792b4bc33f2477cf1615a1610fefb5a27d1e'
if (-not $stageMatched) {
    throw "WP-1049 $Session clean stage identity or contract drifted"
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = if ($Session -eq 'tes3mp') {
        Join-Path $PSScriptRoot 'run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1'
    } else {
        Join-Path $PSScriptRoot 'run-owned-goty-session-visible-world-rpcs3-wp895.ps1'
    }
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($Session -eq 'tes3mp') {
        $arguments += @(
            '-AnchorExe', $AnchorExe,
            '-AnchorMode', '--stock-world-lifecycle-exterior-confirmed')
    } else {
        $arguments += @('-ExpectedSessionMode', 'SinglePlayer')
    }
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1049 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$deepTraceCounts = [ordered]@{}
for ($workPackage = 1038; $workPackage -le 1047; ++$workPackage) {
    $deepTraceCounts["wp$workPackage"] = [regex]::Matches(
        $tty, "OPENMW_PS3_WP${workPackage}_").Count
}
$deepTraceRecordCount = [uint64](
    ($deepTraceCounts.Values | Measure-Object -Sum).Sum)
$badAllocCount = [regex]::Matches($tty, 'std::bad_alloc').Count
$failedRenderCount = [regex]::Matches(
    $tty, 'failed to render ''"player"''').Count

$sharedGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.passed `
    -and [bool]$result.owned_goty_visible_world_gate_passed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.native_world_readback_passed `
    -and [uint64]$result.native_world_present_world_draws -gt 0 `
    -and [uint64]$result.native_world_present_geometry_uploads -gt 0 `
    -and $deepTraceRecordCount -eq 0 `
    -and $badAllocCount -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$sessionGatePassed = if ($Session -eq 'tes3mp') {
    $result.stock_world_anchor_mode -eq `
        '--stock-world-lifecycle-exterior-confirmed' `
        -and $result.stock_world_anchor_cell -eq '16,4' `
        -and [bool]$result.remote_actor_scene_marker_passed `
        -and [uint64]$result.remote_actor_draws_submitted -eq 21 `
        -and [uint64]$result.remote_actor_updated_draws_submitted -eq 21 `
        -and [uint64]$result.remote_actor_interpolated_frames -gt 0 `
        -and [uint64]$result.remote_actor_stats_updates -gt 0 `
        -and [uint64]$result.remote_actor_disconnects -eq 1 `
        -and [uint64]$result.remote_actor_deletes -eq 1 `
        -and [uint64]$result.remote_actor_tracked_after_disconnect -eq 0 `
        -and [bool]$result.stock_server_preserved `
        -and $failedRenderCount -eq 0
} else {
    $result.expected_session_mode -eq 'SinglePlayer' `
        -and [int]$result.session_mode -eq 0 `
        -and [bool]$result.single_player_skipped_network `
        -and -not [bool]$result.tes3mp_selected `
        -and $tty -notlike '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*'
}
$gatePassed = $sharedGatePassed -and $sessionGatePassed

$result.work_package = 'WP-1049'
$fields = [ordered]@{
    wp1049_session = $Session
    wp1049_base_runner_exit_code = $baseExitCode
    exact_wp1049_stage_reused = $stageMatched
    compact_quaternion_keys_retained = $true
    quaternion_key_element_bytes = 20
    removed_deep_observer_count = 10
    deep_trace_record_counts = $deepTraceCounts
    deep_trace_record_count = $deepTraceRecordCount
    std_bad_alloc_count = $badAllocCount
    remote_actor_failed_render_count = $failedRenderCount
    shared_engine_visible_world_gate_passed = $sharedGatePassed
    session_specific_gate_passed = $sessionGatePassed
    exterior_actor_native_submission_repaired = $(
        if ($Session -eq 'tes3mp') {
            [uint64]$result.remote_actor_draws_submitted -gt 0
        } else { $false })
    actor_pixel_visibility_claimed = $false
    physical_ps3_evidence = $false
    wp1049_gate_passed = $gatePassed
    wp1049_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1049_CLEAN_COMPACT_KEYS session={0} base={1} stage={2} ' +
    'world={3} session_gate={4} deep_trace_records={5} bad_alloc={6} ' +
    'server={7} gate={8}') -f
    $Session,
    [int]($baseExitCode -eq 0),
    [int]$stageMatched,
    [int]$sharedGatePassed,
    [int]$sessionGatePassed,
    $deepTraceRecordCount,
    $badAllocCount,
    $(if ($Session -eq 'tes3mp') {
        [int][bool]$result.stock_server_preserved
    } else { 1 }),
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
