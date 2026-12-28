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

    [ValidateRange(300, 1200)]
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
$frameVerifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_sustained_exterior_actor_frames_wp1051.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @(
        $Rpcs3Exe, $Eboot, $AnchorExe, $PythonExe,
        $baseRunner, $frameVerifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

function Get-Sha256([string] $Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Read-Evidence([string] $Path) {
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        return [IO.File]::ReadAllText($Path)
    }
    return ''
}

$expectedEbootSha256 = `
    'c411a166c6559d916887780c573dc8b651a5bc9d1ab96b38ff2ca0c466b52398'
$expectedAnchorSha256 = `
    'b5b3a62f5884f782344d398f0d45cf21e6c68cc68d144b7c2ef2e922e1c1b07e'
$expectedStageResultSha256 = `
    '49f655db92b11b4bf07e23a73471f1d752e89cf6b8169182e4e30f9317f28d7b'
$expectedStageManifestSha256 = `
    '387f9ce3f8a4c2b1b625e0241c368f2ea3520aca29dc118c39d71aa00fd4753e'
if ((Get-Sha256 $Eboot) -ne $expectedEbootSha256) {
    throw 'WP-1051 requires the exact sustained-actor EBOOT.'
}
if ((Get-Sha256 $AnchorExe) -ne $expectedAnchorSha256) {
    throw 'WP-1051 requires the exact six-epoch anchor executable.'
}
$stageRoot = Split-Path (Split-Path $Eboot -Parent) -Parent
$artifactRoot = Split-Path $stageRoot -Parent
$stageResultPath = Join-Path $artifactRoot 'result.json'
$stageManifestPath = Join-Path $artifactRoot 'PAYLOAD-SHA256SUMS'
if ((Get-Sha256 $stageResultPath) -ne $expectedStageResultSha256 `
        -or (Get-Sha256 $stageManifestPath) -ne `
            $expectedStageManifestSha256) {
    throw 'WP-1051 staged payload drifted.'
}
$stageResult = Get-Content -LiteralPath $stageResultPath -Raw `
    | ConvertFrom-Json
if ($stageResult.work_package -ne 'WP-1051' `
        -or $stageResult.explicit_session_selector -ne 'tes3mp' `
        -or -not [bool]$stageResult.compact_quaternion_keys_retained `
        -or [bool]$stageResult.deep_trace_sentinels_present `
        -or [uint32]$stageResult.expected_update_epochs -ne 6 `
        -or [uint32]$stageResult.expected_native_readback_pairs -ne 2 `
        -or -not [bool]$stageResult.stock_account_gui_credential_configured `
        -or [bool]$stageResult.stock_account_gui_password_logged `
        -or @($stageResult.native_readback_capture_epochs).Count -ne 2 `
        -or [uint32]$stageResult.native_readback_capture_epochs[0] -ne 1 `
        -or [uint32]$stageResult.native_readback_capture_epochs[1] -ne 6) {
    throw 'WP-1051 staged payload metadata is inconsistent.'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestRoot = Join-Path $rpcs3Root 'dev_hdd0\tmp'
$guestFiles = [ordered]@{
    'guest-sustained-actor-end.txt' = Join-Path $guestRoot `
        'openmw_ps3_wp1051_sustained_actor_end.txt'
    'guest-sustained-actor-readbacks.txt' = Join-Path $guestRoot `
        'openmw_ps3_wp1051_sustained_actor_readbacks.txt'
}
for ($epoch = 1; $epoch -le 6; ++$epoch) {
    $prefix = "openmw_ps3_wp1051_sustained_actor_epoch_$epoch"
    $guestFiles["guest-sustained-actor-epoch-$epoch-ready.txt"] = `
        Join-Path $guestRoot ($prefix + '_ready.txt')
    if ($epoch -in @(1, 6)) {
        $guestFiles["guest-sustained-actor-epoch-$epoch-present.txt"] = `
            Join-Path $guestRoot ($prefix + '_present.txt')
        $guestFiles["guest-sustained-actor-epoch-$epoch-present.ppm"] = `
            Join-Path $guestRoot ($prefix + '_present.ppm')
        $guestFiles["guest-sustained-actor-epoch-$epoch-absent.txt"] = `
            Join-Path $guestRoot ($prefix + '_absent.txt')
        $guestFiles["guest-sustained-actor-epoch-$epoch-absent.ppm"] = `
            Join-Path $guestRoot ($prefix + '_absent.ppm')
    }
}
$guestCleanupPaths = @($guestFiles.Values)
foreach ($epoch in @(2, 3, 4, 5)) {
    $prefix = Join-Path $guestRoot `
        "openmw_ps3_wp1051_sustained_actor_epoch_$epoch"
    $guestCleanupPaths += @(
        ($prefix + '_present.txt'),
        ($prefix + '_present.ppm'),
        ($prefix + '_absent.txt'),
        ($prefix + '_absent.ppm'))
}
$sharedSuppressionFiles = @(
    (Join-Path $guestRoot 'openmw_ps3_wp898_remote_actor_suppress.request'),
    (Join-Path $guestRoot `
        'openmw_ps3_wp898_remote_actor_suppressed_render.txt'))

$baseExitCode = 1
if (-not $ReuseEvidence) {
    foreach ($path in $guestCleanupPaths + $sharedSuppressionFiles) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    }
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $Eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-AnchorExe', $AnchorExe,
        '-AnchorMode', '--stock-world-lifecycle-exterior-sustained',
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE

    if (Test-Path -LiteralPath $EvidenceDirectory -PathType Container) {
        foreach ($entry in $guestFiles.GetEnumerator()) {
            if (Test-Path -LiteralPath $entry.Value -PathType Leaf) {
                Copy-Item -LiteralPath $entry.Value `
                    -Destination (Join-Path $EvidenceDirectory $entry.Key) `
                    -Force
            }
        }
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$anchorLogPath = Join-Path $EvidenceDirectory 'stock-world-anchor.log'
$frameVerificationPath = Join-Path $EvidenceDirectory `
    'sustained-exterior-actor-frame-verification.json'
foreach ($required in @($resultPath, $ttyPath, $anchorLogPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1051 base evidence is incomplete: $required"
    }
}
if ($ReuseEvidence) {
    $prior = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $baseExitCode = [int]$prior.wp897_gate_exit_code
}

& $PythonExe $frameVerifier `
    --evidence-directory $EvidenceDirectory `
    --output $frameVerificationPath
$frameVerifierExitCode = $LASTEXITCODE
$frameVerification = Get-Content -LiteralPath $frameVerificationPath -Raw `
    | ConvertFrom-Json
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath $ttyPath -Raw
$anchorText = Get-Content -LiteralPath $anchorLogPath -Raw

$accountGuiPattern = (
    'OPENMW_PS3_TES3MP_ACCOUNT_GUI schema=1 ' +
    'action=(?:login|register) id=[12] type=3 credential=1 sent=1'
)
$guestAccountGuiCount = [regex]::Matches(
    $ttyText, $accountGuiPattern).Count
$anchorAccountGuiCount = [regex]::Matches(
    $anchorText, $accountGuiPattern).Count
$accountGuiPassed = $guestAccountGuiCount -ge 1 `
    -and $anchorAccountGuiCount -ge 1

$anchorUpdatePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE schema=1 ' +
    'peer_guid=(?<guid>[0-9]+) delta_y=(?<delta>-?[0-9.]+) ' +
    'health_current=(?<health>-?[0-9.]+) ' +
    'position_sends=(?<positions>[0-9]+) stats_sends=(?<stats>[0-9]+) ' +
    'passed=1 epoch=(?<epoch>[0-9]+)')
$anchorUpdates = @($anchorUpdatePattern.Matches($anchorText))
$anchorUpdateWaitCount = [regex]::Matches(
    $anchorText,
    'OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE_WAIT schema=1').Count
$expectedDeltas = @(4.0, 4.0, 4.0, 4.0, 4.0, 4.0)
$anchorUpdatesPassed = $anchorUpdates.Count -eq 6
for ($index = 0; $anchorUpdatesPassed -and $index -lt 6; ++$index) {
    $match = $anchorUpdates[$index]
    $anchorUpdatesPassed = [uint32]$match.Groups['epoch'].Value -eq `
            ($index + 1) `
        -and [double]$match.Groups['delta'].Value -eq $expectedDeltas[$index] `
        -and [Math]::Abs(
            [double]$match.Groups['health'].Value - (73.25 - 2.0 * $index)) `
            -le 0.001 `
        -and [uint64]$match.Groups['positions'].Value -gt 0 `
        -and [uint64]$match.Groups['stats'].Value -gt 0
}
$anchorEndedPassed = $anchorText -like `
    '*OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=1*' +
    '*update_ready=1 updates_completed=6 updates_expected=6*' +
    '*malformed=0 losses=0*'

$sustainedUpdatePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUSTAINED_UPDATE schema=1 ' +
    'guid=(?<guid>[0-9]+) epoch=(?<epoch>[0-9]+) ' +
    'target_y=(?<target>-?[0-9.]+) applied_y=(?<applied>-?[0-9.]+) ' +
    'health_expected=(?<expected>-?[0-9.]+) ' +
    'health_applied=(?<applied_health>-?[0-9.]+) ' +
    'interpolated_frames=(?<frames>[0-9]+) ' +
    'stats_updates=(?<stats>[0-9]+) passed=1')
$sustainedUpdates = @($sustainedUpdatePattern.Matches($ttyText))
$guestUpdatesPassed = $sustainedUpdates.Count -eq 6
$guestGuid = ''
for ($index = 0; $guestUpdatesPassed -and $index -lt 6; ++$index) {
    $match = $sustainedUpdates[$index]
    if ($index -eq 0) { $guestGuid = $match.Groups['guid'].Value }
    $readyText = Read-Evidence (Join-Path $EvidenceDirectory `
        "guest-sustained-actor-epoch-$($index + 1)-ready.txt")
    $guestUpdatesPassed = [uint32]$match.Groups['epoch'].Value -eq `
            ($index + 1) `
        -and $match.Groups['guid'].Value -eq $guestGuid `
        -and [Math]::Abs(
            [double]$match.Groups['target'].Value -
            [double]$match.Groups['applied'].Value) -le 0.25 `
        -and [Math]::Abs(
            [double]$match.Groups['expected'].Value -
            [double]$match.Groups['applied_health'].Value) -le 0.01 `
        -and [uint64]$match.Groups['frames'].Value -gt 0 `
        -and [uint64]$match.Groups['stats'].Value -gt 0 `
        -and $sustainedUpdatePattern.IsMatch($readyText)
}

$endText = Read-Evidence (Join-Path $EvidenceDirectory `
    'guest-sustained-actor-end.txt')
$guestEndPassed = $endText -match (
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUSTAINED_END schema=1 ' +
    'guid=[0-9]+ epochs=6 expected=6 passed=1')
$readbackText = Read-Evidence (Join-Path $EvidenceDirectory `
    'guest-sustained-actor-readbacks.txt')
$readbackPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_READBACK schema=1 ' +
    'epoch=(?<epoch>[0-9]+) present=1 absent=1 buffer=[0-9]+ ' +
    'suppress_removed=1 pairs=(?<pairs>[0-9]+) expected=2 ' +
    'pair_passed=1 all_passed=(?<all>[01])')
$readbacks = @($readbackPattern.Matches($readbackText))
$captureEpochs = @(1, 6)
$nativeReadbacksPassed = $readbacks.Count -eq 2
for ($index = 0; $nativeReadbacksPassed -and $index -lt 2; ++$index) {
    $epoch = $captureEpochs[$index]
    $presentText = Read-Evidence (Join-Path $EvidenceDirectory `
        "guest-sustained-actor-epoch-$epoch-present.txt")
    $absentText = Read-Evidence (Join-Path $EvidenceDirectory `
        "guest-sustained-actor-epoch-$epoch-absent.txt")
    $nativeReadbacksPassed = `
        [uint32]$readbacks[$index].Groups['epoch'].Value -eq $epoch `
        -and [uint32]$readbacks[$index].Groups['pairs'].Value -eq `
            ($index + 1) `
        -and [uint32]$readbacks[$index].Groups['all'].Value -eq `
            $(if ($index -eq 1) { 1 } else { 0 }) `
        -and $presentText -match `
            'OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured .*passed=1' `
        -and $absentText -match `
            'OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured .*passed=1'
}

$gameplayPresentCount = [regex]::Matches(
    $ttyText, 'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented').Count
$suppressionCount = [regex]::Matches(
    $ttyText,
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUPPRESSED_RENDER schema=1').Count
$cleanRuntimePassed = [regex]::Matches($ttyText, 'std::bad_alloc').Count -eq 0 `
    -and [regex]::Matches($ttyText, 'OPENMW_PS3_FATAL').Count -eq 0 `
    -and [regex]::Matches(
        $ttyText, 'OPENMW_PS3_WP10(?:38|39|40|41|42|43|44|45|46|47)_').Count `
        -eq 0 `
    -and $ttyText -notmatch 'OPENMW_PS3_TES3MP_ACCOUNT_GUI .*sent=0' `
    -and $anchorText -notmatch 'OPENMW_PS3_TES3MP_ACCOUNT_GUI .*sent=0'
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp897_gate_passed `
    -and [bool]$result.stock_server_preserved
$framePairsPassed = $frameVerifierExitCode -eq 0 `
    -and [bool]$frameVerification.passed `
    -and [uint32]$frameVerification.verified_epochs -eq 2
$gatePassed = $basePassed -and $anchorUpdatesPassed -and $anchorEndedPassed `
    -and $accountGuiPassed `
    -and $anchorUpdateWaitCount -eq 0 `
    -and $guestUpdatesPassed -and $guestEndPassed `
    -and $nativeReadbacksPassed -and $framePairsPassed `
    -and $gameplayPresentCount -ge 6 -and $suppressionCount -ge 2 `
    -and $cleanRuntimePassed

$result.work_package = 'WP-1051'
$fields = [ordered]@{
    wp1051_exact_eboot_sha256 = $expectedEbootSha256
    wp1051_exact_anchor_sha256 = $expectedAnchorSha256
    wp1051_exact_stage_result_sha256 = $expectedStageResultSha256
    wp1051_exact_stage_manifest_sha256 = $expectedStageManifestSha256
    wp1051_anchor_mode = '--stock-world-lifecycle-exterior-sustained'
    wp1051_wp897_base_gate_passed = $basePassed
    wp1051_anchor_updates_passed = $anchorUpdatesPassed
    wp1051_anchor_updates_completed = $anchorUpdates.Count
    wp1051_anchor_update_wait_markers = $anchorUpdateWaitCount
    wp1051_anchor_end_passed = $anchorEndedPassed
    wp1051_guest_account_gui_responses = $guestAccountGuiCount
    wp1051_anchor_account_gui_responses = $anchorAccountGuiCount
    wp1051_stock_account_gui_passed = $accountGuiPassed
    wp1051_guest_updates_passed = $guestUpdatesPassed
    wp1051_guest_updates_applied = $sustainedUpdates.Count
    wp1051_guest_end_passed = $guestEndPassed
    wp1051_native_readbacks_passed = $nativeReadbacksPassed
    wp1051_native_readback_pairs = $readbacks.Count
    wp1051_native_readback_capture_epochs = $captureEpochs
    wp1051_actor_frame_pairs_passed = $framePairsPassed
    wp1051_actor_frame_epochs_verified = `
        [uint32]$frameVerification.verified_epochs
    wp1051_distinct_present_frames = `
        [uint32]$frameVerification.distinct_present_frames
    wp1051_distinct_absent_frames = `
        [uint32]$frameVerification.distinct_absent_frames
    wp1051_gameplay_present_markers = $gameplayPresentCount
    wp1051_actor_suppression_markers = $suppressionCount
    wp1051_clean_runtime_passed = $cleanRuntimePassed
    wp1051_stock_server_preserved = [bool]$result.stock_server_preserved
    wp1051_sustained_exterior_actor_visible_in_rpcs3 = $framePairsPassed
    wp1051_physical_ps3_evidence = $false
    wp1051_gate_passed = $gatePassed
    wp1051_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP1051_SUSTAINED_EXTERIOR_ACTOR base={0} anchor={1} ' +
    'auth={2}/{3} applied={4}/6 readbacks={5}/2 pixels={6}/2 ' +
    'presents={7} suppressed={8} clean={9} server_preserved={10} ' +
    'gate={11}') -f
    [int]$basePassed,
    [int]($anchorUpdatesPassed -and $anchorEndedPassed),
    $guestAccountGuiCount,
    $anchorAccountGuiCount,
    $sustainedUpdates.Count,
    $readbacks.Count,
    [uint32]$frameVerification.verified_epochs,
    $gameplayPresentCount,
    $suppressionCount,
    [int]$cleanRuntimePassed,
    [int][bool]$result.stock_server_preserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
