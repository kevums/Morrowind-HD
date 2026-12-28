[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe = 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output = Join-Path $root 'reports/input/wp1425-loader-mono-session-v1.out'
if (Test-Path -LiteralPath $output) { throw 'Observation receipt already exists' }
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1425 bounded New Game player placement observation' -Action {
    $hostExecutable = (Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-player-placement-rpcs3-wp1425.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1425-player-placement-fixture-v1') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1425-player-placement-isolated-nativepack-v1/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1425-player-placement-link-audit-v1.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1425-player-placement-mono-0001') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1425-player-placement-mono-0001') `
        -ObservationSeconds 480 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if ($LASTEXITCODE -ne 0) { throw "WP1425 observation exited $LASTEXITCODE" }
}
