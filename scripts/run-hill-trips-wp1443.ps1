[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^wp1443-revisit-candidate-[0-9]{4}$')][string] $Run,
    [ValidateRange(1,12)][int] $Trips = 6
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
# Call only after visually confirming that the owner hill save is loaded.
# Every command is bounded, acknowledged and neutralized by the existing helper.
for ($trip = 1; $trip -le $Trips; $trip++) {
    foreach ($leg in @('out', 'return')) {
        $axes = if ($leg -eq 'out') { '0,32767,0,0' } else { '0,-32767,0,0' }
        for ($step = 1; $step -le 12; $step++) {
            & python (Join-Path $root 'tools/drive_hill_test_wp1442.py') $Run axes $axes --ms 3000 --note "$leg-$trip-$step" | Out-Null
            if ($LASTEXITCODE -ne 0) { throw 'Movement helper failed' }
        }
        & python (Join-Path $root 'tools/capture_rpcs3_printwindow_wp1370.py') `
            --host-identity (Join-Path $root "reports/runtime/$Run/host-runtime-pid.json") `
            --output (Join-Path $root "reports/runtime/$Run/trip$trip-$leg.png") | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Exact-PID capture failed' }
        Write-Output "HILL_TRIP_CAPTURE run=$Run trip=$trip leg=$leg guest_logs_read=0"
    }
}
