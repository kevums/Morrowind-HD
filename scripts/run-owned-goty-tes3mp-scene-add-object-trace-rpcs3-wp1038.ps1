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
    '414827cf9545fb28a8288fe581ad98b4139429c88b119019b0ca332ba198fff0'
$expectedStageResultSha256 = `
    '278ce390c5a66659118254abf251e50e5d04f9875106ceec6242defd41f021ac'
$expectedStageManifestSha256 = `
    'b39b095c1224c7a413ea2a1bb3b15ad33ae004d11cabc27e98abceb338d41957'
$expectedSourceResultSha256 = `
    '0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca'
$expectedAnchorSha256 = `
    'e0498aa8b68faf2d47a66d94719c153b263bb777729c3538346d4455237b3368'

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
    throw 'WP-1038 requires the exact trace-only EBOOT'
}
if ((Get-FileHash -LiteralPath $StageResult `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedStageResultSha256) {
    throw 'WP-1038 stage result drifted'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageRoot = Split-Path -Parent $StageResult
$stageManifest = Join-Path $stageRoot 'PAYLOAD-SHA256SUMS'
$traceSentinel = Join-Path $stageRoot `
    'stage\USRDIR\openmw\wp1038-scene-add-object-trace.enabled'
$stageMatched = $stage.work_package -eq 'WP-1038' `
    -and $stage.source_work_package -eq 'WP-1035' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and [bool]$stage.diagnostic_trace_only `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and (Test-Path -LiteralPath $traceSentinel -PathType Leaf) `
    -and (Get-FileHash -LiteralPath $stageManifest `
        -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expectedStageManifestSha256
if (-not $stageMatched) {
    throw 'WP-1038 requires the exact accepted trace-only TES3MP stage'
}
if (Test-Path -LiteralPath (Join-Path $stageRoot `
        'stage\USRDIR\openmw\wp898-remote-actor-ab.enabled')) {
    throw 'WP-1038 must not enable the framebuffer A/B sentinel'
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
    throw "WP-1038 base evidence is incomplete: $resultPath"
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

$tracePattern = [regex]::new(
    'OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player ' +
    'event=(?<event>[a-z_]+) stage=(?<stage>[a-z_]+) ' +
    'memory_result=(?<result>-?[0-9]+) total=(?<total>[0-9]+) ' +
    'available=(?<available>[0-9]+) exception=(?<exception>[^\s]+)')
$traceRecords = @($tracePattern.Matches($ttyText) | ForEach-Object {
    [pscustomobject]@{
        Event = $_.Groups['event'].Value
        Stage = $_.Groups['stage'].Value
        MemoryResult = [int]$_.Groups['result'].Value
        Total = [uint64]$_.Groups['total'].Value
        Available = [uint64]$_.Groups['available'].Value
        Exception = $_.Groups['exception'].Value
    }
})
$exceptionRecords = @($traceRecords | Where-Object Event -eq 'exception')
$badAllocRecords = @($exceptionRecords | Where-Object Exception -eq 'std::bad_alloc')
$throwingStage = if ($badAllocRecords.Count -eq 1) {
    $badAllocRecords[0].Stage
} else { '' }
$recognizedStage = @('rendering', 'physics_navigation', 'scale') `
    -contains $throwingStage
$selectedRecords = @()
if ($recognizedStage) {
    $exceptionIndex = -1
    for ($index = 0; $index -lt $traceRecords.Count; $index++) {
        if ($traceRecords[$index].Event -eq 'exception' `
                -and $traceRecords[$index].Exception -eq 'std::bad_alloc') {
            $exceptionIndex = $index
            break
        }
    }
    $startIndex = $exceptionIndex
    while ($startIndex -gt 0) {
        if ($traceRecords[$startIndex].Event -eq 'before' `
                -and $traceRecords[$startIndex].Stage -eq 'rendering') {
            break
        }
        $startIndex--
    }
    if ($startIndex -le $exceptionIndex) {
        $selectedRecords = @($traceRecords[$startIndex..$exceptionIndex])
    }
}
$actualSequence = @($selectedRecords | ForEach-Object {
    '{0}:{1}' -f $_.Event, $_.Stage
})
$expectedSequence = switch ($throwingStage) {
    'rendering' { @('before:rendering', 'exception:rendering') }
    'physics_navigation' {
        @('before:rendering', 'after:rendering',
            'before:physics_navigation', 'exception:physics_navigation')
    }
    'scale' {
        @('before:rendering', 'after:rendering',
            'before:physics_navigation', 'after:physics_navigation',
            'before:scale', 'exception:scale')
    }
    default { @() }
}
$sequencePassed = $expectedSequence.Count -gt 0 `
    -and ($actualSequence -join ',') -eq ($expectedSequence -join ',')
$beforeThrow = @($selectedRecords | Where-Object {
    $_.Event -eq 'before' -and $_.Stage -eq $throwingStage
})
$availableBefore = if ($beforeThrow.Count -eq 1) {
    [uint64]$beforeThrow[0].Available
} else { 0 }
$availableAtException = if ($badAllocRecords.Count -eq 1) {
    [uint64]$badAllocRecords[0].Available
} else { 0 }
$genericBadAllocCount = [regex]::Matches($ttyText,
    'failed to render ''"player"'': std::bad_alloc').Count
$traceAnswered = $recognizedStage -and $sequencePassed `
    -and $badAllocRecords.Count -eq 1 `
    -and $exceptionRecords.Count -eq 1 `
    -and $genericBadAllocCount -eq 1 `
    -and @($selectedRecords | Where-Object MemoryResult -ne 0).Count -eq 0
$diagnosticGatePassed = $stageMatched -and $sharedRuntimePassed `
    -and $anchorPassed -and $actorLifecyclePassed `
    -and $traceAnswered -and [bool]$result.stock_server_preserved

$result.work_package = 'WP-1038'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1038_trace_stage_reused = $stageMatched
    stage_payload_changes_from_wp1035 = @(
        'replace USRDIR/EBOOT.BIN with the trace-only WP1038 image',
        'add USRDIR/openmw/wp1038-scene-add-object-trace.enabled')
    current_shared_runtime_gate_passed = $sharedRuntimePassed
    exterior_anchor_gate_passed = $anchorPassed
    exterior_actor_lifecycle_gate_passed = $actorLifecyclePassed
    exterior_actor_render_gate_passed = $actorRenderPassed
    scene_add_object_trace_record_count = $traceRecords.Count
    scene_add_object_selected_sequence = $actualSequence
    scene_add_object_trace_sequence_passed = $sequencePassed
    scene_add_object_throwing_stage = $throwingStage
    scene_add_object_exception = $(
        if ($badAllocRecords.Count -eq 1) {
            $badAllocRecords[0].Exception
        } else { '' })
    scene_add_object_available_before_bytes = $availableBefore
    scene_add_object_available_at_exception_bytes = $availableAtException
    scene_add_object_stage_identified = $traceAnswered
    scene_add_object_generic_bad_alloc_count = $genericBadAllocCount
    trace_only_target_behavior = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1038_diagnostic_gate_passed = $diagnosticGatePassed
    wp1038_exterior_actor_render_gate_passed = `
        $diagnosticGatePassed -and $actorRenderPassed
    wp1038_gate_exit_code = $(if ($diagnosticGatePassed) { 0 } else { 1 })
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

Write-Output (('WP1038_TES3MP_SCENE_ADD_OBJECT_TRACE stage={0} runtime={1} ' +
    'anchor={2} lifecycle={3} render={4} throwing_stage={5} ' +
    'before={6} exception={7} sequence={8} server={9} gate={10}') -f
    [int]$stageMatched,
    [int]$sharedRuntimePassed,
    [int]$anchorPassed,
    [int]$actorLifecyclePassed,
    [int]$actorRenderPassed,
    $throwingStage,
    $availableBefore,
    $availableAtException,
    [int]$sequencePassed,
    [int][bool]$result.stock_server_preserved,
    [int]$diagnosticGatePassed)
exit $(if ($diagnosticGatePassed) { 0 } else { 1 })
