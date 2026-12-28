[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe = 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output = Join-Path $root 'reports/input/wp1442-hill-baseline-session-v1.out'
if (Test-Path -LiteralPath $output) { throw 'Observation receipt already exists' }
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1441 combined baseline exact owner hill-and-return save' -Action {
    $hostExecutable = (Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-hill-return-rpcs3-wp1442.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1441-ui-refinement-hardware-v1') `
        -NativeIdentity (Join-Path $root 'artifacts/diagnostics/wp1441-ui-refinement-nativepack-v1/candidate-identity.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1442-hill-baseline-0001') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1442-hill-baseline-0001') `
        -ObservationSeconds 3600 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if ($LASTEXITCODE -ne 0) { throw "WP1441 baseline observation exited $LASTEXITCODE" }
}
