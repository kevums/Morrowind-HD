[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory=$true)] [string] $ProbeRoot,
    [Parameter(Mandatory=$true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory=$true)] [string] $ExpectedEbootSha256,
    [Parameter(Mandatory=$true)] [string] $ExpectedSfoSha256,
    [ValidateSet('Async Recompiler with Shader Interpreter', 'Legacy Recompiler (single-threaded)', 'Shader Interpreter only')]
    [string] $ShaderMode = 'Async Recompiler with Shader Interpreter',
    [switch] $WriteDepthBuffer,
    [ValidateRange(1,12)] [int] $Launches = 12
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'New evidence directory required' }
[void](New-Item -ItemType Directory -Path $EvidenceDirectory)
$runs = @()
for ($ordinal=1; $ordinal -le $Launches; ++$ordinal) {
    $directory = Join-Path $EvidenceDirectory ('run-{0:D2}' -f $ordinal)
    $global:LASTEXITCODE = 0
    & (Join-Path $PSScriptRoot 'run-first-person-depth-probe-wp1326.ps1') `
        -Rpcs3Exe $Rpcs3Exe -ProbeRoot $ProbeRoot -EvidenceDirectory $directory `
        -ExpectedEbootSha256 $ExpectedEbootSha256 -ExpectedSfoSha256 $ExpectedSfoSha256 `
        -Profile 0 -ReadDepthBuffer -WriteDepthBuffer:$WriteDepthBuffer -ShaderMode $ShaderMode *> (Join-Path $EvidenceDirectory ('runner-{0:D2}.log' -f $ordinal))
    $runnerExit = $LASTEXITCODE
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    $result = Get-Content -LiteralPath (Join-Path $directory 'result.json') -Raw | ConvertFrom-Json
    $runs += [ordered]@{ ordinal=$ordinal; directory=$directory; runner_exit=$runnerExit; result=$result }
    Write-Output "WP1327_REPEAT_RESULT ordinal=$ordinal passed=$($result.passed) mode=$ShaderMode"
    # Preserve and inspect the first failure; do not retry until a run passes.
    if (-not $result.passed -or $runnerExit -ne 0) { break }
}
$report = [ordered]@{
    work_package='WP-1327'; shader_mode=$ShaderMode; planned_launches=$Launches
    write_depth_buffer=[bool]$WriteDepthBuffer
    completed_launches=$runs.Count; runs=$runs; selected_runtime_stopped=$true
    no_failure_observed=@($runs | Where-Object { -not $_.result.passed }).Count -eq 0
    production_promotion_accepted=$false
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'repeat-result.json'),
    ($report | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
if (-not $report.no_failure_observed) { exit 1 }
