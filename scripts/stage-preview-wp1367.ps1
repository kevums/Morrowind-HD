[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $NativeRoot,
    [Parameter(Mandatory=$true)][string] $NativeAudit,
    [Parameter(Mandatory=$true)][string] $OutputRoot
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$audit = Get-Content -LiteralPath $NativeAudit -Raw | ConvertFrom-Json
if ($audit.work_package -ne 'WP-1367' -or -not $audit.verification_passed -or -not $audit.diagnostic_only `
    -or $audit.production_baseline_promoted -or $audit.control_objects_reproduced -ne 16 `
    -or $audit.rebuilt_game_objects -ne 16 -or $audit.retained_game_objects -ne 23 `
    -or $audit.ui_geometry_slots -ne 640 -or -not $audit.local_map_producer_retained `
    -or -not $audit.controller_reconnect_retained) { throw 'Expected audited native preview candidate' }
if ((Hash-File (Join-Path $NativeRoot 'candidate-identity.json')) -ne $audit.native_identity_sha256) {
    throw 'Native identity differs from independent audit'
}
& (Join-Path $PSScriptRoot 'stage-map-menu-wp1355.ps1') -NativeRoot $NativeRoot `
    -ExpectedEbootSha256 $audit.eboot_sha256 -OutputRoot $OutputRoot
$identityPath = Join-Path $OutputRoot 'result.json'
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1355-NEARBY-TOWN' -or -not $identity.global_map_selected `
    -or $identity.distant_terrain_enabled -or $identity.object_paging_enabled) { throw 'Unexpected preview staging identity' }
$identity.work_package = 'WP-1367-NEARBY-TOWN'
$identity.purpose = 'Observe native inventory character preview between world captures using ordinary controller menu input'
$identity | Add-Member -NotePropertyName native_audit_sha256 -NotePropertyValue (Hash-File $NativeAudit)
$identity | Add-Member -NotePropertyName native_identity_sha256 -NotePropertyValue $audit.native_identity_sha256
$identity | Add-Member -NotePropertyName diagnostic_only -NotePropertyValue $true
$identity | Add-Member -NotePropertyName native_preview_runtime_accepted -NotePropertyValue $false
[IO.File]::WriteAllText($identityPath, ($identity | ConvertTo-Json -Depth 14) + "`n", [Text.UTF8Encoding]::new($false))
'WP1367_STAGE_PASS payloads=411 owner_files=6 diagnostic_only=1'
