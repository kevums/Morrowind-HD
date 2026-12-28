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
    [string] $ExpectedWorkPackage = 'WP-1182-POST-CHARGEN-VISIBLE-UI',
    [string] $ExpectedEbootSha256 = `
        '4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f',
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
    'stage\USRDIR\openmw\wp1182-post-chargen-visible-ui.enabled'
$expectedEboot = $ExpectedEbootSha256.ToLowerInvariant()
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1182 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or -not [bool]$identity.native_menu_action_trace `
        -or -not [bool]$identity.canonical_chargen_completion_required `
        -or -not [bool]$identity.post_chargen_inventory_open_close_required `
        -or -not [bool]$identity.final_native_readback_required `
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
    throw 'WP1182 stage identity drifted'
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
    'openmw_ps3_wp1181_chargen_completion_ready.txt' = `
        'chargen-completion-ready.txt'
    'openmw_ps3_wp1182_post_chargen_visible_ui_complete.txt' = `
        'post-chargen-visible-ui-complete.txt'
    'openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt' = `
        'post-chargen-readback-ready.txt'
    'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt' = `
        'post-chargen-readback.txt'
    'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm' = `
        'post-chargen-frame.ppm'
}
$handoffName = 'openmw_ps3_wp625_handoff_trace.txt'
$guestHandoff = Join-Path $guestTmp $handoffName
New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
foreach ($name in $captures.Keys) {
    Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
        -Force -ErrorAction SilentlyContinue
}
Remove-Item -LiteralPath $guestHandoff -Force -ErrorAction SilentlyContinue

$helperScript = Join-Path $PSScriptRoot 'wp1180-vgamepad-new-game-feedback.py'
$python = (Get-Command python -ErrorAction Stop).Source
$tempRoot = [IO.Path]::GetTempPath()
$helperStdout = Join-Path $tempRoot `
    ("wp1182-vgamepad-{0}.out" -f [guid]::NewGuid())
$helperStderr = Join-Path $tempRoot `
    ("wp1182-vgamepad-{0}.err" -f [guid]::NewGuid())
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
            throw 'WP1182 ViGEm helper exited before controller registration'
        }
        if (Test-Path -LiteralPath $helperStdout -PathType Leaf) {
            $helperReady = (Get-Content -LiteralPath $helperStdout -Raw) -match `
                'WP1180_VGAMEPAD_AUTOSTART_READY'
            if ($helperReady) { break }
        }
        Start-Sleep -Milliseconds 100
    }
    if (-not $helperReady) {
        throw 'WP1182 ViGEm controller did not become ready before RPCS3 launch'
    }

    $baseRunner = Join-Path $PSScriptRoot `
        'run-native-menu-action-trace-rpcs3-wp1171.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-ExpectedWorkPackage', $ExpectedWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1182',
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

foreach ($capture in $captures.GetEnumerator()) {
    $source = Join-Path $guestTmp $capture.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $capture.Value) -Force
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1182 evidence is incomplete: $required"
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
$wp1182ConfigObserved = $tty -match `
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_CONFIG schema=1 enabled=1'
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
$uiOrdered = $tty -match (
    '(?s)OPENMW_PS3_WP1181_CHARGEN_COMPLETION_COMPLETE schema=1.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_ACTION schema=1 ' +
        'stage=inventory_open_press.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_ACTION schema=1 ' +
        'stage=inventory_open_release.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_PROGRESS schema=1 ' +
        'stage=inventory_open.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_ACTION schema=1 ' +
        'stage=inventory_close_press.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_ACTION schema=1 ' +
        'stage=inventory_close_release.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_READBACK_READY schema=1.*' +
    'OPENMW_PS3_WP1182_RENDERER_READBACK schema=1 ' +
        'buffer=[0-9]+ captured=1 isolated_paths=1.*' +
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_COMPLETE schema=1')
$wp1182Complete = [regex]::Match($tty,
    'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_COMPLETE schema=1 ' +
    'stage=post_inventory_close_readback cell=(?<cell>.*?) ' +
    'x=(?<x>-?[0-9.]+) y=(?<y>-?[0-9.]+) z=(?<z>-?[0-9.]+) ' +
    'displacement=(?<displacement>[0-9.]+) ' +
    'inventory_opened=(?<opened>[01]) inventory_closed=(?<closed>[01]) ' +
    'readback_observed=1 marker_written=(?<marker>[01]) ' +
    'ordinary_controller_route=1 direct_gui_callback=0 ' +
    'direct_position_write=0 direct_teleport=0 console=0')
$readyPath = Join-Path $EvidenceDirectory 'chargen-completion-ready.txt'
$readyObserved = Test-Path -LiteralPath $readyPath -PathType Leaf
$wp1182ReadyPath = Join-Path $EvidenceDirectory `
    'post-chargen-visible-ui-complete.txt'
$wp1182ReadyObserved = Test-Path -LiteralPath $wp1182ReadyPath -PathType Leaf
$readbackPath = Join-Path $EvidenceDirectory 'post-chargen-readback.txt'
$imagePath = Join-Path $EvidenceDirectory 'post-chargen-frame.ppm'
$readback = if (Test-Path -LiteralPath $readbackPath -PathType Leaf) {
    [string](Get-Content -LiteralPath $readbackPath -Raw)
} else { '' }
$capture = [regex]::Match($readback,
    'OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=(?<width>[0-9]+) height=(?<height>[0-9]+).*?' +
    'nonblack=(?<nonblack>[0-9]+).*?' +
    'world_nonblack=(?<world>[0-9]+).*?image_written=1 passed=1')
$readbackConfigObserved = $tty -match (
    'OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG schema=1 enabled=1 ' +
    'ready=1 isolated_paths=1')
$readbackCaptureLogged = $tty -match (
    'OPENMW_PS3_WP1182_RENDERER_READBACK schema=1 buffer=[0-9]+ ' +
    'captured=1 isolated_paths=1')
$legacyDoorReadbackInactive = $tty -match (
    'OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 enabled=0 ') `
    -and $tty -notmatch 'OPENMW_PS3_WP961_DOOR_READBACK schema=1'
$frameVerifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_native_world_frame_readback.py'
$verification = $null
$verifierExitCode = -1
if (Test-Path -LiteralPath $imagePath -PathType Leaf) {
    $verificationJson = & $python $frameVerifier --image $imagePath
    $verifierExitCode = $LASTEXITCODE
    $verificationJson | Set-Content -LiteralPath (
        Join-Path $EvidenceDirectory 'post-chargen-frame-verification.json') `
        -Encoding utf8
    $verification = $verificationJson | ConvertFrom-Json
}
$displacement = if ($complete.Success) {
    [double]$complete.Groups['displacement'].Value
} else { 0.0 }
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Native UI packet rejected|Segmentation fault|Aborted'
})
$wp1181FailureLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match ('RACE_TRAVERSAL_FAIL|RACE_SELECTION_FAIL|CLASS_CHOICE_FAIL|' +
        'WP1181_CHARGEN_COMPLETION_FAIL')
})
$wp1182FailureLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'WP1182_POST_CHARGEN_VISIBLE_UI_FAIL'
})
$gatePassed = $helperExitCode -eq 0 -and $newGameClicked `
    -and $newGameStarted -and $configObserved -and $ordered `
    -and $complete.Success -and $complete.Groups['marker'].Value -eq '1' `
    -and $displacement -gt 1.0 `
    -and $readyObserved -and $wp1182ConfigObserved -and $uiOrdered `
    -and $wp1182Complete.Success `
    -and $wp1182Complete.Groups['opened'].Value -eq '1' `
    -and $wp1182Complete.Groups['closed'].Value -eq '1' `
    -and $wp1182Complete.Groups['marker'].Value -eq '1' `
    -and $wp1182ReadyObserved -and $readbackConfigObserved `
    -and $readbackCaptureLogged -and $legacyDoorReadbackInactive `
    -and $capture.Success `
    -and [int]$capture.Groups['width'].Value -eq 1280 `
    -and [int]$capture.Groups['height'].Value -eq 720 `
    -and [uint64]$capture.Groups['world'].Value -gt 0 `
    -and $verifierExitCode -eq 0 -and $null -ne $verification `
    -and [bool]$verification.valid -and [bool]$verification.passed `
    -and $fatalLines.Count -eq 0 `
    -and $wp1181FailureLines.Count -eq 0 `
    -and $wp1182FailureLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1182-POST-CHARGEN-VISIBLE-UI'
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
    wp1181_failure_lines = $wp1181FailureLines.Count
    wp1181_gate_passed = $($ordered -and $complete.Success `
        -and $readyObserved -and $displacement -gt 1.0)
    wp1182_config_observed = $wp1182ConfigObserved
    wp1182_ui_route_ordered = $uiOrdered
    wp1182_inventory_opened = $($wp1182Complete.Success `
        -and $wp1182Complete.Groups['opened'].Value -eq '1')
    wp1182_inventory_closed = $($wp1182Complete.Success `
        -and $wp1182Complete.Groups['closed'].Value -eq '1')
    wp1182_completion_marker_observed = $wp1182ReadyObserved
    wp1182_renderer_readback_config_observed = $readbackConfigObserved
    wp1182_renderer_readback_capture_logged = $readbackCaptureLogged
    wp1182_legacy_door_readback_inactive = $legacyDoorReadbackInactive
    wp1182_readback_marker_observed = $capture.Success
    wp1182_readback_width = $(if ($capture.Success) {
        [int]$capture.Groups['width'].Value } else { 0 })
    wp1182_readback_height = $(if ($capture.Success) {
        [int]$capture.Groups['height'].Value } else { 0 })
    wp1182_readback_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['nonblack'].Value } else { 0 })
    wp1182_readback_world_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['world'].Value } else { 0 })
    wp1182_frame_verifier_exit_code = $verifierExitCode
    wp1182_frame_independent_valid = $($null -ne $verification `
        -and [bool]$verification.valid)
    wp1182_frame_independent_passed = $($null -ne $verification `
        -and [bool]$verification.passed)
    wp1182_frame_sha256 = $(if ($null -ne $verification) {
        [string]$verification.sha256 } else { '' })
    wp1182_failure_lines = $wp1182FailureLines.Count
    fatal_lines = $fatalLines.Count
    wp1182_post_chargen_visible_ui_gate_passed = $gatePassed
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

Write-Output (('WP1182_VISIBLE_UI clicked={0} started={1} chargen={2} ' +
    'ui={3} complete={4} readback={5} verified={6} fatal={7} gate={8}') -f
    [int]$newGameClicked, [int]$newGameStarted, [int]$configObserved,
    [int]$uiOrdered, [int]$wp1182Complete.Success, [int]$capture.Success,
    [int]($null -ne $verification -and [bool]$verification.passed),
    ($fatalLines.Count + $wp1181FailureLines.Count +
        $wp1182FailureLines.Count), [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
