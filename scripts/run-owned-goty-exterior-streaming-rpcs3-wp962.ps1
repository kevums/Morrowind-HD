[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = `
    'da39f634c116f5777c99e3e8110a660127fa2ed154bb975902c619d625b7c4ff'
$initialCell = 'Unknown Shipwreck, Cabin'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-graphics-quality-rpcs3-wp957.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_native_world_frame_readback.py'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $baseRunner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestReady = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp962_exterior_streaming_ready.txt'
$guestReadback = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp962_exterior_streaming_readback.txt'
$guestImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp962_exterior_streaming_frame.ppm'
$capturedReady = Join-Path $EvidenceDirectory 'guest-exterior-streaming-ready.txt'
$capturedReadback = Join-Path $EvidenceDirectory `
    'guest-exterior-streaming-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory 'guest-exterior-streaming-frame.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'exterior-streaming-frame-verification.json'

if (-not $ReuseEvidence) {
    foreach ($stale in @(
        $guestReady,
        $guestReadback,
        $guestImage,
        $capturedReady,
        $capturedReadback,
        $capturedImage,
        $verificationPath
    )) {
        Remove-Item -LiteralPath $stale -Force -ErrorAction SilentlyContinue
    }
}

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
    throw "WP-962 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-962 stage metadata is missing: $stageResultPath"
}

foreach ($capture in @(
    @($guestReady, $capturedReady),
    @($guestReadback, $capturedReadback),
    @($guestImage, $capturedImage)
)) {
    if (Test-Path -LiteralPath $capture[0] -PathType Leaf) {
        Copy-Item -LiteralPath $capture[0] -Destination $capture[1] -Force
    }
}

$verifierExitCode = 1
if (Test-Path -LiteralPath $capturedImage -PathType Leaf) {
    $verificationJson = & $PythonExe $verifier --image $capturedImage
    $verifierExitCode = $LASTEXITCODE
    $verificationJson | Set-Content -LiteralPath $verificationPath -Encoding utf8
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq 'WP-962' -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.initial_cell -eq $initialCell -and
    $stage.initial_cell_flags -eq 1 -and
    $stage.initial_cell_reference_count -eq 7 -and
    $stage.input_device -eq 'DualShock3' -and
    $stage.door_openmw_action_id -eq 9 -and
    $stage.movement_openmw_action_ids.Count -eq 2 -and
    $stage.movement_openmw_action_ids[0] -eq 46 -and
    $stage.movement_openmw_action_ids[1] -eq 47 -and
    [bool]$stage.controller_direction_selected_from_observed_motion -and
    $stage.controller_vector_probe_seconds -eq 0.5 -and
    $stage.source_exterior_grid_x -eq 16 -and
    $stage.source_exterior_grid_y -eq 4 -and
    $stage.destination_exterior_grid_x -eq 16 -and
    $stage.destination_exterior_grid_y -eq 5 -and
    $stage.destination_master_reference_count -eq 162 -and
    $stage.controller_route_policy -eq 'fastest_observed_controller_vector' -and
    [bool]$stage.destination_must_be_adjacent_exterior -and
    $stage.ps3_exterior_active_grid_radius -eq 0 -and
    $stage.ps3_exterior_loading_threshold -eq 0 -and
    [bool]$stage.desktop_exterior_loading_threshold_unchanged -and
    [bool]$stage.departed_exterior_resource_cache_trim -and
    [bool]$stage.departed_scene_unref_flush_wait -and
    $stage.departed_scene_unref_destruction_thread -eq 'normal_work_queue' -and
    [bool]$stage.departed_terrain_view_cache_clear -and
    [bool]$stage.departed_native_world_resource_cache_clear -and
    [bool]$stage.native_world_readback_suspended_during_resource_clear -and
    [bool]$stage.native_world_readback_reacquired_after_streaming -and
    [bool]$stage.desktop_terrain_view_cache_unchanged -and
    [bool]$stage.desktop_unref_queue_unchanged -and
    $stage.native_readback_initial_reservation_bytes -eq 1048576 -and
    $stage.native_readback_boundary_release_bytes -eq 1048576 -and
    [bool]$stage.exploration_music_suspended_at_loading_boundary -and
    [bool]$stage.exploration_music_resumed_after_loading -and
    [bool]$stage.allocator_arena_instrumented_at_loading_boundary -and
    [bool]$stage.allocator_trim_enabled_at_loading_boundary -and
    $stage.allocator_trim_pad_bytes -eq 0 -and
    $stage.heap_physical_page_bytes -eq 65536 -and
    $stage.heap_growth_region_bytes -eq 131072 -and
    $stage.heap_max_region_objects -eq 2048 -and
    -not [bool]$stage.per_reference_cell_memory_telemetry -and
    [bool]$stage.diagnostic_bounded_exterior_reference_insert -and
    $stage.diagnostic_exterior_reference_radius -eq 2048 -and
    -not [bool]$stage.dynamic_exterior_reference_residency -and
    [bool]$stage.heap_mapper_object_limit_avoided -and
    -not [bool]$stage.direct_player_position_write -and
    -not [bool]$stage.direct_teleport -and
    -not [bool]$stage.engine_console_used -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content -and
    -not [bool]$stage.physical_ps3_evidence
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else { '' }
$rpcs3LogPath = Join-Path $EvidenceDirectory 'RPCS3.log'
$rpcs3Text = if (Test-Path -LiteralPath $rpcs3LogPath -PathType Leaf) {
    Get-Content -LiteralPath $rpcs3LogPath -Raw
} else { '' }
$mapperFreeMatches = [regex]::Matches(
    $rpcs3Text,
    'sys_mmapper_free_shared_memory\(mem_id=0x(?<id>[0-9a-fA-F]+)\)'
)
$mapperObjectIds = @(
    $mapperFreeMatches | ForEach-Object {
        $_.Groups['id'].Value.ToLowerInvariant()
    } | Sort-Object -Unique
)
$mapperObjectsFreed = $mapperObjectIds.Count
$mapperObjectLimitAvoided = $mapperObjectsFreed -gt 0 -and $mapperObjectsFreed -lt 2048
$configEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_CONFIG schema=1 enabled=1 ' +
    'device=1 source_x=16 source_y=4 cell_size=8192 loading_threshold=0 ' +
    'route=sdl_controller_axes direct_position_write=0 direct_teleport=0 ' +
    'console=0\r?$'
))
$readbackConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_READBACK_CONFIG schema=1 ' +
    'enabled=1\r?$'
))
$doorPress = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=press .*' +
    'focus=in_de_ship_cabindoor teleport=1 .*$'
))
$doorRelease = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=release .*$'
))
$doorComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=complete .*' +
    'grid_x=16 grid_y=4 .*ready_written=1\r?$'
))
$doorOrdered = $doorPress.Success -and $doorRelease.Success -and `
    $doorComplete.Success -and $doorPress.Index -lt $doorRelease.Index -and `
    $doorRelease.Index -lt $doorComplete.Index

$forwardBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=forward_begin axis=left_y raw=-32768 source_x=16 source_y=4 ' +
    'x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'yaw=(?<yaw>[-+0-9.]+)\r?$'
))
$forwardComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=forward_complete dx=(?<dx>[-+0-9.]+) dy=(?<dy>[-+0-9.]+) .*$'
))
$rightBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=right_begin axis=left_x raw=32767 .*$'
))
$rightComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=right_complete dx=(?<dx>[-+0-9.]+) dy=(?<dy>[-+0-9.]+) .*$'
))
$moveBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_MOVE schema=1 stage=begin ' +
    'direction=(?<direction>\S+) axis=(?<axis>\S+) raw=(?<raw>-?[0-9]+) ' +
    'boundary=(?<boundary>\S+) source_x=16 source_y=4 ' +
    'expected_x=(?<expected_x>-?[0-9]+) expected_y=(?<expected_y>-?[0-9]+) ' +
    'estimated_seconds=(?<estimated>[-+0-9.]+) x=(?<x>[-+0-9.]+) ' +
    'y=(?<y>[-+0-9.]+) direct_position_write=0 direct_teleport=0 ' +
    'console=0\r?$'
))
$boundary = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_BOUNDARY schema=1 ' +
    'source_x=(?<source_x>-?[0-9]+) source_y=(?<source_y>-?[0-9]+) ' +
    'destination_x=(?<destination_x>-?[0-9]+) ' +
    'destination_y=(?<destination_y>-?[0-9]+) x=(?<x>[-+0-9.]+) ' +
    'y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+)\r?$'
))
$complete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_COMPLETE schema=1 ' +
    'route=sdl_controller_axes source_x=(?<source_x>-?[0-9]+) ' +
    'source_y=(?<source_y>-?[0-9]+) destination_x=(?<destination_x>-?[0-9]+) ' +
    'destination_y=(?<destination_y>-?[0-9]+) x=(?<x>[-+0-9.]+) ' +
    'y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+) ' +
    'ready_written=1 direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$failObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_FAIL schema=1 .*$'
))
$orderedStreaming = $forwardBegin.Success -and $forwardComplete.Success -and `
    $rightBegin.Success -and $rightComplete.Success -and $moveBegin.Success -and `
    $boundary.Success -and $complete.Success -and `
    $forwardBegin.Index -lt $forwardComplete.Index -and `
    $forwardComplete.Index -lt $rightBegin.Index -and `
    $rightBegin.Index -lt $rightComplete.Index -and `
    $rightComplete.Index -lt $moveBegin.Index -and `
    $moveBegin.Index -lt $boundary.Index -and $boundary.Index -lt $complete.Index

$sourceX = if ($complete.Success) {
    [int]$complete.Groups['source_x'].Value
} else { 0 }
$sourceY = if ($complete.Success) {
    [int]$complete.Groups['source_y'].Value
} else { 0 }
$destinationX = if ($complete.Success) {
    [int]$complete.Groups['destination_x'].Value
} else { 0 }
$destinationY = if ($complete.Success) {
    [int]$complete.Groups['destination_y'].Value
} else { 0 }
$adjacentDestination = $complete.Success -and $sourceX -eq 16 -and `
    $sourceY -eq 4 -and `
    ([math]::Abs($destinationX - $sourceX) + `
        [math]::Abs($destinationY - $sourceY)) -eq 1
$expectedDestinationMatched = $moveBegin.Success -and $complete.Success -and `
    [int]$moveBegin.Groups['expected_x'].Value -eq $destinationX -and `
    [int]$moveBegin.Groups['expected_y'].Value -eq $destinationY
$positionGridMatched = $complete.Success -and `
    [math]::Floor([double]$complete.Groups['x'].Value / 8192.0) -eq $destinationX -and `
    [math]::Floor([double]$complete.Groups['y'].Value / 8192.0) -eq $destinationY
$auditedDestinationMatched = $moveBegin.Success -and $complete.Success -and `
    [int]$moveBegin.Groups['expected_x'].Value -eq 16 -and `
    [int]$moveBegin.Groups['expected_y'].Value -eq 5 -and `
    $destinationX -eq 16 -and $destinationY -eq 5

$readyText = if (Test-Path -LiteralPath $capturedReady -PathType Leaf) {
    Get-Content -LiteralPath $capturedReady -Raw
} else { '' }
$readyMatch = [regex]::Match($readyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_READY schema=1 ' +
    'source_x=(?<source_x>-?[0-9]+) source_y=(?<source_y>-?[0-9]+) ' +
    'destination_x=(?<destination_x>-?[0-9]+) ' +
    'destination_y=(?<destination_y>-?[0-9]+) x=(?<x>[-+0-9.]+) ' +
    'y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$readyMatched = $readyMatch.Success -and $complete.Success -and `
    [int]$readyMatch.Groups['source_x'].Value -eq $sourceX -and `
    [int]$readyMatch.Groups['source_y'].Value -eq $sourceY -and `
    [int]$readyMatch.Groups['destination_x'].Value -eq $destinationX -and `
    [int]$readyMatch.Groups['destination_y'].Value -eq $destinationY

$readbackText = if (Test-Path -LiteralPath $capturedReadback -PathType Leaf) {
    Get-Content -LiteralPath $capturedReadback -Raw
} else { '' }
$readbackMarkerPassed = [bool]($readbackText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=1280 height=720 .* image_written=1 passed=1 .*$'
))
$readbackCaptureLogged = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_READBACK schema=1 ' +
    'buffer=[01] captured=1\r?$'
))
$readbackRetained = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK_RETAIN schema=1 ' +
    'bytes=1048576 reason=wp962_exterior_streaming\r?$'
))
$interiorNativeResourceClear = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_NATIVE_RESOURCE_CLEAR schema=1 ' +
    'reason=departing_interior sink=1 ' +
    'geometry_residents=(?<geometry>[0-9]+) texture_residents=(?<texture>[0-9]+) ' +
    'geometry_native_bytes=(?<geometry_bytes>[0-9]+) ' +
    'texture_native_bytes=(?<texture_bytes>[0-9]+) ' +
    'before_result=-?[0-9]+ before_available=(?<before>[0-9]+) ' +
    'after_result=-?[0-9]+ after_available=(?<after>[0-9]+) ' +
    'released=(?<released>[0-9]+) readback_bytes=(?<readback_bytes>[0-9]+) ' +
    'readback_released=1 readback_preserved=0\r?$'
))
$interiorReadbackReleasedBytes = if ($interiorNativeResourceClear.Success) {
    [uint64]$interiorNativeResourceClear.Groups['readback_bytes'].Value
} else { 0 }

$gridPolicyMatches = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=0 ' +
    'player_x=(?<player_x>-?[0-9]+) player_y=(?<player_y>-?[0-9]+) ' +
    'departing_interior=(?<departing>[01]) cache_trimmed=(?<trimmed>[01]) ' +
    'before_result=-?[0-9]+ before_available=[0-9]+ ' +
    'after_result=-?[0-9]+ after_available=[0-9]+\r?$'
))
$sourceGridPolicyObserved = $false
$destinationGridPolicyObserved = $false
foreach ($match in $gridPolicyMatches) {
    if ([int]$match.Groups['player_x'].Value -eq 16 -and `
        [int]$match.Groups['player_y'].Value -eq 4 -and `
        $match.Groups['departing'].Value -eq '1' -and `
        $match.Groups['trimmed'].Value -eq '1') {
        $sourceGridPolicyObserved = $true
    }
    if ($complete.Success -and `
        [int]$match.Groups['player_x'].Value -eq $destinationX -and `
        [int]$match.Groups['player_y'].Value -eq $destinationY -and `
        $match.Groups['departing'].Value -eq '0' -and `
        $match.Groups['trimmed'].Value -eq '1') {
        $destinationGridPolicyObserved = $true
    }
}
$exteriorCacheTrim = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_CACHE_TRIM schema=1 ' +
    'reason=exterior_grid_shift before_available=(?<before>[0-9]+) ' +
    'after_available=(?<after>[0-9]+) released=(?<released>[0-9]+)\r?$'
))
$exteriorCacheReleased = if ($exteriorCacheTrim.Success) {
    [uint64]$exteriorCacheTrim.Groups['released'].Value
} else { 0 }
$interiorAllocatorTrim = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_ALLOCATOR_TRIM schema=1 ' +
    'reason=departing_interior trim_result=(?<trim>[01]) ' +
    'before_arena=(?<before_arena>[0-9]+) before_used=(?<before_used>[0-9]+) ' +
    'before_free=(?<before_free>[0-9]+) before_releasable=(?<before_releasable>[0-9]+) ' +
    'after_arena=(?<after_arena>[0-9]+) after_used=(?<after_used>[0-9]+) ' +
    'after_free=(?<after_free>[0-9]+) after_releasable=(?<after_releasable>[0-9]+) ' +
    'before_available=(?<before>[0-9]+) after_result=-?[0-9]+ ' +
    'after_available=(?<after>[0-9]+) released=(?<released>[0-9]+)\r?$'
))
$exteriorAllocatorTrim = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_ALLOCATOR_TRIM schema=1 ' +
    'reason=exterior_grid_shift trim_result=(?<trim>[01]) ' +
    'before_arena=(?<before_arena>[0-9]+) before_used=(?<before_used>[0-9]+) ' +
    'before_free=(?<before_free>[0-9]+) before_releasable=(?<before_releasable>[0-9]+) ' +
    'after_arena=(?<after_arena>[0-9]+) after_used=(?<after_used>[0-9]+) ' +
    'after_free=(?<after_free>[0-9]+) after_releasable=(?<after_releasable>[0-9]+) ' +
    'before_available=(?<before>[0-9]+) after_result=-?[0-9]+ ' +
    'after_available=(?<after>[0-9]+) released=(?<released>[0-9]+)\r?$'
))
$exteriorAllocatorReleased = if ($exteriorAllocatorTrim.Success) {
    [uint64]$exteriorAllocatorTrim.Groups['released'].Value
} else { 0 }
$exteriorAllocatorArenaReleased = if ($exteriorAllocatorTrim.Success -and
    [uint64]$exteriorAllocatorTrim.Groups['before_arena'].Value -ge
        [uint64]$exteriorAllocatorTrim.Groups['after_arena'].Value) {
    [uint64]$exteriorAllocatorTrim.Groups['before_arena'].Value -
        [uint64]$exteriorAllocatorTrim.Groups['after_arena'].Value
} else { 0 }
$exteriorUnrefFlush = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_UNREF_FLUSH schema=1 ' +
    'reason=exterior_grid_shift queued=(?<queued>[0-9]+) worker_waited=1 ' +
    'before_result=-?[0-9]+ before_available=(?<before>[0-9]+) ' +
    'after_result=-?[0-9]+ after_available=(?<after>[0-9]+) ' +
    'released=(?<released>[0-9]+)\r?$'
))
$exteriorUnrefQueued = if ($exteriorUnrefFlush.Success) {
    [uint64]$exteriorUnrefFlush.Groups['queued'].Value
} else { 0 }
$exteriorUnrefReleased = if ($exteriorUnrefFlush.Success) {
    [uint64]$exteriorUnrefFlush.Groups['released'].Value
} else { 0 }
$exteriorViewClear = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_VIEW_CLEAR schema=1 ' +
    'reason=exterior_grid_shift entries=(?<entries>[0-9]+) ' +
    'before_result=-?[0-9]+ before_available=(?<before>[0-9]+) ' +
    'after_result=-?[0-9]+ after_available=(?<after>[0-9]+) ' +
    'released=(?<released>[0-9]+)\r?$'
))
$exteriorViewEntries = if ($exteriorViewClear.Success) {
    [uint64]$exteriorViewClear.Groups['entries'].Value
} else { 0 }
$exteriorViewReleased = if ($exteriorViewClear.Success) {
    [uint64]$exteriorViewClear.Groups['released'].Value
} else { 0 }
$exteriorNativeResourceClear = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_NATIVE_RESOURCE_CLEAR schema=1 ' +
    'reason=exterior_grid_shift sink=1 ' +
    'geometry_residents=(?<geometry>[0-9]+) texture_residents=(?<texture>[0-9]+) ' +
    'geometry_native_bytes=(?<geometry_bytes>[0-9]+) ' +
    'texture_native_bytes=(?<texture_bytes>[0-9]+) ' +
    'before_result=-?[0-9]+ before_available=(?<before>[0-9]+) ' +
    'after_result=-?[0-9]+ after_available=(?<after>[0-9]+) ' +
    'released=(?<released>[0-9]+) readback_bytes=(?<readback_bytes>[0-9]+) ' +
    'readback_released=(?<readback_released>[01]) readback_preserved=0\r?$'
))
$exteriorNativeGeometryResidents = if ($exteriorNativeResourceClear.Success) {
    [uint64]$exteriorNativeResourceClear.Groups['geometry'].Value
} else { 0 }
$exteriorNativeTextureResidents = if ($exteriorNativeResourceClear.Success) {
    [uint64]$exteriorNativeResourceClear.Groups['texture'].Value
} else { 0 }
$exteriorNativeReleased = if ($exteriorNativeResourceClear.Success) {
    [uint64]$exteriorNativeResourceClear.Groups['released'].Value
} else { 0 }
$exteriorTransitionReleased = $exteriorNativeReleased + $exteriorViewReleased + `
    $exteriorUnrefReleased + $exteriorCacheReleased + $exteriorAllocatorReleased + `
    $interiorReadbackReleasedBytes
$exteriorMusicSuspend = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_MUSIC_SUSPEND schema=1 ' +
    'reason=exterior_grid_shift playing=1 suspended=1 ' +
    'before_result=-?[0-9]+ before_available=(?<before>[0-9]+) ' +
    'after_result=-?[0-9]+ after_available=(?<after>[0-9]+) ' +
    'released=(?<released>[0-9]+)\r?$'
))
$exteriorMusicResume = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_EXTERIOR_MUSIC_RESUME schema=1 ' +
    'reason=exterior_grid_shift queued=1 before_result=-?[0-9]+ ' +
    'before_available=[0-9]+ after_result=-?[0-9]+ after_available=[0-9]+\r?$'
))

$sourceDescription = "Azura's Coast Region (16, 4)"
$destinationDescription = "Azura's Coast Region ($destinationX, $destinationY)"
$sourceLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$sourceUnloadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Unloading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$destinationLoadCount = if ($complete.Success) {
    [regex]::Matches($ttyText, (
        '(?m)^\[[^\r\n]* I\] Loading cell ' +
        [regex]::Escape($destinationDescription) + '\r?$'
    )).Count
} else { 0 }
$exteriorLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell Azura''s Coast Region ' +
    '\(-?[0-9]+, -?[0-9]+\)\r?$'
)).Count
$referenceBoundMatches = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP962_REFERENCE_BOUND schema=1 diagnostic=1 ' +
    'radius=2048\.0 retained=(?<retained>[0-9]+) deferred=(?<deferred>[0-9]+) ' +
    'player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
))
$referenceBoundObserved = $referenceBoundMatches.Count -eq 2
$destinationReferenceBound = if ($referenceBoundMatches.Count -gt 0) {
    $referenceBoundMatches[$referenceBoundMatches.Count - 1]
} else { $null }
$destinationRetainedReferences = if ($null -ne $destinationReferenceBound) {
    [uint64]$destinationReferenceBound.Groups['retained'].Value
} else { 0 }
$destinationDeferredReferences = if ($null -ne $destinationReferenceBound) {
    [uint64]$destinationReferenceBound.Groups['deferred'].Value
} else { 0 }

$postCompleteText = if ($complete.Success) {
    $ttyText.Substring($complete.Index + $complete.Length)
} else { '' }
$postCompletePresent = [regex]::Match($postCompleteText, (
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=(?<presents>[0-9]+) ' +
    'frame_world_draws=(?<frame_world_draws>[0-9]+) ' +
    'world_draws=(?<world_draws>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'geometry_uploads=(?<geometry_uploads>[0-9]+) rejected=(?<rejected>[0-9]+)'
))
$postCompleteFrameWorldDraws = if ($postCompletePresent.Success) {
    [uint64]$postCompletePresent.Groups['frame_world_draws'].Value
} else { 0 }
$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$fatalDiagnosticObserved = [bool]($ttyText -match (
    '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)'
))

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp957_gate_passed
$verificationPassed = $null -ne $verification -and `
    $verifierExitCode -eq 0 -and [bool]$verification.passed -and `
    $verification.width -eq 1280 -and $verification.height -eq 720 -and `
    $verification.world_region_nonblack_pixels -gt 0
$displacement = if ($complete.Success) {
    [double]$complete.Groups['displacement'].Value
} else { 0.0 }
$gatePassed = (
    $basePassed -and $stageMatched -and $configEnabled -and `
    $readbackConfigEnabled -and $doorOrdered -and $orderedStreaming -and `
    -not $failObserved -and $adjacentDestination -and `
    $expectedDestinationMatched -and $positionGridMatched -and `
    $auditedDestinationMatched -and `
    $displacement -gt 1000.0 -and $readyMatched -and `
    $sourceGridPolicyObserved -and $destinationGridPolicyObserved -and `
    $interiorNativeResourceClear.Success -and `
    $interiorReadbackReleasedBytes -eq 1048576 -and `
    $exteriorNativeResourceClear.Success -and `
    $exteriorNativeGeometryResidents -gt 0 -and $exteriorViewClear.Success -and `
    $exteriorUnrefFlush.Success -and $exteriorUnrefQueued -gt 0 -and `
    $exteriorCacheTrim.Success -and $exteriorTransitionReleased -gt 0 -and `
    $interiorAllocatorTrim.Success -and $exteriorAllocatorTrim.Success -and `
    $mapperObjectLimitAvoided -and `
    $exteriorMusicSuspend.Success -and $exteriorMusicResume.Success -and `
    $sourceLoadCount -eq 1 -and $sourceUnloadCount -eq 1 -and `
    $destinationLoadCount -eq 1 -and $exteriorLoadCount -eq 2 -and `
    $referenceBoundObserved -and $destinationRetainedReferences -gt 0 -and `
    $destinationDeferredReferences -gt 0 -and `
    $readbackRetained -and $readbackCaptureLogged -and `
    $readbackMarkerPassed -and $verificationPassed -and `
    $postCompletePresent.Success -and $postCompleteFrameWorldDraws -gt 0 -and `
    [bool]$result.native_world_active_observed -and `
    [bool]$result.native_world_readback_independent_passed -and `
    -not $stdBadAllocObserved -and -not $fatalDiagnosticObserved -and `
    $result.cell_enomem_lines -eq 0
)

$result.work_package = 'WP-962'
$fields = [ordered]@{
    wp957_runner_exit_code = $baseExitCode
    wp957_gate_passed_for_exterior_streaming = $basePassed
    wp962_stage_metadata_matched = $stageMatched
    wp962_config_enabled = $configEnabled
    wp962_readback_config_enabled = $readbackConfigEnabled
    wp962_door_action_sequence_ordered = $doorOrdered
    wp962_controller_probe_sequence_ordered = $orderedStreaming
    wp962_forward_probe_dx = $(if ($forwardComplete.Success) {
        [double]$forwardComplete.Groups['dx'].Value } else { 0.0 })
    wp962_forward_probe_dy = $(if ($forwardComplete.Success) {
        [double]$forwardComplete.Groups['dy'].Value } else { 0.0 })
    wp962_right_probe_dx = $(if ($rightComplete.Success) {
        [double]$rightComplete.Groups['dx'].Value } else { 0.0 })
    wp962_right_probe_dy = $(if ($rightComplete.Success) {
        [double]$rightComplete.Groups['dy'].Value } else { 0.0 })
    wp962_selected_direction = $(if ($moveBegin.Success) {
        $moveBegin.Groups['direction'].Value } else { '' })
    wp962_selected_axis = $(if ($moveBegin.Success) {
        $moveBegin.Groups['axis'].Value } else { '' })
    wp962_selected_raw_value = $(if ($moveBegin.Success) {
        [int]$moveBegin.Groups['raw'].Value } else { 0 })
    wp962_selected_boundary = $(if ($moveBegin.Success) {
        $moveBegin.Groups['boundary'].Value } else { '' })
    wp962_source_grid_x = $sourceX
    wp962_source_grid_y = $sourceY
    wp962_destination_grid_x = $destinationX
    wp962_destination_grid_y = $destinationY
    wp962_adjacent_destination = $adjacentDestination
    wp962_expected_destination_matched = $expectedDestinationMatched
    wp962_position_grid_matched = $positionGridMatched
    wp962_audited_destination_matched = $auditedDestinationMatched
    wp962_displacement = $displacement
    wp962_source_grid_policy_observed = $sourceGridPolicyObserved
    wp962_destination_grid_policy_observed = $destinationGridPolicyObserved
    wp962_exterior_cache_trim_observed = $exteriorCacheTrim.Success
    wp962_exterior_cache_trim_released_bytes = $exteriorCacheReleased
    wp962_interior_allocator_trim_observed = $interiorAllocatorTrim.Success
    wp962_interior_allocator_trim_result = $(if ($interiorAllocatorTrim.Success) {
        [int]$interiorAllocatorTrim.Groups['trim'].Value } else { -1 })
    wp962_interior_allocator_trim_released_bytes = $(if ($interiorAllocatorTrim.Success) {
        [uint64]$interiorAllocatorTrim.Groups['released'].Value } else { 0 })
    wp962_exterior_allocator_trim_observed = $exteriorAllocatorTrim.Success
    wp962_exterior_allocator_trim_result = $(if ($exteriorAllocatorTrim.Success) {
        [int]$exteriorAllocatorTrim.Groups['trim'].Value } else { -1 })
    wp962_exterior_allocator_before_arena_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['before_arena'].Value } else { 0 })
    wp962_exterior_allocator_before_used_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['before_used'].Value } else { 0 })
    wp962_exterior_allocator_before_free_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['before_free'].Value } else { 0 })
    wp962_exterior_allocator_before_releasable_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['before_releasable'].Value } else { 0 })
    wp962_exterior_allocator_after_arena_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['after_arena'].Value } else { 0 })
    wp962_exterior_allocator_after_used_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['after_used'].Value } else { 0 })
    wp962_exterior_allocator_after_free_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['after_free'].Value } else { 0 })
    wp962_exterior_allocator_after_releasable_bytes = $(if ($exteriorAllocatorTrim.Success) {
        [uint64]$exteriorAllocatorTrim.Groups['after_releasable'].Value } else { 0 })
    wp962_exterior_allocator_arena_released_bytes = $exteriorAllocatorArenaReleased
    wp962_exterior_allocator_trim_released_bytes = $exteriorAllocatorReleased
    wp962_mapper_objects_freed = $mapperObjectsFreed
    wp962_mapper_object_limit_avoided = $mapperObjectLimitAvoided
    wp962_exterior_unref_flush_observed = $exteriorUnrefFlush.Success
    wp962_exterior_unref_queued = $exteriorUnrefQueued
    wp962_exterior_unref_released_bytes = $exteriorUnrefReleased
    wp962_exterior_view_clear_observed = $exteriorViewClear.Success
    wp962_exterior_view_entries_cleared = $exteriorViewEntries
    wp962_exterior_view_released_bytes = $exteriorViewReleased
    wp962_exterior_native_resource_clear_observed = $exteriorNativeResourceClear.Success
    wp962_exterior_native_geometry_residents = $exteriorNativeGeometryResidents
    wp962_exterior_native_texture_residents = $exteriorNativeTextureResidents
    wp962_exterior_native_resource_released_bytes = $exteriorNativeReleased
    wp962_interior_readback_released_bytes = $interiorReadbackReleasedBytes
    wp962_exterior_transition_released_bytes = $exteriorTransitionReleased
    wp962_exterior_music_suspended = $exteriorMusicSuspend.Success
    wp962_exterior_music_suspend_released_bytes = $(if ($exteriorMusicSuspend.Success) {
        [uint64]$exteriorMusicSuspend.Groups['released'].Value } else { 0 })
    wp962_exterior_music_resume_queued = $exteriorMusicResume.Success
    wp962_source_cell_load_count = $sourceLoadCount
    wp962_source_cell_unload_count = $sourceUnloadCount
    wp962_destination_cell_load_count = $destinationLoadCount
    wp962_exterior_cell_load_count = $exteriorLoadCount
    wp962_diagnostic_reference_bound_observed = $referenceBoundObserved
    wp962_destination_retained_reference_count = $destinationRetainedReferences
    wp962_destination_deferred_reference_count = $destinationDeferredReferences
    wp962_ready_marker_matched = $readyMatched
    wp962_readback_initially_retained_for_streaming = $readbackRetained
    wp962_readback_suspended_at_loading_boundary = `
        ($interiorReadbackReleasedBytes -eq 1048576)
    wp962_readback_reacquired_after_streaming = $readbackCaptureLogged
    wp962_readback_capture_logged = $readbackCaptureLogged
    wp962_readback_marker_passed = $readbackMarkerPassed
    wp962_readback_verifier_exit_code = $verifierExitCode
    wp962_readback_independent_passed = $verificationPassed
    wp962_readback_width = $(if ($null -ne $verification) {
        [int]$verification.width } else { 0 })
    wp962_readback_height = $(if ($null -ne $verification) {
        [int]$verification.height } else { 0 })
    wp962_readback_world_region_nonblack_pixels = $(
        if ($null -ne $verification) {
            [uint64]$verification.world_region_nonblack_pixels } else { 0 })
    wp962_post_stream_presentation_observed = $postCompletePresent.Success
    wp962_post_stream_presented_frame = $(if ($postCompletePresent.Success) {
        [uint64]$postCompletePresent.Groups['frames'].Value } else { 0 })
    wp962_post_stream_frame_world_draws = $postCompleteFrameWorldDraws
    wp962_fail_marker_observed = $failObserved
    wp962_direct_player_position_write = $false
    wp962_direct_teleport = $false
    wp962_engine_console_used = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp962_gate_passed = $gatePassed
    wp962_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP962_EXTERIOR_STREAMING base={0} stage={1} config={2} ' +
    'door={3} probes={4} grid={5},{6}->{7},{8} displacement={9:F3} ' +
    'unload={10} load={11} readback={12} verified={13} ' +
    'post_present={14} frame_draws={15} bad_alloc={16} fatal={17} gate={18}') -f
    [int]$basePassed,
    [int]$stageMatched,
    [int]$configEnabled,
    [int]$doorOrdered,
    [int]$orderedStreaming,
    $sourceX,
    $sourceY,
    $destinationX,
    $destinationY,
    $displacement,
    $sourceUnloadCount,
    $destinationLoadCount,
    [int]$readbackCaptureLogged,
    [int]$verificationPassed,
    [int]$postCompletePresent.Success,
    $postCompleteFrameWorldDraws,
    [int]$stdBadAllocObserved,
    [int]$fatalDiagnosticObserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
