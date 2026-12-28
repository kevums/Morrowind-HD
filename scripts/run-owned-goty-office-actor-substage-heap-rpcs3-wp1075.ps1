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
        throw "WP-1075 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$targetIds = @('chargen door guard', 'chargen captain', 'chargen class')
$expectedSubstages = @(
    'duplicate_guard',
    'model_and_rotation',
    'rendering_insertion',
    'node_rotation',
    'mechanics_registration',
    'ripple_emitter',
    'looping_particles',
    'physics_insertion',
    'lua_notification'
)
$stageMatched = $stage.work_package -eq 'WP-1075' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57407136 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 2344 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_actor_substage_heap_enabled `
    -and $stage.office_actor_substage_heap_cell `
        -eq 'Seyda Neen, Census and Excise Office' `
    -and [bool]$stage.office_actor_allocator_and_system_memory_traced `
    -and -not [bool]$stage.office_actor_insertion_order_changed `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and @($stage.office_actor_substage_heap_targets).Count -eq 3 `
    -and @($stage.office_actor_substages).Count -eq 9 `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'fdb27b1b8a40d41ad365bcceaee41d5855d0fb7aca97d78111d01e36d1002a1f'
if (-not $stageMatched) {
    throw 'WP-1075 office actor-substage stage identity drifted'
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
        throw "WP-1075 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$tracePattern = '(?m)^OPENMW_PS3_WP1075_OFFICE_ACTOR_HEAP schema=1 ' +
    'id=(?<id>.*?) event=(?<event>before|after|skipped) ' +
    'substage=(?<substage>[a-z_]+) result=0 ' +
    'system_available=(?<available>[0-9]+) arena=(?<arena>[0-9]+) ' +
    'used=(?<used>[0-9]+) free=(?<free>[0-9]+) top=(?<top>[0-9]+) ' +
    'free_chunks=(?<chunks>[0-9]+) mmapped_regions=(?<regions>[0-9]+) ' +
    'mmapped_bytes=(?<mapped>[0-9]+)$'
$traceMatches = [regex]::Matches($tty, $tracePattern)
$records = @($traceMatches | ForEach-Object {
    [pscustomobject]@{
        id = $_.Groups['id'].Value
        event = $_.Groups['event'].Value
        substage = $_.Groups['substage'].Value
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

$paired = @()
foreach ($id in $targetIds) {
    foreach ($substage in $expectedSubstages) {
        $before = @($records | Where-Object {
            $_.id -eq $id -and $_.substage -eq $substage -and $_.event -eq 'before'
        }) | Select-Object -First 1
        $after = @($records | Where-Object {
            $_.id -eq $id -and $_.substage -eq $substage -and $_.event -eq 'after'
        }) | Select-Object -First 1
        if ($null -ne $before -and $null -ne $after) {
            $paired += [pscustomobject]@{
                id = $id
                substage = $substage
                used_delta = $after.used - $before.used
                system_consumed = $before.available - $after.available
                allocator_free_consumed = $before.free - $after.free
                combined_free_consumed = `
                    ($before.available + $before.free) - ($after.available + $after.free)
            }
        }
    }
}
$unpairedBegins = @($records | Where-Object { $_.event -eq 'before' } | Where-Object {
    $record = $_
    -not ($records | Where-Object {
        $_.id -eq $record.id -and $_.substage -eq $record.substage -and $_.event -eq 'after'
    })
})
$targetCount = @($targetIds | Where-Object {
    $id = $_
    @($records | Where-Object { $_.id -eq $id }).Count -gt 0
}).Count
$renderPairs = @($paired | Where-Object { $_.substage -eq 'rendering_insertion' })
$largestPair = $paired | Sort-Object used_delta -Descending | Select-Object -First 1
$largestId = if ($null -eq $largestPair) { '' } else { $largestPair.id }
$largestSubstage = if ($null -eq $largestPair) { '' } else { $largestPair.substage }
$largestUsedDelta = if ($null -eq $largestPair) { 0L } else { $largestPair.used_delta }
$largestCombinedConsumed = if ($null -eq $largestPair) { 0L } else { $largestPair.combined_free_consumed }

function Get-UsedDelta([string] $id, [string] $substage) {
    $match = $paired | Where-Object {
        $_.id -eq $id -and $_.substage -eq $substage
    } | Select-Object -First 1
    if ($null -eq $match) { return 0L }
    return [int64]$match.used_delta
}

function Get-SubstageTotal([string] $substage) {
    $matches = @($paired | Where-Object { $_.substage -eq $substage })
    if ($matches.Count -eq 0) { return 0L }
    return [int64](($matches | Measure-Object -Property used_delta -Sum).Sum)
}

$routePreserved = [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$capacityPreserved = [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$simulationFps = [double]$result.wp1055_sim_fps_average
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$measurementGate = $stageMatched -and $capacityPreserved -and $routePreserved `
    -and $traceMatches.Count -gt 0 -and $targetCount -eq 3 `
    -and $renderPairs.Count -eq 3 -and $performanceGate

$result.work_package = 'WP-1075'
$fields = [ordered]@{
    wp1075_base_runner_exit_code = $baseExitCode
    wp1075_stage_matched = $stageMatched
    wp1075_trace_count = $traceMatches.Count
    wp1075_target_count = $targetCount
    wp1075_paired_substage_count = $paired.Count
    wp1075_unpaired_begin_count = $unpairedBegins.Count
    wp1075_rendering_pair_count = $renderPairs.Count
    wp1075_largest_id = $largestId
    wp1075_largest_substage = $largestSubstage
    wp1075_largest_used_delta = $largestUsedDelta
    wp1075_largest_combined_free_consumed = $largestCombinedConsumed
    wp1075_door_guard_rendering_used_delta = `
        (Get-UsedDelta 'chargen door guard' 'rendering_insertion')
    wp1075_captain_rendering_used_delta = `
        (Get-UsedDelta 'chargen captain' 'rendering_insertion')
    wp1075_class_rendering_used_delta = `
        (Get-UsedDelta 'chargen class' 'rendering_insertion')
    wp1075_rendering_used_delta_total = (Get-SubstageTotal 'rendering_insertion')
    wp1075_mechanics_used_delta_total = (Get-SubstageTotal 'mechanics_registration')
    wp1075_physics_used_delta_total = (Get-SubstageTotal 'physics_insertion')
    wp1075_particles_used_delta_total = `
        ((Get-SubstageTotal 'ripple_emitter') + (Get-SubstageTotal 'looping_particles'))
    wp1075_lua_used_delta_total = (Get-SubstageTotal 'lua_notification')
    wp1075_capacity_preserved = $capacityPreserved
    wp1075_route_preserved = $routePreserved
    wp1075_sim_fps_average = $simulationFps
    wp1075_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1075_performance_gate_passed = $performanceGate
    wp1075_office_reached = ([int]$result.wp1061_office_reached_count -eq 1)
    wp1075_single_player_product_gate_passed = $false
    wp1075_world_content_suppressed = $false
    wp1075_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1075_measurement_gate_passed = $measurementGate
    wp1075_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1075_OFFICE_ACTOR_HEAP stage={0} route={1} capacity={2} ' +
    'trace={3} targets={4} pairs={5} unpaired={6} render_pairs={7} ' +
    'largest={8}:{9}:{10} combined={11} render_total={12} mechanics={13} ' +
    'physics={14} particles={15} lua={16} fps={17:F3} measurement={18}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $targetCount, $paired.Count, $unpairedBegins.Count,
    $renderPairs.Count, $largestId, $largestSubstage, $largestUsedDelta,
    $largestCombinedConsumed, (Get-SubstageTotal 'rendering_insertion'),
    (Get-SubstageTotal 'mechanics_registration'), (Get-SubstageTotal 'physics_insertion'),
    ((Get-SubstageTotal 'ripple_emitter') + (Get-SubstageTotal 'looping_particles')),
    (Get-SubstageTotal 'lua_notification'), $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
