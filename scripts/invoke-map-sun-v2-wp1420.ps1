[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidateSet('control','candidate')][string] $Role)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe='F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$number=if($Role -eq 'control'){'1417'}else{'1420'}
$stem=if($Role -eq 'control'){'movie-queue'}else{'map-sun'}
$audit=if($Role -eq 'control'){'reports/renderer/wp1417-movie-queue-native-audit-v1.json'}else{'reports/renderer/wp1420-map-sun-link-audit-v1.json'}
$output=Join-Path $root "reports/input/wp1420-map-$Role-session-v2.out"
if(Test-Path -LiteralPath $output){throw 'Observation receipt already exists'}
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose "WP1420 nighttime map $Role comparison" -Action {
    $hostExecutable=(Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot "run-map-sun-$Role-v2-rpcs3-wp1420.ps1") `
        -Rpcs3Exe $exe `
        -FixtureStageRoot (Join-Path $root "artifacts/diagnostics/wp1420-map-sun-$Role-fixture-v1") `
        -BootIsolationReport (Join-Path $root "artifacts/diagnostics/wp$number-$stem-isolated-nativepack-v1/boot-isolation.json") `
        -NativeAudit (Join-Path $root $audit) `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root "artifacts/diagnostics/wp1420-map-$Role-live-0002") `
        -EvidenceDirectory (Join-Path $root "reports/runtime/wp1420-map-$Role-0002") `
        -ObservationSeconds 300 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if($LASTEXITCODE -ne 0){throw "WP1420 $Role observation exited $LASTEXITCODE"}
}
