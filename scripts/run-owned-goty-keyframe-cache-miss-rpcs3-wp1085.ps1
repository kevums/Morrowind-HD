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
        throw "WP-1085 required file is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$wp1086Stage = $stage.work_package -eq 'WP-1086'
$stageMatched = ($stage.work_package -eq 'WP-1085' -or $wp1086Stage) `
    -and $stage.source_work_package -eq 'WP-1068' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and [int]$stage.linked_imports -eq 585 `
    -and [int]$stage.inline_savres_branch_count -eq 0 `
    -and [int64]$stage.wp1068_loaded_image_bytes -eq 57404792 `
    -and [int64]$stage.optimized_loaded_image_bytes -eq $(if ($wp1086Stage) { 57411800 } else { 57408720 }) `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq $(if ($wp1086Stage) { 7008 } else { 3928 }) `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.keyframe_cache_miss_trace_enabled `
    -and @($stage.keyframe_cache_miss_trace_actors).Count -eq 3 `
    -and @($stage.keyframe_cache_miss_trace_layers).Count -eq 9 `
    -and (-not $wp1086Stage -or ( `
        [bool]$stage.compact_ps3_linear_keyframes_enabled `
        -and [bool]$stage.quadratic_tcb_tangent_storage_split `
        -and [bool]$stage.quadratic_tcb_interpolation_preserved)) `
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
        -eq $(if ($wp1086Stage) {
            'ee87646bf2b798c469bf99364c03cd255df9cca48f555b769342dfa4aaf34266'
        } else {
            '259fcd65a7c89be5b1951af7f98b3699efff6700a0055ab196a8d6c2f1b115cc'
        })
if (-not $stageMatched) { throw 'WP-1085 stage identity drifted' }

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
        throw "WP-1085 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyLines = @([string](Get-Content -LiteralPath $ttyPath -Raw) -split "`r?`n")
$actorPattern = '^OPENMW_PS3_WP1085_KEYFRAME_CACHE_MISS_ACTOR schema=1 event=(?<event>begin|end) id=(?<id>.+)$'
$substagePattern = '^OPENMW_PS3_WP1085_KEYFRAME_CACHE_MISS_SUBSTAGE schema=1 stage=(?<stage>[^ ]+) ' +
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
        # Player setup may load the same shared keyframes. Only office-actor
        # records inside the explicit brackets belong to this measurement.
        if ($null -eq $currentActor) { continue }
        [void]$recordsByActor[$currentActor].Add([pscustomobject]@{
            Stage = $substageMatch.Groups['stage'].Value
            Result = [int]$substageMatch.Groups['result'].Value
            Available = [int64]$substageMatch.Groups['available'].Value
            Arena = [int64]$substageMatch.Groups['arena'].Value
            Used = [int64]$substageMatch.Groups['used'].Value
            Free = [int64]$substageMatch.Groups['free'].Value
            Top = [int64]$substageMatch.Groups['top'].Value
        })
    }
}
if ($null -ne $currentActor) { $parseFailures++ }

function Get-StageRecord([object[]] $records, [string] $stage) {
    $matches = @($records | Where-Object { $_.Stage -eq $stage })
    if ($matches.Count -ne 1) { return $null }
    return $matches[0]
}
function Get-Delta([object[]] $records, [string] $before, [string] $after, [string] $property) {
    $start = Get-StageRecord $records $before
    $finish = Get-StageRecord $records $after
    if ($null -eq $start -or $null -eq $finish) { return 0L }
    return [int64]($finish.$property - $start.$property)
}

$expectedMissStages = @('get_begin','cache_miss','holder_alloc_before','holder_alloc_ready',
    'nif_file_alloc_before','nif_file_alloc_ready','reader_construct_before',
    'reader_construct_ready','vfs_stream_before','vfs_stream_ready','reader_parse_before',
    'reader_parse_ready','load_kf_before','load_kf_ready','cache_add_before',
    'cache_add_ready','get_complete')
$expectedHitStages = @('get_begin','cache_hit')
$actorSummaries = [ordered]@{}
$structurePassed = $parseFailures -eq 0
$substageCount = 0
foreach ($actor in $actorOrder) {
    $records = @($recordsByActor[$actor])
    $substageCount += $records.Count
    $expected = if ($actor -eq 'chargen door guard') { $expectedMissStages } else { $expectedHitStages }
    $stages = @($records | ForEach-Object { $_.Stage })
    $sequencePassed = $stages.Count -eq $expected.Count `
        -and @(Compare-Object -ReferenceObject $expected -DifferenceObject $stages -SyncWindow 0).Count -eq 0
    if (-not $sequencePassed -or @($records | Where-Object { $_.Result -ne 0 }).Count -ne 0) {
        $structurePassed = $false
    }
    $begin = Get-StageRecord $records 'get_begin'
    $peak = if ($records.Count -gt 0) {
        @($records | Sort-Object Used -Descending | Select-Object -First 1)[0]
    } else { $null }
    $actorSummaries[$actor] = [ordered]@{
        trace_records = $records.Count
        stages = $stages
        sequence_passed = $sequencePassed
        cache_miss = @($records | Where-Object { $_.Stage -eq 'cache_miss' }).Count -eq 1
        cache_hit = @($records | Where-Object { $_.Stage -eq 'cache_hit' }).Count -eq 1
        total_get_used_delta_bytes = Get-Delta $records 'get_begin' 'get_complete' 'Used'
        total_get_available_delta_bytes = Get-Delta $records 'get_begin' 'get_complete' 'Available'
        raw_nif_parse_used_delta_bytes = Get-Delta $records 'reader_parse_before' 'reader_parse_ready' 'Used'
        keyframe_conversion_used_delta_bytes = Get-Delta $records 'load_kf_before' 'load_kf_ready' 'Used'
        raw_nif_release_used_delta_bytes = Get-Delta $records 'load_kf_ready' 'cache_add_before' 'Used'
        retained_holder_used_delta_bytes = Get-Delta $records 'cache_miss' 'cache_add_before' 'Used'
        cache_insert_used_delta_bytes = Get-Delta $records 'cache_add_before' 'cache_add_ready' 'Used'
        peak_used_bytes = $(if ($null -eq $peak) { 0L } else { [int64]$peak.Used })
        peak_used_growth_from_get_begin_bytes = $(if ($null -eq $peak -or $null -eq $begin) {
            0L
        } else { [int64]($peak.Used - $begin.Used) })
        peak_stage = $(if ($null -eq $peak) { '' } else { $peak.Stage })
    }
}
$expectedEvents = @(
    'begin:chargen door guard','end:chargen door guard',
    'begin:chargen captain','end:chargen captain',
    'begin:chargen class','end:chargen class'
)
$actorSequencePassed = $actorEvents.Count -eq $expectedEvents.Count `
    -and @(Compare-Object -ReferenceObject $expectedEvents -DifferenceObject @($actorEvents) -SyncWindow 0).Count -eq 0
$structurePassed = $structurePassed -and $actorSequencePassed

$cachePattern = '(?m)^OPENMW_PS3_WP1085_OFFICE_NPC_CACHE_RECLAIM schema=1 ' +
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
$door = $actorSummaries['chargen door guard']
$measurementGate = $stageMatched -and $routePreserved -and $capacityPreserved `
    -and $structurePassed -and $cachePassed -and [bool]$door.cache_miss `
    -and [int64]$door.total_get_used_delta_bytes -gt 0
$simulationFps = [double]$result.wp1055_sim_fps_average

$result.work_package = $stage.work_package
$fields = [ordered]@{
    wp1085_base_runner_exit_code = $baseExitCode
    wp1085_stage_matched = $stageMatched
    wp1085_actor_event_count = $actorEvents.Count
    wp1085_actor_sequence_passed = $actorSequencePassed
    wp1085_parse_failure_count = $parseFailures
    wp1085_substage_trace_count = $substageCount
    wp1085_actor_summaries = $actorSummaries
    wp1085_total_get_used_delta_bytes = [int64]$door.total_get_used_delta_bytes
    wp1085_raw_nif_parse_used_delta_bytes = [int64]$door.raw_nif_parse_used_delta_bytes
    wp1085_keyframe_conversion_used_delta_bytes = [int64]$door.keyframe_conversion_used_delta_bytes
    wp1085_raw_nif_release_used_delta_bytes = [int64]$door.raw_nif_release_used_delta_bytes
    wp1085_retained_holder_used_delta_bytes = [int64]$door.retained_holder_used_delta_bytes
    wp1085_cache_insert_used_delta_bytes = [int64]$door.cache_insert_used_delta_bytes
    wp1085_peak_used_growth_bytes = [int64]$door.peak_used_growth_from_get_begin_bytes
    wp1085_peak_stage = [string]$door.peak_stage
    wp1085_cache_trace_count = $cacheMatches.Count
    wp1085_cache_heap_reclaimed_bytes = (Get-CacheInt64 'before_used') - (Get-CacheInt64 'after_used')
    wp1085_cache_system_released_bytes = (Get-CacheInt64 'after_available') - (Get-CacheInt64 'before_available')
    wp1085_capacity_preserved = $capacityPreserved
    wp1085_route_preserved = $routePreserved
    wp1085_sim_fps_average = $simulationFps
    wp1085_office_actors_suppressed = $false
    wp1085_actor_appearance_or_equipment_suppressed = $false
    wp1085_single_player_product_gate_passed = $false
    wp1085_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1085_measurement_gate_passed = $measurementGate
    wp1085_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } |
    Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (('WP1085_KEYFRAME_CACHE_MISS stage={0} route={1} capacity={2} actors={3} ' +
    'traces={4} total={5} parse={6} convert={7} release={8} retained={9} peak={10}@{11} ' +
    'cache={12} fps={13:F3} measurement={14}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    ($actorEvents.Count / 2), $substageCount, [int64]$door.total_get_used_delta_bytes,
    [int64]$door.raw_nif_parse_used_delta_bytes,
    [int64]$door.keyframe_conversion_used_delta_bytes,
    [int64]$door.raw_nif_release_used_delta_bytes,
    [int64]$door.retained_holder_used_delta_bytes,
    [int64]$door.peak_used_growth_from_get_begin_bytes, [string]$door.peak_stage,
    ((Get-CacheInt64 'before_used') - (Get-CacheInt64 'after_used')),
    $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
