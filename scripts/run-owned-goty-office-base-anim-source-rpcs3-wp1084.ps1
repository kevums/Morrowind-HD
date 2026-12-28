[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)][string] $StageRoot,
    [Parameter(Mandatory = $true)][string] $EvidenceDirectory,
    [ValidateRange(60, 900)][int] $TimeoutSeconds = 300,
    [ValidateRange(30, 1200)][int] $PostSessionGraceSeconds = 300,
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
        throw "WP-1084 required file is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1084' `
    -and $stage.source_work_package -eq 'WP-1068' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.wp1068_loaded_image_bytes -eq 57404792 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57408696 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 3904 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_base_anim_source_trace_enabled `
    -and @($stage.office_base_anim_source_trace_actors).Count -eq 3 `
    -and [bool]$stage.office_npc_cache_reclaim_enabled `
    -and $stage.office_npc_cache_reclaim_actor -eq 'chargen class' `
    -and $stage.office_npc_cache_reclaim_boundary -eq 'after_required_npc_assembly' `
    -and [bool]$stage.office_scene_cache_only `
    -and -not [bool]$stage.all_resource_managers_cleared `
    -and [bool]$stage.live_clone_template_refs_preserved `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.actor_appearance_or_equipment_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '0a15d4bb8687f6db916c2e10d712098f347458fd35b7283e644821d2ffd76b9c'
if (-not $stageMatched) { throw 'WP-1084 stage identity drifted' }

$baseRunner = Join-Path $PSScriptRoot 'run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1'
$arguments = @('-NoProfile','-ExecutionPolicy','Bypass','-File',$baseRunner,
    '-Rpcs3Exe',$Rpcs3Exe,'-StageRoot',$StageRoot,'-EvidenceDirectory',$EvidenceDirectory,
    '-TimeoutSeconds',$TimeoutSeconds,'-PostSessionGraceSeconds',$PostSessionGraceSeconds)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1084 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyLines = @([string](Get-Content -LiteralPath $ttyPath -Raw) -split "`r?`n")
$actorPattern = '^OPENMW_PS3_WP1084_BASE_ANIM_SOURCE_ACTOR schema=1 event=(?<event>begin|end) id=(?<id>.+)$'
$substagePattern = '^OPENMW_PS3_WP1084_BASE_ANIM_SOURCE_SUBSTAGE schema=1 stage=(?<stage>[^ ]+) ' +
    'result=(?<result>-?[0-9]+) system_available=(?<available>[0-9]+) ' +
    'arena=(?<arena>-?[0-9]+) used=(?<used>-?[0-9]+) free=(?<free>-?[0-9]+) ' +
    'top=(?<top>-?[0-9]+) free_chunks=(?<chunks>-?[0-9]+) ' +
    'mmapped_regions=(?<regions>-?[0-9]+) mmapped_bytes=(?<mapped>-?[0-9]+)$'
$actorOrder = @('chargen door guard', 'chargen captain', 'chargen class')
$recordsByActor = @{}
foreach ($actor in $actorOrder) { $recordsByActor[$actor] = [Collections.ArrayList]::new() }
$currentActor = $null
$actorEvents = [Collections.ArrayList]::new()
$parseFailures = 0
foreach ($line in $ttyLines) {
    $actorMatch = [regex]::Match($line, $actorPattern)
    if ($actorMatch.Success) {
        $event = $actorMatch.Groups['event'].Value
        $id = $actorMatch.Groups['id'].Value
        [void]$actorEvents.Add("${event}:${id}")
        if (-not $recordsByActor.ContainsKey($id)) { $parseFailures++; continue }
        if ($event -eq 'begin') {
            if ($null -ne $currentActor) { $parseFailures++ }
            $currentActor = $id
        } else {
            if ($currentActor -ne $id) { $parseFailures++ }
            $currentActor = $null
        }
        continue
    }
    $substageMatch = [regex]::Match($line, $substagePattern)
    if ($substageMatch.Success) {
        # Existing player view-change telemetry also enables these generic
        # checkpoints. Only records bracketed by an office actor belong here.
        if ($null -eq $currentActor) { continue }
        [void]$recordsByActor[$currentActor].Add([pscustomobject]@{
            Stage = $substageMatch.Groups['stage'].Value
            Result = [int]$substageMatch.Groups['result'].Value
            Available = [int64]$substageMatch.Groups['available'].Value
            Used = [int64]$substageMatch.Groups['used'].Value
        })
    }
}
if ($null -ne $currentActor) { $parseFailures++ }

function Get-StageValue([object[]] $records, [string] $stage, [string] $property) {
    $matches = @($records | Where-Object { $_.Stage -eq $stage })
    if ($matches.Count -ne 1) { return $null }
    return [int64]$matches[0].$property
}
function Get-UsedDelta([object[]] $records, [string] $before, [string] $after) {
    $start = Get-StageValue $records $before 'Used'
    $finish = Get-StageValue $records $after 'Used'
    if ($null -eq $start -or $null -eq $finish) { return 0L }
    return [int64]($finish - $start)
}

$actorSummaries = [ordered]@{}
$totalUsed = 0L
$keyframeGetUsed = 0L
$controllerClonesUsed = 0L
$sourceListUsed = 0L
$groupIndexUsed = 0L
$controllerSourcesUsed = 0L
$accumulationUsed = 0L
$blendRulesUsed = 0L
$substageCount = 0
$structurePassed = $parseFailures -eq 0
foreach ($actor in $actorOrder) {
    $records = @($recordsByActor[$actor])
    $substageCount += $records.Count
    $total = Get-UsedDelta $records 'add_source_begin' 'add_source_complete'
    $keyframe = Get-UsedDelta $records 'keyframe_get_before' 'keyframe_get_ready'
    $controllers = Get-UsedDelta $records 'controller_clones_before' 'controller_clones_ready'
    $sourceList = Get-UsedDelta $records 'controller_clones_ready' 'source_list_ready'
    $groupIndex = Get-UsedDelta $records 'group_index_before' 'group_index_ready'
    $controllerSources = Get-UsedDelta $records 'controller_sources_before' 'controller_sources_ready'
    $accumulation = Get-UsedDelta $records 'accumulation_before' 'accumulation_ready'
    $blendRules = Get-UsedDelta $records 'blend_rules_before' 'blend_rules_ready'
    $requiredStages = @('add_source_begin','add_source_complete','keyframe_get_before',
        'keyframe_get_ready','controller_clones_before','controller_clones_ready',
        'source_list_ready','group_index_before','group_index_ready',
        'controller_sources_before','controller_sources_ready','accumulation_before',
        'accumulation_ready','blend_rules_before','blend_rules_ready')
    foreach ($requiredStage in $requiredStages) {
        if (@($records | Where-Object { $_.Stage -eq $requiredStage }).Count -ne 1) {
            $structurePassed = $false
        }
    }
    if (@($records | Where-Object { $_.Result -ne 0 }).Count -ne 0) { $structurePassed = $false }
    $known = $keyframe + $controllers + $sourceList + $groupIndex + $controllerSources +
        $accumulation + $blendRules
    $actorSummaries[$actor] = [ordered]@{
        trace_records = $records.Count
        total_used_delta_bytes = $total
        keyframe_get_used_delta_bytes = $keyframe
        controller_clones_used_delta_bytes = $controllers
        source_list_used_delta_bytes = $sourceList
        group_index_used_delta_bytes = $groupIndex
        controller_sources_used_delta_bytes = $controllerSources
        accumulation_used_delta_bytes = $accumulation
        blend_rules_used_delta_bytes = $blendRules
        other_used_delta_bytes = $total - $known
    }
    $totalUsed += $total
    $keyframeGetUsed += $keyframe
    $controllerClonesUsed += $controllers
    $sourceListUsed += $sourceList
    $groupIndexUsed += $groupIndex
    $controllerSourcesUsed += $controllerSources
    $accumulationUsed += $accumulation
    $blendRulesUsed += $blendRules
}
$expectedEvents = @(
    'begin:chargen door guard','end:chargen door guard',
    'begin:chargen captain','end:chargen captain',
    'begin:chargen class','end:chargen class'
)
$actorSequencePassed = $actorEvents.Count -eq $expectedEvents.Count `
    -and @(Compare-Object -ReferenceObject $expectedEvents -DifferenceObject @($actorEvents) -SyncWindow 0).Count -eq 0
$structurePassed = $structurePassed -and $actorSequencePassed

$cachePattern = '(?m)^OPENMW_PS3_WP1084_OFFICE_NPC_CACHE_RECLAIM schema=1 ' +
    'id=(?<id>.*?) destination=(?<destination>.*?) scene_cache_only=(?<scene>[01]) ' +
    'all_resource_managers_cleared=(?<all>[01]) live_clone_template_refs_preserved=(?<refs>[01]) ' +
    'allocator_trim_result=(?<trim_result>-?[0-9]+) before_result=(?<before_result>-?[0-9]+) ' +
    'before_available=(?<before_available>[0-9]+) before_arena=(?<before_arena>-?[0-9]+) ' +
    'before_used=(?<before_used>-?[0-9]+) before_free=(?<before_free>-?[0-9]+) ' +
    'before_releasable=(?<before_releasable>-?[0-9]+) after_clear_result=(?<after_result>-?[0-9]+) ' +
    'after_clear_available=(?<after_available>[0-9]+) after_clear_arena=(?<after_arena>-?[0-9]+) ' +
    'after_clear_used=(?<after_used>-?[0-9]+) after_clear_free=(?<after_free>-?[0-9]+) ' +
    'after_clear_releasable=(?<after_releasable>-?[0-9]+) after_trim_result=(?<trim_memory_result>-?[0-9]+) ' +
    'after_trim_available=(?<trim_available>[0-9]+) after_trim_arena=(?<trim_arena>-?[0-9]+) ' +
    'after_trim_used=(?<trim_used>-?[0-9]+) after_trim_free=(?<trim_free>-?[0-9]+) ' +
    'after_trim_releasable=(?<trim_releasable>-?[0-9]+)$'
$tty = $ttyLines -join "`n"
$cacheMatches = [regex]::Matches($tty, $cachePattern)
$cache = if ($cacheMatches.Count -eq 1) { $cacheMatches[0] } else { $null }
function Get-CacheInt64([string] $name) {
    if ($null -eq $cache) { return 0L }
    return [int64]$cache.Groups[$name].Value
}
$cachePassed = $cacheMatches.Count -eq 1 `
    -and $cache.Groups['id'].Value -eq 'chargen class' `
    -and $cache.Groups['destination'].Value -eq 'Seyda Neen, Census and Excise Office' `
    -and (Get-CacheInt64 'scene') -eq 1 -and (Get-CacheInt64 'all') -eq 0 `
    -and (Get-CacheInt64 'refs') -eq 1 -and (Get-CacheInt64 'before_result') -eq 0 `
    -and (Get-CacheInt64 'after_result') -eq 0 -and (Get-CacheInt64 'trim_memory_result') -eq 0
$hasRouteFields = $null -ne $result.PSObject.Properties['wp1061_guard_follow_begin_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_guard_goal_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_resident_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_press_count']
$routePreserved = $hasRouteFields -and [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$capacityPreserved = [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$measurementGate = $stageMatched -and $routePreserved -and $capacityPreserved `
    -and $structurePassed -and $cachePassed -and $totalUsed -gt 0
$simulationFps = [double]$result.wp1055_sim_fps_average
$knownTotal = $keyframeGetUsed + $controllerClonesUsed + $sourceListUsed + $groupIndexUsed +
    $controllerSourcesUsed + $accumulationUsed + $blendRulesUsed

$result.work_package = 'WP-1084'
$fields = [ordered]@{
    wp1084_base_runner_exit_code = $baseExitCode
    wp1084_stage_matched = $stageMatched
    wp1084_actor_event_count = $actorEvents.Count
    wp1084_actor_sequence_passed = $actorSequencePassed
    wp1084_parse_failure_count = $parseFailures
    wp1084_substage_trace_count = $substageCount
    wp1084_actor_summaries = $actorSummaries
    wp1084_total_used_delta_bytes = $totalUsed
    wp1084_keyframe_get_used_delta_bytes = $keyframeGetUsed
    wp1084_controller_clones_used_delta_bytes = $controllerClonesUsed
    wp1084_source_list_used_delta_bytes = $sourceListUsed
    wp1084_group_index_used_delta_bytes = $groupIndexUsed
    wp1084_controller_sources_used_delta_bytes = $controllerSourcesUsed
    wp1084_accumulation_used_delta_bytes = $accumulationUsed
    wp1084_blend_rules_used_delta_bytes = $blendRulesUsed
    wp1084_other_used_delta_bytes = $totalUsed - $knownTotal
    wp1084_cache_trace_count = $cacheMatches.Count
    wp1084_cache_heap_reclaimed_bytes = (Get-CacheInt64 'before_used') - (Get-CacheInt64 'after_used')
    wp1084_cache_system_released_bytes = (Get-CacheInt64 'after_available') - (Get-CacheInt64 'before_available')
    wp1084_capacity_preserved = $capacityPreserved
    wp1084_route_preserved = $routePreserved
    wp1084_sim_fps_average = $simulationFps
    wp1084_office_actors_suppressed = $false
    wp1084_actor_appearance_or_equipment_suppressed = $false
    wp1084_single_player_product_gate_passed = $false
    wp1084_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1084_measurement_gate_passed = $measurementGate
    wp1084_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } |
    Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (('WP1084_OFFICE_BASE_ANIM_SOURCE stage={0} route={1} capacity={2} ' +
    'actors={3} traces={4} total={5} keyframe={6} controllers={7} groups={8} ' +
    'other={9} cache={10} fps={11:F3} measurement={12}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    ($actorEvents.Count / 2), $substageCount, $totalUsed, $keyframeGetUsed,
    $controllerClonesUsed, $groupIndexUsed, ($totalUsed - $knownTotal),
    ((Get-CacheInt64 'before_used') - (Get-CacheInt64 'after_used')),
    $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
