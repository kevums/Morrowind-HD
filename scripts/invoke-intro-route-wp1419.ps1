[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe='F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output=Join-Path $root 'reports/input/wp1419-intro-route-session-v1.out'
if(Test-Path -LiteralPath $output){throw 'Observation receipt already exists'}
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1419 shipped intro to ordinary character creation and save/reload' -Action {
    $hostExecutable=(Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-intro-route-rpcs3-wp1419.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1417-movie-queue-isolated-nativepack-v1/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1417-movie-queue-native-audit-v1.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1419-intro-route-live-0001') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1419-intro-route-0001') `
        -ObservationSeconds 5400 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if($LASTEXITCODE -ne 0){throw "WP1419 observation exited $LASTEXITCODE"}
}
