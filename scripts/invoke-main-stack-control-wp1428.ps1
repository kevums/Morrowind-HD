[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe = 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output = Join-Path $root 'reports/input/wp1428-loader-control-session-v1.out'
if (Test-Path -LiteralPath $output) { throw 'Observation receipt already exists' }
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1428 bounded New Game player placement observation' -Action {
    $hostExecutable = (Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-main-stack-rpcs3-wp1428.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1428-main-stack-64k-control-fixture-v1') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1428-main-stack-64k-control-isolated-nativepack-v2/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1428-main-stack-64k-control-audit-v2.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1428-main-stack-control-0001') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1428-main-stack-control-0001') `
        -ObservationSeconds 480 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if ($LASTEXITCODE -ne 0) { throw "WP1428 observation exited $LASTEXITCODE" }
}
