Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../../scripts/rpcs3-process-guard.ps1')
$target = 'F:\OpenMW\portable\rpcs3.exe'
$cases = @(
    @{ path = $target; expected = $true },
    @{ path = 'f:\openmw\PORTABLE\RPCS3.EXE'; expected = $true },
    @{ path = 'F:\OpenMW\portable\config\..\rpcs3.exe'; expected = $true },
    @{ path = 'F:\Other Project\portable\rpcs3.exe'; expected = $false },
    @{ path = ''; expected = $true },
    @{ path = $null; expected = $true }
)
foreach ($case in $cases) {
    if ((Test-Rpcs3ExecutableConflict -Rpcs3Exe $target -RunningExecutable $case.path) -ne $case.expected) {
        throw "Process ownership guard failed for '$($case.path)'"
    }
}
Write-Output "RPCS3_PROCESS_GUARD_PASS cases=$($cases.Count)"
