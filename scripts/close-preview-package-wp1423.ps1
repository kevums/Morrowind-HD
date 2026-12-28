[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][int] $PackageSessionId,
    [Parameter(Mandatory=$true)][int] $PackageExitCode,
    [Parameter(Mandatory=$true)][int] $AuditSessionId,
    [Parameter(Mandatory=$true)][int] $AuditExitCode
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if($PackageExitCode -ne 0 -or $AuditExitCode -ne 0){throw 'Package and audit must finish successfully'}
if(@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count){throw 'An emulator is still running'}
$active=@(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'wsl.exe' -and ($_.CommandLine -like '*package-save-preview-wp1423.sh*' -or $_.CommandLine -like '*audit-save-preview-package-wp1423.sh*')
})
if($active.Count){throw 'A package or audit command is still running'}
$audit=Get-Content -LiteralPath (Join-Path $root 'reports/input/wp1423-hardware-package.json') -Raw | ConvertFrom-Json
if(-not $audit.raw_package_verified -or -not $audit.finalized_header_verified){throw 'Package audit did not pass'}
$lock='F:\DEV\.cache\ps3-rpcs3-shared.lock'
$probe=[IO.File]::Open($lock,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
$probe.Dispose()
$report=[ordered]@{
    work_package='WP-1423-HARDWARE'; package_session_id=$PackageSessionId; package_exit_code=$PackageExitCode;
    audit_session_id=$AuditSessionId; audit_exit_code=$AuditExitCode; all_package_sessions_terminal=$true;
    owned_package_processes_stopped=$true; emulator_running=$false; shared_lease_available=$true;
    lock_retained=(Test-Path -LiteralPath $lock); closed_utc=[DateTime]::UtcNow.ToString('o')
}
$path=Join-Path $root 'reports/input/wp1423-package-closure-v1.json'
if(Test-Path -LiteralPath $path){throw 'Closure receipt already exists'}
$json=($report | ConvertTo-Json).Replace("`r`n","`n")+"`n"
[IO.File]::WriteAllText($path,$json,[Text.UTF8Encoding]::new($false))
Write-Output 'WP1423_CLOSED packaging_terminal=1 audit_terminal=1 emulator_absent=1 lease_available=1'
