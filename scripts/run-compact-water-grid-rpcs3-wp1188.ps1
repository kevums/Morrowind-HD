[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Recompiler (LLVM)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$expectedEboot = `
    'a4013814d04481ad172dff6b50fa1fa78cdbfc205d3959d7f1c10fb60d4d81fa'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1188 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1188-COMPACT-WATER-GRID' `
        -or -not [bool]$identity.loaded_save_exterior_settling_required `
        -or -not [bool]$identity.wp1120_natural_control_required `
        -or -not [bool]$identity.compact_water_grid_required `
        -or [bool]$identity.parked_wp1183_included `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1188 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$modernLogRoot = Join-Path $rpcs3Root 'log'
$ttyLog = if (Test-Path -LiteralPath $modernLogRoot -PathType Container) {
    Join-Path $modernLogRoot 'TTY.log'
} else {
    Join-Path $rpcs3Root 'TTY.log'
}
$handoff = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp625_handoff_trace.txt'
$helperScript = Join-Path $PSScriptRoot 'wp1188-vgamepad-load-feedback.py'
$moduleRoot = Join-Path $PSScriptRoot '..\.cache\wp1170-vgamepad'
$python = (Get-Command python -ErrorAction Stop).Source
$helperStdout = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1187-vgamepad-{0}.out" -f [guid]::NewGuid())
$helperStderr = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1187-vgamepad-{0}.err" -f [guid]::NewGuid())
$helperArguments = @(
    ('"{0}"' -f $helperScript),
    '--tty', ('"{0}"' -f $ttyLog),
    '--handoff-marker', ('"{0}"' -f $handoff),
    '--module-root', ('"{0}"' -f $moduleRoot),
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
    $readyDeadline = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 100
        $helperReady = (Test-Path -LiteralPath $helperStdout -PathType Leaf) `
            -and ((Get-Content -LiteralPath $helperStdout -Raw) -match `
                'WP1188_LOAD_HELPER_READY')
    } while (-not $helperReady -and -not $helperProcess.HasExited `
        -and [DateTime]::UtcNow -lt $readyDeadline)
    if (-not $helperReady) {
        throw 'WP1187 ViGEm controller did not become ready before RPCS3 launch'
    }

    $baseRunner = Join-Path $PSScriptRoot `
        'run-native-menu-action-trace-rpcs3-wp1171.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
        ('"{0}"' -f $baseRunner),
        '-Rpcs3Exe', ('"{0}"' -f $Rpcs3Exe),
        '-StageRoot', ('"{0}"' -f $StageRoot),
        '-EvidenceDirectory', ('"{0}"' -f $EvidenceDirectory),
        '-ExpectedWorkPackage', 'WP-1188-COMPACT-WATER-GRID',
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1188',
        '-PpuDecoder', ('"{0}"' -f $PpuDecoder),
        '-MaxLlvmCompileThreads', $MaxLlvmCompileThreads,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-PadProfile', $PadProfile
    )
    if ($ShowWindow) { $arguments += '-ShowWindow' }
    $hostExe = (Get-Process -Id $PID).Path
    $baseProcess = Start-Process -FilePath $hostExe `
        -ArgumentList $arguments -Wait -PassThru -NoNewWindow
    $baseExitCode = $baseProcess.ExitCode
}
finally {
    if ($helperProcess -and -not $helperProcess.HasExited) {
        [void]$helperProcess.WaitForExit(5000)
    }
    if ($helperProcess -and $helperProcess.HasExited) {
        $helperExitCode = $helperProcess.ExitCode
    } elseif ($helperProcess) {
        Stop-Process -Id $helperProcess.Id -Force
    }
    if (Test-Path -LiteralPath $EvidenceDirectory -PathType Container) {
        foreach ($helperLog in @(
                @{ Source = $helperStdout; Name = 'vgamepad-load.out' },
                @{ Source = $helperStderr; Name = 'vgamepad-load.err' })) {
            if (Test-Path -LiteralPath $helperLog.Source -PathType Leaf) {
                Copy-Item -LiteralPath $helperLog.Source -Destination `
                    (Join-Path $EvidenceDirectory $helperLog.Name) -Force
            }
        }
    }
}

Write-Output ("WP1188_RUN base_exit={0} helper_exit={1} pad_profile={2}" -f `
    $baseExitCode, $helperExitCode, $PadProfile)
exit $baseExitCode
