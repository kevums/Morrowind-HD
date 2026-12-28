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
    [switch] $DerivedWp1043Stage,
    [switch] $DerivedWp1044Stage,
    [switch] $DerivedWp1045Stage,
    [switch] $DerivedWp1046Stage,
    [switch] $DerivedWp1047Stage,
    [switch] $DerivedWp1047V2Stage
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-wp1041.ps1'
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
} elseif ($DerivedWp1043Stage) {
    '47d661fd7f541043f405f0baf075e8d1d694e14a3181895af3233dd3a23ef809'
} else {
    'f0943b1cf8f3e60edcc3dfbe1603b6373d66848717fbc833b6d1dd7668645978'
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
} elseif ($DerivedWp1043Stage) {
    'c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4'
} else {
    '9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88'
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
} elseif ($DerivedWp1043Stage) {
    '87e8b3a9a42f77028a20fcace2e9bb40491459966953e217bcae303fa7d51da9'
} else {
    'dcaadb3b1b122afbc041840c8e176d0f39ea36a47176fd60382ff79f208ba5c3'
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
} elseif ($DerivedWp1043Stage) {
    '9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88'
} else {
    'b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067'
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
    throw 'WP-1042 requires the exact behavior-preserving trace EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1042 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$substageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1042-update-npc-base-substage-trace.enabled'
$derivedSubstageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1043-base-anim-source-substage-trace.enabled'
$wp1044SubstageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1044-keyframe-get-substage-trace.enabled'
$wp1045SubstageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
$wp1046SubstageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
$wp1047SubstageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1047-vector3-key-map-read-substage-trace.enabled'
$stageMatched = if ($DerivedWp1047V2Stage) {
    $stage.work_package -eq 'WP-1047' `
        -and $stage.source_work_package -eq 'WP-1046' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1044SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1045SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1046SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1047SubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1047Stage) {
    $stage.work_package -eq 'WP-1047' `
        -and $stage.source_work_package -eq 'WP-1046' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1044SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1045SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1046SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1047SubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1046Stage) {
    $stage.work_package -eq 'WP-1046' `
        -and $stage.source_work_package -eq 'WP-1045' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1044SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1045SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1046SubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1045Stage) {
    $stage.work_package -eq 'WP-1045' `
        -and $stage.source_work_package -eq 'WP-1044' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1044SubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1045SubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1044Stage) {
    $stage.work_package -eq 'WP-1044' `
        -and $stage.source_work_package -eq 'WP-1043' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $wp1044SubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1043Stage) {
    $stage.work_package -eq 'WP-1043' `
        -and $stage.source_work_package -eq 'WP-1042' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Test-Path -LiteralPath $derivedSubstageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} else {
    $stage.work_package -eq 'WP-1042' `
        -and $stage.source_work_package -eq 'WP-1041' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
}
if (-not $stageMatched) {
    throw 'WP-1042 requires the exact updateNpcBase substage trace stage'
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
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($DerivedWp1047V2Stage) {
    $arguments += '-DerivedWp1047V2Stage'
} elseif ($DerivedWp1047Stage) {
    $arguments += '-DerivedWp1047Stage'
} elseif ($DerivedWp1046Stage) {
    $arguments += '-DerivedWp1046Stage'
} elseif ($DerivedWp1045Stage) {
    $arguments += '-DerivedWp1045Stage'
} elseif ($DerivedWp1044Stage) {
    $arguments += '-DerivedWp1044Stage'
} elseif ($DerivedWp1043Stage) {
    $arguments += '-DerivedWp1043Stage'
} else {
    $arguments += '-DerivedWp1042Stage'
}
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
    throw 'WP-1042 inherited evidence is incomplete'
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
    'OPENMW_PS3_WP1042_UPDATE_NPC_BASE_SUBSTAGE schema=1 ref=player ' +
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
    'update_npc_base_begin',
    'anim_sources_cleared',
    'parts_removed',
    'actor_records_ready',
    'head_hair_paths_ready',
    'vampire_head_before',
    'vampire_head_ready',
    'default_skeleton_path_before',
    'default_skeleton_path_ready',
    'custom_model_path_ready',
    'base_keyframes_preload_before',
    'base_keyframes_preload_ready',
    'object_root_before',
    'object_root_ready',
    'update_parts_before',
    'update_parts_ready',
    'post_assembly_cache_cleared',
    'base_anim_source_before',
    'base_anim_source_ready',
    'default_anim_source_before',
    'default_anim_source_ready',
    'custom_anim_source_before',
    'custom_anim_source_ready',
    'argonian_anim_source_before',
    'argonian_anim_source_ready',
    'weapon_time_before',
    'weapon_time_ready',
    'update_npc_base_complete')
$checkpointIndexes = @($checkpointRecords | ForEach-Object {
    [array]::IndexOf($knownSubstages, $_.Substage)
})
$orderedCheckpointPath = $checkpointRecords.Count -gt 0 `
    -and $checkpointRecords[0].Substage -eq 'update_npc_base_begin' `
    -and @($checkpointIndexes | Where-Object { $_ -lt 0 }).Count -eq 0
for ($index = 1; $orderedCheckpointPath -and $index -lt $checkpointIndexes.Count; `
        $index++) {
    if ($checkpointIndexes[$index] -le $checkpointIndexes[$index - 1]) {
        $orderedCheckpointPath = $false
    }
}
$badAllocRecords = @($exceptionRecords | Where-Object Exception -eq 'std::bad_alloc')
$throwingSubstage = if ($badAllocRecords.Count -eq 1) {
    $badAllocRecords[0].Substage
} else { '' }
$lastCheckpoint = if ($checkpointRecords.Count -gt 0) {
    $checkpointRecords[-1]
} else { $null }
$answered = $rawAnchorCount -eq 1 `
    -and $orderedCheckpointPath `
    -and $exceptionRecords.Count -eq 1 `
    -and $badAllocRecords.Count -eq 1 `
    -and $records[-1].Event -eq 'exception' `
    -and $null -ne $lastCheckpoint `
    -and $throwingSubstage -eq $lastCheckpoint.Substage `
    -and @($records | Where-Object MemoryResult -ne 0).Count -eq 0
$availableBefore = if ($null -ne $lastCheckpoint) {
    [uint64]$lastCheckpoint.Available
} else { 0 }
$availableAtException = if ($badAllocRecords.Count -eq 1) {
    [uint64]$badAllocRecords[0].Available
} else { 0 }
$availableDelta = [int64]$availableAtException - [int64]$availableBefore
$diagnosticGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp1041_diagnostic_gate_passed `
    -and [bool]$result.stock_server_preserved `
    -and $stageMatched -and $answered

$result.work_package = 'WP-1042'
$fields = [ordered]@{
    wp1041_runner_exit_code = $baseExitCode
    exact_wp1042_trace_stage_reused = `
        $stageMatched -and -not $DerivedWp1043Stage -and -not $DerivedWp1044Stage `
        -and -not $DerivedWp1045Stage -and -not $DerivedWp1046Stage `
        -and -not $DerivedWp1047Stage -and -not $DerivedWp1047V2Stage
    derived_wp1043_trace_stage_reused = $stageMatched -and $DerivedWp1043Stage
    derived_wp1044_trace_stage_reused = $stageMatched -and $DerivedWp1044Stage
    derived_wp1045_trace_stage_reused = $stageMatched -and $DerivedWp1045Stage
    derived_wp1046_trace_stage_reused = $stageMatched -and $DerivedWp1046Stage
    derived_wp1047_trace_stage_reused = $stageMatched -and $DerivedWp1047Stage
    derived_wp1047_v2_trace_stage_reused = $stageMatched -and $DerivedWp1047V2Stage
    inherited_stage_payload_changes = $(if ($DerivedWp1047V2Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 v2 trace image',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1047Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 trace image',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled',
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
    } elseif ($DerivedWp1043Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1043 trace image',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled')
    } else {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1042 trace image',
            'add USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled')
    })
    update_npc_base_remote_scope_anchor_count = $rawAnchorCount
    update_npc_base_substage_trace_record_count = $records.Count
    update_npc_base_substage_sequence = $sequence
    update_npc_base_substage_ordered_path_passed = $orderedCheckpointPath
    update_npc_base_throwing_substage = $throwingSubstage
    update_npc_base_exception = $(
        if ($badAllocRecords.Count -eq 1) { $badAllocRecords[0].Exception } else { '' })
    update_npc_base_available_before_bytes = $availableBefore
    update_npc_base_available_at_exception_bytes = $availableAtException
    update_npc_base_available_delta_bytes = $availableDelta
    update_npc_base_substage_identified = $answered
    behavior_changing_deep_telemetry_active = $false
    production_policy_changed = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp1042_diagnostic_gate_passed = $diagnosticGatePassed
    wp1042_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and [bool]$result.exterior_actor_render_gate_passed
    wp1042_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1042_TES3MP_UPDATE_NPC_BASE_SUBSTAGE stage={0} ' +
    'wp1041={1} records={2} ordered={3} throwing_substage={4} ' +
    'before={5} exception={6} server={7} gate={8}') -f
    [int]$stageMatched,
    [int][bool]$result.wp1041_diagnostic_gate_passed,
    $records.Count,
    [int]$orderedCheckpointPath,
    $throwingSubstage,
    $availableBefore,
    $availableAtException,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
