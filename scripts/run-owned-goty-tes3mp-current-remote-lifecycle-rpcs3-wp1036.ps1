[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $StageResult,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $AnchorExe,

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
    'run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1'
$expectedEbootSha256 = `
    'ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3'
$expectedSourceResultSha256 = `
    '8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc'
$expectedStageManifestSha256 = `
    '276e62b6bd0820a152051631aa7a7e8c1811c8d45ff25fe3f72c9f049a0d7f61'
$expectedAnchorSha256 = `
    '410530a1078b0947194c848e8d0343a8a6878a0388b1874d583897cfde43766f'
$expectedAcceptedCabinFrameSha256 = `
    'e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$StageResult = [IO.Path]::GetFullPath($StageResult)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
foreach ($required in @(
        $Rpcs3Exe, $Eboot, $StageResult, $AnchorExe, $baseRunner)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedEbootSha256) {
    throw 'WP-1036 requires the exact WP-1028 shared EBOOT'
}
if ((Get-FileHash -LiteralPath $AnchorExe `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedAnchorSha256) {
    throw 'WP-1036 requires the accepted stock lifecycle peer executable'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
if (-not (Test-Path -LiteralPath $stageManifest -PathType Leaf)) {
    throw "WP-1036 stage manifest is missing: $stageManifest"
}
$stageMetadataMatched = $stage.work_package -eq 'WP-1035' `
    -and $stage.source_work_package -eq 'WP-1028' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and [bool]$stage.shared_engine_renderer_input_display_content_identical `
    -and [bool]$stage.tes3mp_extra_session_network_layer `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMetadataMatched) {
    throw 'WP-1036 requires the exact accepted WP-1035 TES3MP stage'
}
$unneededAbSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled'
if (Test-Path -LiteralPath $unneededAbSentinel) {
    throw 'WP-1036 lifecycle control must not enable the later framebuffer A/B sentinel'
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-AnchorExe', $AnchorExe,
    '-AnchorMode', '--stock-world-lifecycle-current-delayed',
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
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-1036 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$cabinFramePath = Join-Path $EvidenceDirectory 'guest-native-world-frame.ppm'
$cabinFrameSha256 = if (Test-Path -LiteralPath $cabinFramePath -PathType Leaf) {
    (Get-FileHash -LiteralPath $cabinFramePath `
        -Algorithm SHA256).Hash.ToLowerInvariant()
} else { '' }
$acceptedCabinFrameRepeated = $cabinFrameSha256 `
    -eq $expectedAcceptedCabinFrameSha256
$sharedRuntimePassed = [bool]$result.ppu_decoder_request_honored `
    -and $result.ppu_decoder -eq 'Interpreter (static)' `
    -and [bool]$result.session_ready `
    -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.native_world_readback_marker_observed `
    -and [bool]$result.native_world_readback_image_observed `
    -and [bool]$result.native_world_readback_ppm_valid `
    -and [bool]$result.native_world_readback_independent_passed `
    -and [uint64]$result.native_world_readback_world_region_nonblack_pixels -gt 0 `
    -and $acceptedCabinFrameRepeated
$actorCreatedAndRendered = [bool]$result.remote_actor_scene_marker_passed `
    -and [bool]$result.remote_actor_scene_tty_passed `
    -and [bool]$result.remote_actor_render_marker_passed `
    -and [bool]$result.remote_actor_render_tty_passed `
    -and [uint64]$result.remote_actor_draws_submitted -gt 0
$actorUpdatedAndRendered = [bool]$result.remote_actor_update_marker_passed `
    -and [bool]$result.remote_actor_update_tty_passed `
    -and [bool]$result.remote_actor_updated_render_marker_passed `
    -and [bool]$result.remote_actor_updated_render_tty_passed `
    -and [uint64]$result.remote_actor_interpolated_frames -gt 0 `
    -and [uint64]$result.remote_actor_stats_updates -gt 0 `
    -and [uint64]$result.remote_actor_updated_draws_submitted -gt 0
$actorRemoved = [bool]$result.remote_actor_disconnect_marker_passed `
    -and [bool]$result.remote_actor_disconnect_tty_passed `
    -and [uint64]$result.remote_actor_disconnects -eq 1 `
    -and [uint64]$result.remote_actor_deletes -eq 1 `
    -and [uint64]$result.remote_actor_tracked_after_disconnect -eq 0
$identityMatched = $result.remote_actor_guid -ne '' `
    -and $result.stock_world_lifecycle_peer_guid -ne ''
$lifecycleSubgatesPassed = [bool]$result.stock_world_lifecycle_update_passed `
    -and $actorCreatedAndRendered -and $actorUpdatedAndRendered `
    -and $actorRemoved -and $identityMatched
$gatePassed = $sharedRuntimePassed -and $stageMetadataMatched `
    -and $actorCreatedAndRendered -and $actorUpdatedAndRendered `
    -and $actorRemoved -and $identityMatched `
    -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1036'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    wp897_base_gate_passed = [bool]$result.wp897_gate_passed
    wp897_lifecycle_subgates_passed = $lifecycleSubgatesPassed
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    accepted_current_cabin_frame_sha256 = $expectedAcceptedCabinFrameSha256
    current_cabin_frame_sha256 = $cabinFrameSha256
    accepted_current_cabin_frame_repeated = $acceptedCabinFrameRepeated
    auxiliary_depth_snapshot_required_for_remote_lifecycle = $false
    auxiliary_depth_snapshot_different_pixels = `
        [uint64]$result.native_world_readback_depth_different_pixels
    current_shared_wp1028_eboot_matched = $true
    exact_wp1035_tes3mp_stage_reused = $stageMetadataMatched
    stage_payload_changed_for_wp1036 = $false
    remote_actor_extra_sentinel_required = $false
    stock_lifecycle_anchor_sha256 = $expectedAnchorSha256
    stock_lifecycle_anchor_host = '192.168.7.5'
    current_remote_actor_created_and_rendered = $actorCreatedAndRendered
    current_remote_actor_updated_and_rendered = $actorUpdatedAndRendered
    current_remote_actor_removed = $actorRemoved
    current_remote_actor_identity_markers_present = $identityMatched
    shared_engine_renderer_input_display_content_identical = $true
    tes3mp_extra_session_network_remote_actor_layer = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1036_gate_passed = $gatePassed
    wp1036_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1036_TES3MP_CURRENT_REMOTE_LIFECYCLE base={0} stage={1} ' +
    'created_rendered={2} updated_rendered={3} removed={4} server={5} ' +
    'decoder={6} gate={7}') -f
    [int]$sharedRuntimePassed,
    [int]$stageMetadataMatched,
    [int]$actorCreatedAndRendered,
    [int]$actorUpdatedAndRendered,
    [int]$actorRemoved,
    [int][bool]$result.stock_server_preserved,
    [int][bool]$result.ppu_decoder_request_honored,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
