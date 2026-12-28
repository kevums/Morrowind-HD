[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1800)]
    [int] $TimeoutSeconds = 600,

    [ValidateRange(0, 16)]
    [int] $MaxPpuCompileThreads = 0,

    [switch] $DisablePpuLlvmPrecompilation,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp530.ps1'
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', ([IO.Path]::GetFullPath($Rpcs3Exe)),
    '-Eboot', ([IO.Path]::GetFullPath($Eboot)),
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds
)
if ($MaxPpuCompileThreads -gt 0) {
    $arguments += @('-MaxPpuCompileThreads', $MaxPpuCompileThreads)
}
if ($DisablePpuLlvmPrecompilation) {
    $arguments += '-DisablePpuLlvmPrecompilation'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (Test-Path -LiteralPath $resultPath -PathType Leaf) {
    $result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $result.work_package = 'WP-535'
    $result | ConvertTo-Json -Depth 4 | Set-Content `
        -LiteralPath $resultPath -Encoding utf8
}
if (Test-Path -LiteralPath $resultTextPath -PathType Leaf) {
    $resultLines = Get-Content -LiteralPath $resultTextPath
    @($resultLines | ForEach-Object {
        if ($_ -eq 'work_package=WP-530') {
            'work_package=WP-535'
        } else {
            $_
        }
    }) | Set-Content -LiteralPath $resultTextPath -Encoding utf8
}

Write-Output 'WP535_EVIDENCE_WORK_PACKAGE normalized=WP-535'
exit $baseExitCode
