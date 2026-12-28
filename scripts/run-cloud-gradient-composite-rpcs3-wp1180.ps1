[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('control', 'candidate')] [string] $Variant,
    [ValidateRange(300, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 1200,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Recompiler (LLVM)',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp1180-cloud-gradient-composite.enabled'
$expectedEboot = `
    '05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33'
$variantUpper = $Variant.ToUpperInvariant()
$expectedWorkPackage = "WP-1180-CLOUD-GRADIENT-COMPOSITE-$variantUpper"
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1180 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
$sentinelPresent = Test-Path -LiteralPath $sentinel -PathType Leaf
if ($identity.work_package -ne $expectedWorkPackage `
        -or $identity.variant -ne $Variant `
        -or -not [bool]$identity.cell_image_changed `
        -or [bool]$identity.direct_player_position_write `
        -or [bool]$identity.direct_teleport `
        -or [bool]$identity.engine_console_used `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or $sentinelPresent -ne ($Variant -eq 'candidate') `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1180 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$modernLogRoot = Join-Path $rpcs3Root 'log'
$ttyLog = if (Test-Path -LiteralPath $modernLogRoot -PathType Container) {
    Join-Path $modernLogRoot 'TTY.log'
} else {
    Join-Path $rpcs3Root 'TTY.log'
}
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

$helperScript = Join-Path $PSScriptRoot 'wp1180-vgamepad-new-game-feedback.py'
$python = (Get-Command python -ErrorAction Stop).Source
$tempRoot = [IO.Path]::GetTempPath()
$helperStdout = Join-Path $tempRoot `
    ("wp1180-vgamepad-{0}-{1}.out" -f $Variant, [guid]::NewGuid())
$helperStderr = Join-Path $tempRoot `
    ("wp1180-vgamepad-{0}-{1}.err" -f $Variant, [guid]::NewGuid())
$helperArguments = @(
    ('"{0}"' -f $helperScript),
    '--tty', ('"{0}"' -f $ttyLog),
    '--timeout-seconds', [string]$TimeoutSeconds
)
$helperProcess = $null
$helperExitCode = -1
$baseExitCode = 1
try {
    $helperProcess = Start-Process -FilePath $python `
        -ArgumentList $helperArguments -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput $helperStdout `
        -RedirectStandardError $helperStderr

    # RPCS3 enumerates XInput devices during startup. Wait until the helper has
    # created and settled its ViGEm pad before launching the emulator; otherwise
    # the later title-menu pulse can be correct yet invisible to the guest.
    $helperReady = $false
    $helperReadyDeadline = [datetime]::UtcNow.AddSeconds(20)
    while ([datetime]::UtcNow -lt $helperReadyDeadline) {
        if ($helperProcess.HasExited) {
            throw "WP1180 ViGEm helper exited before controller registration"
        }
        if (Test-Path -LiteralPath $helperStdout -PathType Leaf) {
            $helperReady = (Get-Content -LiteralPath $helperStdout -Raw) -match `
                'WP1180_VGAMEPAD_AUTOSTART_READY'
            if ($helperReady) {
                break
            }
        }
        Start-Sleep -Milliseconds 100
    }
    if (-not $helperReady) {
        throw 'WP1180 ViGEm controller did not become ready before RPCS3 launch'
    }

    $baseRunner = Join-Path $PSScriptRoot `
        'run-native-menu-action-trace-rpcs3-wp1171.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-ExpectedWorkPackage', $expectedWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1180',
        '-PpuDecoder', $PpuDecoder,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($ShowWindow) {
        $arguments += '-ShowWindow'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}
finally {
    if ($helperProcess) {
        if (-not $helperProcess.HasExited) {
            [void]$helperProcess.WaitForExit(5000)
        }
        if ($helperProcess.HasExited) {
            $helperExitCode = $helperProcess.ExitCode
        } else {
            Stop-Process -Id $helperProcess.Id -Force
        }
    }
}

foreach ($entry in $captures.GetEnumerator()) {
    $source = Join-Path $guestTmp $entry.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $entry.Value) -Force
    }
}
foreach ($helperLog in @(
        @{ Source = $helperStdout; Name = 'vgamepad-autostart.out' },
        @{ Source = $helperStderr; Name = 'vgamepad-autostart.err' })) {
    if (Test-Path -LiteralPath $helperLog.Source -PathType Leaf) {
        Copy-Item -LiteralPath $helperLog.Source `
            -Destination (Join-Path $EvidenceDirectory $helperLog.Name) -Force
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$readbackPath = Join-Path $EvidenceDirectory 'panorama-readback.txt'
$imagePath = Join-Path $EvidenceDirectory 'panorama-frame.ppm'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1180 evidence is incomplete: $required"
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
$candidateMarker = $tty -match `
    'OPENMW_PS3_WP1180_CLOUD_GRADIENT_COMPOSITE schema=1 enabled=1'
$markerCorrect = $candidateMarker -eq ($Variant -eq 'candidate')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match ('std::bad_alloc|Native UI packet rejected|Segmentation fault|' +
        'Aborted|RACE_TRAVERSAL_FAIL|RACE_SELECTION_FAIL|CLASS_CHOICE_FAIL')
})
$gatePassed = $helperExitCode -eq 0 -and $newGameClicked -and $newGameStarted `
    -and $ordered -and $noShortcut -and $capture.Success `
    -and $maxResidents -ge 92 -and $markerCorrect -and $fatalLines.Count -eq 0

$fields = [ordered]@{
    work_package = $expectedWorkPackage
    variant = $Variant
    wp1180_base_runner_exit_code = $baseExitCode
    wp1180_vgamepad_exit_code = $helperExitCode
    wp1180_ppu_decoder_requested = $PpuDecoder
    wp1180_authentic_new_game_clicked = $newGameClicked
    wp1180_new_game_started = $newGameStarted
    wp1180_canonical_route_ordered = $ordered
    wp1180_no_position_write_teleport_or_console = $noShortcut
    wp1180_candidate_marker_observed = $candidateMarker
    wp1180_variant_marker_correct = $markerCorrect
    wp1180_capture_x = $(if ($complete.Success) {
        [double]$complete.Groups['x'].Value } else { 0.0 })
    wp1180_capture_y = $(if ($complete.Success) {
        [double]$complete.Groups['y'].Value } else { 0.0 })
    wp1180_capture_yaw = $(if ($complete.Success) {
        [double]$complete.Groups['yaw'].Value } else { 0.0 })
    wp1180_max_exterior_residents = $maxResidents
    wp1180_world_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['world'].Value } else { 0 })
    wp1180_frame_sha256 = $(if (
            Test-Path -LiteralPath $imagePath -PathType Leaf) {
        (Get-FileHash -LiteralPath $imagePath `
            -Algorithm SHA256).Hash.ToLowerInvariant()
    } else { $null })
    wp1180_fatal_lines = $fatalLines.Count
    wp1180_gate_passed = $gatePassed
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

Write-Output (('WP1180_CLOUD variant={0} clicked={1} started={2} route={3} ' +
    'capture={4} residents={5} marker={6} fatal={7} gate={8}') -f
    $Variant, [int]$newGameClicked, [int]$newGameStarted, [int]$ordered,
    [int]$capture.Success, $maxResidents, [int]$markerCorrect,
    $fatalLines.Count, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
