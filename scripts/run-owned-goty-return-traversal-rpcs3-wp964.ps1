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
        '5677cd75d33e53b6daa6d43311efb21ba1156e5d9fa37ee28448f798a426dc0a',

    [ValidateSet('WP-964', 'WP-965')]
    [string] $ExpectedStageWorkPackage = 'WP-964',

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
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-dynamic-residency-rpcs3-wp963.ps1'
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
    'dev_hdd0\tmp\openmw_ps3_wp964_return_traversal_ready.txt'
$guestReadback = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp964_return_traversal_readback.txt'
$guestImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp964_return_traversal_frame.ppm'
$capturedReady = Join-Path $EvidenceDirectory 'guest-return-traversal-ready.txt'
$capturedReadback = Join-Path $EvidenceDirectory `
    'guest-return-traversal-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory 'guest-return-traversal-frame.ppm'
$verificationPath = Join-Path $EvidenceDirectory `
    'return-traversal-frame-verification.json'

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
    '-PythonExe', $PythonExe,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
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
    throw "WP-964 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-964 stage metadata is missing: $stageResultPath"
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
    $stage.initial_cell -eq 'Unknown Shipwreck, Cabin' -and
    $stage.input_device -eq 'DualShock3' -and
    $stage.door_openmw_action_id -eq 9 -and
    $stage.movement_openmw_action_ids.Count -eq 2 -and
    $stage.movement_openmw_action_ids[0] -eq 46 -and
    $stage.movement_openmw_action_ids[1] -eq 47 -and
    [bool]$stage.dynamic_exterior_reference_residency -and
    -not [bool]$stage.diagnostic_bounded_exterior_reference_insert -and
    $stage.exterior_reference_activation_radius -eq 2048 -and
    $stage.exterior_reference_retirement_radius -eq 2560 -and
    $stage.exterior_reference_update_distance -eq 256 -and
    $stage.exterior_reference_activation_memory_floor_bytes -eq 2097152 -and
    $stage.return_traversal_source_grid_x -eq 16 -and
    $stage.return_traversal_source_grid_y -eq 5 -and
    $stage.return_traversal_destination_grid_x -eq 16 -and
    $stage.return_traversal_destination_grid_y -eq 4 -and
    $stage.return_traversal_controller_axes.left_y -eq 32767 -and
    $stage.return_traversal_controller_axes.left_x -eq -32768 -and
    [bool]$stage.return_traversal_requires_prior_dynamic_residency -and
    [bool]$stage.return_traversal_requires_revisited_cell_reload -and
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
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_CONFIG schema=1 enabled=1 ' +
    'device=1 source_x=16 source_y=5 destination_x=16 destination_y=4 ' +
    'route=sdl_controller_axes_combined_reverse left_y=32767 left_x=-32768 ' +
    'direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$readbackConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_READBACK_CONFIG schema=1 ' +
    'enabled=1\r?$'
))
$moveBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_MOVE schema=1 stage=begin ' +
    'route=sdl_controller_axes_combined_reverse left_y=32767 left_x=-32768 ' +
    'source_x=16 source_y=5 destination_x=16 destination_y=4 ' +
    'x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$progressMatches = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_MOVE schema=1 stage=progress ' +
    'cell_x=16 cell_y=5 x=[-+0-9.]+ y=[-+0-9.]+ z=[-+0-9.]+ ' +
    'displacement=[-+0-9.]+ elapsed=[-+0-9.]+\r?$'
))
$boundary = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_BOUNDARY schema=1 ' +
    'source_x=16 source_y=5 destination_x=16 destination_y=4 ' +
    'x=(?<x>[-+0-9.]+) y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+)\r?$'
))
$safetySettle = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_MOVE schema=1 ' +
    'stage=safety_settle cell_x=16 cell_y=4 x=[-+0-9.]+ y=[-+0-9.]+ ' +
    'z=[-+0-9.]+ clearance=(?<clearance>[-+0-9.]+) ' +
    'displacement=[-+0-9.]+\r?$'
))
$complete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_COMPLETE schema=1 ' +
    'route=sdl_controller_axes_combined_reverse source_x=16 source_y=5 ' +
    'destination_x=16 destination_y=4 x=(?<x>[-+0-9.]+) ' +
    'y=(?<y>[-+0-9.]+) z=(?<z>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+) ' +
    'ready_written=1 direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$failObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_FAIL schema=1 .*$'
))
$ordered = $moveBegin.Success -and $progressMatches.Count -gt 0 -and `
    $boundary.Success -and $safetySettle.Success -and $complete.Success -and `
    $moveBegin.Index -lt $progressMatches[0].Index -and `
    $progressMatches[$progressMatches.Count - 1].Index -lt $boundary.Index -and `
    $boundary.Index -lt $safetySettle.Index -and `
    $safetySettle.Index -lt $complete.Index -and `
    [double]$safetySettle.Groups['clearance'].Value -ge 512.0
$displacement = if ($complete.Success) {
    [double]$complete.Groups['displacement'].Value
} else { 0.0 }
$positionGridMatched = $complete.Success -and `
    [math]::Floor([double]$complete.Groups['x'].Value / 8192.0) -eq 16 -and `
    [math]::Floor([double]$complete.Groups['y'].Value / 8192.0) -eq 4
$wp964ScopeText = if ($complete.Success) {
    $ttyText.Substring(0, $complete.Index + $complete.Length)
} else { $ttyText }

$routeText = if ($moveBegin.Success -and $complete.Success -and `
    $complete.Index -gt $moveBegin.Index) {
    $ttyText.Substring($moveBegin.Index, `
        $complete.Index + $complete.Length - $moveBegin.Index)
} else { '' }
$activationMatches = [regex]::Matches($routeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate ' +
    'id=\S+ distance=[-+0-9.]+ player_x=[-+0-9.]+ player_y=[-+0-9.]+ ' +
    'available_before=[0-9]+\r?$'
))
$retirementMatches = [regex]::Matches($routeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=retire ' +
    'id=\S+ distance=[-+0-9.]+ player_x=[-+0-9.]+ player_y=[-+0-9.]+\r?$'
))
$updateMatches = [regex]::Matches($routeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 ' +
    'activation_radius=2048\.0 retirement_radius=2560\.0 ' +
    'activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) ' +
    'residents=[0-9]+ dormant=[0-9]+ memory_blocked=(?<blocked>[01]) .*$'
))
$summaryActivations = 0
$summaryRetirements = 0
$memoryBlocked = $false
foreach ($update in $updateMatches) {
    $summaryActivations += [int]$update.Groups['activated'].Value
    $summaryRetirements += [int]$update.Groups['retired'].Value
    if ($update.Groups['blocked'].Value -eq '1') {
        $memoryBlocked = $true
    }
}
$residencyLifecycleMatched = $activationMatches.Count -gt 0 -and `
    $retirementMatches.Count -gt 0 -and $summaryActivations -gt 0 -and `
    $summaryRetirements -gt 0 -and -not $memoryBlocked

$sourceDescription = "Azura's Coast Region (16, 4)"
$targetDescription = "Azura's Coast Region (16, 5)"
$sourceLoadCount = [regex]::Matches($wp964ScopeText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$sourceUnloadCount = [regex]::Matches($wp964ScopeText, (
    '(?m)^\[[^\r\n]* I\] Unloading cell ' +
    [regex]::Escape($sourceDescription) + '\r?$'
)).Count
$targetLoadCount = [regex]::Matches($wp964ScopeText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($targetDescription) + '\r?$'
)).Count
$targetUnloadCount = [regex]::Matches($wp964ScopeText, (
    '(?m)^\[[^\r\n]* I\] Unloading cell ' +
    [regex]::Escape($targetDescription) + '\r?$'
)).Count
$registerMatches = [regex]::Matches($wp964ScopeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 ' +
    'cell_x=(?<x>-?[0-9]+) cell_y=(?<y>-?[0-9]+) ' +
    'activation_radius=2048\.0 retirement_radius=2560\.0 ' +
    'residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) ' +
    'dynamic=1 .*$'
))
$sourceRegistrations = @(
    $registerMatches | Where-Object {
        [int]$_.Groups['x'].Value -eq 16 -and `
        [int]$_.Groups['y'].Value -eq 4
    }
)
$targetRegistrations = @(
    $registerMatches | Where-Object {
        [int]$_.Groups['x'].Value -eq 16 -and `
        [int]$_.Groups['y'].Value -eq 5
    }
)
$revisitedSourceRegistered = $sourceRegistrations.Count -eq 2 -and `
    $targetRegistrations.Count -eq 1 -and `
    [uint64]$sourceRegistrations[1].Groups['residents'].Value -gt 0 -and `
    [uint64]$sourceRegistrations[1].Groups['dormant'].Value -gt 0

$readyText = if (Test-Path -LiteralPath $capturedReady -PathType Leaf) {
    Get-Content -LiteralPath $capturedReady -Raw
} else { '' }
$readyMatch = [regex]::Match($readyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_READY schema=1 ' +
    'source_x=16 source_y=5 destination_x=16 destination_y=4 ' +
    'x=[-+0-9.]+ y=[-+0-9.]+ z=[-+0-9.]+ ' +
    'displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$readyMatched = $readyMatch.Success -and $complete.Success -and `
    [math]::Abs([double]$readyMatch.Groups['displacement'].Value - `
        $displacement) -lt 0.01

$readbackText = if (Test-Path -LiteralPath $capturedReadback -PathType Leaf) {
    Get-Content -LiteralPath $capturedReadback -Raw
} else { '' }
$readbackMarkerPassed = [bool]($readbackText -match (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=1280 height=720 .* image_written=1 passed=1 .*$'
))
$readbackCaptureMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP964_RETURN_TRAVERSAL_READBACK schema=1 ' +
    'buffer=[01] captured=1 frame_world_draws=(?<draws>[1-9][0-9]*)\r?$'
))
$readbackFrameWorldDraws = if ($readbackCaptureMatch.Success) {
    [uint64]$readbackCaptureMatch.Groups['draws'].Value
} else { 0 }
$readbackCaptureLogged = $readbackCaptureMatch.Success -and `
    $readbackFrameWorldDraws -ge 20
$verificationPassed = $null -ne $verification -and `
    $verifierExitCode -eq 0 -and [bool]$verification.passed -and `
    $verification.width -eq 1280 -and $verification.height -eq 720 -and `
    $verification.world_region_nonblack_pixels -gt 1000 -and `
    $verification.world_region_min_luma -lt 200 -and `
    [uint64]$verification.world_region_bright_pixels * 100 -lt `
        [uint64]$verification.world_region_pixels * 99

$postCompleteText = if ($complete.Success) {
    $ttyText.Substring($complete.Index + $complete.Length)
} else { '' }
$postCompletePresentPattern = (
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=(?<presents>[0-9]+) ' +
    'frame_world_draws=(?<frame_world_draws>[0-9]+) ' +
    'world_draws=(?<world_draws>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'geometry_uploads=(?<geometry_uploads>[0-9]+) rejected=(?<rejected>[0-9]+)'
)
$postCompletePresent = [regex]::Match($postCompleteText, $postCompletePresentPattern)
foreach ($candidate in [regex]::Matches($postCompleteText, $postCompletePresentPattern)) {
    if ([uint64]$candidate.Groups['frame_world_draws'].Value -gt 0) {
        $postCompletePresent = $candidate
        break
    }
}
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
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp963_gate_passed
$gatePassed = (
    $basePassed -and $stageMatched -and $configEnabled -and `
    $readbackConfigEnabled -and $ordered -and -not $failObserved -and `
    $displacement -gt 1000.0 -and $positionGridMatched -and `
    $residencyLifecycleMatched -and $sourceLoadCount -eq 2 -and `
    $sourceUnloadCount -eq 1 -and $targetLoadCount -eq 1 -and `
    $targetUnloadCount -eq 1 -and $revisitedSourceRegistered -and `
    $readyMatched -and $readbackCaptureLogged -and `
    $readbackMarkerPassed -and $verificationPassed -and `
    $postCompletePresent.Success -and $postCompleteFrameWorldDraws -gt 0 -and `
    $mapperObjectLimitAvoided -and -not $stdBadAllocObserved -and `
    -not $fatalDiagnosticObserved -and -not $enomemObserved -and `
    $result.cell_enomem_lines -eq 0
)

$result.work_package = 'WP-964'
$fields = [ordered]@{
    wp963_runner_exit_code = $baseExitCode
    wp963_dynamic_residency_gate_passed_for_return = $basePassed
    wp964_stage_metadata_matched = $stageMatched
    wp964_config_enabled = $configEnabled
    wp964_readback_config_enabled = $readbackConfigEnabled
    wp964_controller_sequence_ordered = $ordered
    wp964_controller_progress_samples = $progressMatches.Count
    wp964_boundary_clearance = $(if ($safetySettle.Success) {
        [double]$safetySettle.Groups['clearance'].Value } else { 0.0 })
    wp964_source_grid_x = 16
    wp964_source_grid_y = 5
    wp964_destination_grid_x = 16
    wp964_destination_grid_y = 4
    wp964_position_grid_matched = $positionGridMatched
    wp964_displacement = $displacement
    wp964_activation_events = $activationMatches.Count
    wp964_retirement_events = $retirementMatches.Count
    wp964_residency_update_summaries = $updateMatches.Count
    wp964_summary_activations = $summaryActivations
    wp964_summary_retirements = $summaryRetirements
    wp964_memory_blocked = $memoryBlocked
    wp964_residency_lifecycle_matched = $residencyLifecycleMatched
    wp964_source_cell_load_count = $sourceLoadCount
    wp964_source_cell_unload_count = $sourceUnloadCount
    wp964_target_cell_load_count = $targetLoadCount
    wp964_target_cell_unload_count = $targetUnloadCount
    wp964_source_residency_registration_count = $sourceRegistrations.Count
    wp964_target_residency_registration_count = $targetRegistrations.Count
    wp964_revisited_source_registered = $revisitedSourceRegistered
    wp964_revisited_source_resident_references = $(
        if ($sourceRegistrations.Count -gt 1) {
            [uint64]$sourceRegistrations[1].Groups['residents'].Value
        } else { 0 })
    wp964_revisited_source_dormant_references = $(
        if ($sourceRegistrations.Count -gt 1) {
            [uint64]$sourceRegistrations[1].Groups['dormant'].Value
        } else { 0 })
    wp964_ready_marker_matched = $readyMatched
    wp964_readback_capture_logged = $readbackCaptureLogged
    wp964_readback_frame_world_draws = $readbackFrameWorldDraws
    wp964_readback_marker_passed = $readbackMarkerPassed
    wp964_readback_verifier_exit_code = $verifierExitCode
    wp964_readback_independent_passed = $verificationPassed
    wp964_readback_width = $(if ($null -ne $verification) {
        [int]$verification.width } else { 0 })
    wp964_readback_height = $(if ($null -ne $verification) {
        [int]$verification.height } else { 0 })
    wp964_readback_world_region_nonblack_pixels = $(
        if ($null -ne $verification) {
            [uint64]$verification.world_region_nonblack_pixels } else { 0 })
    wp964_readback_image_sha256 = $(if ($null -ne $verification) {
        [string]$verification.sha256 } else { '' })
    wp964_post_return_presentation_observed = $postCompletePresent.Success
    wp964_post_return_presented_frame = $(if ($postCompletePresent.Success) {
        [uint64]$postCompletePresent.Groups['frames'].Value } else { 0 })
    wp964_post_return_frame_world_draws = $postCompleteFrameWorldDraws
    wp964_mapper_objects_freed = $mapperObjectsFreed
    wp964_mapper_object_limit_avoided = $mapperObjectLimitAvoided
    wp964_std_bad_alloc_observed = $stdBadAllocObserved
    wp964_fatal_diagnostic_observed = $fatalDiagnosticObserved
    wp964_enomem_observed = $enomemObserved
    wp964_fail_marker_observed = $failObserved
    wp964_direct_player_position_write = $false
    wp964_direct_teleport = $false
    wp964_engine_console_used = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp964_gate_passed = $gatePassed
    wp964_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP964_RETURN_TRAVERSAL base={0} stage={1} config={2} ' +
    'ordered={3} grid=16,5->16,4 displacement={4:F3} activate={5} ' +
    'retire={6} blocked={7} loads={8}/{9} unloads={10}/{11} ' +
    'register={12} readback={13} verified={14} post_present={15} ' +
    'frame_draws={16} bad_alloc={17} fatal={18} enomem={19} gate={20}') -f
    [int]$basePassed,
    [int]$stageMatched,
    [int]$configEnabled,
    [int]$ordered,
    $displacement,
    $activationMatches.Count,
    $retirementMatches.Count,
    [int]$memoryBlocked,
    $sourceLoadCount,
    $targetLoadCount,
    $sourceUnloadCount,
    $targetUnloadCount,
    [int]$revisitedSourceRegistered,
    [int]$readbackCaptureLogged,
    [int]$verificationPassed,
    [int]$postCompletePresent.Success,
    $postCompleteFrameWorldDraws,
    [int]$stdBadAllocObserved,
    [int]$fatalDiagnosticObserved,
    [int]$enomemObserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
