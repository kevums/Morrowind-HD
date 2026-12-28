[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 300,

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
        throw "WP-1077 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$targetIds = @('chargen door guard', 'chargen captain', 'chargen class')
$expectedSubstages = @(
    'constructor_total',
    'animation_time_sources',
    'light_list_callback',
    'container_store_lookup',
    'hidden_item_lights',
    'remove_effects',
    'npc_record',
    'head_animation_time',
    'weapon_animation_time',
    'part_slots',
    'sound_slots',
    'update_npc_base'
)
$stageMatched = $stage.work_package -eq 'WP-1077' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57408793 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 4001 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_npc_animation_heap_enabled `
    -and $stage.office_npc_animation_heap_cell -eq 'Seyda Neen, Census and Excise Office' `
    -and [bool]$stage.office_npc_animation_allocator_and_system_memory_traced `
    -and -not [bool]$stage.office_npc_animation_order_changed `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and @($stage.office_npc_animation_heap_targets).Count -eq 3 `
    -and @($stage.office_npc_animation_substages).Count -eq 12 `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'ea0d7d573a13a0e6ce4ea8efd495cf35ef73a14ed718163d6436f33a4adf9829'
if (-not $stageMatched) {
    throw 'WP-1077 office NPC-animation stage identity drifted'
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
        throw "WP-1077 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$tracePattern = '(?m)^OPENMW_PS3_WP1077_OFFICE_NPC_ANIMATION_HEAP schema=1 ' +
    'id=(?<id>.*?) event=(?<event>before|after) ' +
    'layer=(?<substage>[a-z_]+) result=0 ' +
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
$constructorPairs = @($paired | Where-Object { $_.substage -eq 'constructor_total' })
$updateNpcBasePairs = @($paired | Where-Object { $_.substage -eq 'update_npc_base' })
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

$hasRouteFields = $null -ne $result.PSObject.Properties['wp1061_guard_follow_begin_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_guard_goal_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_resident_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_press_count']
$routePreserved = $hasRouteFields `
    -and [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$hasCapacityFields = $null -ne $result.PSObject.Properties['wp1060_geometry_capacity'] `
    -and $null -ne $result.PSObject.Properties['wp1060_texture_capacity']
$capacityPreserved = $hasCapacityFields `
    -and [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$simulationFps = if ($null -eq $result.PSObject.Properties['wp1055_sim_fps_average']) {
    0.0
} else {
    [double]$result.wp1055_sim_fps_average
}
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$measurementGate = $stageMatched -and $capacityPreserved -and $routePreserved `
    -and $traceMatches.Count -gt 0 -and $targetCount -eq 3 `
    -and $paired.Count -eq 36 -and $unpairedBegins.Count -eq 0 `
    -and $constructorPairs.Count -eq 3 -and $updateNpcBasePairs.Count -eq 3 `
    -and $performanceGate

$result.work_package = 'WP-1077'
$fields = [ordered]@{
    wp1077_base_runner_exit_code = $baseExitCode
    wp1077_stage_matched = $stageMatched
    wp1077_trace_count = $traceMatches.Count
    wp1077_target_count = $targetCount
    wp1077_paired_substage_count = $paired.Count
    wp1077_unpaired_begin_count = $unpairedBegins.Count
    wp1077_constructor_pair_count = $constructorPairs.Count
    wp1077_update_npc_base_pair_count = $updateNpcBasePairs.Count
    wp1077_largest_id = $largestId
    wp1077_largest_substage = $largestSubstage
    wp1077_largest_used_delta = $largestUsedDelta
    wp1077_largest_combined_free_consumed = $largestCombinedConsumed
    wp1077_door_guard_constructor_used_delta = `
        (Get-UsedDelta 'chargen door guard' 'constructor_total')
    wp1077_captain_constructor_used_delta = `
        (Get-UsedDelta 'chargen captain' 'constructor_total')
    wp1077_class_constructor_used_delta = `
        (Get-UsedDelta 'chargen class' 'constructor_total')
    wp1077_constructor_used_delta_total = (Get-SubstageTotal 'constructor_total')
    wp1077_animation_time_sources_used_delta_total = (Get-SubstageTotal 'animation_time_sources')
    wp1077_light_list_callback_used_delta_total = (Get-SubstageTotal 'light_list_callback')
    wp1077_container_store_lookup_used_delta_total = (Get-SubstageTotal 'container_store_lookup')
    wp1077_hidden_item_lights_used_delta_total = (Get-SubstageTotal 'hidden_item_lights')
    wp1077_remove_effects_used_delta_total = (Get-SubstageTotal 'remove_effects')
    wp1077_npc_record_used_delta_total = (Get-SubstageTotal 'npc_record')
    wp1077_head_animation_time_used_delta_total = (Get-SubstageTotal 'head_animation_time')
    wp1077_weapon_animation_time_used_delta_total = (Get-SubstageTotal 'weapon_animation_time')
    wp1077_part_slots_used_delta_total = (Get-SubstageTotal 'part_slots')
    wp1077_sound_slots_used_delta_total = (Get-SubstageTotal 'sound_slots')
    wp1077_update_npc_base_used_delta_total = (Get-SubstageTotal 'update_npc_base')
    wp1077_capacity_preserved = $capacityPreserved
    wp1077_route_preserved = $routePreserved
    wp1077_sim_fps_average = $simulationFps
    wp1077_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1077_performance_gate_passed = $performanceGate
    wp1077_office_reached = ($null -ne $result.PSObject.Properties['wp1061_office_reached_count'] `
        -and [int]$result.wp1061_office_reached_count -eq 1)
    wp1077_single_player_product_gate_passed = $false
    wp1077_world_content_suppressed = $false
    wp1077_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1077_measurement_gate_passed = $measurementGate
    wp1077_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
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

Write-Output (('WP1077_OFFICE_NPC_ANIMATION_HEAP stage={0} route={1} capacity={2} ' +
    'trace={3} targets={4} pairs={5} unpaired={6} constructor_pairs={7} ' +
    'update_pairs={8} largest={9}:{10}:{11} combined={12} constructor={13} ' +
    'update_npc_base={14} fps={15:F3} measurement={16}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $targetCount, $paired.Count, $unpairedBegins.Count,
    $constructorPairs.Count, $updateNpcBasePairs.Count, $largestId, $largestSubstage,
    $largestUsedDelta, $largestCombinedConsumed, (Get-SubstageTotal 'constructor_total'),
    (Get-SubstageTotal 'update_npc_base'), $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
