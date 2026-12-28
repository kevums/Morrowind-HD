[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe = 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$output = Join-Path $root 'reports/input/wp1444-traversal-candidate-session-v20.out'
if (Test-Path -LiteralPath $output) { throw 'Observation receipt already exists' }
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1444 traversal, settings, and return observation' -Action {
    $hostExecutable = (Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-traversal-candidate-wp1444.ps1') `
        -Rpcs3Exe $exe `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1444-traversal-diagnostic-v17') `
        -NativeIdentity (Join-Path $root 'artifacts/diagnostics/wp1444-traversal-nativepack-v19/candidate-identity.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1444-traversal-candidate-0020') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1444-traversal-candidate-0020') `
        -ObservationSeconds 3600 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if ($LASTEXITCODE -ne 0) { throw "WP1444 candidate observation exited $LASTEXITCODE" }
}
