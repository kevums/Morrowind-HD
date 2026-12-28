[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = `
    '61204d8bb945012ada71c2918807d915486ed73d63bcb1f0bfe934a499b0f6b4'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-door-activation-rpcs3-wp961.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_owned_goty_collision_query_rpcs3_wp992.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $baseRunner, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required WP-992 file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp992_collision_query_trace.txt'
$capturedTrace = Join-Path $EvidenceDirectory 'collision-query-trace.txt'
$verificationPath = Join-Path $EvidenceDirectory `
    'collision-query-verification.json'
if (-not $ReuseEvidence) {
    foreach ($stale in @($guestTrace, $capturedTrace, $verificationPath)) {
        Remove-Item -LiteralPath $stale -Force -ErrorAction SilentlyContinue
    }
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-PythonExe', $PythonExe,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-ExpectedStageWorkPackage', 'WP-992',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) { $arguments += '-ForceInitial1080p' }
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    $baseOutput = & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
    $baseOutput | ForEach-Object { Write-Host $_ }
}

if (-not (Test-Path -LiteralPath $guestTrace -PathType Leaf)) {
    throw "WP-992 guest trace is missing: $guestTrace"
}
New-Item -ItemType Directory -Path $EvidenceDirectory -Force | Out-Null
Copy-Item -LiteralPath $guestTrace -Destination $capturedTrace -Force

$stageRoot = Split-Path -Parent (
    Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-992 stage metadata is missing: $stageResultPath"
}

$verificationOutput = & $PythonExe $verifier `
    --evidence-dir $EvidenceDirectory `
    --stage-result $stageResultPath `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$verificationOutput | ForEach-Object { Write-Host $_ }

$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }
$passed = $baseExitCode -eq 0 -and $verifierExitCode -eq 0 -and `
    $null -ne $verification -and [bool]$verification.passed
if ($null -ne $verification) {
    Write-Host (
        "WP-992 collision query: passed={0} classification={1} checks={2}/{3}" -f `
        $passed, $verification.classification, $verification.checks_passed, `
        $verification.checks_total)
}
exit $(if ($passed) { 0 } else { 1 })
