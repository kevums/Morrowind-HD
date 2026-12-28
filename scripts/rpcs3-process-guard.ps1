function Test-Rpcs3ExecutableConflict {
    param([string] $Rpcs3Exe, [AllowNull()] [string] $RunningExecutable)
    # An inaccessible process path cannot establish that its files are separate.
    if ([string]::IsNullOrWhiteSpace($RunningExecutable)) { return $true }
    return [IO.Path]::GetFullPath($Rpcs3Exe).Equals(
        [IO.Path]::GetFullPath($RunningExecutable), [StringComparison]::OrdinalIgnoreCase)
}

function Assert-Rpcs3ExecutableStopped {
    param([Parameter(Mandatory = $true)] [string] $Rpcs3Exe)
    foreach ($runningRpc in @(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue)) {
        if (Test-Rpcs3ExecutableConflict -Rpcs3Exe $Rpcs3Exe -RunningExecutable $runningRpc.Path) {
            throw "RPCS3 process $($runningRpc.Id) may own the selected executable's files; stop it before this test."
        }
    }
}
