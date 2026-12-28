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
    '311a7244ac66d8b98a1a3491c1d364fdcd9815e8cc4c24943b09b889d5175958'
$expectedStageResultSha256 = `
    '115f0f9554ba2efb3256eafff61f2e64fb0ab2312aae8bdfd883c64b129ba243'
$expectedStageManifestSha256 = `
    '2e249023a08919dc10d5749f1994a906188deeda613f275b1c333ee4ec994c68'
$expectedSourceResultSha256 = `
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'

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
    throw 'WP-1047 requires the exact behavior-preserving trace EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1047 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$parentSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
$parentWp1046Sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
$sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1047-vector3-key-map-read-substage-trace.enabled'
$stageMatched = $stage.work_package -eq 'WP-1047' `
    -and $stage.source_work_package -eq 'WP-1046' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.production_behavior_changed `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
    -and (Test-Path -LiteralPath $parentSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $parentWp1046Sentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $sentinel -PathType Leaf) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1047 requires the exact Vector3 key-map read substage trace stage'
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
    '-DerivedWp1047Stage'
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
    throw 'WP-1047 inherited evidence is incomplete'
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
    'OPENMW_PS3_WP1047_VECTOR3_KEY_MAP_READ_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'scope=(?<scope>[0-9]+) count=(?<count>[0-9]+) ' +
    'interpolation=(?<interpolation>[0-9]+) ' +
    'element_bytes=(?<element_bytes>[0-9]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$records = @($tracePattern.Matches($remoteText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Substage = $_.Groups['substage'].Value
        Scope = [uint64]$_.Groups['scope'].Value
        Count = [uint64]$_.Groups['count'].Value
        Interpolation = [uint64]$_.Groups['interpolation'].Value
        ElementBytes = [uint64]$_.Groups['element_bytes'].Value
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
    '{0}:{1}:scope={2}:count={3}:interpolation={4}:element_bytes={5}' -f `
        $_.Event, $_.Substage, $_.Scope, $_.Count, $_.Interpolation,
        $_.ElementBytes
})
$knownSubstages = @(
    'read_begin', 'count_before', 'count_ready', 'empty',
    'interpolation_before', 'interpolation_ready', 'reserve_before',
    'reserve_ready', 'linear_records_before', 'linear_records_ready',
    'quadratic_records_before', 'quadratic_records_ready',
    'tcb_records_before', 'tcb_records_ready', 'tcb_tangents_ready',
    'read_complete')
$nextSubstages = @{
    read_begin = @('count_before')
    count_before = @('count_ready')
    count_ready = @('empty', 'interpolation_before')
    interpolation_before = @('interpolation_ready')
    interpolation_ready = @('reserve_before')
    reserve_before = @('reserve_ready')
    reserve_ready = @('linear_records_before', 'quadratic_records_before',
        'tcb_records_before', 'read_complete')
    linear_records_before = @('linear_records_ready')
    linear_records_ready = @('read_complete')
    quadratic_records_before = @('quadratic_records_ready')
    quadratic_records_ready = @('read_complete')
    tcb_records_before = @('tcb_records_ready')
    tcb_records_ready = @('tcb_tangents_ready')
    tcb_tangents_ready = @('read_complete')
}
$scopeSummaries = @()
$orderedScopePaths = $records.Count -gt 0
foreach ($group in @($records | Group-Object Scope)) {
    $scopeRecords = @($group.Group)
    $checkpoints = @($scopeRecords | Where-Object Event -eq 'checkpoint')
    $exceptions = @($scopeRecords | Where-Object Event -eq 'exception')
    $scopeOrdered = $checkpoints.Count -gt 0 `
        -and $checkpoints[0].Substage -eq 'read_begin' `
        -and @($checkpoints | Where-Object {
            $_.Substage -notin $knownSubstages
        }).Count -eq 0 `
        -and @($scopeRecords | Where-Object {
            $_.Scope -ne [uint64]$group.Name
        }).Count -eq 0 `
        -and @($scopeRecords | Where-Object ElementBytes -ne 16).Count -eq 0 `
        -and $exceptions.Count -le 1
    for ($index = 1; $scopeOrdered -and $index -lt $checkpoints.Count; $index++) {
        $previous = $checkpoints[$index - 1]
        $current = $checkpoints[$index]
        if (-not $nextSubstages.ContainsKey($previous.Substage) `
                -or $current.Substage -notin $nextSubstages[$previous.Substage]) {
            $scopeOrdered = $false
        }
    }
    $lastCheckpoint = if ($checkpoints.Count -gt 0) {
        $checkpoints[-1]
    } else { $null }
    $terminalPassed = if ($exceptions.Count -eq 1) {
        $scopeRecords[-1].Event -eq 'exception' `
            -and $exceptions[0].Exception -eq 'escaping' `
            -and $null -ne $lastCheckpoint `
            -and $exceptions[0].Substage -eq $lastCheckpoint.Substage `
            -and $exceptions[0].Count -eq $lastCheckpoint.Count `
            -and $exceptions[0].Interpolation -eq $lastCheckpoint.Interpolation
    } else {
        $null -ne $lastCheckpoint `
            -and $lastCheckpoint.Substage -in @('empty', 'read_complete')
    }
    $scopeOrdered = $scopeOrdered -and $terminalPassed
    $orderedScopePaths = $orderedScopePaths -and $scopeOrdered
    $scopeSummaries += [pscustomobject]@{
        Scope = [uint64]$group.Name
        Records = $scopeRecords.Count
        Checkpoints = $checkpoints.Count
        Exceptions = $exceptions.Count
        Ordered = $scopeOrdered
        LastSubstage = $(if ($null -ne $lastCheckpoint) {
            $lastCheckpoint.Substage
        } else { '' })
        Count = $(if ($null -ne $lastCheckpoint) {
            $lastCheckpoint.Count
        } else { 0 })
        Interpolation = $(if ($null -ne $lastCheckpoint) {
            $lastCheckpoint.Interpolation
        } else { 0 })
    }
}
$exceptionRecords = @($records | Where-Object Event -eq 'exception')
$escapingRecords = @($exceptionRecords | Where-Object Exception -eq 'escaping')
$failingRecord = if ($escapingRecords.Count -eq 1) {
    $escapingRecords[0]
} else { $null }
$failingScopeRecords = if ($null -ne $failingRecord) {
    @($records | Where-Object Scope -eq $failingRecord.Scope)
} else { @() }
$failingCheckpoints = @($failingScopeRecords | Where-Object Event -eq 'checkpoint')
$lastFailingCheckpoint = if ($failingCheckpoints.Count -gt 0) {
    $failingCheckpoints[-1]
} else { $null }
$throwingSubstage = if ($null -ne $failingRecord) {
    $failingRecord.Substage
} else { '' }
$parentTracePreserved = `
    [bool]$result.nif_reader_parse_internal_substage_identified `
    -and $result.nif_reader_parse_throwing_substage -eq 'record_read_before' `
    -and $result.nif_reader_parse_throwing_index -gt 0 `
    -and $result.nif_reader_parse_record_count -eq 104 `
    -and $result.nif_reader_parse_throwing_type -eq 'NiKeyframeData' `
    -and $result.nif_reader_parse_unwind_marker -eq 'escaping' `
    -and $result.nif_reader_parse_outer_exception -eq 'std::bad_alloc'
$answered = $rawAnchorCount -eq 1 `
    -and $orderedScopePaths `
    -and $scopeSummaries.Count -gt 0 `
    -and $exceptionRecords.Count -eq 1 `
    -and $escapingRecords.Count -eq 1 `
    -and $records[-1].Event -eq 'exception' `
    -and $null -ne $lastFailingCheckpoint `
    -and $throwingSubstage -eq $lastFailingCheckpoint.Substage `
    -and @($records | Where-Object MemoryResult -ne 0).Count -eq 0 `
    -and $parentTracePreserved
$availableBefore = if ($null -ne $lastFailingCheckpoint) {
    [uint64]$lastFailingCheckpoint.Available
} else { 0 }
$availableAtException = if ($null -ne $failingRecord) {
    [uint64]$failingRecord.Available
} else { 0 }
$availableDelta = [int64]$availableAtException - [int64]$availableBefore
$requestedElementBytes = if ($null -ne $failingRecord) {
    [uint64]$failingRecord.Count * [uint64]$failingRecord.ElementBytes
} else { 0 }
$diagnosticGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp1045_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1047'
$fields = [ordered]@{
    wp1045_runner_exit_code = $baseExitCode
    exact_wp1047_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1046 = @(
        'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 trace image',
        'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    vector3_key_map_read_remote_scope_anchor_count = $rawAnchorCount
    vector3_key_map_read_scope_count = $scopeSummaries.Count
    vector3_key_map_read_scope_summaries = $scopeSummaries
    vector3_key_map_read_substage_trace_record_count = $records.Count
    vector3_key_map_read_substage_sequence = $sequence
    vector3_key_map_read_substage_detailed_sequence = $detailedSequence
    vector3_key_map_read_ordered_scope_paths_passed = $orderedScopePaths
    vector3_key_map_read_throwing_substage = $throwingSubstage
    vector3_key_map_read_throwing_scope = $(
        if ($null -ne $failingRecord) { $failingRecord.Scope } else { 0 })
    vector3_key_map_read_key_count = $(
        if ($null -ne $failingRecord) { $failingRecord.Count } else { 0 })
    vector3_key_map_read_interpolation = $(
        if ($null -ne $failingRecord) { $failingRecord.Interpolation } else { 0 })
    vector3_key_map_read_element_bytes = $(
        if ($null -ne $failingRecord) { $failingRecord.ElementBytes } else { 0 })
    vector3_key_map_read_requested_element_bytes = $requestedElementBytes
    vector3_key_map_read_unwind_marker = $(
        if ($null -ne $failingRecord) { $failingRecord.Exception } else { '' })
    vector3_key_map_read_parent_throwing_substage = `
        $result.nif_reader_parse_throwing_substage
    vector3_key_map_read_parent_throwing_index = `
        $result.nif_reader_parse_throwing_index
    vector3_key_map_read_outer_exception = `
        $result.nif_reader_parse_outer_exception
    vector3_key_map_read_available_before_bytes = $availableBefore
    vector3_key_map_read_available_at_exception_bytes = $availableAtException
    vector3_key_map_read_available_delta_bytes = $availableDelta
    vector3_key_map_read_internal_substage_identified = $answered
    behavior_changing_deep_telemetry_active = $false
    production_policy_changed = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp1047_diagnostic_gate_passed = $diagnosticGatePassed
    wp1047_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and [bool]$result.exterior_actor_render_gate_passed
    wp1047_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1047_TES3MP_VECTOR3_KEY_MAP_READ_SUBSTAGE stage={0} ' +
    'wp1045={1} records={2} scopes={3} ordered={4} throwing_substage={5} ' +
    'scope={6} count={7} interpolation={8} element_bytes={9} before={10} ' +
    'exception={11} server={12} gate={13}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1045_diagnostic_gate_passed,
    $records.Count,
    $scopeSummaries.Count,
    [int]$orderedScopePaths,
    $throwingSubstage,
    $(if ($null -ne $failingRecord) { $failingRecord.Scope } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.Count } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.Interpolation } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.ElementBytes } else { 0 }),
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
