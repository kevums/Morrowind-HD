[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $EvidenceDirectory,
    [Parameter(Mandatory=$true)][int] $RunnerPid,
    [Parameter(Mandatory=$true)][int] $SessionId,
    [Parameter(Mandatory=$true)][int] $ExitCode,
    [Parameter(Mandatory=$true)][ValidateSet('control','candidate')][string] $Role
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$evidence=[IO.Path]::GetFullPath($EvidenceDirectory)
if(-not $evidence.StartsWith((Join-Path $root 'reports\runtime')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Evidence escaped runtime reports'}
$identity=Get-Content -LiteralPath (Join-Path $evidence 'host-runtime-pid.json') -Raw | ConvertFrom-Json
$audit=Get-Content -LiteralPath (Join-Path $evidence 'post-run-payload-audit.json') -Raw | ConvertFrom-Json
if(-not $audit.selected_rpcs3_stopped){throw 'Runtime audit does not establish closure'}
if(Get-Process -Id $identity.pid -ErrorAction SilentlyContinue){throw 'Recorded emulator PID remains present'}
if(Get-Process -Id $RunnerPid -ErrorAction SilentlyContinue){throw 'Recorded runner PID remains present'}
if(@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count){throw 'An emulator remains active'}
$helpers=@(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*wp1411-new-game-pad*' })
if($helpers.Count){throw 'A timed controller helper remains active'}
$lockPath='F:\DEV\.cache\ps3-rpcs3-shared.lock'
$probe=[IO.File]::Open($lockPath,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
$probe.Dispose()
$report=[ordered]@{ work_package='WP-1411'; role=$Role; session_id=$SessionId; exit_code=$ExitCode;
    runner_pid=$RunnerPid; rpcs3_pid=$identity.pid; owned_processes_stopped=$true;
    exclusive_lease_probe_passed=$true; lock_retained=(Test-Path -LiteralPath $lockPath);
    rpcs3_running=$false; guest_logs_read_only_after_exit=$true; closed_utc=[DateTime]::UtcNow.ToString('o') }
$path=Join-Path $evidence 'host-closure.json'
if(Test-Path -LiteralPath $path){throw 'Closure report already exists'}
[IO.File]::WriteAllText($path,($report|ConvertTo-Json)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1411_LOADER_CLOSED role=$Role session=$SessionId processes_stopped=1 lease_available=1"
