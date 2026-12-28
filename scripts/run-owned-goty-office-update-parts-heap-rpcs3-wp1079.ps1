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
        throw "WP-1079 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$targetIds = @('chargen door guard', 'chargen captain', 'chargen class')
$expectedSubstages = @(
    'update_parts_total',
    'arrow_ammunition_reset',
    'slot_robe',
    'slot_skirt',
    'slot_helmet',
    'slot_cuirass',
    'slot_greaves',
    'slot_left_pauldron',
    'slot_right_pauldron',
    'slot_boots',
    'slot_left_gauntlet',
    'slot_right_gauntlet',
    'slot_shirt',
    'slot_pants',
    'slot_carried_left',
    'slot_carried_right',
    'head_hair',
    'carried_light',
    'visible_equipment',
    'body_parts_lookup',
    'body_part_assembly',
    'body_neck',
    'body_cuirass',
    'body_groin',
    'body_skirt',
    'body_right_hand',
    'body_left_hand',
    'body_right_wrist',
    'body_left_wrist',
    'body_shield',
    'body_right_forearm',
    'body_left_forearm',
    'body_right_upperarm',
    'body_left_upperarm',
    'body_right_foot',
    'body_left_foot',
    'body_right_ankle',
    'body_left_ankle',
    'body_right_knee',
    'body_left_knee',
    'body_right_leg',
    'body_left_leg',
    'body_right_pauldron',
    'body_left_pauldron',
    'body_weapon',
    'body_tail',
    'arrow_restore'
)
$stageMatched = $stage.work_package -eq 'WP-1079' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57409153 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 4361 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_update_parts_heap_enabled `
    -and $stage.office_update_parts_heap_cell -eq 'Seyda Neen, Census and Excise Office' `
    -and [bool]$stage.office_update_parts_allocator_and_system_memory_traced `
    -and -not [bool]$stage.office_update_parts_order_changed `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and @($stage.office_update_parts_heap_targets).Count -eq 3 `
    -and @($stage.office_update_parts_substages).Count -eq 47 `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '29d412a1a72a8954eea412f6e6f2a70138e425ce924b22e43934d4b775358501'
if (-not $stageMatched) {
    throw 'WP-1079 office update-parts stage identity drifted'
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
        throw "WP-1079 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$tracePattern = '(?m)^OPENMW_PS3_WP1079_OFFICE_UPDATE_PARTS_HEAP schema=1 ' +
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
$updatePartsPairs = @($paired | Where-Object { $_.substage -eq 'update_parts_total' })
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
    -and $paired.Count -eq 141 -and $unpairedBegins.Count -eq 0 `
    -and $updatePartsPairs.Count -eq 3 `
    -and $performanceGate

$result.work_package = 'WP-1079'
$fields = [ordered]@{
    wp1079_base_runner_exit_code = $baseExitCode
    wp1079_stage_matched = $stageMatched
    wp1079_trace_count = $traceMatches.Count
    wp1079_target_count = $targetCount
    wp1079_paired_substage_count = $paired.Count
    wp1079_unpaired_begin_count = $unpairedBegins.Count
    wp1079_update_parts_pair_count = $updatePartsPairs.Count
    wp1079_largest_id = $largestId
    wp1079_largest_substage = $largestSubstage
    wp1079_largest_used_delta = $largestUsedDelta
    wp1079_largest_combined_free_consumed = $largestCombinedConsumed
    wp1079_door_guard_update_parts_used_delta = `
        (Get-UsedDelta 'chargen door guard' 'update_parts_total')
    wp1079_captain_update_parts_used_delta = `
        (Get-UsedDelta 'chargen captain' 'update_parts_total')
    wp1079_class_update_parts_used_delta = `
        (Get-UsedDelta 'chargen class' 'update_parts_total')
    wp1079_update_parts_total_used_delta_total = (Get-SubstageTotal 'update_parts_total')
    wp1079_arrow_ammunition_reset_used_delta_total = (Get-SubstageTotal 'arrow_ammunition_reset')
    wp1079_slot_robe_used_delta_total = (Get-SubstageTotal 'slot_robe')
    wp1079_slot_skirt_used_delta_total = (Get-SubstageTotal 'slot_skirt')
    wp1079_slot_helmet_used_delta_total = (Get-SubstageTotal 'slot_helmet')
    wp1079_slot_cuirass_used_delta_total = (Get-SubstageTotal 'slot_cuirass')
    wp1079_slot_greaves_used_delta_total = (Get-SubstageTotal 'slot_greaves')
    wp1079_slot_left_pauldron_used_delta_total = (Get-SubstageTotal 'slot_left_pauldron')
    wp1079_slot_right_pauldron_used_delta_total = (Get-SubstageTotal 'slot_right_pauldron')
    wp1079_slot_boots_used_delta_total = (Get-SubstageTotal 'slot_boots')
    wp1079_slot_left_gauntlet_used_delta_total = (Get-SubstageTotal 'slot_left_gauntlet')
    wp1079_slot_right_gauntlet_used_delta_total = (Get-SubstageTotal 'slot_right_gauntlet')
    wp1079_slot_shirt_used_delta_total = (Get-SubstageTotal 'slot_shirt')
    wp1079_slot_pants_used_delta_total = (Get-SubstageTotal 'slot_pants')
    wp1079_slot_carried_left_used_delta_total = (Get-SubstageTotal 'slot_carried_left')
    wp1079_slot_carried_right_used_delta_total = (Get-SubstageTotal 'slot_carried_right')
    wp1079_head_hair_used_delta_total = (Get-SubstageTotal 'head_hair')
    wp1079_carried_light_used_delta_total = (Get-SubstageTotal 'carried_light')
    wp1079_visible_equipment_used_delta_total = (Get-SubstageTotal 'visible_equipment')
    wp1079_body_parts_lookup_used_delta_total = (Get-SubstageTotal 'body_parts_lookup')
    wp1079_body_part_assembly_used_delta_total = (Get-SubstageTotal 'body_part_assembly')
    wp1079_body_neck_used_delta_total = (Get-SubstageTotal 'body_neck')
    wp1079_body_cuirass_used_delta_total = (Get-SubstageTotal 'body_cuirass')
    wp1079_body_groin_used_delta_total = (Get-SubstageTotal 'body_groin')
    wp1079_body_skirt_used_delta_total = (Get-SubstageTotal 'body_skirt')
    wp1079_body_right_hand_used_delta_total = (Get-SubstageTotal 'body_right_hand')
    wp1079_body_left_hand_used_delta_total = (Get-SubstageTotal 'body_left_hand')
    wp1079_body_right_wrist_used_delta_total = (Get-SubstageTotal 'body_right_wrist')
    wp1079_body_left_wrist_used_delta_total = (Get-SubstageTotal 'body_left_wrist')
    wp1079_body_shield_used_delta_total = (Get-SubstageTotal 'body_shield')
    wp1079_body_right_forearm_used_delta_total = (Get-SubstageTotal 'body_right_forearm')
    wp1079_body_left_forearm_used_delta_total = (Get-SubstageTotal 'body_left_forearm')
    wp1079_body_right_upperarm_used_delta_total = (Get-SubstageTotal 'body_right_upperarm')
    wp1079_body_left_upperarm_used_delta_total = (Get-SubstageTotal 'body_left_upperarm')
    wp1079_body_right_foot_used_delta_total = (Get-SubstageTotal 'body_right_foot')
    wp1079_body_left_foot_used_delta_total = (Get-SubstageTotal 'body_left_foot')
    wp1079_body_right_ankle_used_delta_total = (Get-SubstageTotal 'body_right_ankle')
    wp1079_body_left_ankle_used_delta_total = (Get-SubstageTotal 'body_left_ankle')
    wp1079_body_right_knee_used_delta_total = (Get-SubstageTotal 'body_right_knee')
    wp1079_body_left_knee_used_delta_total = (Get-SubstageTotal 'body_left_knee')
    wp1079_body_right_leg_used_delta_total = (Get-SubstageTotal 'body_right_leg')
    wp1079_body_left_leg_used_delta_total = (Get-SubstageTotal 'body_left_leg')
    wp1079_body_right_pauldron_used_delta_total = (Get-SubstageTotal 'body_right_pauldron')
    wp1079_body_left_pauldron_used_delta_total = (Get-SubstageTotal 'body_left_pauldron')
    wp1079_body_weapon_used_delta_total = (Get-SubstageTotal 'body_weapon')
    wp1079_body_tail_used_delta_total = (Get-SubstageTotal 'body_tail')
    wp1079_arrow_restore_used_delta_total = (Get-SubstageTotal 'arrow_restore')
    wp1079_capacity_preserved = $capacityPreserved
    wp1079_route_preserved = $routePreserved
    wp1079_sim_fps_average = $simulationFps
    wp1079_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1079_performance_gate_passed = $performanceGate
    wp1079_office_reached = ($null -ne $result.PSObject.Properties['wp1061_office_reached_count'] `
        -and [int]$result.wp1061_office_reached_count -eq 1)
    wp1079_single_player_product_gate_passed = $false
    wp1079_world_content_suppressed = $false
    wp1079_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1079_measurement_gate_passed = $measurementGate
    wp1079_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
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

Write-Output (('WP1079_OFFICE_UPDATE_PARTS_HEAP stage={0} route={1} capacity={2} ' +
    'trace={3} targets={4} pairs={5} unpaired={6} parts_pairs={7} ' +
    'largest={8}:{9}:{10} combined={11} total={12} slots={13} body={14} ' +
    'head_hair={15} fps={16:F3} measurement={17}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $targetCount, $paired.Count, $unpairedBegins.Count,
    $updatePartsPairs.Count, $largestId, $largestSubstage, $largestUsedDelta,
    $largestCombinedConsumed, (Get-SubstageTotal 'update_parts_total'),
    ((Get-SubstageTotal 'slot_robe') + (Get-SubstageTotal 'slot_skirt') +
        (Get-SubstageTotal 'slot_helmet') + (Get-SubstageTotal 'slot_cuirass') +
        (Get-SubstageTotal 'slot_greaves') + (Get-SubstageTotal 'slot_left_pauldron') +
        (Get-SubstageTotal 'slot_right_pauldron') + (Get-SubstageTotal 'slot_boots') +
        (Get-SubstageTotal 'slot_left_gauntlet') + (Get-SubstageTotal 'slot_right_gauntlet') +
        (Get-SubstageTotal 'slot_shirt') + (Get-SubstageTotal 'slot_pants') +
        (Get-SubstageTotal 'slot_carried_left') + (Get-SubstageTotal 'slot_carried_right')),
    (Get-SubstageTotal 'body_part_assembly'), (Get-SubstageTotal 'head_hair'),
    $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
