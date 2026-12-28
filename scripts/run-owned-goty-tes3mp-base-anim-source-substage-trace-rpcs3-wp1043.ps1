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
    [switch] $DerivedWp1044Stage,
    [switch] $DerivedWp1045Stage,
    [switch] $DerivedWp1046Stage,
    [switch] $DerivedWp1047Stage,
    [switch] $DerivedWp1047V2Stage
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-wp1042.ps1'
$expectedEbootSha256 = if ($DerivedWp1047V2Stage) {
    'bfdff15428f773f84458eb3d427b4e2959845a330a614a2af24e0daea45a79ba'
} elseif ($DerivedWp1047Stage) {
    '311a7244ac66d8b98a1a3491c1d364fdcd9815e8cc4c24943b09b889d5175958'
} elseif ($DerivedWp1046Stage) {
    'ec9a28d38da3fc653e4460839be89b9213b3ad51818133c6a41a025ec6790f57'
} elseif ($DerivedWp1045Stage) {
    'f5a55691061c701a50aacc4b1dfa075bc9d7c3dc43d3954b785b1f8170238684'
} elseif ($DerivedWp1044Stage) {
    '64893740a99cceb31086b0dfba2126c71a03235123592c0c743615af78b665e1'
} else {
    '47d661fd7f541043f405f0baf075e8d1d694e14a3181895af3233dd3a23ef809'
}
$expectedStageResultSha256 = if ($DerivedWp1047V2Stage) {
    'a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef'
} elseif ($DerivedWp1047Stage) {
    '115f0f9554ba2efb3256eafff61f2e64fb0ab2312aae8bdfd883c64b129ba243'
} elseif ($DerivedWp1046Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} elseif ($DerivedWp1045Stage) {
    '9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb'
} elseif ($DerivedWp1044Stage) {
    'c9154bd24357e2ef4f80bf0a7aef035f81001ef1d153c44f85b21ded73730fdb'
} else {
    'c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4'
}
$expectedStageManifestSha256 = if ($DerivedWp1047V2Stage) {
    '846af81b676fdcb34d47d32ace209cf8aff8d48ccc264ed811886bbf2364e0b5'
} elseif ($DerivedWp1047Stage) {
    '2e249023a08919dc10d5749f1994a906188deeda613f275b1c333ee4ec994c68'
} elseif ($DerivedWp1046Stage) {
    '9257c29cfd3a04aa7d2513c80eeb9c16110fd88e55d21c2a320d368281bb857d'
} elseif ($DerivedWp1045Stage) {
    '3df2e8a43239bce29e561c4998eaab09a7694bed584e81670e4a65c287383a14'
} elseif ($DerivedWp1044Stage) {
    'a3dbeef55d6fa3ce60d9f2d02a4f2d815eaddceda50a1910dd941c39a469c58b'
} else {
    '87e8b3a9a42f77028a20fcace2e9bb40491459966953e217bcae303fa7d51da9'
}
$expectedSourceResultSha256 = if ($DerivedWp1047V2Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} elseif ($DerivedWp1047Stage) {
    '3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3'
} elseif ($DerivedWp1046Stage) {
    '9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb'
} elseif ($DerivedWp1045Stage) {
    'c9154bd24357e2ef4f80bf0a7aef035f81001ef1d153c44f85b21ded73730fdb'
} elseif ($DerivedWp1044Stage) {
    'c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4'
} else {
    '9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88'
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
    throw 'WP-1043 requires the exact behavior-preserving trace EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1043 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1043-base-anim-source-substage-trace.enabled'
$derivedSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1044-keyframe-get-substage-trace.enabled'
$wp1045Sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
$wp1046Sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
$wp1047Sentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1047-vector3-key-map-read-substage-trace.enabled'
$stageMatched = $stage.work_package -eq $(if ($DerivedWp1047V2Stage) {
        'WP-1047'
    } elseif ($DerivedWp1047Stage) {
        'WP-1047'
    } elseif ($DerivedWp1046Stage) {
        'WP-1046'
    } elseif ($DerivedWp1045Stage) {
        'WP-1045'
    } elseif ($DerivedWp1044Stage) { 'WP-1044' } else { 'WP-1043' }) `
    -and $stage.source_work_package -eq $(
        if ($DerivedWp1047V2Stage) { 'WP-1046' }
        elseif ($DerivedWp1047Stage) { 'WP-1046' }
        elseif ($DerivedWp1046Stage) { 'WP-1045' }
        elseif ($DerivedWp1045Stage) { 'WP-1044' }
        elseif ($DerivedWp1044Stage) { 'WP-1043' } else { 'WP-1042' }) `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.production_behavior_changed `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
    -and (Test-Path -LiteralPath $sentinel -PathType Leaf) `
    -and (-not $DerivedWp1044Stage `
        -or (Test-Path -LiteralPath $derivedSentinel -PathType Leaf)) `
    -and (-not ($DerivedWp1045Stage -or $DerivedWp1046Stage `
            -or $DerivedWp1047Stage -or $DerivedWp1047V2Stage) `
        -or ((Test-Path -LiteralPath $derivedSentinel -PathType Leaf) `
            -and (Test-Path -LiteralPath $wp1045Sentinel -PathType Leaf))) `
    -and (-not ($DerivedWp1046Stage -or $DerivedWp1047Stage `
            -or $DerivedWp1047V2Stage) `
        -or (Test-Path -LiteralPath $wp1046Sentinel -PathType Leaf)) `
    -and (-not ($DerivedWp1047Stage -or $DerivedWp1047V2Stage) `
        -or (Test-Path -LiteralPath $wp1047Sentinel -PathType Leaf)) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1043 requires the exact base animation-source trace stage'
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
        elseif ($DerivedWp1045Stage) { '-DerivedWp1045Stage' }
        elseif ($DerivedWp1044Stage) { '-DerivedWp1044Stage' }
        else { '-DerivedWp1043Stage' })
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
    throw 'WP-1043 inherited evidence is incomplete'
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
    'OPENMW_PS3_WP1043_BASE_ANIM_SOURCE_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$records = @($tracePattern.Matches($remoteText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Substage = $_.Groups['substage'].Value
        MemoryResult = [int]$_.Groups['result'].Value
        Total = [uint64]$_.Groups['total'].Value
        Available = [uint64]$_.Groups['available'].Value
        Exception = $_.Groups['exception'].Value
    }
})
$sequence = @($records | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Substage
})
$checkpointRecords = @($records | Where-Object Event -eq 'checkpoint')
$exceptionRecords = @($records | Where-Object Event -eq 'exception')
$knownSubstages = @(
    'add_source_begin',
    'keyframe_path_ready',
    'single_source_before',
    'single_begin',
    'vfs_exists_ready',
    'anim_source_alloc_before',
    'anim_source_alloc_ready',
    'keyframe_get_before',
    'keyframe_get_ready',
    'keyframe_validated',
    'controller_clones_before',
    'controller_clones_ready',
    'source_list_ready',
    'group_index_before',
    'group_index_ready',
    'controller_sources_before',
    'controller_sources_ready',
    'accumulation_before',
    'accumulation_ready',
    'blend_rules_before',
    'blend_rules_ready',
    'single_complete',
    'single_source_ready',
    'additional_sources_before',
    'additional_sources_ready',
    'add_source_complete')
$checkpointIndexes = @($checkpointRecords | ForEach-Object {
    [array]::IndexOf($knownSubstages, $_.Substage)
})
$orderedCheckpointPath = $checkpointRecords.Count -gt 0 `
    -and $checkpointRecords[0].Substage -eq 'add_source_begin' `
    -and @($checkpointIndexes | Where-Object { $_ -lt 0 }).Count -eq 0
for ($index = 1; $orderedCheckpointPath -and $index -lt $checkpointIndexes.Count; `
        $index++) {
    if ($checkpointIndexes[$index] -le $checkpointIndexes[$index - 1]) {
        $orderedCheckpointPath = $false
    }
}
$lastCheckpoint = if ($checkpointRecords.Count -gt 0) {
    $checkpointRecords[-1]
} else { $null }
$escapingRecords = @($exceptionRecords | Where-Object Exception -eq 'escaping')
$throwingSubstage = if ($escapingRecords.Count -eq 1) {
    $escapingRecords[0].Substage
} else { '' }
$outerBadAllocPreserved = `
    $result.update_npc_base_throwing_substage -eq 'base_anim_source_before' `
    -and $result.update_npc_base_exception -eq 'std::bad_alloc'
$answered = $rawAnchorCount -eq 1 `
    -and $orderedCheckpointPath `
    -and $exceptionRecords.Count -eq 1 `
    -and $escapingRecords.Count -eq 1 `
    -and $records[-1].Event -eq 'exception' `
    -and $null -ne $lastCheckpoint `
    -and $throwingSubstage -eq $lastCheckpoint.Substage `
    -and @($records | Where-Object MemoryResult -ne 0).Count -eq 0 `
    -and $outerBadAllocPreserved
$availableBefore = if ($null -ne $lastCheckpoint) {
    [uint64]$lastCheckpoint.Available
} else { 0 }
$availableAtException = if ($escapingRecords.Count -eq 1) {
    [uint64]$escapingRecords[0].Available
} else { 0 }
$availableDelta = [int64]$availableAtException - [int64]$availableBefore
$diagnosticGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp1042_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1043'
$fields = [ordered]@{
    wp1042_runner_exit_code = $baseExitCode
    exact_wp1043_trace_stage_reused = `
        $stageMatched -and -not $DerivedWp1044Stage `
            -and -not $DerivedWp1045Stage -and -not $DerivedWp1046Stage `
            -and -not $DerivedWp1047Stage -and -not $DerivedWp1047V2Stage
    derived_wp1044_trace_stage_reused = $stageMatched -and $DerivedWp1044Stage
    derived_wp1045_trace_stage_reused = $stageMatched -and $DerivedWp1045Stage
    derived_wp1046_trace_stage_reused = $stageMatched -and $DerivedWp1046Stage
    derived_wp1047_trace_stage_reused = $stageMatched -and $DerivedWp1047Stage
    derived_wp1047_v2_trace_stage_reused = $stageMatched -and $DerivedWp1047V2Stage
    inherited_stage_payload_changes = $(if ($DerivedWp1047V2Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 v2 trace image',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1047Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 trace image',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1046Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1046 trace image',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled')
    } elseif ($DerivedWp1045Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1045 trace image',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled')
    } elseif ($DerivedWp1044Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1044 trace image',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled')
    } else {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1043 trace image',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled')
    })
    base_anim_source_remote_scope_anchor_count = $rawAnchorCount
    base_anim_source_substage_trace_record_count = $records.Count
    base_anim_source_substage_sequence = $sequence
    base_anim_source_substage_ordered_path_passed = $orderedCheckpointPath
    base_anim_source_throwing_substage = $throwingSubstage
    base_anim_source_unwind_marker = $(
        if ($escapingRecords.Count -eq 1) { $escapingRecords[0].Exception } else { '' })
    base_anim_source_outer_exception = $result.update_npc_base_exception
    base_anim_source_available_before_bytes = $availableBefore
    base_anim_source_available_at_exception_bytes = $availableAtException
    base_anim_source_available_delta_bytes = $availableDelta
    base_anim_source_internal_substage_identified = $answered
    behavior_changing_deep_telemetry_active = $false
    production_policy_changed = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp1043_diagnostic_gate_passed = $diagnosticGatePassed
    wp1043_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and [bool]$result.exterior_actor_render_gate_passed
    wp1043_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1043_TES3MP_BASE_ANIM_SOURCE_SUBSTAGE stage={0} ' +
    'wp1042={1} records={2} ordered={3} throwing_substage={4} ' +
    'before={5} exception={6} server={7} gate={8}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1042_diagnostic_gate_passed,
    $records.Count,
    [int]$orderedCheckpointPath,
    $throwingSubstage,
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
