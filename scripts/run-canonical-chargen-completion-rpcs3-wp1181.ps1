[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(180, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 360,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Recompiler (LLVM)',
    [ValidateRange(1, 8)] [int] $MaxLlvmCompileThreads = 2,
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
    'stage\USRDIR\openmw\wp1181-canonical-chargen-completion.enabled'
$expectedEboot = `
    '9f3a24c564f2ba1ef8cc4fa8bfa52383b61f14b02b0aac2d7ce818804de74df6'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1181 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1181-CANONICAL-CHARGEN-COMPLETION' `
        -or -not [bool]$identity.native_menu_action_trace `
        -or -not [bool]$identity.canonical_chargen_completion_required `
        -or [bool]$identity.direct_player_position_write `
        -or [bool]$identity.direct_teleport `
        -or [bool]$identity.direct_class_setter `
        -or [bool]$identity.direct_birthsign_setter `
        -or [bool]$identity.direct_gui_callback `
        -or [bool]$identity.engine_console_used `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1181 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$modernLogRoot = Join-Path $rpcs3Root 'log'
$ttyLog = if (Test-Path -LiteralPath $modernLogRoot -PathType Container) {
    Join-Path $modernLogRoot 'TTY.log'
} else {
    Join-Path $rpcs3Root 'TTY.log'
}
$guestTmp = Join-Path $rpcs3Root 'dev_hdd0\tmp'
$readyName = 'openmw_ps3_wp1181_chargen_completion_ready.txt'
$handoffName = 'openmw_ps3_wp625_handoff_trace.txt'
$guestHandoff = Join-Path $guestTmp $handoffName
New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
Remove-Item -LiteralPath (Join-Path $guestTmp $readyName) `
    -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $guestHandoff -Force -ErrorAction SilentlyContinue

$helperScript = Join-Path $PSScriptRoot 'wp1180-vgamepad-new-game-feedback.py'
$python = (Get-Command python -ErrorAction Stop).Source
$tempRoot = [IO.Path]::GetTempPath()
$helperStdout = Join-Path $tempRoot `
    ("wp1181-vgamepad-{0}.out" -f [guid]::NewGuid())
$helperStderr = Join-Path $tempRoot `
    ("wp1181-vgamepad-{0}.err" -f [guid]::NewGuid())
$helperArguments = @(
    ('"{0}"' -f $helperScript),
    '--tty', ('"{0}"' -f $ttyLog),
    '--handoff-marker', ('"{0}"' -f $guestHandoff),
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
    $helperReady = $false
    $helperReadyDeadline = [datetime]::UtcNow.AddSeconds(20)
    while ([datetime]::UtcNow -lt $helperReadyDeadline) {
        if ($helperProcess.HasExited) {
            throw 'WP1181 ViGEm helper exited before controller registration'
        }
        if (Test-Path -LiteralPath $helperStdout -PathType Leaf) {
            $helperReady = (Get-Content -LiteralPath $helperStdout -Raw) -match `
                'WP1180_VGAMEPAD_AUTOSTART_READY'
            if ($helperReady) { break }
        }
        Start-Sleep -Milliseconds 100
    }
    if (-not $helperReady) {
        throw 'WP1181 ViGEm controller did not become ready before RPCS3 launch'
    }

    $baseRunner = Join-Path $PSScriptRoot `
        'run-native-menu-action-trace-rpcs3-wp1171.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-ExpectedWorkPackage', 'WP-1181-CANONICAL-CHARGEN-COMPLETION',
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1181',
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', $MaxLlvmCompileThreads,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($ShowWindow) { $arguments += '-ShowWindow' }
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

$guestReady = Join-Path $guestTmp $readyName
if (Test-Path -LiteralPath $guestReady -PathType Leaf) {
    Copy-Item -LiteralPath $guestReady `
        -Destination (Join-Path $EvidenceDirectory 'chargen-completion-ready.txt') `
        -Force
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1181 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyContent = Get-Content -LiteralPath $ttyPath -Raw
$tty = if ($null -eq $ttyContent) { '' } else { [string]$ttyContent }
$newGameClicked = $tty -match `
    'OPENMW_PS3_MENU_ACTION schema=1 phase=click name=newgame'
$newGameStarted = [bool]$result.new_game_start_observed `
    -or $tty -match 'Loading cell Imperial Prison Ship'
$configObserved = $tty -match `
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_CONFIG schema=1 enabled=1'
$ordered = $tty -match (
    '(?s)OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_committed.*' +
    'OPENMW_PS3_WP1059_RACE_SELECTION_COMPLETE schema=1.*' +
    'OPENMW_PS3_WP1061_CLASS_CHOICE_COMPLETE schema=1.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_ACTION schema=1 ' +
        'stage=class_pick_focus_press.*' +
    'OPENMW_PS3_WP1181_CHARGEN schema=1 stage=class_method_selected method=1.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_PROGRESS schema=1 ' +
        'stage=class_committed.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_PROGRESS schema=1 ' +
        'stage=birthsign_visible.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_PROGRESS schema=1 ' +
        'stage=birthsign_committed.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_PROGRESS schema=1 ' +
        'stage=review_visible.*' +
    'OPENMW_PS3_WP1181_CHARGEN schema=1 stage=review_accepted.*' +
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_COMPLETE schema=1')
$complete = [regex]::Match($tty,
    'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_COMPLETE schema=1 ' +
    'stage=post_review_input cell=(?<cell>.*?) class=(?<class>\S+) ' +
    'birthsign=(?<birthsign>\S+) x=(?<x>-?[0-9.]+) ' +
    'y=(?<y>-?[0-9.]+) z=(?<z>-?[0-9.]+) ' +
    'displacement=(?<displacement>[0-9.]+) marker_written=(?<marker>[01]) ' +
    'ordinary_controller_route=1 direct_class_setter=0 ' +
    'direct_birthsign_setter=0 direct_gui_callback=0 ' +
    'direct_position_write=0 direct_teleport=0 console=0')
$readyPath = Join-Path $EvidenceDirectory 'chargen-completion-ready.txt'
$readyObserved = Test-Path -LiteralPath $readyPath -PathType Leaf
$displacement = if ($complete.Success) {
    [double]$complete.Groups['displacement'].Value
} else { 0.0 }
$failureLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match ('std::bad_alloc|Native UI packet rejected|Segmentation fault|' +
        'Aborted|RACE_TRAVERSAL_FAIL|RACE_SELECTION_FAIL|CLASS_CHOICE_FAIL|' +
        'WP1181_CHARGEN_COMPLETION_FAIL')
})
$gatePassed = $helperExitCode -eq 0 -and $newGameClicked `
    -and $newGameStarted -and $configObserved -and $ordered `
    -and $complete.Success -and $complete.Groups['marker'].Value -eq '1' `
    -and $displacement -gt 1.0 `
    -and $readyObserved -and $failureLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1181-CANONICAL-CHARGEN-COMPLETION'
    wp1181_base_runner_exit_code = $baseExitCode
    wp1181_vgamepad_exit_code = $helperExitCode
    wp1181_ppu_decoder_requested = $PpuDecoder
    wp1181_authentic_new_game_clicked = $newGameClicked
    wp1181_new_game_started = $newGameStarted
    wp1181_config_observed = $configObserved
    wp1181_chargen_route_ordered = $ordered
    wp1181_completion_marker_observed = $readyObserved
    wp1181_cell = $(if ($complete.Success) { $complete.Groups['cell'].Value } else { '' })
    wp1181_class = $(if ($complete.Success) { $complete.Groups['class'].Value } else { '' })
    wp1181_birthsign = $(if ($complete.Success) { $complete.Groups['birthsign'].Value } else { '' })
    wp1181_post_review_displacement = $displacement
    wp1181_post_review_input_functional = $displacement -gt 1.0
    wp1181_failure_lines = $failureLines.Count
    wp1181_gate_passed = $gatePassed
    single_player_start_to_visible_world_gate_complete = $false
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

Write-Output (('WP1181_CHARGEN clicked={0} started={1} config={2} ' +
    'ordered={3} complete={4} ready={5} fatal={6} gate={7}') -f
    [int]$newGameClicked, [int]$newGameStarted, [int]$configObserved,
    [int]$ordered, [int]$complete.Success, [int]$readyObserved,
    $failureLines.Count, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
