[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1302-terrain-a8-surface-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
if (Get-Process rpcs3 -ErrorAction SilentlyContinue) { throw 'RPCS3 must be stopped' }
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence must be new' }
$stage = Get-Content -LiteralPath (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
if (-not $stage.a8_surface_diagnostic -or -not $stage.eboot_unchanged -or
    $stage.work_package -ne 'WP-1302-NEARBY-RENDER-CENSUS') { throw 'Wrong surface fixture' }
$markerName = 'openmw_ps3_wp1025_main_display_a8.txt'
$marker = Join-Path (Split-Path -Parent $Rpcs3Exe) "dev_hdd0/tmp/$markerName"
$existed = Test-Path -LiteralPath $marker
$bytes = [byte[]]@()
if ($existed) { $bytes = [IO.File]::ReadAllBytes($marker) }
$originalHash = if ($existed) { (Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash.ToLowerInvariant() } else { $null }
$runExit = 1
try {
    if ($existed) { Remove-Item -LiteralPath $marker }
    & (Get-Process -Id $PID).Path -NoProfile -File (Join-Path $PSScriptRoot 'run-nearby-fog-baseline-rpcs3-wp1297.ps1') `
        -Rpcs3Exe $Rpcs3Exe -StageRoot $StageRoot -EvidenceDirectory $EvidenceDirectory `
        -ExpectedEbootSha256 030568d046e0ad3a8b5d7d11621cfc4d6a228652edc96d5061569956dc5585dd `
        -ExpectedWorkPackage WP-1302-NEARBY-RENDER-CENSUS -RunnerWorkPackage WP-1302 `
        -AnalysisOutputName wp1302-nearby-result.json -DiagnosticCensus
    $runExit = $LASTEXITCODE
}
finally {
    if ((Test-Path -LiteralPath $marker) -and (Test-Path -LiteralPath $EvidenceDirectory)) {
        Copy-Item -LiteralPath $marker -Destination (Join-Path $EvidenceDirectory $markerName)
    }
    if ($existed) { [IO.File]::WriteAllBytes($marker,$bytes) }
    elseif (Test-Path -LiteralPath $marker) { Remove-Item -LiteralPath $marker }
}
$restoredHash = if (Test-Path -LiteralPath $marker) { (Get-FileHash -LiteralPath $marker -Algorithm SHA256).Hash.ToLowerInvariant() } else { $null }
$restored = ($existed -eq (Test-Path -LiteralPath $marker)) -and $restoredHash -eq $originalHash
$audit = @{ existed_before=$existed; original_sha256=$originalHash; restored_sha256=$restoredHash; restored=$restored }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'wp1302-a8-trace-audit.json'),($audit | ConvertTo-Json)+"`n",[Text.UTF8Encoding]::new($false))
if (-not $restored) { throw 'Original A8 marker not restored' }
exit $runExit
