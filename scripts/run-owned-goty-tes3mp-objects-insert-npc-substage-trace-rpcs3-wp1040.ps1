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
    '97da14fc084c8ab05994f40fea08b4282a9206999cab6e00ac3733f83a2d6f67'
$expectedStageResultSha256 = `
    '6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5'
$expectedStageManifestSha256 = `
    '3f8056843d66e7b875e8f6f8a4d5736c2960e830fe56ccb3e7c6763ff8725e8b'
$expectedSourceResultSha256 = `
    '3d81e743d2c5295c20eb9ce3355cf210bd860a3bed0d728f52d2ebaf71dd9c8d'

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
    throw 'WP-1040 requires the exact trace-only EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1040 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$outerSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1038-scene-add-object-trace.enabled'
$renderingSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1039-rendering-insertion-substage-trace.enabled'
$objectsSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1040-objects-insert-npc-substage-trace.enabled'
$stageMatched = $stage.work_package -eq 'WP-1040' `
    -and $stage.source_work_package -eq 'WP-1039' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and (Test-Path -LiteralPath $outerSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $renderingSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $objectsSentinel -PathType Leaf) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1040 requires the exact Objects::insertNPC TES3MP trace stage'
}
if (Test-Path -LiteralPath (Join-Path $stageRoot `
        'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled')) {
    throw 'WP-1040 must not enable the framebuffer A/B sentinel'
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
    throw "WP-1040 base evidence is incomplete: $resultPath"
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
$outerRecords = Convert-TraceRecords $outerPattern $ttyText 'stage'
$outerSequence = @($outerRecords | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Stage
})
$outerPassed = $outerRecords.Count -eq 2 `
    -and ($outerSequence -join ',') -eq `
        'before:rendering,exception:rendering' `
    -and $outerRecords[1].Exception -eq 'std::bad_alloc'

$renderingPattern = [regex]::new(
    'OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$renderingRecords = Convert-TraceRecords $renderingPattern $ttyText 'substage'
$renderingSequence = @($renderingRecords | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Stage
})
$renderingPassed = $renderingRecords.Count -eq 5 `
    -and ($renderingSequence -join ',') -eq (
        'before:duplicate_guard,before:corrected_model_lookup,' +
        'before:direct_node_rotation,before:rendering_insertion,' +
        'exception:rendering_insertion') `
    -and $renderingRecords[4].Exception -eq 'std::bad_alloc'

$objectsPattern = [regex]::new(
    'OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$objectsRecords = Convert-TraceRecords $objectsPattern $ttyText 'substage'
$exceptionRecords = @($objectsRecords | Where-Object Event -eq 'exception')
$badAllocRecords = @($exceptionRecords | Where-Object Exception -eq 'std::bad_alloc')
$throwingSubstage = if ($badAllocRecords.Count -eq 1) {
    $badAllocRecords[0].Stage
} else { '' }
$orderedSubstages = @(
    'insert_begin',
    'actor_mask',
    'type_branch',
    'npc_animation_construction',
    'object_map_insertion',
    'inventory_listener',
    'container_listener')
$throwingIndex = [array]::IndexOf($orderedSubstages, $throwingSubstage)
$actualSequence = @($objectsRecords | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Stage
})
$expectedSequence = @()
if ($throwingIndex -ge 0) {
    $expectedSequence = @(0..$throwingIndex | ForEach-Object {
        'before:{0}' -f $orderedSubstages[$_]
    })
    $expectedSequence += 'exception:{0}' -f $throwingSubstage
}
$sequencePassed = $expectedSequence.Count -gt 0 `
    -and ($actualSequence -join ',') -eq ($expectedSequence -join ',')
$beforeThrow = @($objectsRecords | Where-Object {
    $_.Event -eq 'before' -and $_.Stage -eq $throwingSubstage
})
$availableBefore = if ($beforeThrow.Count -eq 1) {
    [uint64]$beforeThrow[0].Available
} else { 0 }
$availableAtException = if ($badAllocRecords.Count -eq 1) {
    [uint64]$badAllocRecords[0].Available
} else { 0 }
$genericBadAllocCount = [regex]::Matches($ttyText,
    'failed to render ''"player"'': std::bad_alloc').Count
$substageAnswered = $throwingIndex -ge 0 -and $sequencePassed `
    -and $badAllocRecords.Count -eq 1 `
    -and $exceptionRecords.Count -eq 1 `
    -and $genericBadAllocCount -eq 1 `
    -and @($objectsRecords | Where-Object MemoryResult -ne 0).Count -eq 0
$diagnosticGatePassed = $stageMatched -and $sharedRuntimePassed `
    -and $anchorPassed -and $actorLifecyclePassed -and $outerPassed `
    -and $renderingPassed -and $substageAnswered `
    -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1040'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1040_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1039 = @(
        'replace USRDIR/EBOOT.BIN with the trace-only WP1040 image',
        'add USRDIR/openmw/wp1040-objects-insert-npc-substage-trace.enabled')
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    exterior_anchor_gate_passed = $anchorPassed
    exterior_actor_lifecycle_gate_passed = $actorLifecyclePassed
    exterior_actor_render_gate_passed = $actorRenderPassed
    outer_scene_add_object_trace_passed = $outerPassed
    rendering_insertion_substage_trace_passed = $renderingPassed
    rendering_insertion_substage_sequence = $renderingSequence
    objects_insert_npc_substage_trace_record_count = $objectsRecords.Count
    objects_insert_npc_substage_sequence = $actualSequence
    objects_insert_npc_substage_sequence_passed = $sequencePassed
    objects_insert_npc_throwing_substage = $throwingSubstage
    objects_insert_npc_exception = $(
        if ($badAllocRecords.Count -eq 1) {
            $badAllocRecords[0].Exception
        } else { '' })
    objects_insert_npc_available_before_bytes = $availableBefore
    objects_insert_npc_available_at_exception_bytes = $availableAtException
    objects_insert_npc_substage_identified = $substageAnswered
    scene_add_object_generic_bad_alloc_count = $genericBadAllocCount
    trace_only_target_behavior = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1040_diagnostic_gate_passed = $diagnosticGatePassed
    wp1040_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and $actorRenderPassed
    wp1040_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1040_TES3MP_OBJECTS_INSERT_NPC_SUBSTAGE stage={0} ' +
    'runtime={1} anchor={2} lifecycle={3} render={4} outer={5} ' +
    'rendering={6} throwing_substage={7} before={8} exception={9} ' +
    'sequence={10} server={11} gate={12}') -f
    [int]$stageMatched,
    [int]$sharedRuntimePassed,
    [int]$anchorPassed,
    [int]$actorLifecyclePassed,
    [int]$actorRenderPassed,
    [int]$outerPassed,
    [int]$renderingPassed,
    $throwingSubstage,
    $availableBefore,
    $availableAtException,
    [int]$sequencePassed,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
