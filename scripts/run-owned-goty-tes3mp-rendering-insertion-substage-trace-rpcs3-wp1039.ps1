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
    'fd466ce2e0b081c0011b55646f70cbc405ca298e06920601976bb72625fb60ce'
$expectedStageResultSha256 = `
    '3d81e743d2c5295c20eb9ce3355cf210bd860a3bed0d728f52d2ebaf71dd9c8d'
$expectedStageManifestSha256 = `
    '3c79800d193a8848b5e27b189f97d12c40506aa68045c1bfdf3c28687599ffc0'
$expectedSourceResultSha256 = `
    '278ce390c5a66659118254abf251e50e5d04f9875106ceec6242defd41f021ac'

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
    throw 'WP-1039 requires the exact trace-only EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1039 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$outerSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1038-scene-add-object-trace.enabled'
$substageSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1039-rendering-insertion-substage-trace.enabled'
$stageMatched = $stage.work_package -eq 'WP-1039' `
    -and $stage.source_work_package -eq 'WP-1038' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and (Test-Path -LiteralPath $outerSentinel -PathType Leaf) `
    -and (Test-Path -LiteralPath $substageSentinel -PathType Leaf) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1039 requires the exact rendering-substage TES3MP stage'
}
if (Test-Path -LiteralPath (Join-Path $stageRoot `
        'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled')) {
    throw 'WP-1039 must not enable the framebuffer A/B sentinel'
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
    throw "WP-1039 base evidence is incomplete: $resultPath"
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

$substagePattern = [regex]::new(
    'OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) substage=(?<substage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$substageRecords = Convert-TraceRecords $substagePattern $ttyText 'substage'
$exceptionRecords = @($substageRecords | Where-Object Event -eq 'exception')
$badAllocRecords = @($exceptionRecords | Where-Object Exception -eq 'std::bad_alloc')
$throwingSubstage = if ($badAllocRecords.Count -eq 1) {
    $badAllocRecords[0].Stage
} else { '' }
$orderedSubstages = @(
    'duplicate_guard',
    'corrected_model_lookup',
    'direct_node_rotation',
    'rendering_insertion',
    'node_rotation',
    'mechanics_registration',
    'ripple_emitter',
    'looping_particles',
    'physics_object_insertion',
    'shipwreck_collision_report',
    'lua_notification')
$throwingIndex = -1
for ($index = 0; $index -lt $orderedSubstages.Count; $index++) {
    if ($orderedSubstages[$index] -eq $throwingSubstage) {
        $throwingIndex = $index
        break
    }
}
$actualSequence = @($substageRecords | ForEach-Object {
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
$beforeThrow = @($substageRecords | Where-Object {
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
    -and @($substageRecords | Where-Object MemoryResult -ne 0).Count -eq 0
$diagnosticGatePassed = $stageMatched -and $sharedRuntimePassed `
    -and $anchorPassed -and $actorLifecyclePassed -and $outerPassed `
    -and $substageAnswered -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1039'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1039_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1038 = @(
        'replace USRDIR/EBOOT.BIN with the trace-only WP1039 image',
        'add USRDIR/openmw/wp1039-rendering-insertion-substage-trace.enabled')
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    exterior_anchor_gate_passed = $anchorPassed
    exterior_actor_lifecycle_gate_passed = $actorLifecyclePassed
    exterior_actor_render_gate_passed = $actorRenderPassed
    outer_scene_add_object_trace_passed = $outerPassed
    rendering_insertion_substage_trace_record_count = $substageRecords.Count
    rendering_insertion_substage_sequence = $actualSequence
    rendering_insertion_substage_sequence_passed = $sequencePassed
    rendering_insertion_throwing_substage = $throwingSubstage
    rendering_insertion_exception = $(
        if ($badAllocRecords.Count -eq 1) {
            $badAllocRecords[0].Exception
        } else { '' })
    rendering_insertion_available_before_bytes = $availableBefore
    rendering_insertion_available_at_exception_bytes = $availableAtException
    rendering_insertion_substage_identified = $substageAnswered
    scene_add_object_generic_bad_alloc_count = $genericBadAllocCount
    trace_only_target_behavior = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1039_diagnostic_gate_passed = $diagnosticGatePassed
    wp1039_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and $actorRenderPassed
    wp1039_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1039_TES3MP_RENDERING_INSERTION_SUBSTAGE stage={0} ' +
    'runtime={1} anchor={2} lifecycle={3} render={4} outer={5} ' +
    'throwing_substage={6} before={7} exception={8} sequence={9} ' +
    'server={10} gate={11}') -f
    [int]$stageMatched,
    [int]$sharedRuntimePassed,
    [int]$anchorPassed,
    [int]$actorLifecyclePassed,
    [int]$actorRenderPassed,
    [int]$outerPassed,
    $throwingSubstage,
    $availableBefore,
    $availableAtException,
    [int]$sequencePassed,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
