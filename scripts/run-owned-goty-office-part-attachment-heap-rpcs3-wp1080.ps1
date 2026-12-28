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
        throw "WP-1080 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$targetIds = @('chargen door guard', 'chargen captain', 'chargen class')
$expectedSubstages = @(
    'individual_part_total',
    'part_state_setup',
    'insert_bounded_part_total',
    'actor_attach_total',
    'template_lookup',
    'attachment_node_lookup',
    'sceneutil_attach_total',
    'rig_handle',
    'rig_scan',
    'rig_clone',
    'rig_template_ref',
    'rig_finalize',
    'node_clone',
    'bone_offset_scan',
    'transform_setup',
    'node_finalize',
    'enchanted_glow',
    'part_holder',
    'sound_setup',
    'controller_setup'
)
$stageMatched = $stage.work_package -eq 'WP-1080' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57414281 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 9489 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_part_attachment_heap_enabled `
    -and $stage.office_part_attachment_heap_cell -eq 'Seyda Neen, Census and Excise Office' `
    -and [bool]$stage.office_part_attachment_allocator_and_system_memory_traced `
    -and -not [bool]$stage.office_part_attachment_order_changed `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and @($stage.office_part_attachment_heap_targets).Count -eq 3 `
    -and @($stage.office_part_attachment_substages).Count -eq 20 `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'f0ad39dc0ec089c30bc8c779c2870d43bfd70804747911c5c5aebee3d51cd66c'
if (-not $stageMatched) {
    throw 'WP-1080 office part-attachment stage identity drifted'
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
        throw "WP-1080 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$tracePattern = '(?m)^OPENMW_PS3_WP1080_OFFICE_PART_ATTACHMENT_HEAP schema=1 ' +
    'id=(?<id>.*?) sequence=(?<sequence>[0-9]+) part=(?<part>-?[0-9]+) ' +
    'group=(?<group>-?[0-9]+) event=(?<event>before|after) ' +
    'layer=(?<substage>[a-z_]+) result=0 ' +
    'system_available=(?<available>[0-9]+) arena=(?<arena>[0-9]+) ' +
    'used=(?<used>[0-9]+) free=(?<free>[0-9]+) top=(?<top>[0-9]+) ' +
    'free_chunks=(?<chunks>[0-9]+) mmapped_regions=(?<regions>[0-9]+) ' +
    'mmapped_bytes=(?<mapped>[0-9]+)$'
$traceMatches = [regex]::Matches($tty, $tracePattern)
$records = @($traceMatches | ForEach-Object {
    [pscustomobject]@{
        id = $_.Groups['id'].Value
        sequence = [int]$_.Groups['sequence'].Value
        part = [int]$_.Groups['part'].Value
        group = [int]$_.Groups['group'].Value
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
$beginRecords = @($records | Where-Object { $_.event -eq 'before' })
foreach ($before in $beginRecords) {
    $after = @($records | Where-Object {
        $_.id -eq $before.id -and $_.sequence -eq $before.sequence -and $_.substage -eq $before.substage -and $_.event -eq 'after'
    }) | Select-Object -First 1
    if ($null -ne $after) {
        $paired += [pscustomobject]@{
            id = $before.id
            sequence = $before.sequence
            part = $before.part
            group = $before.group
            substage = $before.substage
            used_delta = $after.used - $before.used
            system_consumed = $before.available - $after.available
            allocator_free_consumed = $before.free - $after.free
            combined_free_consumed = ($before.available + $before.free) - ($after.available + $after.free)
        }
    }
}
$unpairedBegins = @($beginRecords | Where-Object {
    $before = $_
    -not ($records | Where-Object {
        $_.id -eq $before.id -and $_.sequence -eq $before.sequence -and $_.substage -eq $before.substage -and $_.event -eq 'after'
    })
})
$targetCount = @($targetIds | Where-Object {
    $id = $_
    @($records | Where-Object { $_.id -eq $id }).Count -gt 0
}).Count
$sequenceKeys = @($records | ForEach-Object { '{0}|{1}' -f $_.id, $_.sequence } | Sort-Object -Unique)
$sequenceCount = $sequenceKeys.Count
$individualPartPairs = @($paired | Where-Object { $_.substage -eq 'individual_part_total' })
$sceneAttachPairs = @($paired | Where-Object { $_.substage -eq 'sceneutil_attach_total' })
$clonePairs = @($paired | Where-Object { $_.substage -eq 'rig_clone' -or $_.substage -eq 'node_clone' })
$observedSubstageCount = @(
    $records | ForEach-Object { $_.substage } | Sort-Object -Unique
).Count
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

function Get-PartTotal([int] $part) {
    $matches = @($individualPartPairs | Where-Object { $_.part -eq $part })
    if ($matches.Count -eq 0) { return 0L }
    return [int64](($matches | Measure-Object -Property used_delta -Sum).Sum)
}

function Get-GroupTotal([int] $group) {
    $matches = @($individualPartPairs | Where-Object { $_.group -eq $group })
    if ($matches.Count -eq 0) { return 0L }
    return [int64](($matches | Measure-Object -Property used_delta -Sum).Sum)
}

$individualPartMeasurements = @($individualPartPairs | ForEach-Object {
    [pscustomobject]@{
        id = $_.id
        sequence = $_.sequence
        part = $_.part
        group = $_.group
        used_delta = $_.used_delta
        combined_free_consumed = $_.combined_free_consumed
    }
})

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
$measurementGate = $stageMatched -and $capacityPreserved -and $routePreserved -and $traceMatches.Count -gt 0 -and $targetCount -eq 3 -and $sequenceCount -gt 0 -and $paired.Count -gt 0 -and $unpairedBegins.Count -eq 0 -and $individualPartPairs.Count -eq $sequenceCount -and $sceneAttachPairs.Count -eq $sequenceCount -and $clonePairs.Count -eq $sequenceCount -and $performanceGate

$result.work_package = 'WP-1080'
$fields = [ordered]@{
    wp1080_base_runner_exit_code = $baseExitCode
    wp1080_stage_matched = $stageMatched
    wp1080_trace_count = $traceMatches.Count
    wp1080_target_count = $targetCount
    wp1080_sequence_count = $sequenceCount
    wp1080_observed_substage_count = $observedSubstageCount
    wp1080_paired_substage_count = $paired.Count
    wp1080_unpaired_begin_count = $unpairedBegins.Count
    wp1080_individual_part_pair_count = $individualPartPairs.Count
    wp1080_scene_attach_pair_count = $sceneAttachPairs.Count
    wp1080_clone_pair_count = $clonePairs.Count
    wp1080_largest_id = $largestId
    wp1080_largest_substage = $largestSubstage
    wp1080_largest_used_delta = $largestUsedDelta
    wp1080_largest_combined_free_consumed = $largestCombinedConsumed
    wp1080_individual_part_total_used_delta_total = (Get-SubstageTotal 'individual_part_total')
    wp1080_part_state_setup_used_delta_total = (Get-SubstageTotal 'part_state_setup')
    wp1080_insert_bounded_part_total_used_delta_total = (Get-SubstageTotal 'insert_bounded_part_total')
    wp1080_actor_attach_total_used_delta_total = (Get-SubstageTotal 'actor_attach_total')
    wp1080_template_lookup_used_delta_total = (Get-SubstageTotal 'template_lookup')
    wp1080_attachment_node_lookup_used_delta_total = (Get-SubstageTotal 'attachment_node_lookup')
    wp1080_sceneutil_attach_total_used_delta_total = (Get-SubstageTotal 'sceneutil_attach_total')
    wp1080_rig_handle_used_delta_total = (Get-SubstageTotal 'rig_handle')
    wp1080_rig_scan_used_delta_total = (Get-SubstageTotal 'rig_scan')
    wp1080_rig_clone_used_delta_total = (Get-SubstageTotal 'rig_clone')
    wp1080_rig_template_ref_used_delta_total = (Get-SubstageTotal 'rig_template_ref')
    wp1080_rig_finalize_used_delta_total = (Get-SubstageTotal 'rig_finalize')
    wp1080_node_clone_used_delta_total = (Get-SubstageTotal 'node_clone')
    wp1080_bone_offset_scan_used_delta_total = (Get-SubstageTotal 'bone_offset_scan')
    wp1080_transform_setup_used_delta_total = (Get-SubstageTotal 'transform_setup')
    wp1080_node_finalize_used_delta_total = (Get-SubstageTotal 'node_finalize')
    wp1080_enchanted_glow_used_delta_total = (Get-SubstageTotal 'enchanted_glow')
    wp1080_part_holder_used_delta_total = (Get-SubstageTotal 'part_holder')
    wp1080_sound_setup_used_delta_total = (Get-SubstageTotal 'sound_setup')
    wp1080_controller_setup_used_delta_total = (Get-SubstageTotal 'controller_setup')
    wp1080_head_part_used_delta_total = (Get-PartTotal 0)
    wp1080_hair_part_used_delta_total = (Get-PartTotal 1)
    wp1080_cuirass_part_used_delta_total = (Get-PartTotal 3)
    wp1080_right_hand_part_used_delta_total = (Get-PartTotal 6)
    wp1080_bare_body_group_used_delta_total = (Get-GroupTotal -1)
    wp1080_individual_part_measurements = $individualPartMeasurements
    wp1080_capacity_preserved = $capacityPreserved
    wp1080_route_preserved = $routePreserved
    wp1080_sim_fps_average = $simulationFps
    wp1080_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1080_performance_gate_passed = $performanceGate
    wp1080_office_actor_construction_reached = ($targetCount -eq 3)
    wp1080_single_player_product_gate_passed = $false
    wp1080_world_content_suppressed = $false
    wp1080_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1080_measurement_gate_passed = $measurementGate
    wp1080_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })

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

Write-Output (('WP1080_OFFICE_PART_ATTACHMENT_HEAP stage={0} route={1} capacity={2} ' +
    'trace={3} targets={4} sequences={5} pairs={6} unpaired={7} attach={8} clone={9} ' +
    'observed_layers={10} largest={11}:{12}:{13} individual={14} template={15} ' +
    'rig_clone={16} node_clone={17} controllers={18} fps={19:F3} measurement={20}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $targetCount, $sequenceCount, $paired.Count,
    $unpairedBegins.Count, $sceneAttachPairs.Count, $clonePairs.Count,
    $observedSubstageCount, $largestId, $largestSubstage, $largestUsedDelta,
    (Get-SubstageTotal 'individual_part_total'), (Get-SubstageTotal 'template_lookup'),
    (Get-SubstageTotal 'rig_clone'), (Get-SubstageTotal 'node_clone'),
    (Get-SubstageTotal 'controller_setup'), $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
