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
if ($audit.work_package -ne 'WP-1360' -or -not $audit.verification_passed -or -not $audit.diagnostic_only `
    -or $audit.production_baseline_promoted -or $audit.control_objects_reproduced -ne 1 `
    -or $audit.retained_ui_geometry_slots -ne 640) { throw 'Expected audited global-map publication candidate' }
& (Join-Path $PSScriptRoot 'stage-map-menu-wp1355.ps1') -NativeRoot $NativeRoot `
    -ExpectedEbootSha256 $audit.eboot_sha256 -OutputRoot $OutputRoot
$identityPath = Join-Path $OutputRoot 'result.json'
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1355-NEARBY-TOWN') { throw 'Unexpected staging identity' }
$identity.work_package = 'WP-1360-NEARBY-TOWN'
$identity.purpose = 'Verify global-overlay CPU image retention in the same map/menu traversal'
$identity | Add-Member -NotePropertyName native_audit_sha256 -NotePropertyValue (Hash-File $NativeAudit)
$identity | Add-Member -NotePropertyName diagnostic_only -NotePropertyValue $true
[IO.File]::WriteAllText($identityPath, ($identity | ConvertTo-Json -Depth 14) + "`n", [Text.UTF8Encoding]::new($false))
'WP1360_STAGE_PASS payloads=411 owner_files=6 diagnostic_only=1'
