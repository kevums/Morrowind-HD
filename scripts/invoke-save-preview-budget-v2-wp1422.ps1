[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$output=Join-Path $root 'reports/input/wp1422-runtime-session-v2.out'
if(Test-Path -LiteralPath $output){throw 'Observation receipt already exists'}
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1422 bounded thumbnail ordinary load' -Action {
    $hostExecutable=(Get-Process -Id $PID).Path
    & $hostExecutable -NoProfile -File (Join-Path $PSScriptRoot 'run-save-preview-budget-rpcs3-wp1422.ps1') `
        -Rpcs3Exe 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe' `
        -HardwareStageRoot (Join-Path $root 'artifacts/diagnostics/wp1422-save-preview-runtime-fixture-v2') `
        -BootIsolationReport (Join-Path $root 'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v2/boot-isolation.json') `
        -NativeAudit (Join-Path $root 'reports/renderer/wp1422-save-preview-budget-link-audit-v2.json') `
        -OwnerContent 'F:\DEV\OpenMW PS3\Morrowind\Data Files' `
        -RuntimeStageRoot (Join-Path $root 'artifacts/diagnostics/wp1422-save-preview-live-0002') `
        -EvidenceDirectory (Join-Path $root 'reports/runtime/wp1422-save-preview-0002') `
        -SaveFixture (Join-Path $root 'artifacts/diagnostics/wp1419-intro-route-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_1___16_Last_Seed_11_p_m_.omwsave') `
        -ObservationSeconds 1200 -DisplayProfile 0 2>&1 | Tee-Object -FilePath $output
    if($LASTEXITCODE -ne 0){throw "WP1422 observation exited $LASTEXITCODE"}
}
