[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $NativeRoot,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string] $ExpectedEbootSha256,
    [Parameter(Mandatory=$true)][string] $OutputRoot
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourceRoot = Join-Path $root 'artifacts/diagnostics/wp1350-uniform-names-rpcs3-v1'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
if (-not $OutputRoot.StartsWith((Join-Path $root 'artifacts\diagnostics') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Stage escaped diagnostics' }
if (Test-Path -LiteralPath $OutputRoot) { throw 'Stage must be new' }
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$identity = Get-Content -LiteralPath (Join-Path $sourceRoot 'result.json') -Raw | ConvertFrom-Json
$manifestPath = Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS'
if ($identity.work_package -ne 'WP-1350-NEARBY-TOWN' -or (Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Source stage changed' }
$eboot = Join-Path $NativeRoot 'EBOOT.BIN'
if ((Hash-File $eboot) -ne $ExpectedEbootSha256) { throw 'Unexpected candidate EBOOT' }
$rows = [IO.File]::ReadAllLines($manifestPath)
if ($rows.Count -ne 411) { throw 'Expected 411 source payloads' }
foreach ($row in $rows) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid manifest row' }
    $hash = $Matches[1]; $relative = $Matches[2]
    $inputPath = [IO.Path]::GetFullPath((Join-Path $sourceRoot "stage/$relative"))
    $outputPath = [IO.Path]::GetFullPath((Join-Path $OutputRoot "stage/$relative"))
    if (-not $inputPath.StartsWith((Join-Path $sourceRoot 'stage') + '\', [StringComparison]::OrdinalIgnoreCase) -or
        -not $outputPath.StartsWith((Join-Path $OutputRoot 'stage') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Payload escaped stage' }
    if ((Hash-File $inputPath) -ne $hash) { throw "Source payload changed: $relative" }
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $outputPath))
    Copy-Item -LiteralPath $inputPath -Destination $outputPath
}
$ownerRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$ownerLink = Get-Item -LiteralPath (Join-Path $sourceRoot $ownerRelative) -Force
if ($ownerLink.LinkType -ne 'Junction' -or @($ownerLink.Target).Count -ne 1) { throw 'Expected source owner junction' }
foreach ($owner in $identity.owned_content_file_identities) {
    if ((Hash-File (Join-Path $ownerLink.FullName $owner.name)) -ne $owner.sha256) { throw 'Owner file changed' }
}
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $ownerRelative) -Target ([string]$ownerLink.Target))
Copy-Item -LiteralPath $eboot -Destination (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN')
$settingsRelative = 'USRDIR/config/openmw/settings.cfg'
$settingsPath = Join-Path $OutputRoot "stage/$settingsRelative"
$settings = [IO.File]::ReadAllText($settingsPath)
if ([regex]::Matches($settings, '(?m)^\[Map\]\r?$').Count -ne 1 -or $settings -match '(?m)^global\s*=') { throw 'Unexpected map settings' }
$settings = [regex]::Replace($settings, '(?m)^\[Map\]\r?$', "[Map]`nglobal = true")
[IO.File]::WriteAllText($settingsPath, $settings, [Text.UTF8Encoding]::new($false))
$updated = @($rows | ForEach-Object {
    $relative = $_.Substring(68)
    '{0}  ./{1}' -f (Hash-File (Join-Path $OutputRoot "stage/$relative")), $relative
})
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'), $updated, [Text.UTF8Encoding]::new($false))
$updates = [ordered]@{
    work_package='WP-1355-NEARBY-TOWN'; source_work_package='WP-1350-NEARBY-TOWN';
    purpose='Observe world, global map in inventory, and world again using ordinary controller input';
    eboot_sha256=$ExpectedEbootSha256; eboot_bytes=(Get-Item -LiteralPath $eboot).Length;
    nativepack_source=(Split-Path -Leaf $NativeRoot); global_map_selected=$true;
    changed_payloads=@('USRDIR/EBOOT.BIN',$settingsRelative);
    payload_manifest_sha256=(Hash-File (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'));
    source_payload_manifest_sha256=$identity.payload_manifest_sha256;
    production_baseline_promoted=$false; physical_ps3_evidence=$false; town_runtime_accepted=$false
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'), ($identity | ConvertTo-Json -Depth 14) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "WP1355_STAGE_PASS payloads=$($updated.Count) owner_files=$($identity.owned_content_file_identities.Count) global_map=1"
