[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $Rpcs3Exe,
    [Parameter(Mandatory=$true)][string] $OwnerContent,
    [Parameter(Mandatory=$true)][string] $RuntimeStageRoot,
    [Parameter(Mandatory=$true)][string] $EvidenceDirectory,
    [switch] $EnterName
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$stage = Join-Path $root 'artifacts/diagnostics/wp1356-osk-menu-runtime-source-v1'
$boot = Join-Path $root 'artifacts/diagnostics/wp1356-osk-isolated-nativepack-v1/boot-isolation.json'
$auditPath = Join-Path $root 'reports/input/wp1356-native-audit.json'
$audit = Get-Content -LiteralPath $auditPath -Raw | ConvertFrom-Json
$identity = Get-Content -LiteralPath (Join-Path $stage 'result.json') -Raw | ConvertFrom-Json
if (-not $audit.verification_passed -or $audit.work_package -ne 'WP-1356' -or
    $audit.isolated_eboot_sha256 -ne $identity.eboot_sha256 -or $audit.game_objects_retained -ne 34 -or
    $audit.sdl_members_changed -ne 1 -or $audit.sdl_members_retained -ne 147) { throw 'Candidate native audit required' }
# Caller holds the shared RPCS3 lease. All input goes through the external pad.
$runnerName = if ($EnterName) { 'run-osk-name-entry-rpcs3-wp1356.ps1' } else { 'run-hardware-new-game-rpcs3-wp1354.ps1' }
$helperName = if ($EnterName) { 'wp1356-vgamepad-name-entry.py' } else { 'wp1354-vgamepad-new-game.py' }
$hostExe = (Get-Process -Id $PID).Path
& $hostExe -NoProfile -File (Join-Path $PSScriptRoot $runnerName) `
    -Rpcs3Exe $Rpcs3Exe -HardwareStageRoot $stage -BootIsolationReport $boot `
    -OwnerContent $OwnerContent -RuntimeStageRoot $RuntimeStageRoot -EvidenceDirectory $EvidenceDirectory `
    -ObservationSeconds 480
$probeExit = $LASTEXITCODE
Copy-Item -LiteralPath (Join-Path $PSScriptRoot $runnerName) -Destination (Join-Path $EvidenceDirectory 'executed-runner.ps1')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot $helperName) -Destination (Join-Path $EvidenceDirectory 'executed-helper.py')
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $EvidenceDirectory 'executed-wrapper.ps1')
Copy-Item -LiteralPath $auditPath -Destination (Join-Path $EvidenceDirectory 'native-audit.json')
exit $probeExit
