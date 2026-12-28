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
    'bfdff15428f773f84458eb3d427b4e2959845a330a614a2af24e0daea45a79ba'
$expectedStageResultSha256 = `
    'a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef'
$expectedStageManifestSha256 = `
    '846af81b676fdcb34d47d32ace209cf8aff8d48ccc264ed811886bbf2364e0b5'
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
    '-DerivedWp1047V2Stage'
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
    'OPENMW_PS3_WP1047_KEY_MAP_READ_SUBSTAGE schema=2 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'scope=(?<scope>[0-9]+) map=(?<map>[a-z_]+) count=(?<count>[0-9]+) ' +
    'interpolation=(?<interpolation>[0-9]+) ' +
    'element_bytes=(?<element_bytes>[0-9]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$records = @($tracePattern.Matches($remoteText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Substage = $_.Groups['substage'].Value
        Scope = [uint64]$_.Groups['scope'].Value
        Map = $_.Groups['map'].Value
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
    '{0}:{1}:scope={2}:map={3}:count={4}:interpolation={5}:element_bytes={6}' -f `
        $_.Event, $_.Substage, $_.Scope, $_.Map, $_.Count, $_.Interpolation,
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
    $scopeOrdered = $checkpoints.Count -gt 0 `
        -and $checkpoints[0].Substage -eq 'read_begin' `
        -and @($checkpoints | Where-Object {
            $_.Substage -notin $knownSubstages
        }).Count -eq 0 `
        -and @($scopeRecords | Where-Object {
            $_.Scope -ne [uint64]$group.Name
        }).Count -eq 0 `
        -and @($scopeRecords | Where-Object {
            $_.Map -ne $scopeRecords[0].Map
        }).Count -eq 0 `
        -and $scopeRecords[0].Map -in @(
            'rotations', 'x_rotations', 'y_rotations', 'z_rotations',
            'translations', 'scales') `
        -and @($scopeRecords | Where-Object ElementBytes -le 0).Count -eq 0 `
        -and @($scopeRecords | Where-Object Event -ne 'checkpoint').Count -eq 0 `
        -and @($scopeRecords | Where-Object Exception -ne 'none').Count -eq 0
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
    $orderedScopePaths = $orderedScopePaths -and $scopeOrdered
    $scopeSummaries += [pscustomobject]@{
        Scope = [uint64]$group.Name
        Map = $scopeRecords[0].Map
        ElementBytes = $scopeRecords[0].ElementBytes
        Records = $scopeRecords.Count
        Checkpoints = $checkpoints.Count
        Ordered = $scopeOrdered
        Complete = $null -ne $lastCheckpoint `
            -and $lastCheckpoint.Substage -in @('empty', 'read_complete')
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
$incompleteScopes = @($scopeSummaries | Where-Object Complete -eq $false)
$scopeIdsSequential = $scopeSummaries.Count -gt 0
for ($index = 0; $scopeIdsSequential -and $index -lt $scopeSummaries.Count; $index++) {
    if ($scopeSummaries[$index].Scope -ne [uint64]($index + 1)) {
        $scopeIdsSequential = $false
    }
}
$failingScope = if ($incompleteScopes.Count -eq 1) {
    $incompleteScopes[0]
} else { $null }
$failingRecord = if ($null -ne $failingScope) {
    @($records | Where-Object Scope -eq $failingScope.Scope)[-1]
} else { $null }
$throwingSubstage = if ($null -ne $failingScope) {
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
    -and $scopeIdsSequential `
    -and $scopeSummaries.Count -gt 0 `
    -and $incompleteScopes.Count -eq 1 `
    -and $exceptionRecords.Count -eq 0 `
    -and $null -ne $failingScope `
    -and $failingScope.Scope -eq $scopeSummaries[-1].Scope `
    -and $failingRecord.Scope -eq $records[-1].Scope `
    -and $throwingSubstage -notin @('empty', 'read_complete') `
    -and @($records | Where-Object MemoryResult -ne 0).Count -eq 0 `
    -and $parentTracePreserved
$availableBefore = if ($null -ne $failingScope) {
    [uint64]$failingRecord.Available
} else { 0 }
$availableAtException = if ($parentTracePreserved) {
    [uint64]$result.nif_reader_parse_available_at_exception_bytes
} else { 0 }
$availableDelta = [int64]$availableAtException - [int64]$availableBefore
$requestedElementBytes = if ($null -ne $failingScope) {
    [uint64]$failingRecord.Count * [uint64]$failingRecord.ElementBytes
} else { 0 }
$diagnosticGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp1045_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1047'
$fields = [ordered]@{
    wp1045_runner_exit_code = $baseExitCode
    exact_wp1047_v2_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1046 = @(
        'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 v2 trace image',
        'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    key_map_read_trace_schema_version = 2
    key_map_read_remote_scope_anchor_count = $rawAnchorCount
    key_map_read_scope_count = $scopeSummaries.Count
    key_map_read_complete_scope_count = `
        @($scopeSummaries | Where-Object Complete -eq $true).Count
    key_map_read_incomplete_scope_count = $incompleteScopes.Count
    key_map_read_scope_ids_sequential = $scopeIdsSequential
    key_map_read_scope_summaries = $scopeSummaries
    key_map_read_substage_trace_record_count = $records.Count
    key_map_read_substage_sequence = $sequence
    key_map_read_substage_detailed_sequence = $detailedSequence
    key_map_read_ordered_scope_paths_passed = $orderedScopePaths
    key_map_read_throwing_map = $(
        if ($null -ne $failingRecord) { $failingRecord.Map } else { '' })
    key_map_read_throwing_substage = $throwingSubstage
    key_map_read_throwing_scope = $(
        if ($null -ne $failingRecord) { $failingRecord.Scope } else { 0 })
    key_map_read_key_count = $(
        if ($null -ne $failingRecord) { $failingRecord.Count } else { 0 })
    key_map_read_interpolation = $(
        if ($null -ne $failingRecord) { $failingRecord.Interpolation } else { 0 })
    key_map_read_element_bytes = $(
        if ($null -ne $failingRecord) { $failingRecord.ElementBytes } else { 0 })
    key_map_read_requested_element_bytes = $requestedElementBytes
    key_map_read_inference_method = `
        'last_incomplete_scope_before_parent_bad_alloc'
    key_map_read_parent_throwing_substage = `
        $result.nif_reader_parse_throwing_substage
    key_map_read_parent_throwing_index = `
        $result.nif_reader_parse_throwing_index
    key_map_read_outer_exception = `
        $result.nif_reader_parse_outer_exception
    key_map_read_available_before_bytes = $availableBefore
    key_map_read_available_at_exception_bytes = $availableAtException
    key_map_read_available_delta_bytes = $availableDelta
    key_map_read_internal_substage_identified = $answered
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

Write-Output (('WP1047_TES3MP_KEY_MAP_READ_SUBSTAGE_V2 stage={0} ' +
    'wp1045={1} records={2} scopes={3} ordered={4} throwing_substage={5} ' +
    'map={6} scope={7} count={8} interpolation={9} element_bytes={10} before={11} ' +
    'exception={12} server={13} gate={14}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1045_diagnostic_gate_passed,
    $records.Count,
    $scopeSummaries.Count,
    [int]$orderedScopePaths,
    $throwingSubstage,
    $(if ($null -ne $failingRecord) { $failingRecord.Map } else { '' }),
    $(if ($null -ne $failingRecord) { $failingRecord.Scope } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.Count } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.Interpolation } else { 0 }),
    $(if ($null -ne $failingRecord) { $failingRecord.ElementBytes } else { 0 }),
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
