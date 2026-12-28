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
    'run-owned-goty-tes3mp-nif-reader-parse-substage-trace-rpcs3-wp1045.ps1'
$expectedEbootSha256 = `
    'ec9a28d38da3fc653e4460839be89b9213b3ad51818133c6a41a025ec6790f57'
$expectedStageResultSha256 = `
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
$expectedStageManifestSha256 = `
    '9257c29cfd3a04aa7d2513c80eeb9c16110fd88e55d21c2a320d368281bb857d'
$expectedSourceResultSha256 = `
    '9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb'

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
    throw 'WP-1046 requires the exact behavior-preserving trace EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1046 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$parentSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
$sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
$stageMatched = $stage.work_package -eq 'WP-1046' `
    -and $stage.source_work_package -eq 'WP-1045' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.production_behavior_changed `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
    -and (Test-Path -LiteralPath $parentSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $sentinel -PathType Leaf) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1046 requires the exact NiKeyframeData read substage trace stage'
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-StageResult', $StageResult,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-AnchorExe', $AnchorExe,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-DerivedWp1046Stage'
)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf) `
        -or -not (Test-Path -LiteralPath $ttyPath -PathType Leaf)) {
    throw 'WP-1046 inherited evidence is incomplete'
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = [string](Get-Content -LiteralPath $ttyPath -Raw)

$rawAnchor = 'OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER ' +
    'schema=1 ref=player event=before layer=raw_storage_allocation '
$rawAnchorCount = [regex]::Matches(
    $ttyText, [regex]::Escape($rawAnchor)).Count
$rawAnchorIndex = $ttyText.IndexOf($rawAnchor, [StringComparison]::Ordinal)
$remoteText = if ($rawAnchorCount -eq 1 -and $rawAnchorIndex -ge 0) {
    $ttyText.Substring($rawAnchorIndex)
} else { '' }

$tracePattern = [regex]::new(
    'OPENMW_PS3_WP1046_NI_KEYFRAME_DATA_READ_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'index=(?<index>[0-9]+) memory_result=(?<result>-?[0-9]+) ' +
    'total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$records = @($tracePattern.Matches($remoteText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Substage = $_.Groups['substage'].Value
        Index = [uint64]$_.Groups['index'].Value
        MemoryResult = [int]$_.Groups['result'].Value
        Total = [uint64]$_.Groups['total'].Value
        Available = [uint64]$_.Groups['available'].Value
        Exception = $_.Groups['exception'].Value
    }
})
$sequence = @($records | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Substage
})
$detailedSequence = @($records | ForEach-Object {
    '{0}:{1}:{2}' -f $_.Event, $_.Substage, $_.Index
})
$checkpointRecords = @($records | Where-Object Event -eq 'checkpoint')
$exceptionRecords = @($records | Where-Object Event -eq 'exception')
$knownSubstages = @(
    'read_begin', 'rotations_alloc_before', 'rotations_alloc_ready',
    'rotations_read_before', 'rotations_read_ready', 'xyz_axis_order_before',
    'xyz_axis_order_ready', 'xyz_alloc_before', 'xyz_alloc_ready',
    'x_rotation_read_before', 'x_rotation_read_ready',
    'y_rotation_read_before', 'y_rotation_read_ready',
    'z_rotation_read_before', 'z_rotation_read_ready',
    'translations_alloc_before', 'translations_alloc_ready',
    'translations_read_before', 'translations_read_ready',
    'scales_alloc_before', 'scales_alloc_ready', 'scales_read_before',
    'scales_read_ready', 'read_complete')
$nextSubstages = @{
    read_begin = @('rotations_alloc_before')
    rotations_alloc_before = @('rotations_alloc_ready')
    rotations_alloc_ready = @('rotations_read_before')
    rotations_read_before = @('rotations_read_ready')
    rotations_read_ready = @('xyz_axis_order_before', 'translations_alloc_before')
    xyz_axis_order_before = @('xyz_axis_order_ready')
    xyz_axis_order_ready = @('xyz_alloc_before')
    xyz_alloc_before = @('xyz_alloc_ready')
    xyz_alloc_ready = @('x_rotation_read_before')
    x_rotation_read_before = @('x_rotation_read_ready')
    x_rotation_read_ready = @('y_rotation_read_before')
    y_rotation_read_before = @('y_rotation_read_ready')
    y_rotation_read_ready = @('z_rotation_read_before')
    z_rotation_read_before = @('z_rotation_read_ready')
    z_rotation_read_ready = @('translations_alloc_before')
    translations_alloc_before = @('translations_alloc_ready')
    translations_alloc_ready = @('translations_read_before')
    translations_read_before = @('translations_read_ready')
    translations_read_ready = @('scales_alloc_before')
    scales_alloc_before = @('scales_alloc_ready')
    scales_alloc_ready = @('scales_read_before')
    scales_read_before = @('scales_read_ready')
    scales_read_ready = @('read_complete')
}
$orderedCheckpointPath = $checkpointRecords.Count -gt 0 `
    -and $checkpointRecords[0].Substage -eq 'read_begin' `
    -and @($checkpointRecords | Where-Object {
        $_.Substage -notin $knownSubstages
    }).Count -eq 0 `
    -and @($checkpointRecords | Where-Object { $_.Index -ne 95 }).Count -eq 0
for ($index = 1; $orderedCheckpointPath -and $index -lt $checkpointRecords.Count; `
        $index++) {
    $previous = $checkpointRecords[$index - 1]
    $current = $checkpointRecords[$index]
    if ($current.Substage -notin $nextSubstages[$previous.Substage]) {
        $orderedCheckpointPath = $false
        break
    }
}
$lastCheckpoint = if ($checkpointRecords.Count -gt 0) {
    $checkpointRecords[-1]
} else { $null }
$escapingRecords = @($exceptionRecords | Where-Object Exception -eq 'escaping')
$throwingSubstage = if ($escapingRecords.Count -eq 1) {
    $escapingRecords[0].Substage
} else { '' }
$parentTracePreserved = `
    [bool]$result.nif_reader_parse_internal_substage_identified `
    -and $result.nif_reader_parse_throwing_substage -eq 'record_read_before' `
    -and $result.nif_reader_parse_throwing_index -eq 95 `
    -and $result.nif_reader_parse_record_count -eq 104 `
    -and $result.nif_reader_parse_throwing_type -eq 'NiKeyframeData' `
    -and $result.nif_reader_parse_unwind_marker -eq 'escaping' `
    -and $result.nif_reader_parse_outer_exception -eq 'std::bad_alloc'
$answered = $rawAnchorCount -eq 1 `
    -and $orderedCheckpointPath `
    -and $exceptionRecords.Count -eq 1 `
    -and $escapingRecords.Count -eq 1 `
    -and $records[-1].Event -eq 'exception' `
    -and $null -ne $lastCheckpoint `
    -and $throwingSubstage -eq $lastCheckpoint.Substage `
    -and $escapingRecords[0].Index -eq $lastCheckpoint.Index `
    -and $escapingRecords[0].Index -eq 95 `
    -and @($records | Where-Object MemoryResult -ne 0).Count -eq 0 `
    -and $parentTracePreserved
$availableBefore = if ($null -ne $lastCheckpoint) {
    [uint64]$lastCheckpoint.Available
} else { 0 }
$availableAtException = if ($escapingRecords.Count -eq 1) {
    [uint64]$escapingRecords[0].Available
} else { 0 }
$availableDelta = [int64]$availableAtException - [int64]$availableBefore
$diagnosticGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp1045_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1046'
$fields = [ordered]@{
    wp1045_runner_exit_code = $baseExitCode
    exact_wp1046_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1045 = @(
        'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1046 trace image',
        'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled')
    ni_keyframe_data_read_remote_scope_anchor_count = $rawAnchorCount
    ni_keyframe_data_read_substage_trace_record_count = $records.Count
    ni_keyframe_data_read_substage_sequence = $sequence
    ni_keyframe_data_read_substage_detailed_sequence = $detailedSequence
    ni_keyframe_data_read_substage_ordered_path_passed = $orderedCheckpointPath
    ni_keyframe_data_read_throwing_substage = $throwingSubstage
    ni_keyframe_data_read_throwing_index = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Index } else { 0 })
    ni_keyframe_data_read_unwind_marker = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Exception } else { '' })
    ni_keyframe_data_read_parent_throwing_substage = `
        $result.nif_reader_parse_throwing_substage
    ni_keyframe_data_read_outer_exception = `
        $result.nif_reader_parse_outer_exception
    ni_keyframe_data_read_available_before_bytes = $availableBefore
    ni_keyframe_data_read_available_at_exception_bytes = $availableAtException
    ni_keyframe_data_read_available_delta_bytes = $availableDelta
    ni_keyframe_data_read_internal_substage_identified = $answered
    behavior_changing_deep_telemetry_active = $false
    production_policy_changed = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp1046_diagnostic_gate_passed = $diagnosticGatePassed
    wp1046_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and [bool]$result.exterior_actor_render_gate_passed
    wp1046_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $diagnosticGatePassed
$result | ConvertTo-Json -Depth 6 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1046_TES3MP_NI_KEYFRAME_DATA_READ_SUBSTAGE stage={0} ' +
    'wp1045={1} records={2} ordered={3} throwing_substage={4} ' +
    'index={5} before={6} exception={7} server={8} gate={9}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1045_diagnostic_gate_passed,
    $records.Count,
    [int]$orderedCheckpointPath,
    $throwingSubstage,
    $(if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Index } else { 0 }),
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
