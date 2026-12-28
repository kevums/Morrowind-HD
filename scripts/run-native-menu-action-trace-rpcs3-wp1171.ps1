[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 1000,
    [string] $ExpectedWorkPackage = 'WP-1171-NATIVE-MENU-ACTION-TRACE',
    [string] $ExpectedEbootSha256 = `
        'aba133330484e43380125b28b3b40b11e460d6838ab39b8d7bf6f52bb074d33b',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $RunnerWorkPackage = 'WP-1171',
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 0,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')] [string] $PadProfile = '',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1171 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or -not [bool]$identity.native_menu_action_trace `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedEbootSha256) {
    throw 'WP1171 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\game'))
$guestTitle = [IO.Path]::GetFullPath((Join-Path $guestGameRoot 'OMWP00010'))
$guestTmp = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\tmp'))
if (-not $guestTitle.StartsWith(
        $guestGameRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe RPCS3 installed-title path: $guestTitle"
}
if (Test-Path -LiteralPath $guestTitle) {
    throw "RPCS3 OMWP00010 already exists: $guestTitle"
}

$traceNames = @(
    'openmw_ps3_wp1143_installed_runtime_root.txt',
    'openmw_ps3_wp470_entry.txt',
    'openmw_ps3_wp942_engine_trace.txt',
    'openmw_ps3_wp951_exception.txt',
    'openmw_ps3_wp790_native_world_active.txt',
    'openmw_ps3_wp795_native_world_present_trace.txt',
    'openmw_ps3_wp800_native_world_draw.txt',
    'openmw_ps3_wp800_native_world_frame.ppm',
    'openmw_ps3_wp800_native_world_readback.txt'
)
$junctionCreated = $false
$baseExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
    foreach ($name in $traceNames) {
        Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
            -Force -ErrorAction SilentlyContinue
    }
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
    $junctionCreated = $true
    $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
    if ($junction.LinkType -ne 'Junction' `
            -or -not $junctionTarget.Equals(
                $stage, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WP1171 title junction drifted'
    }

    $arguments = @(
        '-NoProfile', '-File',
        ('"{0}"' -f (Join-Path $PSScriptRoot `
            'run-game-shell-rpcs3-wp705.ps1')),
        '-Rpcs3Exe', ('"{0}"' -f $Rpcs3Exe),
        '-Eboot', ('"{0}"' -f $eboot),
        '-EvidenceDirectory', ('"{0}"' -f $EvidenceDirectory),
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-WorkPackage', $RunnerWorkPackage,
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-PpuDecoder', ('"{0}"' -f $PpuDecoder),
        '-MaxLlvmCompileThreads', $MaxLlvmCompileThreads,
        '-UseVideoRenderer', '-RequireRendererHandoff', '-RequireEngineLoop'
    )
    if ($PadProfile) {
        $arguments += @('-PadProfile', $PadProfile)
    }
    if ($ShowWindow) {
        $arguments += '-ShowWindow'
    }
    $hostExe = (Get-Process -Id $PID).Path
    $baseProcess = Start-Process -FilePath $hostExe `
        -ArgumentList $arguments -Wait -PassThru -NoNewWindow
    $baseExitCode = $baseProcess.ExitCode
    foreach ($name in $traceNames) {
        $guestTrace = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $guestTrace -PathType Leaf) {
            Copy-Item -LiteralPath $guestTrace `
                -Destination (Join-Path $EvidenceDirectory $name) -Force
        }
    }
}
finally {
    if ($junctionCreated -and (Test-Path -LiteralPath $guestTitle)) {
        $junction = Get-Item -LiteralPath $guestTitle -Force
        $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
        if ($junction.LinkType -ne 'Junction' `
                -or -not $junctionTarget.Equals(
                    $stage, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Refusing to remove an unexpected RPCS3 title path'
        }
        [IO.Directory]::Delete($guestTitle)
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1171 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyContent = Get-Content -LiteralPath $ttyPath -Raw
$tty = if ($null -eq $ttyContent) { '' } else { [string]$ttyContent }
$phases = [ordered]@{
    action_execute_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=execute action='
    menu_toggle_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=toggle'
    menu_click_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=click name='
    menu_focus_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=focus name='
    dialog_mode_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=dialog_mode load='
    dialog_open_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=dialog_open saving='
    dialog_accept_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=dialog_accept saving='
    save_dispatch_observed = $tty -match 'OPENMW_PS3_MENU_ACTION schema=1 phase=save_dispatch'
}
$result | Add-Member -NotePropertyName wp1171_base_runner_exit_code `
    -NotePropertyValue $baseExitCode -Force
foreach ($phase in $phases.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $phase.Key `
        -NotePropertyValue $phase.Value -Force
}
$result | Add-Member -NotePropertyName physical_ps3_evidence `
    -NotePropertyValue $false -Force
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $resultPath -Encoding utf8

Write-Output (('WP1171_MENU_TRACE execute={0} toggle={1} click={2} focus={3} mode={4} ' +
    'open={5} accept={6} save={7}') -f
    [int][bool]$phases['action_execute_observed'],
    [int][bool]$phases['menu_toggle_observed'],
    [int][bool]$phases['menu_click_observed'],
    [int][bool]$phases['menu_focus_observed'],
    [int][bool]$phases['dialog_mode_observed'],
    [int][bool]$phases['dialog_open_observed'],
    [int][bool]$phases['dialog_accept_observed'],
    [int][bool]$phases['save_dispatch_observed'])
exit $baseExitCode
