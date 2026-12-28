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
    [int] $PostSessionGraceSeconds = 180,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-third-person-rpcs3-wp875.ps1'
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
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-888 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw
$rpcs3Text = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
$capturedText = if ($ttyText) { $ttyText } else { $rpcs3Text }

$number = '[-+]?[0-9]+(?:\.[0-9]+)?'
$motionBeginPattern = (
    'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=begin ' +
    'source=lua_controls x=(?<x>{0}) y=(?<y>{0}) z=(?<z>{0})' -f $number
)
$motionCompletePattern = (
    'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=complete ' +
    ('source=lua_controls x=(?<x>{0}) y=(?<y>{0}) z=(?<z>{0}) ' +
    'displacement=(?<displacement>{0}) max_distance=(?<max_distance>{0})') -f $number
)
$motionBegin = [regex]::Match($capturedText, $motionBeginPattern)
$motionComplete = [regex]::Match($capturedText, $motionCompletePattern)
$invariant = [Globalization.CultureInfo]::InvariantCulture
$displacement = if ($motionComplete.Success) {
    [double]::Parse($motionComplete.Groups['displacement'].Value, $invariant)
} else { 0.0 }
$maxDistance = if ($motionComplete.Success) {
    [double]::Parse($motionComplete.Groups['max_distance'].Value, $invariant)
} else { 0.0 }

$traceConfigEnabled = $capturedText -like `
    '*OPENMW_PS3_GAMEPLAY_PRESENT_CONFIG schema=1 enabled=1 interval=120*'
$postMotionText = if ($motionComplete.Success) {
    $capturedText.Substring($motionComplete.Index + $motionComplete.Length)
} else { '' }
$presentPattern = (
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=(?<presents>[0-9]+) ' +
    'frame_world_draws=(?<frame_world_draws>[0-9]+) ' +
    'world_draws=(?<world_draws>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'geometry_uploads=(?<geometry_uploads>[0-9]+) rejected=(?<rejected>[0-9]+)'
)
$postMotionPresent = [regex]::Match($postMotionText, $presentPattern)
$postMotionFrameWorldDraws = if ($postMotionPresent.Success) {
    [int]$postMotionPresent.Groups['frame_world_draws'].Value
} else { 0 }
$postMotionPresentedFrame = if ($postMotionPresent.Success) {
    [int]$postMotionPresent.Groups['frames'].Value
} else { 0 }
$orderedMotion = $capturedText -match (
    '(?s)OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=complete mode=third_person.*' +
    'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=begin source=lua_controls.*' +
    'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=complete source=lua_controls.*' +
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented'
)
$luaErrorLines = @($capturedText -split "`r?`n" | Where-Object {
    $_ -match '(?i)(Lua error|Error in Lua|stack traceback)'
})
$voidResetLines = @($capturedText -split "`r?`n" | Where-Object {
    $_ -match 'Player position has been reset due to falling into the void'
})
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp875_gate_passed
$gatePassed = $basePassed -and $traceConfigEnabled `
    -and $motionBegin.Success -and $motionComplete.Success `
    -and $displacement -ge 1.0 -and $maxDistance -ge 1.0 `
    -and $postMotionPresent.Success -and $postMotionFrameWorldDraws -gt 0 `
    -and $orderedMotion -and $luaErrorLines.Count -eq 0 `
    -and $voidResetLines.Count -eq 0

$result.work_package = 'WP-888'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp875_base_gate_passed = $basePassed
    gameplay_presentation_trace_enabled = $traceConfigEnabled
    gameplay_motion_begin_observed = $motionBegin.Success
    gameplay_motion_complete_observed = $motionComplete.Success
    gameplay_motion_source = 'lua_controls'
    gameplay_motion_direct_position_write = $false
    gameplay_motion_displacement = $displacement
    gameplay_motion_max_distance = $maxDistance
    gameplay_motion_minimum_distance = 1.0
    gameplay_motion_ordered_after_third_person = $orderedMotion
    post_motion_presentation_observed = $postMotionPresent.Success
    post_motion_presented_frame = $postMotionPresentedFrame
    post_motion_frame_world_draws = $postMotionFrameWorldDraws
    gameplay_lua_error_lines = $luaErrorLines.Count
    gameplay_void_reset_lines = $voidResetLines.Count
    wp888_gate_passed = $gatePassed
    wp888_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP888_GAMEPLAY base={0} begin={1} complete={2} ' +
    'displacement={3:F3} max_distance={4:F3} post_present={5} ' +
    'frame_world_draws={6} ordered={7} lua_errors={8} void_resets={9} gate={10}') -f
    [int]$basePassed,
    [int]$motionBegin.Success,
    [int]$motionComplete.Success,
    $displacement,
    $maxDistance,
    [int]$postMotionPresent.Success,
    $postMotionFrameWorldDraws,
    [int]$orderedMotion,
    $luaErrorLines.Count,
    $voidResetLines.Count,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
