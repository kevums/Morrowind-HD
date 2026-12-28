[CmdletBinding()]
param([ValidateSet('full','skip')][string]$MovieTest='full')
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe='F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output=Join-Path $root ('reports/input/wp1417-intro-' + $MovieTest + '-session-v1.out')
if(Test-Path -LiteralPath $output){throw 'Observation receipt already exists'}
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1417 real intro playback and return to character creation' -Action {
    $hostExecutable=(Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-movie-queue-rpcs3-wp1417.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1417-movie-queue-fixture-v1') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1417-movie-queue-isolated-nativepack-v1/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1417-movie-queue-native-audit-v1.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root ('artifacts/diagnostics/wp1417-movie-queue-' + $MovieTest + '-0001')) `
        -EvidenceDirectory (Join-Path $root ('reports/runtime/wp1417-movie-queue-' + $MovieTest + '-0001')) `
        -ObservationSeconds 660 -DisplayProfile 0 -MovieTest $MovieTest 2>&1 | Tee-Object -FilePath $output
    if($LASTEXITCODE -ne 0){throw "WP1417 observation exited $LASTEXITCODE"}
}
