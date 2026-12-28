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
    'e0498aa8b68faf2d47a66d94719c153b263bb777729c3538346d4455237b3368'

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
    throw 'WP-1037 requires the exact WP-1028 shared EBOOT'
}
if ((Get-FileHash -LiteralPath $AnchorExe `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedAnchorSha256) {
    throw 'WP-1037 requires the exact exterior-settle peer executable'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$stageMatched = $stage.work_package -eq 'WP-1035' `
    -and $stage.source_work_package -eq 'WP-1028' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1037 requires the exact accepted WP-1035 TES3MP stage'
}
if (Test-Path -LiteralPath (Join-Path $stageRoot `
        'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled')) {
    throw 'WP-1037 settle control must not enable the framebuffer A/B sentinel'
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-AnchorExe', $AnchorExe,
    '-AnchorMode', '--stock-world-lifecycle-exterior-settled',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-1037 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$anchorText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'stock-world-anchor.log') -Raw)
$badAllocCount = [regex]::Matches($ttyText,
    'failed to render ''"player"'': std::bad_alloc').Count
$sharedRuntimePassed = [bool]$result.ppu_decoder_request_honored `
    -and $result.ppu_decoder -eq 'Interpreter (static)' `
    -and [bool]$result.session_ready `
    -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.native_world_presented
$anchorPassed = [bool]$result.stock_world_anchor_ready `
    -and [bool]$result.stock_world_anchor_ended_cleanly `
    -and $result.stock_world_anchor_cell -eq '16,4' `
    -and $result.stock_world_anchor_startup_delay_ms -eq 165000 `
    -and $anchorText -like `
        '*host=192.168.7.5 port=25565 connected=1 preinit=1 request=1 response=1*'
$actorLifecyclePassed = [bool]$result.remote_actor_scene_marker_passed `
    -and [bool]$result.remote_actor_update_marker_passed `
    -and [bool]$result.remote_actor_disconnect_marker_passed `
    -and [uint64]$result.remote_actor_deletes -eq 1 `
    -and [uint64]$result.remote_actor_tracked_after_disconnect -eq 0
$actorRenderPassed = [bool]$result.remote_actor_render_marker_passed `
    -and [bool]$result.remote_actor_updated_render_marker_passed `
    -and [uint64]$result.remote_actor_draws_submitted -gt 0 `
    -and [uint64]$result.remote_actor_updated_draws_submitted -gt 0
$renderMemoryFailureObserved = $badAllocCount -gt 0 -and -not $actorRenderPassed
$settleQuestionAnswered = $actorRenderPassed -xor $renderMemoryFailureObserved
$diagnosticGatePassed = $stageMatched -and $sharedRuntimePassed `
    -and $anchorPassed -and $actorLifecyclePassed `
    -and $settleQuestionAnswered -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1037'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1035_tes3mp_stage_reused = $stageMatched
    stage_payload_changed_for_wp1037 = $false
    exterior_settle_anchor_sha256 = $expectedAnchorSha256
    exterior_settle_anchor_host = '192.168.7.5'
    exterior_settle_delay_ms = 165000
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    exterior_anchor_gate_passed = $anchorPassed
    exterior_actor_lifecycle_gate_passed = $actorLifecyclePassed
    exterior_actor_render_gate_passed = $actorRenderPassed
    exterior_actor_render_bad_alloc_count = $badAllocCount
    exterior_actor_render_memory_failure_observed = $renderMemoryFailureObserved
    exterior_settle_question_answered = $settleQuestionAnswered
    rpcs3_is_physical_ps3_evidence = $false
    wp1037_diagnostic_gate_passed = $diagnosticGatePassed
    wp1037_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and $actorRenderPassed
    wp1037_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $diagnosticGatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1037_TES3MP_EXTERIOR_ACTOR_SETTLE stage={0} runtime={1} ' +
    'anchor={2} lifecycle={3} render={4} bad_alloc={5} answered={6} ' +
    'server={7} gate={8}') -f
    [int]$stageMatched,
    [int]$sharedRuntimePassed,
    [int]$anchorPassed,
    [int]$actorLifecyclePassed,
    [int]$actorRenderPassed,
    $badAllocCount,
    [int]$settleQuestionAnswered,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
