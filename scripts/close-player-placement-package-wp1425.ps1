[CmdletBinding()]
param([Parameter(Mandatory=$true)][int] $PackageSessionId,
      [Parameter(Mandatory=$true)][int] $PackageExitCode)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if($PackageExitCode -ne 0){throw 'Package and audit must finish successfully'}
if(@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count){throw 'An emulator remains active'}
$active=@(Get-CimInstance Win32_Process | Where-Object {
    ($_.Name -eq 'wsl.exe' -and $_.CommandLine -like '*package-player-placement-wp1425.sh*') -or
    ($_.Name -eq 'python.exe' -and $_.CommandLine -like '*wp1425-new-game-pad*')
})
if($active.Count){throw 'A package or controller process remains active'}
$audit=Get-Content -LiteralPath (Join-Path $root 'reports/input/wp1425-hardware-package.json') -Raw | ConvertFrom-Json
$runtime=Get-Content -LiteralPath (Join-Path $root 'reports/runtime/wp1425-player-placement-mono-0001/host-closure.json') -Raw | ConvertFrom-Json
if(-not $audit.raw_package_verified -or -not $audit.finalized_header_verified){throw 'Package audit did not pass'}
if(-not $runtime.owned_processes_stopped -or $runtime.exit_code -ne 0){throw 'Runtime session not closed successfully'}
$lock='F:\DEV\.cache\ps3-rpcs3-shared.lock'
$probe=[IO.File]::Open($lock,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
$probe.Dispose()
$report=[ordered]@{
    work_package='WP-1425'; package_session_id=$PackageSessionId; package_exit_code=$PackageExitCode;
    package_and_audit_same_session=$true; all_owned_sessions_terminal=$true;
    emulator_running=$false; shared_lease_available=$true; lock_retained=(Test-Path -LiteralPath $lock);
    runtime_session_id=$runtime.session_id; runtime_exit_code=$runtime.exit_code;
    closed_utc=[DateTime]::UtcNow.ToString('o')
}
$path=Join-Path $root 'reports/input/wp1425-package-closure-v1.json'
if(Test-Path -LiteralPath $path){throw 'Closure receipt already exists'}
[IO.File]::WriteAllText($path,(($report|ConvertTo-Json).Replace("`r`n","`n")+"`n"),[Text.UTF8Encoding]::new($false))
Write-Output 'WP1425_PACKAGE_CLOSED packaging_terminal=1 audit_terminal=1 lease_available=1'
