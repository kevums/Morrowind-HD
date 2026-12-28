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
        throw "WP-1083 required file is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1083' `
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
    -and [int64]$stage.optimized_loaded_image_bytes -eq 57408121 `
    -and [int64]$stage.loaded_image_growth_vs_wp1068_bytes -eq 3329 `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.resource_cache_capacity_reduced `
    -and [bool]$stage.office_template_handle_reclaim_enabled `
    -and $stage.office_template_handle_reclaim_destination -eq 'Seyda Neen, Census and Excise Office' `
    -and $stage.office_template_handle_reclaim_actor -eq 'chargen class' `
    -and $stage.office_template_handle_reclaim_boundary -eq 'after_required_npc_assembly' `
    -and [bool]$stage.ps3_skeleton_whole_template_handle_refs_omitted `
    -and [bool]$stage.per_clone_template_refs_preserved `
    -and [bool]$stage.non_ps3_template_handle_policy_unchanged `
    -and [bool]$stage.office_scene_cache_only `
    -and -not [bool]$stage.all_resource_managers_cleared `
    -and [bool]$stage.allocator_trimmed_after_scene_cache_clear `
    -and -not [bool]$stage.office_actors_suppressed `
    -and -not [bool]$stage.actor_appearance_or_equipment_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and [bool]$stage.tes3mp_specific_work_parked `
    -and -not [bool]$stage.physical_hardware_target `
    -and -not [bool]$stage.physical_ps3_evidence `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'aa5e2284e9b53dcb525f1b50329dfdeeed458648b7ec61b22597a3225acd00db'
if (-not $stageMatched) { throw 'WP-1083 stage identity drifted' }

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
        throw "WP-1083 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$tracePattern = '(?m)^OPENMW_PS3_WP1083_OFFICE_NPC_TEMPLATE_RECLAIM schema=1 ' +
    'id=(?<id>.*?) destination=(?<destination>.*?) scene_cache_only=(?<scene>[01]) ' +
    'all_resource_managers_cleared=(?<all>[01]) ' +
    'whole_template_handle_refs_omitted=(?<omitted>[01]) ' +
    'per_clone_template_refs_preserved=(?<refs>[01]) allocator_trim_result=(?<trim_result>-?[0-9]+) ' +
    'before_result=(?<before_result>-?[0-9]+) before_available=(?<before_available>[0-9]+) ' +
    'before_arena=(?<before_arena>-?[0-9]+) before_used=(?<before_used>-?[0-9]+) ' +
    'before_free=(?<before_free>-?[0-9]+) before_releasable=(?<before_releasable>-?[0-9]+) ' +
    'after_clear_result=(?<after_clear_result>-?[0-9]+) after_clear_available=(?<after_clear_available>[0-9]+) ' +
    'after_clear_arena=(?<after_clear_arena>-?[0-9]+) after_clear_used=(?<after_clear_used>-?[0-9]+) ' +
    'after_clear_free=(?<after_clear_free>-?[0-9]+) after_clear_releasable=(?<after_clear_releasable>-?[0-9]+) ' +
    'after_trim_result=(?<after_trim_result>-?[0-9]+) after_trim_available=(?<after_trim_available>[0-9]+) ' +
    'after_trim_arena=(?<after_trim_arena>-?[0-9]+) after_trim_used=(?<after_trim_used>-?[0-9]+) ' +
    'after_trim_free=(?<after_trim_free>-?[0-9]+) after_trim_releasable=(?<after_trim_releasable>-?[0-9]+) ' +
    'cache_released=(?<cache_released>[0-9]+) trim_released=(?<trim_released>[0-9]+) ' +
    'total_released=(?<total_released>[0-9]+)$'
$traceMatches = [regex]::Matches($tty, $tracePattern)
$trace = if ($traceMatches.Count -eq 1) { $traceMatches[0] } else { $null }
function Get-TraceInt64([string] $name) {
    if ($null -eq $trace) { return 0L }
    return [int64]$trace.Groups[$name].Value
}
$id = if ($null -eq $trace) { '' } else { $trace.Groups['id'].Value }
$destination = if ($null -eq $trace) { '' } else { $trace.Groups['destination'].Value }
$policyPattern = '(?m)^OPENMW_PS3_WP1083_RIG_TEMPLATE_POLICY schema=1 ' +
    'filter=(?<filter>.*?) cloned_nodes=(?<clones>[0-9]+) ' +
    'whole_template_handle_ref=0 per_clone_template_refs=1$'
$policyMatches = [regex]::Matches($tty, $policyPattern)
$cloneCounts = @($policyMatches | ForEach-Object { [int]$_.Groups['clones'].Value })
$clonedNodesTotal = if ($cloneCounts.Count -eq 0) { 0 } `
    else { [int](($cloneCounts | Measure-Object -Sum).Sum) }
$multiNodeHandles = @($cloneCounts | Where-Object { $_ -gt 1 }).Count
$hasRouteFields = $null -ne $result.PSObject.Properties['wp1061_guard_follow_begin_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_guard_goal_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_resident_count'] `
    -and $null -ne $result.PSObject.Properties['wp1061_customs_door_press_count']
$routePreserved = $hasRouteFields -and [int]$result.wp1061_guard_follow_begin_count -eq 1 `
    -and [int]$result.wp1061_guard_goal_count -eq 1 `
    -and [int]$result.wp1061_customs_door_resident_count -eq 1 `
    -and [int]$result.wp1061_customs_door_press_count -eq 1
$hasCapacityFields = $null -ne $result.PSObject.Properties['wp1060_geometry_capacity'] `
    -and $null -ne $result.PSObject.Properties['wp1060_texture_capacity']
$capacityPreserved = $hasCapacityFields -and [int]$result.wp1060_geometry_capacity -eq 4096 `
    -and [int]$result.wp1060_texture_capacity -eq 2048
$simulationFps = if ($null -eq $result.PSObject.Properties['wp1055_sim_fps_average']) { 0.0 } `
    else { [double]$result.wp1055_sim_fps_average }
$minimumReleasePerformanceFps = [double]41.322
$performanceGate = $simulationFps -ge $minimumReleasePerformanceFps
$measurementGate = $stageMatched -and $capacityPreserved -and $routePreserved `
    -and $traceMatches.Count -eq 1 -and $id -eq 'chargen class' `
    -and $destination -eq 'Seyda Neen, Census and Excise Office' `
    -and (Get-TraceInt64 'scene') -eq 1 -and (Get-TraceInt64 'all') -eq 0 `
    -and (Get-TraceInt64 'omitted') -eq 1 -and (Get-TraceInt64 'refs') -eq 1 `
    -and (Get-TraceInt64 'before_result') -eq 0 `
    -and (Get-TraceInt64 'after_clear_result') -eq 0 `
    -and (Get-TraceInt64 'after_trim_result') -eq 0 `
    -and $policyMatches.Count -gt 0 -and $clonedNodesTotal -gt 0 `
    -and $performanceGate
$result.work_package = 'WP-1083'
$fields = [ordered]@{
    wp1083_base_runner_exit_code = $baseExitCode
    wp1083_stage_matched = $stageMatched
    wp1083_trace_count = $traceMatches.Count
    wp1083_actor = $id
    wp1083_destination = $destination
    wp1083_rig_policy_trace_count = $policyMatches.Count
    wp1083_rig_policy_cloned_nodes_total = $clonedNodesTotal
    wp1083_rig_policy_multi_node_handle_count = $multiNodeHandles
    wp1083_scene_cache_only = ((Get-TraceInt64 'scene') -eq 1)
    wp1083_all_resource_managers_cleared = ((Get-TraceInt64 'all') -eq 1)
    wp1083_whole_template_handle_refs_omitted = ((Get-TraceInt64 'omitted') -eq 1)
    wp1083_per_clone_template_refs_preserved = ((Get-TraceInt64 'refs') -eq 1)
    wp1083_before_available = (Get-TraceInt64 'before_available')
    wp1083_after_clear_available = (Get-TraceInt64 'after_clear_available')
    wp1083_after_trim_available = (Get-TraceInt64 'after_trim_available')
    wp1083_before_heap_used = (Get-TraceInt64 'before_used')
    wp1083_after_clear_heap_used = (Get-TraceInt64 'after_clear_used')
    wp1083_after_trim_heap_used = (Get-TraceInt64 'after_trim_used')
    wp1083_cache_released = (Get-TraceInt64 'cache_released')
    wp1083_trim_released = (Get-TraceInt64 'trim_released')
    wp1083_total_released = (Get-TraceInt64 'total_released')
    wp1083_capacity_preserved = $capacityPreserved
    wp1083_route_preserved = $routePreserved
    wp1083_sim_fps_average = $simulationFps
    wp1083_minimum_release_performance_fps = $minimumReleasePerformanceFps
    wp1083_performance_gate_passed = $performanceGate
    wp1083_office_actors_suppressed = $false
    wp1083_actor_appearance_or_equipment_suppressed = $false
    wp1083_single_player_product_gate_passed = $false
    wp1083_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1083_measurement_gate_passed = $measurementGate
    wp1083_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } |
    Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (('WP1083_OFFICE_TEMPLATE_HANDLE_RECLAIM stage={0} route={1} capacity={2} ' +
    'trace={3} policies={4} cloned={5} multi={6} before={7} after_clear={8} ' +
    'heap_reclaimed={9} system_released={10} fps={11:F3} measurement={12}') -f
    [int]$stageMatched, [int]$routePreserved, [int]$capacityPreserved,
    $traceMatches.Count, $policyMatches.Count, $clonedNodesTotal, $multiNodeHandles,
    (Get-TraceInt64 'before_available'), (Get-TraceInt64 'after_clear_available'),
    ((Get-TraceInt64 'before_used') - (Get-TraceInt64 'after_clear_used')),
    (Get-TraceInt64 'total_released'), $simulationFps, [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
