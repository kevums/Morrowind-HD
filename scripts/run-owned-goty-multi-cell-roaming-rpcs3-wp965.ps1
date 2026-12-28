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
    'afb013253a3c5f059f4d62f82aeb4b7b47c654701d6a34dfde6a574b02231062'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-door-activation-rpcs3-wp961.ps1'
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
$captures = [ordered]@{
    outbound_ready = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_outbound_ready.txt'),
        (Join-Path $EvidenceDirectory 'guest-roaming-outbound-ready.txt'))
    outbound_readback = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_outbound_readback.txt'),
        (Join-Path $EvidenceDirectory 'guest-roaming-outbound-readback.txt'))
    outbound_image = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_outbound_frame.ppm'),
        (Join-Path $EvidenceDirectory 'guest-roaming-outbound-frame.ppm'))
    return_ready = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_return_ready.txt'),
        (Join-Path $EvidenceDirectory 'guest-roaming-return-ready.txt'))
    return_readback = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_return_readback.txt'),
        (Join-Path $EvidenceDirectory 'guest-roaming-return-readback.txt'))
    return_image = @(
        (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp965_roaming_return_frame.ppm'),
        (Join-Path $EvidenceDirectory 'guest-roaming-return-frame.ppm'))
}
$outboundVerificationPath = Join-Path $EvidenceDirectory `
    'roaming-outbound-frame-verification.json'
$returnVerificationPath = Join-Path $EvidenceDirectory `
    'roaming-return-frame-verification.json'

if (-not $ReuseEvidence) {
    foreach ($capture in $captures.Values) {
        Remove-Item -LiteralPath $capture[0] -Force -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $capture[1] -Force -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $outboundVerificationPath -Force `
        -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $returnVerificationPath -Force `
        -ErrorAction SilentlyContinue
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
    '-ExpectedStageWorkPackage', 'WP-965',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) { $arguments += '-ForceInitial1080p' }
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-965 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-965 stage metadata is missing: $stageResultPath"
}

foreach ($capture in $captures.Values) {
    if (Test-Path -LiteralPath $capture[0] -PathType Leaf) {
        Copy-Item -LiteralPath $capture[0] -Destination $capture[1] -Force
    }
}

function Invoke-FrameVerification {
    param([string] $ImagePath, [string] $OutputPath)
    $exitCode = 1
    if (Test-Path -LiteralPath $ImagePath -PathType Leaf) {
        $json = & $PythonExe $verifier --image $ImagePath
        $exitCode = $LASTEXITCODE
        $json | Set-Content -LiteralPath $OutputPath -Encoding utf8
    }
    $value = if (Test-Path -LiteralPath $OutputPath -PathType Leaf) {
        Get-Content -LiteralPath $OutputPath -Raw | ConvertFrom-Json
    } else { $null }
    return [pscustomobject]@{ exit_code = $exitCode; value = $value }
}

$outboundCheck = Invoke-FrameVerification `
    -ImagePath $captures.outbound_image[1] -OutputPath $outboundVerificationPath
$returnCheck = Invoke-FrameVerification `
    -ImagePath $captures.return_image[1] -OutputPath $returnVerificationPath
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq 'WP-965' -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.initial_cell -eq 'Unknown Shipwreck, Cabin' -and
    $stage.input_device -eq 'DualShock3' -and
    [bool]$stage.dynamic_exterior_reference_residency -and
    $stage.exterior_reference_minimum_initial_references -eq 8 -and
    $stage.multi_cell_roaming_outbound_source_grid_x -eq 16 -and
    $stage.multi_cell_roaming_outbound_source_grid_y -eq 4 -and
    $stage.multi_cell_roaming_outbound_destination_grid_x -eq 15 -and
    $stage.multi_cell_roaming_outbound_destination_grid_y -eq 4 -and
    $stage.multi_cell_roaming_return_destination_grid_x -eq 16 -and
    $stage.multi_cell_roaming_return_destination_grid_y -eq 4 -and
    $stage.multi_cell_roaming_target_distance -eq 3500 -and
    $stage.multi_cell_roaming_boundary_clearance -eq 512 -and
    $stage.multi_cell_roaming_return_minimum_distance -eq 2000 -and
    $stage.multi_cell_roaming_minimum_frame_world_draws -eq 4 -and
    $stage.multi_cell_roaming_post_session_observation_seconds -eq 300 -and
    [bool]$stage.ps3_transparent_depth_legacy_blit_bypassed -and
    $stage.multi_cell_roaming_outbound_controller_axes.left_y -eq 0 -and
    $stage.multi_cell_roaming_outbound_controller_axes.left_x -eq -32768 -and
    $stage.multi_cell_roaming_return_controller_axes.left_y -eq 0 -and
    $stage.multi_cell_roaming_return_controller_axes.left_x -eq 32767 -and
    [bool]$stage.multi_cell_roaming_requires_wp961_door_readback -and
    -not [bool]$stage.multi_cell_roaming_requires_wp964_readback -and
    [bool]$stage.multi_cell_roaming_requires_two_varied_readbacks -and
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
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_CONFIG schema=1 enabled=1 ' +
    'device=1 outbound_source_x=16 outbound_source_y=4 ' +
    'outbound_destination_x=15 outbound_destination_y=4 ' +
    'return_destination_x=16 return_destination_y=4 ' +
    'route=sdl_controller_axis_x_reverse outbound_left_x=-32768 ' +
    'return_left_x=32767 left_y=0 target_distance=3500\.0 ' +
    'prerequisite=wp961_door_readback ' +
    'direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$readbackConfigEnabled = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK_CONFIG schema=1 ' +
    'enabled=1 minimum_frame_world_draws=4\r?$'
))
$outboundBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=outbound_begin route=sdl_controller_axis_x_reverse ' +
    'left_y=0 left_x=-32768 source_x=16 source_y=4 ' +
    'destination_x=15 destination_y=4 x=[-+0-9.]+ y=[-+0-9.]+ ' +
    'z=[-+0-9.]+ direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$outboundProgress = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=outbound_progress cell_x=(?:15|16) cell_y=4 .*\r?$'
))
$outboundBoundary = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_BOUNDARY schema=1 ' +
    'stage=outbound source_x=16 source_y=4 destination_x=15 destination_y=4 ' +
    '.* displacement=(?<displacement>[-+0-9.]+) elapsed=[-+0-9.]+\r?$'
))
$outboundSettle = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=outbound_settle cell_x=15 cell_y=4 .* ' +
    'displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$outboundComplete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_OUTBOUND_COMPLETE schema=1 ' +
    'cell_x=15 cell_y=4 .* displacement=(?<displacement>[-+0-9.]+) ' +
    'ready_written=1\r?$'
))
$returnBegin = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=return_begin route=sdl_controller_axis_x_reverse left_y=0 ' +
    'left_x=32767 source_x=15 source_y=4 destination_x=16 destination_y=4 ' +
    '.*\r?$'
))
$returnProgress = [regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=return_progress cell_x=(?:15|16) cell_y=4 .*\r?$'
))
$returnBoundary = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_BOUNDARY schema=1 ' +
    'stage=return source_x=15 source_y=4 destination_x=16 destination_y=4 ' +
    '.* displacement=(?<displacement>[-+0-9.]+) elapsed=[-+0-9.]+\r?$'
))
$returnSettle = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=return_settle cell_x=16 cell_y=4 .* ' +
    'clearance=(?<clearance>[-+0-9.]+) ' +
    'displacement=(?<displacement>[-+0-9.]+)\r?$'
))
$complete = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_COMPLETE schema=1 ' +
    'outbound_source_x=16 outbound_source_y=4 outbound_destination_x=15 ' +
    'outbound_destination_y=4 return_destination_x=16 return_destination_y=4 ' +
    'outbound_displacement=(?<outbound>[-+0-9.]+) ' +
    'return_displacement=(?<return>[-+0-9.]+) elapsed=(?<elapsed>[-+0-9.]+) ' +
    'ready_written=1 direct_position_write=0 direct_teleport=0 console=0\r?$'
))
$failObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_FAIL schema=1 .*$'
))
$ordered = $outboundBegin.Success -and $outboundProgress.Count -gt 0 -and
    $outboundBoundary.Success -and $outboundSettle.Success -and
    $outboundComplete.Success -and $returnBegin.Success -and
    $returnProgress.Count -gt 0 -and $returnBoundary.Success -and
    $returnSettle.Success -and $complete.Success -and
    $outboundBegin.Index -lt $outboundBoundary.Index -and
    $outboundBoundary.Index -lt $outboundSettle.Index -and
    $outboundSettle.Index -lt $outboundComplete.Index -and
    $outboundComplete.Index -lt $returnBegin.Index -and
    $returnBegin.Index -lt $returnBoundary.Index -and
    $returnBoundary.Index -lt $returnSettle.Index -and
    $returnSettle.Index -lt $complete.Index
$outboundDisplacement = if ($complete.Success) {
    [double]$complete.Groups['outbound'].Value
} else { 0.0 }
$returnDisplacement = if ($complete.Success) {
    [double]$complete.Groups['return'].Value
} else { 0.0 }
$returnClearance = if ($returnSettle.Success) {
    [double]$returnSettle.Groups['clearance'].Value
} else { 0.0 }

$routeText = if ($outboundBegin.Success -and $complete.Success) {
    $ttyText.Substring($outboundBegin.Index,
        $complete.Index + $complete.Length - $outboundBegin.Index)
} else { '' }
$outboundRouteText = if ($outboundBegin.Success -and $returnBegin.Success) {
    $ttyText.Substring($outboundBegin.Index,
        $returnBegin.Index - $outboundBegin.Index)
} else { '' }
$returnRouteText = if ($returnBegin.Success -and $complete.Success) {
    $ttyText.Substring($returnBegin.Index,
        $complete.Index + $complete.Length - $returnBegin.Index)
} else { '' }
$activationPattern = (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate .*$'
)
$retirementPattern = (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=retire .*$'
)
$updatePattern = (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .* ' +
    'activated=(?<activated>[0-9]+) retired=(?<retired>[0-9]+) ' +
    'residents=[0-9]+ dormant=[0-9]+ memory_blocked=(?<blocked>[01]) .*$'
)
$outboundActivations = [regex]::Matches($outboundRouteText, $activationPattern).Count
$outboundRetirements = [regex]::Matches($outboundRouteText, $retirementPattern).Count
$returnActivations = [regex]::Matches($returnRouteText, $activationPattern).Count
$returnRetirements = [regex]::Matches($returnRouteText, $retirementPattern).Count
$updates = [regex]::Matches($routeText, $updatePattern)
$memoryBlocked = $false
foreach ($update in $updates) {
    if ($update.Groups['blocked'].Value -eq '1') { $memoryBlocked = $true }
}
$repeatedResidency = $outboundActivations -gt 0 -and
    $outboundRetirements -gt 0 -and $returnActivations -gt 0 -and
    $returnRetirements -gt 0 -and -not $memoryBlocked

$scopeText = if ($complete.Success) {
    $ttyText.Substring(0, $complete.Index + $complete.Length)
} else { $ttyText }
function Get-CellEventCount {
    param([string] $Verb, [string] $Description)
    return [regex]::Matches($scopeText, (
        '(?m)^\[[^\r\n]* I\] ' + $Verb + ' cell ' +
        [regex]::Escape($Description) + '\r?$'
    )).Count
}
$cell164 = "Azura's Coast Region (16, 4)"
$cell165 = "Azura's Coast Region (16, 5)"
$cell154 = "Azura's Coast Region (15, 4)"
$cell164Loads = Get-CellEventCount -Verb 'Loading' -Description $cell164
$cell164Unloads = Get-CellEventCount -Verb 'Unloading' -Description $cell164
$cell165Loads = Get-CellEventCount -Verb 'Loading' -Description $cell165
$cell165Unloads = Get-CellEventCount -Verb 'Unloading' -Description $cell165
$cell154Loads = Get-CellEventCount -Verb 'Loading' -Description $cell154
$cell154Unloads = Get-CellEventCount -Verb 'Unloading' -Description $cell154
$registerMatches = [regex]::Matches($scopeText, (
    '(?m)^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 ' +
    'cell_x=(?<x>-?[0-9]+) cell_y=(?<y>-?[0-9]+) ' +
    'activation_radius=2048\.0 retirement_radius=2560\.0 ' +
    'residents=(?<residents>[0-9]+) dormant=(?<dormant>[0-9]+) dynamic=1 .*$'
))
$registrations164 = @($registerMatches | Where-Object {
    $_.Groups['x'].Value -eq '16' -and $_.Groups['y'].Value -eq '4' })
$registrations165 = @($registerMatches | Where-Object {
    $_.Groups['x'].Value -eq '16' -and $_.Groups['y'].Value -eq '5' })
$registrations154 = @($registerMatches | Where-Object {
    $_.Groups['x'].Value -eq '15' -and $_.Groups['y'].Value -eq '4' })
$cellLifecycleMatched = $cell164Loads -eq 2 -and $cell164Unloads -eq 1 -and
    $cell165Loads -eq 0 -and $cell165Unloads -eq 0 -and
    $cell154Loads -eq 1 -and $cell154Unloads -eq 1 -and
    $registrations164.Count -eq 2 -and $registrations165.Count -eq 0 -and
    $registrations154.Count -eq 1 -and
    [uint64]$registrations164[1].Groups['residents'].Value -gt 0 -and
    [uint64]$registrations164[1].Groups['dormant'].Value -gt 0

$outboundCapture = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 ' +
    'stage=outbound buffer=[01] captured=1 ' +
    'frame_world_draws=(?<draws>[1-9][0-9]*)\r?$'
))
$returnCapture = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 ' +
    'stage=return buffer=[01] captured=1 ' +
    'frame_world_draws=(?<draws>[1-9][0-9]*)\r?$'
))
function Test-Verification {
    param($Check)
    return $null -ne $Check.value -and $Check.exit_code -eq 0 -and
        [bool]$Check.value.passed -and $Check.value.width -eq 1280 -and
        $Check.value.height -eq 720 -and
        $Check.value.world_region_nonblack_pixels -gt 1000 -and
        $Check.value.world_region_min_luma -lt 200 -and
        [uint64]$Check.value.world_region_bright_pixels * 100 -lt
            [uint64]$Check.value.world_region_pixels * 99
}
$outboundVerified = Test-Verification $outboundCheck
$returnVerified = Test-Verification $returnCheck
$capturesVaried = $outboundVerified -and $returnVerified -and
    $outboundCheck.value.sha256 -ne $returnCheck.value.sha256

$postCompleteText = if ($complete.Success) {
    $ttyText.Substring($complete.Index + $complete.Length)
} else { '' }
$presentPattern = (
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=[0-9]+ ' +
    'frame_world_draws=(?<draws>[0-9]+) .*'
)
$postCompletePresent = [regex]::Match($postCompleteText, $presentPattern)
foreach ($candidate in [regex]::Matches($postCompleteText, $presentPattern)) {
    if ([uint64]$candidate.Groups['draws'].Value -gt 0) {
        $postCompletePresent = $candidate
        break
    }
}
$postCompleteDraws = if ($postCompletePresent.Success) {
    [uint64]$postCompletePresent.Groups['draws'].Value
} else { 0 }
$mapperIds = @([regex]::Matches($rpcs3Text,
    'sys_mmapper_free_shared_memory\(mem_id=0x(?<id>[0-9a-fA-F]+)\)') |
    ForEach-Object { $_.Groups['id'].Value.ToLowerInvariant() } |
    Sort-Object -Unique)
$mapperObjectsFreed = $mapperIds.Count
$mapperObjectLimitAvoided = $mapperObjectsFreed -gt 0 -and
    $mapperObjectsFreed -lt 2048
$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$fatalObserved = [bool]($ttyText -match
    '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)')
$enomemObserved = [bool]($ttyText -match '(?i)ENOMEM')
$transparentDepthBypass = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_TRANSPARENT_DEPTH_BYPASS schema=1 ' +
    'native_rsx=1 traversal=1\r?$'
))

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp961_gate_passed
$gatePassed = $basePassed -and $stageMatched -and $configEnabled -and
    $readbackConfigEnabled -and $ordered -and -not $failObserved -and
    $outboundDisplacement -ge 3500.0 -and $returnDisplacement -ge 2000.0 -and
    $returnClearance -ge 512.0 -and $repeatedResidency -and
    $cellLifecycleMatched -and $outboundCapture.Success -and
    [uint64]$outboundCapture.Groups['draws'].Value -ge 4 -and
    $returnCapture.Success -and
    [uint64]$returnCapture.Groups['draws'].Value -ge 4 -and
    $capturesVaried -and $postCompletePresent.Success -and
    $postCompleteDraws -gt 0 -and $mapperObjectLimitAvoided -and
    -not $stdBadAllocObserved -and -not $fatalObserved -and
    -not $enomemObserved -and $result.cell_enomem_lines -eq 0

$result.work_package = 'WP-965'
$fields = [ordered]@{
    wp961_runner_exit_code = $baseExitCode
    wp961_door_gate_passed_for_roaming = $basePassed
    wp963_accepted_prerequisite = `
        'reports/runtime/wp963-owned-dynamic-residency-rpcs3-0001'
    wp964_accepted_prerequisite = `
        'reports/runtime/wp964-owned-return-traversal-rpcs3-0004'
    wp965_stage_metadata_matched = $stageMatched
    wp965_config_enabled = $configEnabled
    wp965_readback_config_enabled = $readbackConfigEnabled
    wp965_controller_sequence_ordered = $ordered
    wp965_outbound_progress_samples = $outboundProgress.Count
    wp965_return_progress_samples = $returnProgress.Count
    wp965_outbound_displacement = $outboundDisplacement
    wp965_return_displacement = $returnDisplacement
    wp965_return_boundary_clearance = $returnClearance
    wp965_outbound_activation_events = $outboundActivations
    wp965_outbound_retirement_events = $outboundRetirements
    wp965_return_activation_events = $returnActivations
    wp965_return_retirement_events = $returnRetirements
    wp965_residency_update_summaries = $updates.Count
    wp965_memory_blocked = $memoryBlocked
    wp965_repeated_residency_lifecycle_matched = $repeatedResidency
    wp965_cell_16_4_load_count = $cell164Loads
    wp965_cell_16_4_unload_count = $cell164Unloads
    wp965_cell_16_5_load_count = $cell165Loads
    wp965_cell_16_5_unload_count = $cell165Unloads
    wp965_cell_15_4_load_count = $cell154Loads
    wp965_cell_15_4_unload_count = $cell154Unloads
    wp965_cell_16_4_registration_count = $registrations164.Count
    wp965_cell_16_5_registration_count = $registrations165.Count
    wp965_cell_15_4_registration_count = $registrations154.Count
    wp965_cell_lifecycle_matched = $cellLifecycleMatched
    wp965_outbound_readback_frame_world_draws = $(if ($outboundCapture.Success) {
        [uint64]$outboundCapture.Groups['draws'].Value } else { 0 })
    wp965_return_readback_frame_world_draws = $(if ($returnCapture.Success) {
        [uint64]$returnCapture.Groups['draws'].Value } else { 0 })
    wp965_outbound_readback_verified = $outboundVerified
    wp965_return_readback_verified = $returnVerified
    wp965_readbacks_varied = $capturesVaried
    wp965_outbound_readback_sha256 = $(if ($null -ne $outboundCheck.value) {
        [string]$outboundCheck.value.sha256 } else { '' })
    wp965_return_readback_sha256 = $(if ($null -ne $returnCheck.value) {
        [string]$returnCheck.value.sha256 } else { '' })
    wp965_post_complete_presented_frame = $(if ($postCompletePresent.Success) {
        [uint64]$postCompletePresent.Groups['frames'].Value } else { 0 })
    wp965_post_complete_frame_world_draws = $postCompleteDraws
    wp965_mapper_objects_freed = $mapperObjectsFreed
    wp965_mapper_object_limit_avoided = $mapperObjectLimitAvoided
    wp965_transparent_depth_legacy_blit_bypass_observed = $transparentDepthBypass
    wp965_std_bad_alloc_observed = $stdBadAllocObserved
    wp965_fatal_diagnostic_observed = $fatalObserved
    wp965_enomem_observed = $enomemObserved
    wp965_fail_marker_observed = $failObserved
    wp965_direct_player_position_write = $false
    wp965_direct_teleport = $false
    wp965_engine_console_used = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp965_gate_passed = $gatePassed
    wp965_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP965_MULTI_CELL_ROAMING base={0} stage={1} config={2} ' +
    'ordered={3} distance={4:F3}/{5:F3} clearance={6:F3} ' +
    'activate={7}/{8} retire={9}/{10} blocked={11} cells={12} ' +
    'readbacks={13}/{14} varied={15} post_present={16} frame_draws={17} ' +
    'bad_alloc={18} fatal={19} enomem={20} gate={21}') -f
    [int]$basePassed, [int]$stageMatched, [int]$configEnabled,
    [int]$ordered, $outboundDisplacement, $returnDisplacement,
    $returnClearance, $outboundActivations, $returnActivations,
    $outboundRetirements, $returnRetirements, [int]$memoryBlocked,
    [int]$cellLifecycleMatched, [int]$outboundVerified,
    [int]$returnVerified, [int]$capturesVaried,
    [int]$postCompletePresent.Success, $postCompleteDraws,
    [int]$stdBadAllocObserved, [int]$fatalObserved,
    [int]$enomemObserved, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
