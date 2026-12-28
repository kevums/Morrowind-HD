[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $stageResultPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1074 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1074' `
    -and $stage.source_work_package -eq 'WP-1068' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [bool]$stage.selective_cold_size_stage2 `
    -and -not [bool]$stage.selective_cold_size_stage3 `
    -and -not [bool]$stage.whole_engine_minsizerel `
    -and [int]$stage.total_size_optimized_translation_units -eq 367 `
    -and [bool]$stage.hot_renderer_world_input_lua_scheduler_release_o3 `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.wp1068_loaded_image_bytes -eq 57404792 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57406488 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 1696 `
    -and -not [bool]$stage.lazy_native_resource_cache_storage `
    -and $stage.native_resource_cache_container -eq 'embedded std::array' `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_insertion_heap_census_enabled `
    -and $stage.office_insertion_heap_census_cell `
        -eq 'Seyda Neen, Census and Excise Office' `
    -and [bool]$stage.office_insertion_rendering_pass_traced `
    -and [bool]$stage.office_insertion_physics_pass_traced `
    -and [bool]$stage.office_insertion_begin_and_result_traced `
    -and [bool]$stage.office_insertion_allocator_arena_traced `
    -and [bool]$stage.office_insertion_allocator_used_traced `
    -and [bool]$stage.office_insertion_allocator_free_traced `
    -and [bool]$stage.office_insertion_allocator_top_releasable_traced `
    -and [bool]$stage.office_insertion_system_available_traced `
    -and -not [bool]$stage.office_insertion_order_changed `
    -and -not [bool]$stage.office_objects_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'c946589a7eb2e10f593a07b3c7c7ea4cb2eea68c9c0ca39afb612be94f0c5050'
if (-not $stageMatched) {
    throw 'WP-1074 office-insertion heap-census stage identity drifted'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1'
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-StageRoot', $StageRoot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($ReuseEvidence) {
    $arguments += '-ReuseEvidence'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1074 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$tracePattern = '(?m)^OPENMW_PS3_WP1074_OFFICE_INSERT_HEAP schema=1 ' +
    'pass=(?<pass>rendering|physics) sequence=(?<sequence>[0-9]+) ' +
    'event=(?<event>begin|complete|exception|skipped) id=(?<id>.*?) ' +
    'result=0 system_available=(?<available>[0-9]+) arena=(?<arena>[0-9]+) ' +
    'used=(?<used>[0-9]+) free=(?<free>[0-9]+) top=(?<top>[0-9]+) ' +
    'free_chunks=(?<chunks>[0-9]+) mmapped_regions=(?<regions>[0-9]+) ' +
    'mmapped_bytes=(?<mapped>[0-9]+)$'
$traceMatches = [regex]::Matches($tty, $tracePattern)
$records = @($traceMatches | ForEach-Object {
    [pscustomobject]@{
        pass = $_.Groups['pass'].Value
        sequence = [int]$_.Groups['sequence'].Value
        event = $_.Groups['event'].Value
        id = $_.Groups['id'].Value
        available = [int64]$_.Groups['available'].Value
        arena = [int64]$_.Groups['arena'].Value
        used = [int64]$_.Groups['used'].Value
        free = [int64]$_.Groups['free'].Value
        top = [int64]$_.Groups['top'].Value
        chunks = [int]$_.Groups['chunks'].Value
        regions = [int]$_.Groups['regions'].Value
        mapped = [int64]$_.Groups['mapped'].Value
    }
})
$renderRecords = @($records | Where-Object { $_.pass -eq 'rendering' })
$renderBegins = @($renderRecords | Where-Object { $_.event -eq 'begin' })
$renderOutcomes = @($renderRecords | Where-Object { $_.event -ne 'begin' })
$physicsRecords = @($records | Where-Object { $_.pass -eq 'physics' })
$physicsBegins = @($physicsRecords | Where-Object { $_.event -eq 'begin' })
$physicsOutcomes = @($physicsRecords | Where-Object { $_.event -ne 'begin' })
$pairedOutcomes = 0
foreach ($outcome in @($renderOutcomes + $physicsOutcomes)) {
    $begin = @($records | Where-Object {
        $_.pass -eq $outcome.pass -and $_.sequence -eq $outcome.sequence `
            -and $_.event -eq 'begin'
    })
    if ($begin.Count -eq 1 -and $begin[0].id -eq $outcome.id) {
        ++$pairedOutcomes
    }
}
$allOutcomes = @($renderOutcomes + $physicsOutcomes)
$pairGate = $allOutcomes.Count -gt 0 -and $pairedOutcomes -eq $allOutcomes.Count
$renderExceptions = @($renderOutcomes | Where-Object { $_.event -eq 'exception' })
$firstException = $renderExceptions | Sort-Object sequence | Select-Object -First 1
$firstExceptionBegin = $null
$previousComplete = $null
if ($null -ne $firstException) {
    $firstExceptionBegin = $renderBegins | Where-Object {
        $_.sequence -eq $firstException.sequence
    } | Select-Object -First 1
    $previousComplete = $renderOutcomes | Where-Object {
        $_.event -eq 'complete' -and $_.sequence -lt $firstException.sequence
    } | Sort-Object sequence -Descending | Select-Object -First 1
}
$firstExceptionSequence = if ($null -eq $firstException) { 0 } else { $firstException.sequence }
$firstExceptionId = if ($null -eq $firstException) { '' } else { $firstException.id }
$firstExceptionAvailable = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.available }
$firstExceptionArena = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.arena }
$firstExceptionUsed = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.used }
$firstExceptionFree = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.free }
$firstExceptionTop = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.top }
$firstExceptionChunks = if ($null -eq $firstExceptionBegin) { 0 } else { $firstExceptionBegin.chunks }
$firstExceptionMappedRegions = if ($null -eq $firstExceptionBegin) { 0 } else { $firstExceptionBegin.regions }
$firstExceptionMappedBytes = if ($null -eq $firstExceptionBegin) { 0L } else { $firstExceptionBegin.mapped }
$topToFreeRatio = if ($firstExceptionFree -gt 0) {
    [double]$firstExceptionTop / [double]$firstExceptionFree
} else { 0.0 }
$previousCompleteSequence = if ($null -eq $previousComplete) { 0 } else { $previousComplete.sequence }
$previousCompleteId = if ($null -eq $previousComplete) { '' } else { $previousComplete.id }
$previousCompleteAvailable = if ($null -eq $previousComplete) { 0L } else { $previousComplete.available }
$previousCompleteUsed = if ($null -eq $previousComplete) { 0L } else { $previousComplete.used }
$previousCompleteFree = if ($null -eq $previousComplete) { 0L } else { $previousComplete.free }
$previousCompleteTop = if ($null -eq $previousComplete) { 0L } else { $previousComplete.top }
$firstRenderBegin = $renderBegins | Sort-Object sequence | Select-Object -First 1
$initialAvailable = if ($null -eq $firstRenderBegin) { 0L } else { $firstRenderBegin.available }
$initialArena = if ($null -eq $firstRenderBegin) { 0L } else { $firstRenderBegin.arena }
$initialUsed = if ($null -eq $firstRenderBegin) { 0L } else { $firstRenderBegin.used }
$initialFree = if ($null -eq $firstRenderBegin) { 0L } else { $firstRenderBegin.free }
$initialTop = if ($null -eq $firstRenderBegin) { 0L } else { $firstRenderBegin.top }
$usedGrowthToFailure = $firstExceptionUsed - $initialUsed
$systemConsumedToFailure = $initialAvailable - $firstExceptionAvailable
$allocatorFreeConsumedToFailure = $initialFree - $firstExceptionFree
$initialCombinedFree = $initialAvailable + $initialFree
$failureCombinedFree = $firstExceptionAvailable + $firstExceptionFree
$combinedFreeConsumedToFailure = $initialCombinedFree - $failureCombinedFree
$completeDeltas = @($renderOutcomes | Where-Object { $_.event -eq 'complete' } | ForEach-Object {
    $outcome = $_
    $begin = $renderBegins | Where-Object {
        $_.sequence -eq $outcome.sequence
    } | Select-Object -First 1
    if ($null -ne $begin) {
        [pscustomobject]@{
            sequence = $outcome.sequence
            id = $outcome.id
            used_delta = $outcome.used - $begin.used
        }
    }
})
$largestUsedDelta = $completeDeltas | Sort-Object used_delta -Descending | Select-Object -First 1
$largestUsedDeltaSequence = if ($null -eq $largestUsedDelta) { 0 } else { $largestUsedDelta.sequence }
$largestUsedDeltaId = if ($null -eq $largestUsedDelta) { '' } else { $largestUsedDelta.id }
$largestUsedDeltaBytes = if ($null -eq $largestUsedDelta) { 0L } else { $largestUsedDelta.used_delta }
$doorGuardDelta = $completeDeltas | Where-Object { $_.id -eq 'chargen door guard' } | Select-Object -First 1
$captainDelta = $completeDeltas | Where-Object { $_.id -eq 'chargen captain' } | Select-Object -First 1
$classDelta = $completeDeltas | Where-Object { $_.id -eq 'chargen class' } | Select-Object -First 1
$doorGuardUsedDelta = if ($null -eq $doorGuardDelta) { 0L } else { $doorGuardDelta.used_delta }
$captainUsedDelta = if ($null -eq $captainDelta) { 0L } else { $captainDelta.used_delta }
$classUsedDelta = if ($null -eq $classDelta) { 0L } else { $classDelta.used_delta }
$chargenActorUsedDelta = $doorGuardUsedDelta + $captainUsedDelta + $classUsedDelta
$officeReached = [int]$result.wp1061_office_reached_count -eq 1
$terminalBoundaryObserved = $null -ne $firstException -or $officeReached

$routePreserved = [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$capacityPreserved = [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$runtimeSafe = [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$simulationFps = [double]$result.wp1055_sim_fps_average
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$measurementGate = $stageMatched -and $capacityPreserved -and $routePreserved `
    -and $traceMatches.Count -gt 0 -and $renderBegins.Count -gt 0 `
    -and $pairGate -and $terminalBoundaryObserved -and $performanceGate
$classChoiceGate = $officeReached -and [bool]$result.wp1061_class_choice_reached `
    -and $runtimeSafe
$singlePlayerProductGate = $false

$result.work_package = 'WP-1074'
$fields = [ordered]@{
    wp1074_base_runner_exit_code = $baseExitCode
    wp1074_stage_matched = $stageMatched
    wp1074_single_player_first_image = $true
    wp1074_trace_count = $traceMatches.Count
    wp1074_rendering_begin_count = $renderBegins.Count
    wp1074_rendering_outcome_count = $renderOutcomes.Count
    wp1074_rendering_exception_count = $renderExceptions.Count
    wp1074_physics_begin_count = $physicsBegins.Count
    wp1074_physics_outcome_count = $physicsOutcomes.Count
    wp1074_paired_outcomes = $pairedOutcomes
    wp1074_pair_gate_passed = $pairGate
    wp1074_first_exception_sequence = $firstExceptionSequence
    wp1074_first_exception_id = $firstExceptionId
    wp1074_first_exception_system_available = $firstExceptionAvailable
    wp1074_first_exception_arena = $firstExceptionArena
    wp1074_first_exception_used = $firstExceptionUsed
    wp1074_first_exception_free = $firstExceptionFree
    wp1074_first_exception_top = $firstExceptionTop
    wp1074_first_exception_free_chunks = $firstExceptionChunks
    wp1074_first_exception_mmapped_regions = $firstExceptionMappedRegions
    wp1074_first_exception_mmapped_bytes = $firstExceptionMappedBytes
    wp1074_first_exception_top_to_free_ratio = $topToFreeRatio
    wp1074_previous_complete_sequence = $previousCompleteSequence
    wp1074_previous_complete_id = $previousCompleteId
    wp1074_previous_complete_system_available = $previousCompleteAvailable
    wp1074_previous_complete_used = $previousCompleteUsed
    wp1074_previous_complete_free = $previousCompleteFree
    wp1074_previous_complete_top = $previousCompleteTop
    wp1074_initial_system_available = $initialAvailable
    wp1074_initial_arena = $initialArena
    wp1074_initial_used = $initialUsed
    wp1074_initial_free = $initialFree
    wp1074_initial_top = $initialTop
    wp1074_used_growth_to_failure = $usedGrowthToFailure
    wp1074_system_consumed_to_failure = $systemConsumedToFailure
    wp1074_allocator_free_consumed_to_failure = $allocatorFreeConsumedToFailure
    wp1074_initial_combined_free = $initialCombinedFree
    wp1074_failure_combined_free = $failureCombinedFree
    wp1074_combined_free_consumed_to_failure = $combinedFreeConsumedToFailure
    wp1074_largest_used_delta_sequence = $largestUsedDeltaSequence
    wp1074_largest_used_delta_id = $largestUsedDeltaId
    wp1074_largest_used_delta_bytes = $largestUsedDeltaBytes
    wp1074_chargen_door_guard_used_delta = $doorGuardUsedDelta
    wp1074_chargen_captain_used_delta = $captainUsedDelta
    wp1074_chargen_class_used_delta = $classUsedDelta
    wp1074_chargen_actor_used_delta = $chargenActorUsedDelta
    wp1074_terminal_boundary_observed = $terminalBoundaryObserved
    wp1074_capacity_preserved = $capacityPreserved
    wp1074_route_preserved = $routePreserved
    wp1074_runtime_safe = $runtimeSafe
    wp1074_sim_fps_average = $simulationFps
    wp1074_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1074_performance_gate_passed = $performanceGate
    wp1074_office_reached = $officeReached
    wp1074_class_choice_gate_passed = $classChoiceGate
    wp1074_single_player_product_gate_passed = $singlePlayerProductGate
    wp1074_world_content_suppressed = $false
    wp1074_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1074_measurement_gate_passed = $measurementGate
    wp1074_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1074_OFFICE_HEAP_CENSUS stage={0} route={1} capacity={2} ' +
    'trace={3} render={4}/{5} exceptions={6} physics={7}/{8} pairs={9} ' +
    'first={10}:{11} available={12} used={13} free={14} top={15} chunks={16} ' +
    'top_free_ratio={17:F6} used_growth={18} combined_consumed={19} ' +
    'largest={20}:{21} actor_delta={22} bad_alloc={23} enomem={24} fatal={25} ' +
    'fps={26:F3} measurement={27} office={28} product={29}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $renderBegins.Count, $renderOutcomes.Count,
    $renderExceptions.Count, $physicsBegins.Count, $physicsOutcomes.Count,
    $pairedOutcomes, $firstExceptionSequence, $firstExceptionId,
    $firstExceptionAvailable, $firstExceptionUsed, $firstExceptionFree,
    $firstExceptionTop, $firstExceptionChunks, $topToFreeRatio,
    $usedGrowthToFailure, $combinedFreeConsumedToFailure,
    $largestUsedDeltaSequence, $largestUsedDeltaId, $chargenActorUsedDelta,
    [int]$result.wp1055_std_bad_alloc_count, [int]$result.cell_enomem_lines,
    [int]$result.fatal_lines, $simulationFps, [int]$measurementGate,
    [int]$officeReached, [int]$singlePlayerProductGate)
exit $(if ($measurementGate) { 0 } else { 1 })
