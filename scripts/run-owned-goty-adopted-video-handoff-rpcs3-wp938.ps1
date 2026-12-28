[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 120,

    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7',

    [string] $WorkPackage = 'WP-938',

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-native-world-rpcs3-wp805.ps1'
$expectedEbootSha256 = $ExpectedEbootSha256.ToLowerInvariant()
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestRsxTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp936_rsx_init_trace.txt'
$capturedRsxTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp936_rsx_init_trace.txt'
$guestVideoTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp938_video_transition_trace.txt'
$capturedVideoTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp938_video_transition_trace.txt'
$actualEbootSha256 = (Get-FileHash -LiteralPath $Eboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualEbootSha256 -ne $expectedEbootSha256) {
    throw "$WorkPackage EBOOT hash mismatch: $actualEbootSha256"
}

Remove-Item -LiteralPath $guestRsxTrace -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $guestVideoTrace -Force -ErrorAction SilentlyContinue
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-ExpectedSessionMode', 'SinglePlayer'
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "$WorkPackage base evidence is incomplete: $resultPath"
}

$rsxTraceCopied = $false
if (Test-Path -LiteralPath $guestRsxTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestRsxTrace -Destination $capturedRsxTrace -Force
    $rsxTraceCopied = $true
}
$rsxTraceText = if ($rsxTraceCopied) {
    Get-Content -LiteralPath $capturedRsxTrace -Raw
} else { '' }
$videoTraceCopied = $false
if (Test-Path -LiteralPath $guestVideoTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestVideoTrace -Destination $capturedVideoTrace -Force
    $videoTraceCopied = $true
}
$videoTraceText = if ($videoTraceCopied) {
    Get-Content -LiteralPath $capturedVideoTrace -Raw
} else { '' }
$capturedText = @(
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
) -join "`n"

$automationTargetObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME_AUTOMATION schema=3 target_session=single_player explicit_selector=1*'
$handoffObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME handoff profile=0 session=0 saved=1 reference=1*'
$shellObserved = $capturedText -like `
    '*OPENMW_PS3_GAME_SHELL_BEGIN schema=5*session_mode=0 tes3mp_ready=1*'
$singlePlayerSkippedNetwork = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*ready=1*active=0*config=skipped*connected=0*preinit=0*request=0*response=0*marker=0*status=skipped*' `
    -and $capturedText -notlike `
        '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*' `
    -and $capturedText -notlike '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*'
$renderTargetsPassed = $rsxTraceText -like `
    '*stage=render_targets phase=complete value=1 display_profile=0 stereo_mode=0*'
$initializationPassed = $rsxTraceText -like `
    '*stage=initialize phase=complete value=1 display_profile=0 stereo_mode=0*'
$videoTransitionCompleted = $videoTraceText -like `
    '*phase=retained_adopted result=0*' `
    -or $videoTraceText -like '*phase=complete result=0*'
$retainedAdoptedObserved = $videoTraceText -like `
    '*phase=retained_adopted result=0*reused_adopted=1*'
$targetConfigureIndex = -1
$targetBuffersIndex = -1
$videoTraceLines = @($videoTraceText -split "`r?`n")
for ($lineIndex = 0; $lineIndex -lt $videoTraceLines.Count; ++$lineIndex) {
    $line = $videoTraceLines[$lineIndex]
    if ($targetConfigureIndex -lt 0 `
        -and $line -like '*phase=target_configure result=0*reused_adopted=1*') {
        $targetConfigureIndex = $lineIndex
    }
    if ($targetBuffersIndex -lt 0 `
        -and $line -like '*phase=target_buffers result=0*reused_adopted=1*') {
        $targetBuffersIndex = $lineIndex
    }
}
$changedAdoptedOrderObserved = $targetConfigureIndex -ge 0 `
    -and $targetBuffersIndex -gt $targetConfigureIndex
$adoptedHandoffObserved = $retainedAdoptedObserved `
    -or $changedAdoptedOrderObserved

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp805_gate_passed
$worldGatePassed = [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.native_world_readback_passed `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.cell_activation_observed
$gatePassed = $basePassed -and $worldGatePassed `
    -and $automationTargetObserved -and $handoffObserved `
    -and $shellObserved -and $singlePlayerSkippedNetwork `
    -and $rsxTraceCopied -and $renderTargetsPassed `
    -and $initializationPassed -and $videoTraceCopied `
    -and $videoTransitionCompleted -and $adoptedHandoffObserved

$result.work_package = $WorkPackage
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp805_base_gate_passed = $basePassed
    eboot_sha256 = $actualEbootSha256
    exact_eboot_matched = $actualEbootSha256 -eq $expectedEbootSha256
    expected_session_mode = 'SinglePlayer'
    automation_target_observed = $automationTargetObserved
    explicit_session_selector_observed = $automationTargetObserved
    session_handoff_observed = $handoffObserved
    session_shell_observed = $shellObserved
    single_player_skipped_network = $singlePlayerSkippedNetwork
    rsx_initialization_trace_captured = $rsxTraceCopied
    video_transition_trace_captured = $videoTraceCopied
    video_transition_completed = $videoTransitionCompleted
    retained_adopted_observed = $retainedAdoptedObserved
    changed_adopted_configure_before_register_observed = `
        $changedAdoptedOrderObserved
    adopted_handoff_observed = $adoptedHandoffObserved
    mono_render_targets_initialized = $renderTargetsPassed
    rsx_initialization_completed = $initializationPassed
    mono_eye_target_bytes_avoided = 14745600
    owned_goty_visible_world_gate_passed = $worldGatePassed
    adopted_video_handoff_gate_passed = $gatePassed
    wp938_gate_passed = $gatePassed
    wp938_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP938_ADOPTED_VIDEO_HANDOFF base={0} target={1} ' +
    'handoff={2} shell={3} network_skipped={4} render_targets={5} ' +
    'initialize={6} video_trace={7} retained={8} configured_before_registered={9} ' +
    'goty={10} readback={11} presentation={12} gate={13}') -f
    [int]$basePassed,
    [int]$automationTargetObserved,
    [int]$handoffObserved,
    [int]$shellObserved,
    [int]$singlePlayerSkippedNetwork,
    [int]$renderTargetsPassed,
    [int]$initializationPassed,
    [int]$videoTraceCopied,
    [int]$retainedAdoptedObserved,
    [int]$changedAdoptedOrderObserved,
    [int][bool]$result.owned_goty_all_masters_loaded,
    [int][bool]$result.native_world_readback_passed,
    [int][bool]$result.native_world_presented,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
