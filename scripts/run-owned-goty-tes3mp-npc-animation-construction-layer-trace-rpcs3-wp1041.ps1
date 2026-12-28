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
    [switch] $DerivedWp1042Stage,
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
    'run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1'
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
} elseif ($DerivedWp1042Stage) {
    'f0943b1cf8f3e60edcc3dfbe1603b6373d66848717fbc833b6d1dd7668645978'
} else {
    'c826c935727ceaf3ae668b75f3e4dd26a08db92867aa926a66711765f929ecf8'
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
} elseif ($DerivedWp1042Stage) {
    '9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88'
} else {
    'b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067'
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
} elseif ($DerivedWp1042Stage) {
    'dcaadb3b1b122afbc041840c8e176d0f39ea36a47176fd60382ff79f208ba5c3'
} else {
    'f41dd26886ef7911556c140ba8026f396f67dc472e4330202efcf6320ab560e6'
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
} elseif ($DerivedWp1042Stage) {
    'b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067'
} else {
    '6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5'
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
    throw 'WP-1041 requires the exact trace-only EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1041 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$sentinelPaths = @(
    'stage\USRDIR\openmw\wp1038-scene-add-object-trace.enabled',
    'stage\USRDIR\openmw\wp1039-rendering-insertion-substage-trace.enabled',
    'stage\USRDIR\openmw\wp1040-objects-insert-npc-substage-trace.enabled',
    'stage\USRDIR\openmw\wp1041-npc-animation-construction-layer-trace.enabled'
)
if ($DerivedWp1042Stage -or $DerivedWp1043Stage -or $DerivedWp1044Stage `
        -or $DerivedWp1045Stage -or $DerivedWp1046Stage -or $DerivedWp1047Stage `
        -or $DerivedWp1047V2Stage) {
    $sentinelPaths += `
        'stage\USRDIR\openmw\wp1042-update-npc-base-substage-trace.enabled'
}
if ($DerivedWp1043Stage -or $DerivedWp1044Stage -or $DerivedWp1045Stage `
        -or $DerivedWp1046Stage -or $DerivedWp1047Stage -or $DerivedWp1047V2Stage) {
    $sentinelPaths += `
        'stage\USRDIR\openmw\wp1043-base-anim-source-substage-trace.enabled'
}
if ($DerivedWp1044Stage -or $DerivedWp1045Stage -or $DerivedWp1046Stage `
        -or $DerivedWp1047Stage -or $DerivedWp1047V2Stage) {
    $sentinelPaths += `
        'stage\USRDIR\openmw\wp1044-keyframe-get-substage-trace.enabled'
}
if ($DerivedWp1045Stage -or $DerivedWp1046Stage -or $DerivedWp1047Stage `
        -or $DerivedWp1047V2Stage) {
    $sentinelPaths += `
        'stage\USRDIR\openmw\wp1045-nif-reader-parse-substage-trace.enabled'
}
$wp1046Sentinel = `
    'stage\USRDIR\openmw\wp1046-ni-keyframe-data-read-substage-trace.enabled'
if ($DerivedWp1046Stage -or $DerivedWp1047Stage -or $DerivedWp1047V2Stage) {
    $sentinelPaths += $wp1046Sentinel
}
$wp1047Sentinel = `
    'stage\USRDIR\openmw\wp1047-vector3-key-map-read-substage-trace.enabled'
if ($DerivedWp1047Stage -or $DerivedWp1047V2Stage) {
    $sentinelPaths += $wp1047Sentinel
}
$sentinelsPresent = @($sentinelPaths | Where-Object {
    Test-Path -LiteralPath (Join-Path $stageRoot $_) -PathType Leaf
}).Count -eq $sentinelPaths.Count
$stageMatched = if ($DerivedWp1047V2Stage) {
    $stage.work_package -eq 'WP-1047' `
        -and $stage.source_work_package -eq 'WP-1046' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and -not [bool]$stage.production_behavior_changed `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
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
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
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
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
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
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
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
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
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
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} elseif ($DerivedWp1042Stage) {
    $stage.work_package -eq 'WP-1042' `
        -and $stage.source_work_package -eq 'WP-1041' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and $stage.remote_scope_anchor -eq 'before:raw_storage_allocation' `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
} else {
    $stage.work_package -eq 'WP-1041' `
        -and $stage.source_work_package -eq 'WP-1040' `
        -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
        -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
        -and $stage.explicit_session_selector -eq 'tes3mp' `
        -and [bool]$stage.diagnostic_trace_only `
        -and [bool]$stage.placement_construction_only_when_trace_enabled `
        -and [bool]$stage.trace_target_requires_missing_content_file `
        -and -not [bool]$stage.single_player_sentinel_present `
        -and $sentinelsPresent `
        -and (Get-FileHash -LiteralPath $stageManifest `
            -Algorithm SHA256).Hash.ToLowerInvariant() `
            -eq $expectedStageManifestSha256
}
if (-not $stageMatched) {
    throw 'WP-1041 requires the exact NpcAnimation construction-layer trace stage'
}
if (Test-Path -LiteralPath (Join-Path $stageRoot `
        'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled')) {
    throw 'WP-1041 must not enable the framebuffer A/B sentinel'
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-AnchorExe', $AnchorExe,
    '-AnchorMode', $(if ($DerivedWp1047V2Stage) {
        '--stock-world-lifecycle-exterior-confirmed'
    } else { '--stock-world-lifecycle-exterior-settled' }),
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
    throw "WP-1041 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$anchorText = [string](Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'stock-world-anchor.log') -Raw)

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

function Convert-TraceRecords([regex] $Pattern, [string] $Text, [string] $StageName) {
    return @($Pattern.Matches($Text) | ForEach-Object {
        [pscustomobject]@{
            Event = $_.Groups['event'].Value
            Stage = $_.Groups[$StageName].Value
            MemoryResult = [int]$_.Groups['result'].Value
            Total = [uint64]$_.Groups['total'].Value
            Available = [uint64]$_.Groups['available'].Value
            Exception = $_.Groups['exception'].Value
        }
    })
}

$outerPattern = [regex]::new(
    'OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) stage=(?<stage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$outerRecords = @(Convert-TraceRecords $outerPattern $ttyText 'stage')
$outerSequence = @($outerRecords | ForEach-Object { '{0}:{1}' -f $_.Event, $_.Stage })
$outerPassed = $outerRecords.Count -eq 2 `
    -and ($outerSequence -join ',') -eq 'before:rendering,exception:rendering' `
    -and $outerRecords[1].Exception -eq 'std::bad_alloc'

$renderingPattern = [regex]::new(
    'OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$renderingRecords = @(Convert-TraceRecords $renderingPattern $ttyText 'substage')
$renderingSequence = @($renderingRecords | ForEach-Object { '{0}:{1}' -f $_.Event, $_.Stage })
$renderingPassed = ($renderingSequence -join ',') -eq (
    'before:duplicate_guard,before:corrected_model_lookup,' +
    'before:direct_node_rotation,before:rendering_insertion,' +
    'exception:rendering_insertion')

$objectsPattern = [regex]::new(
    'OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$objectsRecords = @(Convert-TraceRecords $objectsPattern $ttyText 'substage')
$objectsSequence = @($objectsRecords | ForEach-Object { '{0}:{1}' -f $_.Event, $_.Stage })
$objectsPassed = ($objectsSequence -join ',') -eq (
    'before:insert_begin,before:actor_mask,before:type_branch,' +
    'before:npc_animation_construction,exception:npc_animation_construction')

$constructionPattern = [regex]::new(
    'OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) layer=(?<layer>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$allConstructionRecords = @(
    Convert-TraceRecords $constructionPattern $ttyText 'layer'
)
$remoteConstructionStarts = @()
for ($recordIndex = 0; $recordIndex -lt $allConstructionRecords.Count; `
        $recordIndex++) {
    $record = $allConstructionRecords[$recordIndex]
    if ($record.Event -eq 'before' `
            -and $record.Stage -eq 'raw_storage_allocation') {
        $remoteConstructionStarts += $recordIndex
    }
}
$remoteConstructionScopePassed = $remoteConstructionStarts.Count -eq 1
$constructionRecords = @(if ($remoteConstructionScopePassed) {
    $allConstructionRecords | Select-Object -Skip $remoteConstructionStarts[0]
})
$constructionSequence = @($constructionRecords | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Stage
})
$fullConstructionSequence = @(
    'before:raw_storage_allocation',
    'after:raw_storage_allocation',
    'before:placement_construction',
    'before:animation_member_initialization',
    'before:animation_body',
    'before:animation_time_sources',
    'before:light_list_callback',
    'complete:animation_base',
    'before:actor_member_initialization',
    'before:actor_animation_body',
    'before:container_store',
    'before:hidden_item_lights',
    'before:remove_effects',
    'complete:actor_animation_base',
    'before:npc_member_initialization',
    'before:npc_animation_body',
    'before:npc_record',
    'before:head_animation_time',
    'before:weapon_animation_time',
    'before:part_slots',
    'before:sound_slots',
    'before:update_npc_base',
    'complete:npc_animation',
    'after:placement_construction')
$constructionExceptions = @($constructionRecords | Where-Object Event -eq 'exception')
$badAllocRecords = @($constructionExceptions | Where-Object Exception -eq 'std::bad_alloc')
$throwingLayer = if ($badAllocRecords.Count -eq 1) {
    $badAllocRecords[0].Stage
} else { '' }
$prefixCount = [Math]::Max(0, $constructionSequence.Count - 1)
$expectedPrefix = @($fullConstructionSequence | Select-Object -First $prefixCount)
$actualPrefix = @($constructionSequence | Select-Object -First $prefixCount)
$prefixPassed = $prefixCount -gt 0 `
    -and ($actualPrefix -join ',') -eq ($expectedPrefix -join ',')
$previousRecord = if ($constructionRecords.Count -ge 2) {
    $constructionRecords[$constructionRecords.Count - 2]
} else { $null }
$constructionAnswered = $constructionExceptions.Count -eq 1 `
    -and $badAllocRecords.Count -eq 1 `
    -and $constructionRecords[-1].Event -eq 'exception' `
    -and $null -ne $previousRecord `
    -and $previousRecord.Stage -eq $throwingLayer `
    -and $prefixPassed `
    -and @($constructionRecords | Where-Object MemoryResult -ne 0).Count -eq 0
$beforeThrow = @($constructionRecords | Where-Object {
    $_.Event -eq 'before' -and $_.Stage -eq $throwingLayer
})
$availableBefore = if ($beforeThrow.Count -gt 0) {
    [uint64]$beforeThrow[-1].Available
} else { 0 }
$availableAtException = if ($badAllocRecords.Count -eq 1) {
    [uint64]$badAllocRecords[0].Available
} else { 0 }
$genericBadAllocCount = [regex]::Matches($ttyText,
    'failed to render ''"player"'': std::bad_alloc').Count
$diagnosticGatePassed = $stageMatched -and $sharedRuntimePassed `
    -and $anchorPassed -and $actorLifecyclePassed -and $outerPassed `
    -and $renderingPassed -and $objectsPassed -and $remoteConstructionScopePassed `
    -and $constructionAnswered `
    -and $genericBadAllocCount -eq 1 -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1041'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1041_trace_stage_reused = $stageMatched `
        -and -not ($DerivedWp1042Stage -or $DerivedWp1043Stage `
            -or $DerivedWp1044Stage -or $DerivedWp1045Stage `
            -or $DerivedWp1046Stage -or $DerivedWp1047Stage `
            -or $DerivedWp1047V2Stage)
    derived_wp1046_trace_stage_reused = $stageMatched -and $DerivedWp1046Stage
    derived_wp1047_trace_stage_reused = $stageMatched -and $DerivedWp1047Stage
    derived_wp1047_v2_trace_stage_reused = $stageMatched -and $DerivedWp1047V2Stage
    stage_payload_changes_from_wp1040 = $(if ($DerivedWp1047V2Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 v2 trace image',
            'add USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1047Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1047 trace image',
            'add USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled',
            'add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled',
            'add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled',
            'add USRDIR/openmw/wp1045-nif-reader-parse-substage-trace.enabled',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled',
            'add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled')
    } elseif ($DerivedWp1046Stage) {
        @(
            'replace USRDIR/EBOOT.BIN with the behavior-preserving WP1046 trace image',
            'add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled')
    } else {
        @(
            'replace USRDIR/EBOOT.BIN with the trace-only WP1041 image',
            'add USRDIR/openmw/wp1041-npc-animation-construction-layer-trace.enabled')
    })
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    exterior_anchor_gate_passed = $anchorPassed
    exterior_actor_lifecycle_gate_passed = $actorLifecyclePassed
    exterior_actor_render_gate_passed = $actorRenderPassed
    outer_scene_add_object_trace_passed = $outerPassed
    rendering_insertion_substage_trace_passed = $renderingPassed
    objects_insert_npc_substage_trace_passed = $objectsPassed
    npc_animation_construction_layer_unscoped_record_count = `
        $allConstructionRecords.Count
    npc_animation_construction_remote_scope_start_count = `
        $remoteConstructionStarts.Count
    npc_animation_construction_remote_scope_passed = `
        $remoteConstructionScopePassed
    npc_animation_construction_layer_trace_record_count = $constructionRecords.Count
    npc_animation_construction_layer_sequence = $constructionSequence
    npc_animation_construction_layer_prefix_passed = $prefixPassed
    npc_animation_construction_throwing_layer = $throwingLayer
    npc_animation_construction_exception = $(
        if ($badAllocRecords.Count -eq 1) { $badAllocRecords[0].Exception } else { '' })
    npc_animation_construction_available_before_bytes = $availableBefore
    npc_animation_construction_available_at_exception_bytes = $availableAtException
    npc_animation_construction_layer_identified = $constructionAnswered
    scene_add_object_generic_bad_alloc_count = $genericBadAllocCount
    trace_only_target_behavior = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1041_diagnostic_gate_passed = $diagnosticGatePassed
    wp1041_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and $actorRenderPassed
    wp1041_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $diagnosticGatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1041_TES3MP_NPC_ANIMATION_CONSTRUCTION_LAYER stage={0} ' +
    'runtime={1} anchor={2} lifecycle={3} render={4} outer={5} ' +
    'rendering={6} objects={7} throwing_layer={8} before={9} exception={10} ' +
    'prefix={11} server={12} gate={13}') -f
    [int]$stageMatched,
    [int]$sharedRuntimePassed,
    [int]$anchorPassed,
    [int]$actorLifecyclePassed,
    [int]$actorRenderPassed,
    [int]$outerPassed,
    [int]$renderingPassed,
    [int]$objectsPassed,
    $throwingLayer,
    $availableBefore,
    $availableAtException,
    [int]$prefixPassed,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
