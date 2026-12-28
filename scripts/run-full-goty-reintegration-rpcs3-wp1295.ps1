[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1295-full-goty-reintegration-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120,1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60,1200)] [int] $PostSessionGraceSeconds = 240,
    [switch] $WaitForWorld
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Get-Content (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
if ($stage.fixture_work_package -ne 'WP-1295-FULL-GOTY-REINTEGRATION' -or -not $stage.full_goty_fixture) {
    throw 'WP1295 full-GOTY fixture identity missing'
}
$previousWait = $env:OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD
try {
    if ($WaitForWorld) { $env:OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD = '1' }
    & (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File `
        (Join-Path $PSScriptRoot 'run-direct-vbo-scan-production-rpcs3-wp1294.ps1') `
        -Rpcs3Exe $Rpcs3Exe -StageRoot $StageRoot -EvidenceDirectory $EvidenceDirectory `
        -TimeoutSeconds $TimeoutSeconds -PostSessionGraceSeconds $PostSessionGraceSeconds
    $baseExit = $LASTEXITCODE
} finally {
    $env:OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD = $previousWait
}
& python (Join-Path $PSScriptRoot '..\tools\analyze_full_goty_wp1295.py') `
    --stage $StageRoot --evidence $EvidenceDirectory --base-exit-code $baseExit
exit $LASTEXITCODE
