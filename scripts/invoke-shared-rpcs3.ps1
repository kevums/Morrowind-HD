[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Project,
    [Parameter(Mandatory = $true)] [string] $Purpose,
    [Parameter(Mandatory = $true)] [scriptblock] $Action,
    [string] $LockPath = 'F:\DEV\.cache\ps3-rpcs3-shared.lock'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$LockPath = [IO.Path]::GetFullPath($LockPath)
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($LockPath))
$lease = $null
try {
    # Both projects open ReadWrite with FileShare.Read. A second writer is
    # denied by Windows while this handle lives. Metadata is advisory only;
    # readers must use FileShare.ReadWrite and never delete the lock file.
    try {
        $lease = [IO.File]::Open($LockPath, [IO.FileMode]::OpenOrCreate,
            [IO.FileAccess]::ReadWrite, [IO.FileShare]::Read)
    } catch [IO.IOException] {
        throw "Shared RPCS3 slot is unavailable at $LockPath. Wait for the current owner; do not remove its lock."
    }
    # This also catches an orphaned emulator after a runner exits unexpectedly.
    # Never stop an emulator belonging to another task here.
    $running = @(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue)
    if ($running.Count -ne 0) {
        throw "RPCS3 is already running (PID $($running.Id -join ', ')); the shared slot cannot start another session."
    }
    $metadata = [ordered]@{
        schema_version = 1
        project = $Project
        purpose = $Purpose
        runner_pid = $PID
        acquired_utc = [DateTime]::UtcNow.ToString('o')
        protocol = 'ReadWrite handle with FileShare.Read; file contents are not an ownership test'
    }
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($metadata | ConvertTo-Json) + "`n")
    $lease.SetLength(0)
    $lease.Write($bytes, 0, $bytes.Length)
    $lease.Flush($true)
    Write-Output "SHARED_RPCS3_ACQUIRED project=$Project runner_pid=$PID"
    & $Action
    if (@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count -ne 0) {
        throw 'The action returned with RPCS3 still running. The next owner must wait for that process to stop.'
    }
} finally {
    if ($null -ne $lease) {
        $lease.Dispose()
        Write-Output "SHARED_RPCS3_RELEASED project=$Project runner_pid=$PID"
    }
}
