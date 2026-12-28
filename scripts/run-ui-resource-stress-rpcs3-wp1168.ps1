[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 900,
    [ValidateRange(60, 300)] [int] $PostSessionGraceSeconds = 120,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageIdentityPath = Join-Path $StageRoot 'result.json'
$stageEboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $stageIdentityPath, $stageEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1168 UI stress input is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageIdentityPath -Raw | ConvertFrom-Json
$expectedEboot = `
    '4514f5f7e4c7ecddb72c9d5fb5a3403d03ee1372f292f599cdae86fe52a8ca56'
if ($stage.work_package -ne 'WP-1168-UI-RESOURCE-STRESS' `
        -or $stage.eboot_sha256 -ne $expectedEboot `
        -or -not [bool]$stage.sdl_gamepad_actions_enabled `
        -or $stage.fixture_forced_start_cell -ne 'Unknown Shipwreck, Cabin' `
        -or [bool]$stage.physical_ps3_evidence `
        -or (Get-FileHash -LiteralPath $stageEboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1168 UI stress stage identity drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = Join-Path $PSScriptRoot 'run-pregame-gate-rpcs3-wp1159.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-ExpectedWorkPackage', 'WP-1168-UI-RESOURCE-STRESS',
        '-ParseOptionsVariant', 1163,
        '-RunnerWorkPackage', 'WP-1168',
        '-Build', 1163,
        '-EntrySchema', 10,
        '-GateSchema', 3,
        '-EngineSchema', 9,
        '-DurableSchema', 8
    )
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1168 UI stress evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$number = '[-+]?[0-9]+(?:\.[0-9]+)?'
$movement = [regex]::Match($tty,
    ('OPENMW_PS3_SDL_GAMEPAD_ACTION schema=1 stage=movement_complete ' +
     'route=sdl_controller_axis action=46 neutral_value=(?<neutral>{0}) ' +
     'x={0} y={0} z={0} displacement=(?<displacement>{0})') -f $number)
$complete = [regex]::Match($tty,
    ('OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_COMPLETE schema=1 ' +
     'route=sdl_controller_to_openmw_actions movement_action=46 ' +
     'inventory_action=3 gui_mode=inventory displacement=(?<displacement>{0})') -f
        $number)
$invariant = [Globalization.CultureInfo]::InvariantCulture
$displacement = if ($complete.Success) {
    [double]::Parse($complete.Groups['displacement'].Value, $invariant)
} else { 0.0 }
$ordered = $tty -match (
    '(?s)OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1.*' +
    'stage=movement_begin.*stage=movement_complete.*' +
    'stage=inventory_press.*stage=inventory_release.*' +
    'OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_COMPLETE schema=1')
$reservation = $tty -match (
    'OPENMW_PS3_WP1168_UI_RESOURCE_RESERVATION schema=1 ' +
    'geometry_total=512 geometry_world=448 geometry_ui=64 ' +
    'texture_total=256 texture_world=127 texture_ui=129')
$uiRejectLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'Native UI packet rejected|OPENMW_PS3_SDL_GAMEPAD_DIAGNOSTIC_FAIL'
})
$passed = [bool]$result.passed `
    -and $result.eboot_sha256 -eq $expectedEboot `
    -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.native_world_active_observed `
    -and [bool]$result.process_alive_after_grace `
    -and [int]$result.fatal_lines -eq 0 `
    -and $reservation -and $movement.Success -and $complete.Success `
    -and $displacement -ge 1.0 -and $ordered -and $uiRejectLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1168-UI-RESOURCE-STRESS'
    wp1168_base_runner_exit_code = $baseExitCode
    wp1168_ui_reservation_observed = $reservation
    wp1168_world_active_before_ui_actions = $ordered
    wp1168_movement_complete = $movement.Success
    wp1168_inventory_opened = $complete.Success
    wp1168_movement_displacement = $displacement
    wp1168_ui_rejection_lines = $uiRejectLines.Count
    wp1168_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1168_UI_RESOURCE_STRESS reservation={0} world_ui_order={1} ' +
    'movement={2:F3} inventory={3} rejects={4} fatal={5} gate={6}') -f
    [int]$reservation, [int]$ordered, $displacement, [int]$complete.Success,
    $uiRejectLines.Count, [int]$result.fatal_lines, [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
