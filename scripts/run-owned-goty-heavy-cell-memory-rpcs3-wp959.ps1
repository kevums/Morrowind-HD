[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 240,

    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'f45b1ef849e7f17007e45eefea22a28d548243c905323b24fd426580a329d3db',

    [string] $ExpectedStageWorkPackage = 'WP-959',

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = $ExpectedEbootSha256.ToLowerInvariant()
$targetMaster = 'Tribunal.esm'
$targetCell = 'Mournhold, Royal Palace: Reception Area'
$positionProbeCell = 'Mournhold, Royal Palace: Courtyard'
$unexpectedLoadedCell = 'Norenen-dur, The Teeth that Gnash'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-graphics-quality-rpcs3-wp957.ps1'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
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
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-959 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-959 stage metadata is missing: $stageResultPath"
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq $ExpectedStageWorkPackage -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.target_master -eq $targetMaster -and
    $stage.target_cell -eq $targetCell -and
    $stage.target_cell_reference_count -eq 163 -and
    [bool]$stage.scene_insertion_memory_telemetry_compiled -and
    [bool]$stage.interior_transition_cache_trim_compiled -and
    [bool]$stage.interior_transition_cache_trim_release_default -and
    [bool]$stage.bounded_secondary_beast_animation_policy_compiled -and
    $stage.bounded_secondary_beast_animation_reserve_bytes -eq 25165824 -and
    [bool]$stage.streaming_global_get_all_compiled -and
    [bool]$stage.cell_load_caller_telemetry_compiled -and
    -not [bool]$stage.cell_load_caller_telemetry_release_default -and
    [bool]$stage.cell_lookup_caller_telemetry_compiled -and
    -not [bool]$stage.cell_lookup_caller_telemetry_release_default -and
    [bool]$stage.door_destination_metadata_only_compiled -and
    [bool]$stage.door_destination_metadata_only_release_default -and
    [bool]$stage.low_memory_teleport_door_preload_policy_compiled -and
    $stage.low_memory_teleport_door_preload_reserve_bytes -eq 25165824 -and
    [bool]$stage.low_memory_teleport_door_preload_policy_release_default -and
    [bool]$stage.bounded_interior_worldspace_search_compiled -and
    $stage.bounded_interior_worldspace_search_reserve_bytes -eq 25165824 -and
    [bool]$stage.bounded_interior_worldspace_search_release_default -and
    -not [bool]$stage.interior_worldspace_search_materializes_unloaded_cells -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $ttyPath -Raw)
} else { '' }
$exactCellObserved = [bool]($ttyText -match (
    '(?m)^\[[^\r\n]* I\] Loading cell ' + [regex]::Escape($targetCell) + '\r?$'
))
$pattern = [regex](
    '(?m)^OPENMW_PS3_SCENE_INSERT_MEMORY schema=1 ' +
    'pass=(\S+) sequence=(\d+) event=(\S+) id=(.*?) ' +
    'result=(-?\d+) total=(\d+) available=(\d+) used=(\d+)\r?$'
)
$traceMatches = $pattern.Matches($ttyText)
$traceLines = [System.Collections.Generic.List[string]]::new()
$beginAvailable = @{}
$maxDeltaBytes = 0L
$maxDeltaPass = ''
$maxDeltaSequence = 0
$maxDeltaId = ''
$minimumAvailable = [long]::MaxValue
$exceptionEvents = 0
foreach ($match in $traceMatches) {
    $traceLines.Add($match.Value.TrimEnd("`r"))
    $pass = $match.Groups[1].Value
    $sequence = [int]$match.Groups[2].Value
    $event = $match.Groups[3].Value
    $id = $match.Groups[4].Value
    $available = [long]$match.Groups[7].Value
    if ($available -lt $minimumAvailable) {
        $minimumAvailable = $available
    }
    $key = '{0}:{1}' -f $pass, $sequence
    if ($event -eq 'begin') {
        $beginAvailable[$key] = $available
    } elseif ($beginAvailable.ContainsKey($key)) {
        $delta = [long]$beginAvailable[$key] - $available
        if ($delta -gt $maxDeltaBytes) {
            $maxDeltaBytes = $delta
            $maxDeltaPass = $pass
            $maxDeltaSequence = $sequence
            $maxDeltaId = $id
        }
    }
    if ($event -eq 'exception') {
        ++$exceptionEvents
    }
}
if ($minimumAvailable -eq [long]::MaxValue) {
    $minimumAvailable = 0
}
$tracePath = Join-Path $EvidenceDirectory 'guest-heavy-cell-memory-trace.txt'
$traceLines | Set-Content -LiteralPath $tracePath -Encoding utf8

$callerPattern = [regex](
    '(?m)^OPENMW_PS3_CELL_LOAD_CALLER schema=1 state=(\d+) ' +
    'caller=(\S+) cell=(.*?)\r?$'
)
$callerMatches = $callerPattern.Matches($ttyText)
$worldspacePolicyMarker = 'OPENMW_PS3_INTERIOR_WORLDSPACE_SEARCH_POLICY schema=1 result=fallback '
$worldspacePolicyIndex = $ttyText.IndexOf(
    $worldspacePolicyMarker, [StringComparison]::Ordinal
)
$targetLoadMatches = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' + [regex]::Escape($targetCell) + '\r?$'
))
$targetWindowStart = 0
foreach ($targetLoadMatch in $targetLoadMatches) {
    if ($worldspacePolicyIndex -lt 0 -or $targetLoadMatch.Index -lt $worldspacePolicyIndex) {
        $targetWindowStart = $targetLoadMatch.Index
    }
}
$preWorldspacePolicyText = if ($worldspacePolicyIndex -ge 0) {
    $ttyText.Substring($targetWindowStart, $worldspacePolicyIndex - $targetWindowStart)
} else { $ttyText.Substring($targetWindowStart) }
$preWorldspacePolicyCallerMatches = $callerPattern.Matches($preWorldspacePolicyText)
$callerLines = [System.Collections.Generic.List[string]]::new()
$unexpectedCellLoadCallerObserved = $false
$unexpectedCellLoadCallerState = -1
$unexpectedCellLoadCallerAddress = ''
$portalFanoutCellLoadCount = 0
foreach ($callerMatch in $callerMatches) {
    $callerLines.Add($callerMatch.Value.TrimEnd("`r"))
    $loadedCell = $callerMatch.Groups[3].Value
    if ($loadedCell -eq $unexpectedLoadedCell) {
        $unexpectedCellLoadCallerObserved = $true
        $unexpectedCellLoadCallerState = [int]$callerMatch.Groups[1].Value
        $unexpectedCellLoadCallerAddress = $callerMatch.Groups[2].Value
    }
}
foreach ($callerMatch in $preWorldspacePolicyCallerMatches) {
    $loadedCell = $callerMatch.Groups[3].Value
    if ($loadedCell -ne $targetCell -and $loadedCell -ne $positionProbeCell) {
        ++$portalFanoutCellLoadCount
    }
}
$callerTracePath = Join-Path $EvidenceDirectory 'guest-cell-load-caller-trace.txt'
$callerLines | Set-Content -LiteralPath $callerTracePath -Encoding utf8
$doorDestinationMetadataOnlyObserved = (
    $callerMatches.Count -ge 1 -and $portalFanoutCellLoadCount -eq 0 -and
    -not $unexpectedCellLoadCallerObserved
)

$lookupPattern = [regex](
    '(?m)^OPENMW_PS3_CELL_LOOKUP_CALLER schema=1 function=(\S+) ' +
    'caller=(\S+) force_load=(\d+) id=(.*?)\r?$'
)
$lookupMatches = $lookupPattern.Matches($ttyText)
$lookupLines = [System.Collections.Generic.List[string]]::new()
$unexpectedGetCellCallerAddress = ''
$unexpectedFindCellCallerAddress = ''
foreach ($lookupMatch in $lookupMatches) {
    $lookupLines.Add($lookupMatch.Value.TrimEnd("`r"))
    if ($lookupMatch.Groups[4].Value -ne $unexpectedLoadedCell) {
        continue
    }
    if ($lookupMatch.Groups[1].Value -eq 'get_cell') {
        $unexpectedGetCellCallerAddress = $lookupMatch.Groups[2].Value
    } elseif ($lookupMatch.Groups[1].Value -eq 'find_cell') {
        $unexpectedFindCellCallerAddress = $lookupMatch.Groups[2].Value
    }
}
$lookupTracePath = Join-Path $EvidenceDirectory 'guest-cell-lookup-caller-trace.txt'
$lookupLines | Set-Content -LiteralPath $lookupTracePath -Encoding utf8
$unexpectedLookupCallersObserved = (
    $unexpectedGetCellCallerAddress -ne '' -and $unexpectedFindCellCallerAddress -ne ''
)

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$badAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$allocationFailureObserved = $badAllocObserved -or $result.cell_enomem_lines -gt 0
$cacheTrimObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_INTERIOR_CACHE_TRIM schema=1 event=complete\r?$'
))
$boundedSecondaryAnimationObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_NPC_SECONDARY_ANIMATION_POLICY schema=1 .*bounded=1 .*$'
))
$streamingGetAllObserved = (
    [bool]($ttyText -match (
        '(?m)^OPENMW_PS3_STREAMING_REF schema=1 checkpoint=get_all_begin .*$'
    )) -and
    [bool]($ttyText -match (
        '(?m)^OPENMW_PS3_STREAMING_REF schema=1 checkpoint=get_all_complete .*$'
    ))
)
$doorPreloadPolicyMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_DOOR_PRELOAD_MEMORY_POLICY schema=1 result=suppress ' +
    'available=(\d+) reserve=(\d+)\r?$'
))
$doorPreloadSuppressedObserved = $doorPreloadPolicyMatch.Success
$doorPreloadAvailableBytes = if ($doorPreloadPolicyMatch.Success) {
    [long]$doorPreloadPolicyMatch.Groups[1].Value
} else { 0L }
$doorPreloadReserveBytes = if ($doorPreloadPolicyMatch.Success) {
    [long]$doorPreloadPolicyMatch.Groups[2].Value
} else { 0L }
$worldspaceSearchPolicyMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_INTERIOR_WORLDSPACE_SEARCH_POLICY schema=1 result=fallback ' +
    'available=(\d+) reserve=(\d+) checked=(\d+)\r?$'
))
$worldspaceSearchFallbackObserved = $worldspaceSearchPolicyMatch.Success
$worldspaceSearchAvailableBytes = if ($worldspaceSearchPolicyMatch.Success) {
    [long]$worldspaceSearchPolicyMatch.Groups[1].Value
} else { 0L }
$worldspaceSearchReserveBytes = if ($worldspaceSearchPolicyMatch.Success) {
    [long]$worldspaceSearchPolicyMatch.Groups[2].Value
} else { 0L }
$worldspaceSearchCheckedCells = if ($worldspaceSearchPolicyMatch.Success) {
    [int]$worldspaceSearchPolicyMatch.Groups[3].Value
} else { -1 }
$terminalOutcomeObserved = $allocationFailureObserved -or `
    [bool]$result.native_world_active_observed
$diagnosticPassed = (
    $stageMatched -and $exactCellObserved -and $traceMatches.Count -ge 2 -and
    $callerMatches.Count -ge 1 -and $terminalOutcomeObserved
)
$mitigationPassed = (
    $diagnosticPassed -and $cacheTrimObserved -and
    $boundedSecondaryAnimationObserved -and $doorDestinationMetadataOnlyObserved -and
    $worldspaceSearchFallbackObserved -and $worldspaceSearchReserveBytes -eq 25165824 -and
    [bool]$result.native_world_active_observed -and
    $result.cell_enomem_lines -eq 0
)
$fields = [ordered]@{
    expected_stage_work_package = $ExpectedStageWorkPackage
    wp957_runner_exit_code = $baseExitCode
    wp957_gate_passed_for_diagnostic_image = [bool]$result.wp957_gate_passed
    target_master = $targetMaster
    target_cell = $targetCell
    target_cell_reference_count = 163
    target_cell_activation_observed = $exactCellObserved
    stage_metadata_matched = $stageMatched
    scene_insert_memory_trace_lines = $traceMatches.Count
    scene_insert_memory_exception_events = $exceptionEvents
    scene_insert_memory_minimum_available_bytes = $minimumAvailable
    scene_insert_memory_maximum_reference_delta_bytes = $maxDeltaBytes
    scene_insert_memory_maximum_reference_delta_pass = $maxDeltaPass
    scene_insert_memory_maximum_reference_delta_sequence = $maxDeltaSequence
    scene_insert_memory_maximum_reference_delta_id = $maxDeltaId
    std_bad_alloc_observed = $badAllocObserved
    allocation_failure_observed = $allocationFailureObserved
    interior_cache_trim_observed = $cacheTrimObserved
    interior_cache_trim_recovery_measured_directly = $false
    bounded_secondary_beast_animation_observed = $boundedSecondaryAnimationObserved
    streaming_global_get_all_observed = $streamingGetAllObserved
    cell_load_caller_trace_lines = $callerMatches.Count
    position_probe_cell = $positionProbeCell
    portal_fanout_cell_load_count = $portalFanoutCellLoadCount
    post_worldspace_fallback_cell_load_count = `
        $callerMatches.Count - $preWorldspacePolicyCallerMatches.Count
    door_destination_metadata_only_observed = $doorDestinationMetadataOnlyObserved
    low_memory_door_preload_suppressed_observed = $doorPreloadSuppressedObserved
    low_memory_door_preload_available_bytes = $doorPreloadAvailableBytes
    low_memory_door_preload_reserve_bytes = $doorPreloadReserveBytes
    bounded_interior_worldspace_search_fallback_observed = $worldspaceSearchFallbackObserved
    bounded_interior_worldspace_search_available_bytes = $worldspaceSearchAvailableBytes
    bounded_interior_worldspace_search_reserve_bytes = $worldspaceSearchReserveBytes
    bounded_interior_worldspace_search_checked_cells = $worldspaceSearchCheckedCells
    unexpected_loaded_cell = $unexpectedLoadedCell
    unexpected_cell_load_caller_observed = $unexpectedCellLoadCallerObserved
    unexpected_cell_load_caller_state = $unexpectedCellLoadCallerState
    unexpected_cell_load_caller_address = $unexpectedCellLoadCallerAddress
    cell_lookup_caller_trace_lines = $lookupMatches.Count
    unexpected_get_cell_caller_address = $unexpectedGetCellCallerAddress
    unexpected_find_cell_caller_address = $unexpectedFindCellCallerAddress
    unexpected_lookup_callers_observed = $unexpectedLookupCallersObserved
    rpcs3_is_physical_ps3_evidence = $false
    wp959_diagnostic_gate_passed = $diagnosticPassed
    wp959_diagnostic_gate_exit_code = $(if ($diagnosticPassed) { 0 } else { 1 })
    wp959_heavy_cell_mitigation_gate_passed = $mitigationPassed
    wp959_heavy_cell_mitigation_gate_exit_code = $(if ($mitigationPassed) { 0 } else { 1 })
}
$result.work_package = 'WP-959'
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $mitigationPassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP959_HEAVY_CELL_MEMORY stage={0} cell={1} traces={2} ' +
    'exceptions={3} min_available={4} max_delta={5} max_id={6} ' +
    'allocation_failure={7} cache_trim={8} bounded_animation={9} ' +
    'streaming_get_all={10} caller_lines={11} portal_fanout={12} ' +
    'door_metadata_only={13} door_preload_suppressed={14} ' +
    'unexpected_caller={15} lookup_lines={16} lookup_callers={17} ' +
    'worldspace_fallback={18} world={19} gate={20}') -f
    [int]$stageMatched,
    [int]$exactCellObserved,
    $traceMatches.Count,
    $exceptionEvents,
    $minimumAvailable,
    $maxDeltaBytes,
    $maxDeltaId,
    [int]$allocationFailureObserved,
    [int]$cacheTrimObserved,
    [int]$boundedSecondaryAnimationObserved,
    [int]$streamingGetAllObserved,
    $callerMatches.Count,
    $portalFanoutCellLoadCount,
    [int]$doorDestinationMetadataOnlyObserved,
    [int]$doorPreloadSuppressedObserved,
    [int]$unexpectedCellLoadCallerObserved,
    $lookupMatches.Count,
    [int]$unexpectedLookupCallersObserved,
    [int]$worldspaceSearchFallbackObserved,
    [int][bool]$result.native_world_active_observed,
    [int]$mitigationPassed)
exit $(if ($mitigationPassed) { 0 } else { 1 })
