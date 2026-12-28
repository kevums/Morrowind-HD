[CmdletBinding()]
param([ValidateSet('full','skip')][string]$MovieTest='full')
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe='F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output=Join-Path $root ('reports/input/wp1416-intro-' + $MovieTest + '-session-v1.out')
if(Test-Path -LiteralPath $output){throw 'Observation receipt already exists'}
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1416 real intro playback and return to character creation' -Action {
    $hostExecutable=(Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-intro-game-rpcs3-wp1416.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1416-intro-game-fixture-v1') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1416-intro-game-isolated-nativepack-v1/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1416-intro-game-native-audit-v1.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root ('artifacts/diagnostics/wp1416-intro-game-' + $MovieTest + '-0001')) `
        -EvidenceDirectory (Join-Path $root ('reports/runtime/wp1416-intro-game-' + $MovieTest + '-0001')) `
        -ObservationSeconds 660 -DisplayProfile 0 -MovieTest $MovieTest 2>&1 | Tee-Object -FilePath $output
    if($LASTEXITCODE -ne 0){throw "WP1416 observation exited $LASTEXITCODE"}
}
