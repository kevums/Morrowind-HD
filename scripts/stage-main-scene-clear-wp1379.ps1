[CmdletBinding()]
param([Parameter(Mandatory=$true)][string] $OutputRoot)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourceRoot = Join-Path $root 'artifacts/diagnostics/wp1368-opaque-preview-rpcs3-v2'
$nativeRoot = Join-Path $root 'artifacts/diagnostics/wp1379-main-scene-isolated-nativepack-v1'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
if (-not $OutputRoot.StartsWith((Join-Path $root 'artifacts\diagnostics') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Stage escaped diagnostics' }
if (Test-Path -LiteralPath $OutputRoot) { throw 'Stage must be new' }
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$manifest = Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS'
if ((Hash-File $manifest) -ne 'cb8756f1298d391331a761498eb5af45ce73008d53854727f7309508572c6805') { throw 'Known inventory fixture changed' }
$auditPath = Join-Path $root 'reports/renderer/wp1379-main-scene-native-audit-v1.json'
$audit = Get-Content -LiteralPath $auditPath -Raw | ConvertFrom-Json
$bootPath = Join-Path $nativeRoot 'boot-isolation.json'
$boot = Get-Content -LiteralPath $bootPath -Raw | ConvertFrom-Json
if (-not $audit.verification_passed -or $boot.native_audit_sha256 -ne (Hash-File $auditPath) -or
    $boot.native_identity_sha256 -ne $audit.native_identity_sha256 -or $boot.code_bytes_changed -or $boot.layout_changed) { throw 'Isolated native identity mismatch' }
foreach ($line in [IO.File]::ReadAllLines((Join-Path $nativeRoot 'SHA256SUMS'))) {
    if ($line -notmatch '^([0-9a-f]{64})  (.+)$') { throw 'Invalid isolated executable seal' }
    if ((Hash-File (Join-Path $nativeRoot ([IO.Path]::GetFileName($Matches[2])))) -ne $Matches[1]) { throw 'Isolated executable changed' }
}
$enabledDiagnostics = @('wp1298-nearby-render-census.enabled','wp1324-later-scene-capture.enabled')
$rows = [IO.File]::ReadAllLines($manifest)
if ($rows.Count -ne 411) { throw 'Expected 411 fixture payloads' }
$updated = @()
foreach ($line in $rows) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid fixture manifest' }
    $expected = $Matches[1]; $relative = $Matches[2]
    $source = [IO.Path]::GetFullPath((Join-Path $sourceRoot ('stage/' + $relative)))
    if (-not $source.StartsWith((Join-Path $sourceRoot 'stage') + '\', [StringComparison]::OrdinalIgnoreCase) -or (Hash-File $source) -ne $expected) { throw 'Fixture path or bytes changed' }
    foreach ($name in $enabledDiagnostics) {
        if ($relative -eq ('USRDIR/openmw/' + $name)) {
            $old = '/dev_hdd0/game/OMWP00010/' + $relative
            $mapping = @($boot.replacements | Where-Object { $_.old -ceq $old })
            if ($mapping.Count -ne 1 -or $mapping[0].new -notmatch '^/dev_hdd0/game/OMWP00010/(USRDIR/openmw/[^/]+\.w1379of)$') { throw 'Private diagnostic mapping missing' }
            $relative = $Matches[1]
        }
    }
    $destination = [IO.Path]::GetFullPath((Join-Path $OutputRoot ('stage/' + $relative)))
    if (-not $destination.StartsWith((Join-Path $OutputRoot 'stage') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Destination escaped stage' }
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $destination))
    if ($relative -eq 'USRDIR/EBOOT.BIN') { Copy-Item -LiteralPath (Join-Path $nativeRoot 'EBOOT.BIN') -Destination $destination }
    else { Copy-Item -LiteralPath $source -Destination $destination }
    $updated += '{0}  ./{1}' -f (Hash-File $destination), $relative
}
$outputManifest = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
[IO.File]::WriteAllLines($outputManifest, ($updated | Sort-Object { $_.Substring(68) }), [Text.UTF8Encoding]::new($false))
$identity = Get-Content -LiteralPath (Join-Path $sourceRoot 'result.json') -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package='WP-1379-MAIN-SCENE-CLEAR-FIXTURE'; purpose='Explicit per-eye main-scene clear candidate over v2.45';
    stage_files=411; eboot_sha256=(Hash-File (Join-Path $nativeRoot 'EBOOT.BIN'));
    native_identity_sha256=$audit.native_identity_sha256; native_audit_sha256=(Hash-File $auditPath);
    boot_isolation_sha256=(Hash-File $bootPath); fresh_profile='OPENMWPS3-W1379';
    payload_manifest_sha256=(Hash-File $outputManifest); source_payload_manifest_sha256=(Hash-File $manifest);
    enabled_private_diagnostics=$enabledDiagnostics; hardware_package_promoted=$false;
    hardware_freeze_resolved=$false; runtime_tested=$false; diagnostic_only=$false; experimental_candidate=$true
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'), ($identity | ConvertTo-Json -Depth 14) + "`n", [Text.UTF8Encoding]::new($false))
'WP1379_MAIN_SCENE_STAGE_PASS payloads=411 owner_content=0 private_diagnostics=2'
