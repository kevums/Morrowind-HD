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
    [switch] $ReuseEvidence,
    [switch] $DerivedWp1046Stage,
    [switch] $DerivedWp1047Stage,
    [switch] $DerivedWp1047V2Stage
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-tes3mp-keyframe-get-substage-trace-rpcs3-wp1044.ps1'
$expectedEbootSha256 = if ($DerivedWp1047V2Stage) {
    'bfdff15428f773f84458eb3d427b4e2959845a330a614a2af24e0daea45a79ba'
} elseif ($DerivedWp1047Stage) {
    '311a7244ac66d8b98a1a3491c1d364fdcd9815e8cc4c24943b09b889d5175958'
} elseif ($DerivedWp1046Stage) {
    'ec9a28d38da3fc653e4460839be89b9213b3ad51818133c6a41a025ec6790f57'
} else {
    'f5a55691061c701a50aacc4b1dfa075bc9d7c3dc43d3954b785b1f8170238684'
}
$expectedStageResultSha256 = if ($DerivedWp1047V2Stage) {
    'a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef'
} elseif ($DerivedWp1047Stage) {
    '115f0f9554ba2efb3256eafff61f2e64fb0ab2312aae8bdfd883c64b129ba243'
} elseif ($DerivedWp1046Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} else {
    '9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb'
}
$expectedStageManifestSha256 = if ($DerivedWp1047V2Stage) {
    '846af81b676fdcb34d47d32ace209cf8aff8d48ccc264ed811886bbf2364e0b5'
} elseif ($DerivedWp1047Stage) {
    '2e249023a08919dc10d5749f1994a906188deeda613f275b1c333ee4ec994c68'
} elseif ($DerivedWp1046Stage) {
    '9257c29cfd3a04aa7d2513c80eeb9c16110fd88e55d21c2a320d368281bb857d'
} else {
    '3df2e8a43239bce29e561c4998eaab09a7694bed584e81670e4a65c287383a14'
}
$expectedSourceResultSha256 = if ($DerivedWp1047V2Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} elseif ($DerivedWp1047Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} elseif ($DerivedWp1046Stage) {
    '9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb'
} else {
    'c9154bd24357e2ef4f80bf0a7aef035f81001ef1d153c44f85b21ded73730fdb'
}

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
    throw 'WP-1045 requires the exact behavior-preserving trace EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1045 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$parentSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1044-keyframe-get-substage-trace.enabled'
$sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
$derivedSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
$derivedWp1047Sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1047-vector3-key-map-read-substage-trace.enabled'
$stageMatched = $stage.work_package -eq $(
        if ($DerivedWp1047V2Stage) { 'WP-1047' }
        elseif ($DerivedWp1047Stage) { 'WP-1047' }
        elseif ($DerivedWp1046Stage) { 'WP-1046' }
        else { 'WP-1045' }) `
    -and $stage.source_work_package -eq $(
        if ($DerivedWp1047V2Stage) { 'WP-1046' }
        elseif ($DerivedWp1047Stage) { 'WP-1046' }
        elseif ($DerivedWp1046Stage) { 'WP-1045' }
        else { 'WP-1044' }) `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.production_behavior_changed `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
    -and (Test-Path -LiteralPath $parentSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $sentinel -PathType Leaf) `
    -and (-not ($DerivedWp1046Stage -or $DerivedWp1047Stage `
            -or $DerivedWp1047V2Stage) `
        -or (Test-Path -LiteralPath $derivedSentinel -PathType Leaf)) `
    -and (-not ($DerivedWp1047Stage -or $DerivedWp1047V2Stage) `
        -or (Test-Path -LiteralPath $derivedWp1047Sentinel -PathType Leaf)) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1045 requires the exact NIF reader parse substage trace stage'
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
    $(if ($DerivedWp1047V2Stage) { '-DerivedWp1047V2Stage' }
      elseif ($DerivedWp1047Stage) { '-DerivedWp1047Stage' }
      elseif ($DerivedWp1046Stage) { '-DerivedWp1046Stage' }
      else { '-DerivedWp1045Stage' })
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
    throw 'WP-1045 inherited evidence is incomplete'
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
    'OPENMW_PS3_WP1045_NIF_READER_PARSE_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'index=(?<index>[0-9]+) count=(?<count>[0-9]+) type=(?<type>[^\s]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$records = @($tracePattern.Matches($remoteText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Substage = $_.Groups['substage'].Value
        Index = [uint64]$_.Groups['index'].Value
        Count = [uint64]$_.Groups['count'].Value
        Type = $_.Groups['type'].Value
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
    '{0}:{1}:{2}:{3}' -f $_.Event, $_.Substage, $_.Index, $_.Type
})
$checkpointRecords = @($records | Where-Object Event -eq 'checkpoint')
$exceptionRecords = @($records | Where-Object Event -eq 'exception')
$knownSubstages = @(
    'parse_begin', 'hash_ready', 'nif_stream_ready', 'header_ready',
    'record_count_ready', 'records_reserve_before', 'records_reserve_ready',
    'record_begin', 'record_type_ready', 'record_alloc_ready',
    'record_read_before', 'record_read_ready', 'records_ready', 'roots_ready',
    'post_before', 'post_ready', 'parse_complete')
$nextSubstages = @{
    parse_begin = @('hash_ready')
    hash_ready = @('nif_stream_ready')
    nif_stream_ready = @('header_ready')
    header_ready = @('record_count_ready')
    record_count_ready = @('records_reserve_before')
    records_reserve_before = @('records_reserve_ready')
    records_reserve_ready = @('record_begin', 'records_ready')
    record_begin = @('record_type_ready')
    record_type_ready = @('record_alloc_ready')
    record_alloc_ready = @('record_read_before')
    record_read_before = @('record_read_ready')
    record_read_ready = @('record_begin', 'records_ready')
    records_ready = @('roots_ready')
    roots_ready = @('post_before')
    post_before = @('post_ready')
    post_ready = @('parse_complete')
}
$orderedCheckpointPath = $checkpointRecords.Count -gt 0 `
    -and $checkpointRecords[0].Substage -eq 'parse_begin' `
    -and @($checkpointRecords | Where-Object {
        $_.Substage -notin $knownSubstages
    }).Count -eq 0
$recordSubstages = @(
    'record_begin', 'record_type_ready', 'record_alloc_ready',
    'record_read_before', 'record_read_ready')
for ($index = 1; $orderedCheckpointPath -and $index -lt $checkpointRecords.Count; `
        $index++) {
    $previous = $checkpointRecords[$index - 1]
    $current = $checkpointRecords[$index]
    if ($current.Substage -notin $nextSubstages[$previous.Substage]) {
        $orderedCheckpointPath = $false
        break
    }
    if ($current.Substage -in $recordSubstages) {
        if ($current.Count -eq 0 -or $current.Index -ge $current.Count) {
            $orderedCheckpointPath = $false
            break
        }
        if ($previous.Substage -eq 'record_read_ready') {
            if ($current.Substage -ne 'record_begin' `
                    -or $current.Index -ne $previous.Index + 1 `
                    -or $current.Count -ne $previous.Count) {
                $orderedCheckpointPath = $false
                break
            }
        } elseif ($previous.Substage -in $recordSubstages `
                -and ($current.Index -ne $previous.Index `
                    -or $current.Count -ne $previous.Count)) {
            $orderedCheckpointPath = $false
            break
        }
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
    $result.keyframe_get_throwing_substage -eq 'reader_parse_before' `
    -and $result.keyframe_get_unwind_marker -eq 'escaping' `
    -and $result.keyframe_get_outer_exception -eq 'std::bad_alloc'
$answered = $rawAnchorCount -eq 1 `
    -and $orderedCheckpointPath `
    -and $exceptionRecords.Count -eq 1 `
    -and $escapingRecords.Count -eq 1 `
    -and $records[-1].Event -eq 'exception' `
    -and $null -ne $lastCheckpoint `
    -and $throwingSubstage -eq $lastCheckpoint.Substage `
    -and $escapingRecords[0].Index -eq $lastCheckpoint.Index `
    -and $escapingRecords[0].Count -eq $lastCheckpoint.Count `
    -and $escapingRecords[0].Type -eq $lastCheckpoint.Type `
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
    -and [bool]$result.wp1044_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1045'
$fields = [ordered]@{
    wp1044_runner_exit_code = $baseExitCode
    exact_wp1045_trace_stage_reused = $stageMatched `
        -and -not ($DerivedWp1046Stage -or $DerivedWp1047Stage `
            -or $DerivedWp1047V2Stage)
    derived_wp1046_trace_stage_reused = $stageMatched -and $DerivedWp1046Stage
    derived_wp1047_trace_stage_reused = $stageMatched -and $DerivedWp1047Stage
    derived_wp1047_v2_trace_stage_reused = $stageMatched -and $DerivedWp1047V2Stage
    stage_payload_changes_from_wp1044 = $(if ($DerivedWp1047V2Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 v2 trace image',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1047Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 trace image',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1046Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1046 trace image',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled')
    } else {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1045 trace image',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled')
    })
    nif_reader_parse_remote_scope_anchor_count = $rawAnchorCount
    nif_reader_parse_substage_trace_record_count = $records.Count
    nif_reader_parse_substage_sequence = $sequence
    nif_reader_parse_substage_detailed_sequence = $detailedSequence
    nif_reader_parse_substage_ordered_path_passed = $orderedCheckpointPath
    nif_reader_parse_throwing_substage = $throwingSubstage
    nif_reader_parse_throwing_index = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Index } else { 0 })
    nif_reader_parse_record_count = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Count } else { 0 })
    nif_reader_parse_throwing_type = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Type } else { '' })
    nif_reader_parse_unwind_marker = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Exception } else { '' })
    nif_reader_parse_parent_throwing_substage = $result.keyframe_get_throwing_substage
    nif_reader_parse_outer_exception = $result.keyframe_get_outer_exception
    nif_reader_parse_available_before_bytes = $availableBefore
    nif_reader_parse_available_at_exception_bytes = $availableAtException
    nif_reader_parse_available_delta_bytes = $availableDelta
    nif_reader_parse_internal_substage_identified = $answered
    behavior_changing_deep_telemetry_active = $false
    production_policy_changed = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp1045_diagnostic_gate_passed = $diagnosticGatePassed
    wp1045_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and [bool]$result.exterior_actor_render_gate_passed
    wp1045_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1045_TES3MP_NIF_READER_PARSE_SUBSTAGE stage={0} ' +
    'wp1044={1} records={2} ordered={3} throwing_substage={4} ' +
    'index={5} count={6} type={7} before={8} exception={9} ' +
    'server={10} gate={11}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1044_diagnostic_gate_passed,
    $records.Count,
    [int]$orderedCheckpointPath,
    $throwingSubstage,
    $(if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Index } else { 0 }),
    $(if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Count } else { 0 }),
    $(if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Type } else { '' }),
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
