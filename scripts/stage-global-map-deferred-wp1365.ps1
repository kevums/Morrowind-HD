[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $NativeRoot,
    [Parameter(Mandatory=$true)][string] $NativeAudit,
    [Parameter(Mandatory=$true)][string] $OutputRoot,
    [switch] $LocalMap
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$audit = Get-Content -LiteralPath $NativeAudit -Raw | ConvertFrom-Json
if ($audit.work_package -ne 'WP-1365' -or -not $audit.verification_passed -or -not $audit.diagnostic_only `
    -or $audit.production_baseline_promoted -or $audit.control_objects_reproduced -ne 4 `
    -or $audit.ui_geometry_slots -ne 640) { throw 'Expected audited deferred global-map candidate' }
& (Join-Path $PSScriptRoot 'stage-map-menu-wp1355.ps1') -NativeRoot $NativeRoot `
    -ExpectedEbootSha256 $audit.eboot_sha256 -OutputRoot $OutputRoot
$identityPath = Join-Path $OutputRoot 'result.json'
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1355-NEARBY-TOWN' -or -not $identity.global_map_selected) {
    throw 'Unexpected global-map staging identity'
}
$identity.work_package = 'WP-1365-NEARBY-TOWN'
$identity.purpose = 'Observe deferred local-tile publication into the global map and nearby world before/after menu input'
if ($LocalMap) {
    $settingsPath = Join-Path $OutputRoot 'stage/USRDIR/config/openmw/settings.cfg'
    $settings = [IO.File]::ReadAllText($settingsPath)
    if ([regex]::Matches($settings, '(?m)^global = true\r?$').Count -ne 1) { throw 'Expected global map fixture' }
    $settings = [regex]::Replace($settings, '(?m)^global = true\r?$', 'global = false')
    [IO.File]::WriteAllText($settingsPath, $settings, [Text.UTF8Encoding]::new($false))
    $manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
    $rows = @([IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
        if ($_ -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid manifest row' }
        $relative = $Matches[2]
        '{0}  ./{1}' -f (Hash-File (Join-Path $OutputRoot "stage/$relative")), $relative
    })
    if ($rows.Count -ne 411) { throw 'Expected 411 payloads' }
    [IO.File]::WriteAllLines($manifestPath, $rows, [Text.UTF8Encoding]::new($false))
    $identity.payload_manifest_sha256 = Hash-File $manifestPath
    $identity.global_map_selected = $false
    $identity.purpose = 'Observe local map and minimap after ordinary movement, retaining deferred global-map publication'
}
$identity | Add-Member -NotePropertyName native_audit_sha256 -NotePropertyValue (Hash-File $NativeAudit)
$identity | Add-Member -NotePropertyName diagnostic_only -NotePropertyValue $true
[IO.File]::WriteAllText($identityPath, ($identity | ConvertTo-Json -Depth 14) + "`n", [Text.UTF8Encoding]::new($false))
'WP1365_STAGE_PASS payloads=411 owner_files=6 global_map={0} diagnostic_only=1' -f [int]$identity.global_map_selected
