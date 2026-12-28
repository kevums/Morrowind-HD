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
    throw "WP-889 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw
$rpcs3Text = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
$capturedText = if ($ttyText) { $ttyText } else { $rpcs3Text }

$number = '[-+]?[0-9]+(?:\.[0-9]+)?'
$movementBeginPattern = (
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=movement_begin ' +
    'route=sdl_controller_axis device=1 axis=left_y raw=-32768 ' +
    'action=46 value=(?<value>{0}) x=(?<x>{0}) y=(?<y>{0}) z=(?<z>{0})' -f $number
)
$movementCompletePattern = ((
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=movement_complete ' +
    'route=sdl_controller_axis action=46 neutral_value=(?<neutral>{0}) ' +
    'x=(?<x>{0}) y=(?<y>{0}) z=(?<z>{0}) displacement=(?<displacement>{0})'
) -f $number)
$diagnosticCompletePattern = (
    'OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_COMPLETE schema=1 ' +
    'route=sdl_controller_to_openmw_actions movement_action=46 ' +
    'inventory_action=3 gui_mode=inventory displacement=(?<displacement>{0})' -f $number
)
$movementBegin = [regex]::Match($capturedText, $movementBeginPattern)
$movementComplete = [regex]::Match($capturedText, $movementCompletePattern)
$diagnosticComplete = [regex]::Match($capturedText, $diagnosticCompletePattern)
$inventoryPress = $capturedText -like `
    '*OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=inventory_press route=sdl_controller_button device=1 button=b action=3*'
$inventoryRelease = $capturedText -like `
    '*OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=inventory_release route=sdl_controller_button device=1 button=b action=3*'
$configEnabled = $capturedText -like `
    '*OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_CONFIG schema=1 enabled=1 device=1 movement_axis=left_y ui_button=b ui_action=inventory*'
$invariant = [Globalization.CultureInfo]::InvariantCulture
$displacement = if ($diagnosticComplete.Success) {
    [double]::Parse($diagnosticComplete.Groups['displacement'].Value, $invariant)
} elseif ($movementComplete.Success) {
    [double]::Parse($movementComplete.Groups['displacement'].Value, $invariant)
} else { 0.0 }
$neutralValue = if ($movementComplete.Success) {
    [double]::Parse($movementComplete.Groups['neutral'].Value, $invariant)
} else { -1.0 }

$postActionText = if ($diagnosticComplete.Success) {
    $capturedText.Substring($diagnosticComplete.Index + $diagnosticComplete.Length)
} else { '' }
$presentPattern = (
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented ' +
    'frames=(?<frames>[0-9]+) presents=(?<presents>[0-9]+) ' +
    'frame_world_draws=(?<frame_world_draws>[0-9]+) ' +
    'world_draws=(?<world_draws>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'geometry_uploads=(?<geometry_uploads>[0-9]+) rejected=(?<rejected>[0-9]+)'
)
$postActionPresent = [regex]::Match($postActionText, $presentPattern)
$postActionFrameWorldDraws = if ($postActionPresent.Success) {
    [int]$postActionPresent.Groups['frame_world_draws'].Value
} else { 0 }
$postActionPresentedFrame = if ($postActionPresent.Success) {
    [int]$postActionPresent.Groups['frames'].Value
} else { 0 }
$orderedActions = $capturedText -match (
    '(?s)OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=complete mode=third_person.*' +
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=movement_begin.*' +
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=movement_complete.*' +
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=inventory_press.*' +
    'OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=inventory_release.*' +
    'OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_COMPLETE schema=1.*' +
    'OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented'
)
$diagnosticFailureLines = @($capturedText -split "`r?`n" | Where-Object {
    $_ -match 'OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_FAIL'
})
$luaErrorLines = @($capturedText -split "`r?`n" | Where-Object {
    $_ -match '(?i)(Lua error|Error in Lua|stack traceback)'
})
$voidResetLines = @($capturedText -split "`r?`n" | Where-Object {
    $_ -match 'Player position has been reset due to falling into the void'
})
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp875_gate_passed
$gatePassed = $basePassed -and $configEnabled `
    -and $movementBegin.Success -and $movementComplete.Success `
    -and $inventoryPress -and $inventoryRelease -and $diagnosticComplete.Success `
    -and $displacement -ge 1.0 -and [Math]::Abs($neutralValue - 0.5) -le 0.001 `
    -and $postActionPresent.Success -and $postActionFrameWorldDraws -gt 0 `
    -and $orderedActions -and $diagnosticFailureLines.Count -eq 0 `
    -and $luaErrorLines.Count -eq 0 -and $voidResetLines.Count -eq 0

$result.work_package = 'WP-889'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp875_base_gate_passed = $basePassed
    sdl_gamepad_diagnostic_enabled = $configEnabled
    movement_begin_observed = $movementBegin.Success
    movement_complete_observed = $movementComplete.Success
    movement_route = 'SDL ControllerManager axis -> BindingsManager -> A_MoveForwardBackward'
    movement_displacement = $displacement
    movement_minimum_distance = 1.0
    movement_neutral_action_value = $neutralValue
    inventory_press_observed = $inventoryPress
    inventory_release_observed = $inventoryRelease
    inventory_route = 'SDL ControllerManager B -> BindingsManager -> A_Inventory -> Lua UI'
    inventory_gui_mode_observed = $diagnosticComplete.Success
    actions_ordered_after_third_person = $orderedActions
    post_action_presentation_observed = $postActionPresent.Success
    post_action_presented_frame = $postActionPresentedFrame
    post_action_frame_world_draws = $postActionFrameWorldDraws
    diagnostic_failure_lines = $diagnosticFailureLines.Count
    gameplay_lua_error_lines = $luaErrorLines.Count
    gameplay_void_reset_lines = $voidResetLines.Count
    wp889_gate_passed = $gatePassed
    wp889_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP889_SDL_GAMEPAD base={0} begin={1} movement={2} ' +
    'displacement={3:F3} press={4} release={5} inventory={6} ' +
    'post_present={7} frame_world_draws={8} ordered={9} failures={10} gate={11}') -f
    [int]$basePassed,
    [int]$movementBegin.Success,
    [int]$movementComplete.Success,
    $displacement,
    [int]$inventoryPress,
    [int]$inventoryRelease,
    [int]$diagnosticComplete.Success,
    [int]$postActionPresent.Success,
    $postActionFrameWorldDraws,
    [int]$orderedActions,
    $diagnosticFailureLines.Count,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
