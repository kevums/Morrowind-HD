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

    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string] $ExpectedEbootSha256 = `
        '347dbd24347c1afb26b2d18715ea7a8f2a75fbed644d6367a307d6bc4018c93a',

    [ValidateSet('WP-963', 'WP-964', 'WP-965')]
    [string] $ExpectedStageWorkPackage = 'WP-963',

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

$expectedEbootSha256 = $ExpectedEbootSha256.ToLowerInvariant()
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
    'dev_hdd0\tmp\openmw_ps3_wp963_dynamic_residency_ready.txt'
$guestReadback = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp963_dynamic_residency_readback.txt'
$guestImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp963_dynamic_residency_frame.ppm'
$capturedReady = Join-Path $EvidenceDirectory 'guest-dynamic-residency-ready.txt'
$capturedReadback = Join-Path $EvidenceDirectory `
    'guest-dynamic-residency-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory 'guest-dynamic-residency-frame.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'dynamic-residency-frame-verification.json'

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
    throw "WP-963 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-963 stage metadata is missing: $stageResultPath"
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
    $stage.work_package -eq $ExpectedStageWorkPackage -and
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
    $stage.source_exterior_grid_x -eq 16 -and
    $stage.source_exterior_grid_y -eq 4 -and
    $stage.destination_exterior_grid_x -eq 16 -and
    $stage.destination_exterior_grid_y -eq 5 -and
    $stage.destination_master_reference_count -eq 162 -and
    [bool]$stage.destination_must_be_adjacent_exterior -and
    $stage.ps3_exterior_active_grid_radius -eq 0 -and
    $stage.ps3_exterior_loading_threshold -eq 0 -and
    -not [bool]$stage.diagnostic_bounded_exterior_reference_insert -and
    [bool]$stage.dynamic_exterior_reference_residency -and
    $stage.exterior_reference_activation_radius -eq 2048 -and
    $stage.exterior_reference_retirement_radius -eq 2560 -and
    $stage.exterior_reference_update_distance -eq 256 -and
    $stage.exterior_reference_update_seconds -eq 0.25 -and
    $stage.exterior_reference_activation_memory_floor_bytes -eq 2097152 -and
    $stage.exterior_reference_activations_per_update -eq 1 -and
    $stage.dynamic_residency_target_distance -eq 3500 -and
    $stage.dynamic_residency_controller_axes.left_y -eq -32768 -and
    $stage.dynamic_residency_controller_axes.left_x -eq 32767 -and
    [bool]$stage.departed_native_world_resource_cache_clear -and
    [bool]$stage.departed_scene_unref_flush_wait -and
    [bool]$stage.departed_terrain_view_cache_clear -and
    [bool]$stage.allocator_trim_enabled_at_loading_boundary -and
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

$configEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_CONFIG schema=1 enabled=1 ' +
    'device=1 source_x=16 source_y=5 activation_radius=2048\.0 ' +
    'retirement_radius=2560\.0 target_distance=3500\.0 ' +
    'route=sdl_controller_axes_combined direct_position_write=0 ' +
    'direct_teleport=0 console=0\r?$'
))
$readbackConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READBACK_CONFIG schema=1 ' +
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

$streamConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_CONFIG schema=1 enabled=1 ' +
    'device=1 source_x=16 source_y=4 cell_size=8192 loading_threshold=0 ' +
    'route=sdl_controller_axes direct_position_write=0 direct_teleport=0 ' +
    'console=0\r?$'
))
$forwardBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=forward_begin .*$'
))
$forwardComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=forward_complete .*$'
))
$rightBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=right_begin .*$'
))
$rightComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_PROBE schema=1 ' +
    'stage=right_complete .*$'
))
$streamMoveBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_MOVE schema=1 stage=begin ' +
    '.*expected_x=16 expected_y=5 .*direct_position_write=0 ' +
    'direct_teleport=0 console=0\r?$'
))
$boundary = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_BOUNDARY schema=1 ' +
    'source_x=16 source_y=4 destination_x=16 destination_y=5 .*$'
))
$streamComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_COMPLETE schema=1 ' +
    'route=sdl_controller_axes source_x=16 source_y=4 destination_x=16 ' +
    'destination_y=5 x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) ' +
    'z=(?<z>[-+0-9.]+) displacement=(?<displacement>[-+0-9.]+) ' +
    'elapsed=(?<elapsed>[-+0-9.]+) ready_written=1 direct_position_write=0 ' +
    'direct_teleport=0 console=0\r?$'
))
$streamOrdered = $forwardBegin.Success -and $forwardComplete.Success -and `
    $rightBegin.Success -and $rightComplete.Success -and `
    $streamMoveBegin.Success -and $boundary.Success -and `
    $streamComplete.Success -and `
    $forwardBegin.Index -lt $forwardComplete.Index -and `
    $forwardComplete.Index -lt $rightBegin.Index -and `
    $rightBegin.Index -lt $rightComplete.Index -and `
    $rightComplete.Index -lt $streamMoveBegin.Index -and `
    $streamMoveBegin.Index -lt $boundary.Index -and `
    $boundary.Index -lt $streamComplete.Index
$streamFailObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP962_EXTERIOR_STREAMING_FAIL schema=1 .*$'
))

$dynamicCompleteForScope = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_COMPLETE schema=1 .*\r?$'
))
$wp963ScopeText = if ($dynamicCompleteForScope.Success) {
    $ttyText.Substring(0, `
        $dynamicCompleteForScope.Index + $dynamicCompleteForScope.Length)
} else { $ttyText }
$referenceBounds = [regex]::Matches($wp963ScopeText, (
    '(?m)^OPENMW_PS3_WP962_REFERENCE_BOUND schema=1 diagnostic=0 ' +
    'radius=2048\.0 retained=(?<retained>[0-9]+) deferred=(?<deferred>[0-9]+) ' +
    'player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
))
$referenceBoundsMatched = $referenceBounds.Count -eq 2
$targetRetained = if ($referenceBounds.Count -gt 1) {
    [uint64]$referenceBounds[1].Groups['retained'].Value
} else { 0 }
$targetDeferred = if ($referenceBounds.Count -gt 1) {
    [uint64]$referenceBounds[1].Groups['deferred'].Value
} else { 0 }

$residencyRegisters = [regex]::Matches($wp963ScopeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 ' +
    'cell_x=(?<x>-?[0-9]+) cell_y=(?<y>-?[0-9]+) ' +
    'activation_radius=2048\.0 retirement_radius=2560\.0 ' +
    'residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) ' +
    'dynamic=1 player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
))
$sourceRegister = $null
$targetRegister = $null
foreach ($register in $residencyRegisters) {
    if ([int]$register.Groups['x'].Value -eq 16 -and `
        [int]$register.Groups['y'].Value -eq 4) {
        $sourceRegister = $register
    }
    if ([int]$register.Groups['x'].Value -eq 16 -and `
        [int]$register.Groups['y'].Value -eq 5) {
        $targetRegister = $register
    }
}
$registersMatched = $null -ne $sourceRegister -and $null -ne $targetRegister -and `
    [uint64]$sourceRegister.Groups['residents'].Value -gt 0 -and `
    [uint64]$sourceRegister.Groups['dormant'].Value -gt 0 -and `
    [uint64]$targetRegister.Groups['residents'].Value -gt 0 -and `
    [uint64]$targetRegister.Groups['dormant'].Value -gt 0

$moveBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_MOVE schema=1 stage=begin ' +
    'route=sdl_controller_axes_combined left_y=-32768 left_x=32767 ' +
    'cell_x=16 cell_y=5 x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) ' +
    'z=(?<z>[-+0-9.]+) target_distance=3500\.0 direct_position_write=0 ' +
    'direct_teleport=0 console=0\r?$'
))
$progressMatches = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_MOVE schema=1 stage=progress ' +
    'cell_x=(?<x>-?[0-9]+) cell_y=(?<y>-?[0-9]+) .*' +
    'displacement=(?<displacement>[-+0-9.]+) elapsed=[-+0-9.]+\r?$'
))
$settle = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_MOVE schema=1 stage=settle ' +
    'cell_x=16 cell_y=5 .*displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$complete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_COMPLETE schema=1 ' +
    'route=sdl_controller_axes_combined cell_x=16 cell_y=5 ' +
    'x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+) ' +
    'ready_written=1 direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$moveFailObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_FAIL schema=1 .*$'
))
$allProgressInTarget = $progressMatches.Count -gt 0
foreach ($progress in $progressMatches) {
    if ([int]$progress.Groups['x'].Value -ne 16 -or `
        [int]$progress.Groups['y'].Value -ne 5) {
        $allProgressInTarget = $false
    }
}
$movementOrdered = $streamComplete.Success -and $moveBegin.Success -and `
    $progressMatches.Count -gt 0 -and $settle.Success -and $complete.Success -and `
    $streamComplete.Index -lt $moveBegin.Index -and `
    $moveBegin.Index -lt $progressMatches[0].Index -and `
    $progressMatches[$progressMatches.Count - 1].Index -lt $settle.Index -and `
    $settle.Index -lt $complete.Index
$dynamicDisplacement = if ($complete.Success) {
    [double]$complete.Groups['displacement'].Value
} else { 0.0 }

$residencyRouteText = if ($streamMoveBegin.Success -and $complete.Success -and `
    $complete.Index -gt $streamMoveBegin.Index) {
    $ttyText.Substring($streamMoveBegin.Index, `
        $complete.Index + $complete.Length - $streamMoveBegin.Index)
} else { '' }
$sourceResidencyText = if ($streamMoveBegin.Success -and `
    $streamComplete.Success -and $streamComplete.Index -gt $streamMoveBegin.Index) {
    $ttyText.Substring($streamMoveBegin.Index, `
        $streamComplete.Index + $streamComplete.Length - $streamMoveBegin.Index)
} else { '' }
$targetResidencyText = if ($moveBegin.Success -and $complete.Success -and `
    $complete.Index -gt $moveBegin.Index) {
    $ttyText.Substring($moveBegin.Index, `
        $complete.Index + $complete.Length - $moveBegin.Index)
} else { '' }
$activationPattern = (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate ' +
    'id=\S+ distance=[-+0-9.]+ player_x=[-+0-9.]+ player_y=[-+0-9.]+ ' +
    'available_before=[0-9]+\r?$'
)
$retirementPattern = (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=retire ' +
    'id=\S+ distance=[-+0-9.]+ player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
)
$activationMatches = [regex]::Matches($residencyRouteText, $activationPattern)
$retirementMatches = [regex]::Matches($residencyRouteText, $retirementPattern)
$sourceRetirementMatches = [regex]::Matches($sourceResidencyText, $retirementPattern)
$targetActivationMatches = [regex]::Matches($targetResidencyText, $activationPattern)
$updateMatches = [regex]::Matches($residencyRouteText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 ' +
    'activation_radius=2048\.0 retirement_radius=2560\.0 ' +
    'activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) ' +
    'residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) ' +
    'memory_blocked=(?<blocked>[01]) before_activation_available=[0-9]+ ' +
    'after_result=-?[0-9]+ after_available=[0-9]+ ' +
    'native_geometry_cleared=[0-9]+ native_textures_cleared=[0-9]+ ' +
    'unrefs_flushed=[0-9]+ allocator_trim_result=-?[0-9]+ ' +
    'player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
))
$activatedInSummary = 0
$retiredInSummary = 0
$memoryBlocked = $false
foreach ($update in $updateMatches) {
    $activatedInSummary += [int]$update.Groups['activated'].Value
    $retiredInSummary += [int]$update.Groups['retired'].Value
    if ($update.Groups['blocked'].Value -eq '1') {
        $memoryBlocked = $true
    }
}
$dynamicEventsMatched = $activationMatches.Count -gt 0 -and `
    $retirementMatches.Count -gt 0 -and $updateMatches.Count -gt 0 -and `
    $activatedInSummary -gt 0 -and $retiredInSummary -gt 0 -and `
    $sourceRetirementMatches.Count -gt 0 -and `
    $targetActivationMatches.Count -gt 0 -and `
    -not $memoryBlocked

$sourceDescription = "Azura's Coast Region (16, 4)"
$targetDescription = "Azura's Coast Region (16, 5)"
$sourceLoadCount = [regex]::Matches($wp963ScopeText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$sourceUnloadCount = [regex]::Matches($wp963ScopeText, (
    '(?m)^\[[^\r\n]* I\] Unloading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$targetLoadCount = [regex]::Matches($wp963ScopeText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($targetDescription) + '\r?$'
)).Count

$readyText = if (Test-Path -LiteralPath $capturedReady -PathType Leaf) {
    Get-Content -LiteralPath $capturedReady -Raw
} else { '' }
$readyMatch = [regex]::Match($readyText, (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READY schema=1 ' +
    'cell_x=16 cell_y=5 x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) ' +
    'z=(?<z>[-+0-9.]+) displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$readyMatched = $readyMatch.Success -and $complete.Success -and `
    [math]::Abs([double]$readyMatch.Groups['displacement'].Value - `
        $dynamicDisplacement) -lt 0.01

$readbackText = if (Test-Path -LiteralPath $capturedReadback -PathType Leaf) {
    Get-Content -LiteralPath $capturedReadback -Raw
} else { '' }
$readbackMarkerPassed = [bool]($readbackText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=1280 height=720 .* image_written=1 passed=1 .*$'
))
$readbackCaptureLogged = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READBACK schema=1 ' +
    'buffer=[01] captured=1\r?$'
))
$verificationPassed = $null -ne $verification -and `
    $verifierExitCode -eq 0 -and [bool]$verification.passed -and `
    $verification.width -eq 1280 -and $verification.height -eq 720 -and `
    $verification.world_region_nonblack_pixels -gt 0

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
$mapperObjectLimitAvoided = $mapperObjectsFreed -gt 0 -and `
    $mapperObjectsFreed -lt 2048
$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$fatalDiagnosticObserved = [bool]($ttyText -match (
    '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)'
))
$enomemObserved = [bool]($ttyText -match '(?i)ENOMEM')

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp957_gate_passed
$gatePassed = (
    $basePassed -and $stageMatched -and $configEnabled -and `
    $readbackConfigEnabled -and $doorOrdered -and $streamConfigEnabled -and `
    $streamOrdered -and -not $streamFailObserved -and `
    $referenceBoundsMatched -and $targetRetained -gt 0 -and `
    $targetDeferred -gt 0 -and $registersMatched -and $movementOrdered -and `
    -not $moveFailObserved -and $allProgressInTarget -and `
    $dynamicDisplacement -ge 3500.0 -and $dynamicEventsMatched -and `
    $sourceLoadCount -eq 1 -and $sourceUnloadCount -eq 1 -and `
    $targetLoadCount -eq 1 -and $readyMatched -and `
    $readbackCaptureLogged -and $readbackMarkerPassed -and `
    $verificationPassed -and $postCompletePresent.Success -and `
    $postCompleteFrameWorldDraws -gt 0 -and $mapperObjectLimitAvoided -and `
    [bool]$result.native_world_active_observed -and `
    [bool]$result.native_world_readback_independent_passed -and `
    -not $stdBadAllocObserved -and -not $fatalDiagnosticObserved -and `
    -not $enomemObserved -and $result.cell_enomem_lines -eq 0
)

$result.work_package = 'WP-963'
$fields = [ordered]@{
    wp957_runner_exit_code = $baseExitCode
    wp957_gate_passed_for_dynamic_residency = $basePassed
    wp963_stage_metadata_matched = $stageMatched
    wp963_config_enabled = $configEnabled
    wp963_readback_config_enabled = $readbackConfigEnabled
    wp963_door_action_sequence_ordered = $doorOrdered
    wp963_wp962_streaming_config_enabled = $streamConfigEnabled
    wp963_wp962_controller_route_ordered = $streamOrdered
    wp963_wp962_fail_marker_observed = $streamFailObserved
    wp963_diagnostic_reference_bounds_observed = $referenceBoundsMatched
    wp963_target_initial_resident_references = $targetRetained
    wp963_target_initial_dormant_references = $targetDeferred
    wp963_source_and_target_residency_registered = $registersMatched
    wp963_controller_move_sequence_ordered = $movementOrdered
    wp963_controller_progress_samples = $progressMatches.Count
    wp963_controller_stayed_in_target_cell = $allProgressInTarget
    wp963_controller_displacement = $dynamicDisplacement
    wp963_activation_events = $activationMatches.Count
    wp963_retirement_events = $retirementMatches.Count
    wp963_source_route_retirement_events = $sourceRetirementMatches.Count
    wp963_target_route_activation_events = $targetActivationMatches.Count
    wp963_residency_update_summaries = $updateMatches.Count
    wp963_summary_activations = $activatedInSummary
    wp963_summary_retirements = $retiredInSummary
    wp963_memory_blocked = $memoryBlocked
    wp963_dynamic_events_matched = $dynamicEventsMatched
    wp963_source_cell_load_count = $sourceLoadCount
    wp963_source_cell_unload_count = $sourceUnloadCount
    wp963_target_cell_load_count = $targetLoadCount
    wp963_ready_marker_matched = $readyMatched
    wp963_readback_capture_logged = $readbackCaptureLogged
    wp963_readback_marker_passed = $readbackMarkerPassed
    wp963_readback_verifier_exit_code = $verifierExitCode
    wp963_readback_independent_passed = $verificationPassed
    wp963_readback_width = $(if ($null -ne $verification) {
        [int]$verification.width } else { 0 })
    wp963_readback_height = $(if ($null -ne $verification) {
        [int]$verification.height } else { 0 })
    wp963_readback_world_region_nonblack_pixels = $(
        if ($null -ne $verification) {
            [uint64]$verification.world_region_nonblack_pixels } else { 0 })
    wp963_readback_image_sha256 = $(if ($null -ne $verification) {
        [string]$verification.sha256 } else { '' })
    wp963_post_move_presentation_observed = $postCompletePresent.Success
    wp963_post_move_presented_frame = $(if ($postCompletePresent.Success) {
        [uint64]$postCompletePresent.Groups['frames'].Value } else { 0 })
    wp963_post_move_frame_world_draws = $postCompleteFrameWorldDraws
    wp963_mapper_objects_freed = $mapperObjectsFreed
    wp963_mapper_object_limit_avoided = $mapperObjectLimitAvoided
    wp963_std_bad_alloc_observed = $stdBadAllocObserved
    wp963_fatal_diagnostic_observed = $fatalDiagnosticObserved
    wp963_enomem_observed = $enomemObserved
    wp963_fail_marker_observed = $moveFailObserved
    wp963_direct_player_position_write = $false
    wp963_direct_teleport = $false
    wp963_engine_console_used = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp963_gate_passed = $gatePassed
    wp963_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP963_DYNAMIC_RESIDENCY base={0} stage={1} config={2} ' +
    'door={3} stream={4} register={5} movement={6} displacement={7:F3} ' +
    'activate={8} retire={9} blocked={10} readback={11} verified={12} ' +
    'post_present={13} frame_draws={14} bad_alloc={15} fatal={16} ' +
    'enomem={17} gate={18}') -f
    [int]$basePassed,
    [int]$stageMatched,
    [int]$configEnabled,
    [int]$doorOrdered,
    [int]$streamOrdered,
    [int]$registersMatched,
    [int]$movementOrdered,
    $dynamicDisplacement,
    $activationMatches.Count,
    $retirementMatches.Count,
    [int]$memoryBlocked,
    [int]$readbackCaptureLogged,
    [int]$verificationPassed,
    [int]$postCompletePresent.Success,
    $postCompleteFrameWorldDraws,
    [int]$stdBadAllocObserved,
    [int]$fatalDiagnosticObserved,
    [int]$enomemObserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
