[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(300, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 1000,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$expectedEboot = `
    '563fc8c6afae7c558ff129e27651a7191bd02768660ebffee88623dd68de592d'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1179 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1179-NATIVE-MENU-NEW-GAME-PANORAMA' `
        -or -not [bool]$identity.cell_image_changed `
        -or [bool]$identity.direct_player_position_write `
        -or [bool]$identity.direct_teleport `
        -or [bool]$identity.engine_console_used `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1179 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestTmp = Join-Path $rpcs3Root 'dev_hdd0\tmp'
$captures = [ordered]@{
    'openmw_ps3_wp1055_race_traversal_ready.txt' = 'race-traversal-ready.txt'
    'openmw_ps3_wp1059_race_selection_ready.txt' = 'race-selection-ready.txt'
    'openmw_ps3_wp1061_class_choice_ready.txt' = 'class-choice-ready.txt'
    'openmw_ps3_wp961_door_transition_ready.txt' = 'panorama-ready.txt'
    'openmw_ps3_wp961_door_transition_readback.txt' = 'panorama-readback.txt'
    'openmw_ps3_wp961_door_transition_frame.ppm' = 'panorama-frame.ppm'
}
New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
foreach ($name in $captures.Keys) {
    Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
        -Force -ErrorAction SilentlyContinue
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-StageRoot', $StageRoot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedWorkPackage', 'WP-1179-NATIVE-MENU-NEW-GAME-PANORAMA',
    '-ExpectedEbootSha256', $expectedEboot,
    '-RunnerWorkPackage', 'WP-1179',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ShowWindow) {
    $arguments += '-ShowWindow'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

foreach ($entry in $captures.GetEnumerator()) {
    $source = Join-Path $guestTmp $entry.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $entry.Value) -Force
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$readyPath = Join-Path $EvidenceDirectory 'panorama-ready.txt'
$readbackPath = Join-Path $EvidenceDirectory 'panorama-readback.txt'
$imagePath = Join-Path $EvidenceDirectory 'panorama-frame.ppm'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1179 evidence is incomplete: $required"
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$readback = if (Test-Path -LiteralPath $readbackPath -PathType Leaf) {
    Get-Content -LiteralPath $readbackPath -Raw
} else { '' }
$newGameClicked = $tty -match `
    'OPENMW_PS3_MENU_ACTION schema=1 phase=click name=newgame'
$newGameStarted = [bool]$result.new_game_start_observed `
    -or $tty -match 'Loading cell Imperial Prison Ship'
$ordered = $tty -match (
    '(?s)OPENMW_PS3_WP1055_RACE_TRAVERSAL_CONFIG schema=1 enabled=1.*' +
    'OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_committed.*' +
    'OPENMW_PS3_WP1179_NEW_GAME_PANORAMA_ACTION schema=1 ' +
        'stage=dock_departure_reached.*ordinary_controller_route=1.*' +
    'OPENMW_PS3_WP1059_RACE_SELECTION_ACTION schema=1 stage=accept_press.*' +
    'OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_ACTION schema=1 stage=settle_begin.*' +
    'OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1.*' +
    'OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_COMPLETE schema=1')
$complete = [regex]::Match($tty,
    'OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_COMPLETE schema=1 ' +
    'x=(?<x>-?[0-9.]+) y=(?<y>-?[0-9.]+) z=(?<z>-?[0-9.]+) ' +
    'yaw=(?<yaw>-?[0-9.]+) pitch=(?<pitch>-?[0-9.]+) ' +
    'ordinary_controller_route=1')
$noShortcut = $tty -match (
    'OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_CONFIG schema=1 .*' +
    'direct_position_write=0 direct_teleport=0 console=0') `
    -and $complete.Success
$capture = [regex]::Match($readback,
    'status=captured width=(?<width>[0-9]+) height=(?<height>[0-9]+) .*?' +
    'nonblack=(?<nonblack>[0-9]+).*?world_nonblack=(?<world>[0-9]+).*?' +
    'image_written=1 passed=1')
$residentMatches = [regex]::Matches($tty,
    'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .*residents=(?<count>[0-9]+)')
$maxResidents = 0
foreach ($match in $residentMatches) {
    $maxResidents = [math]::Max(
        $maxResidents, [int]$match.Groups['count'].Value)
}
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match ('std::bad_alloc|Native UI packet rejected|Segmentation fault|' +
        'Aborted|RACE_TRAVERSAL_FAIL|RACE_SELECTION_FAIL|CLASS_CHOICE_FAIL')
})
$gatePassed = $newGameClicked -and $newGameStarted -and $ordered `
    -and $noShortcut -and $capture.Success -and $maxResidents -ge 92 `
    -and $fatalLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1179-NATIVE-MENU-NEW-GAME-PANORAMA'
    wp1179_base_runner_exit_code = $baseExitCode
    wp1179_authentic_new_game_clicked = $newGameClicked
    wp1179_new_game_started = $newGameStarted
    wp1179_canonical_route_ordered = $ordered
    wp1179_no_position_write_teleport_or_console = $noShortcut
    wp1179_capture_x = $(if ($complete.Success) {
        [double]$complete.Groups['x'].Value } else { 0.0 })
    wp1179_capture_y = $(if ($complete.Success) {
        [double]$complete.Groups['y'].Value } else { 0.0 })
    wp1179_capture_yaw = $(if ($complete.Success) {
        [double]$complete.Groups['yaw'].Value } else { 0.0 })
    wp1179_max_exterior_residents = $maxResidents
    wp1179_world_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['world'].Value } else { 0 })
    wp1179_frame_sha256 = $(if (
            Test-Path -LiteralPath $imagePath -PathType Leaf) {
        (Get-FileHash -LiteralPath $imagePath `
            -Algorithm SHA256).Hash.ToLowerInvariant()
    } else { $null })
    wp1179_fatal_lines = $fatalLines.Count
    wp1179_gate_passed = $gatePassed
    physical_ps3_evidence = $false
    hardware_test_requested = $false
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1179_NEW_GAME clicked={0} started={1} route={2} ' +
    'shortcuts={3} capture={4} residents={5} world={6} fatal={7} gate={8}') -f
    [int]$newGameClicked, [int]$newGameStarted, [int]$ordered,
    [int]$noShortcut, [int]$capture.Success, $maxResidents,
    $fields.wp1179_world_nonblack_pixels, $fatalLines.Count,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
