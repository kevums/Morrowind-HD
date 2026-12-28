[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1310-nearby-town-rpcs3-v1')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$sourceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1309-nearby-readback-rpcs3-v2'))
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$sourceEvidence = Join-Path $PSScriptRoot '../reports/runtime/wp1309-nearby-readback-rpcs3-0002'
$expectedEboot = 'b52058814353bed758d5214618c37853a29f6932bde5e85da01391ca8de50277'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if (Test-Path -LiteralPath $OutputRoot) { throw 'Town stage must be new' }
foreach ($name in @('wp1309-nearby-result.json','wp1309-terrain-routing-result.json','wp1309-coast-readback-result.json')) {
    $audit = Get-Content -LiteralPath (Join-Path $sourceEvidence $name) -Raw | ConvertFrom-Json
    if (-not $audit.passed -or $audit.eboot_sha256 -ne $expectedEboot) { throw "Source coast audit did not pass: $name" }
}
if ((Hash-File (Join-Path $sourceRoot 'result.json')) -ne 'da4dcd7902ef55eb3c60bb39de2d4e39a865d3b0b4a0ae5f5cae27b5021657be' `
    -or (Hash-File (Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS')) -ne 'a9e71b1b5ecf6caabe39aa1356fbea4c3a4d5b67ee4a61e5ea1416a4146adbad') { throw 'Source coast identity changed' }
$identity = Get-Content -LiteralPath (Join-Path $sourceRoot 'result.json') -Raw | ConvertFrom-Json
$manifest = [IO.File]::ReadAllLines((Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS'))
if ($manifest.Count -ne 409) { throw 'Unexpected source payload count' }
foreach ($row in $manifest) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $sourceRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Source payload changed' }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$ownerLink = Get-Item -LiteralPath (Join-Path $sourceRoot $linkRelative) -Force
if ($ownerLink.LinkType -ne 'Junction' -or @($ownerLink.Target).Count -ne 1) { throw 'Expected owner-content junction' }
foreach ($owner in $identity.owned_content_file_identities) {
    if ((Hash-File (Join-Path $ownerLink.FullName $owner.name)) -ne $owner.sha256) { throw 'Owner content changed' }
}
& robocopy $sourceRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw 'Town stage copy failed' }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$ownerLink.Target))
$scriptRelative = 'USRDIR/openmw/wp1310-seyda-neen-startup.txt'
$scriptGuest = '/dev_hdd0/game/OMWP00010/' + $scriptRelative
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '../tests/fixtures/wp1310-seyda-neen-startup.txt') -Destination (Join-Path $OutputRoot "stage/$scriptRelative")
$configRelative = 'USRDIR/config/openmw/openmw.cfg'
$configPath = Join-Path $OutputRoot "stage/$configRelative"
if (-not [string]::IsNullOrWhiteSpace([IO.File]::ReadAllText($configPath))) { throw 'Expected empty source user config' }
[IO.File]::WriteAllText($configPath, "script-run=$scriptGuest`n", [Text.UTF8Encoding]::new($false))
$configHash = Hash-File $configPath
$scriptHash = Hash-File (Join-Path $OutputRoot "stage/$scriptRelative")
$updated = @($manifest | ForEach-Object { if ($_.EndsWith("  ./$configRelative")) { "$configHash  ./$configRelative" } else { $_ } })
$updated += "$scriptHash  ./$scriptRelative"
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'), $updated, [Text.UTF8Encoding]::new($false))
foreach ($row in $updated) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Town payload verification failed' }
}
$updates = [ordered]@{
    work_package = 'WP-1310-NEARBY-TOWN'
    source_work_package = 'WP-1309-NEARBY-RENDER-CENSUS'
    purpose = 'Populated nearby Seyda Neen fixture with fixed starting view and an existing NPC placed ahead'
    expected_scene = 'Seyda Neen'
    startup_script_path = $scriptGuest
    startup_script_sha256 = $scriptHash
    startup_config_sha256 = $configHash
    player_start = @(-10500,-71750,250,0)
    actor_fixture = @{ id = 'fargoth'; position = @(-10500,-71200,220); rotation_minutes = 10800; enabled = $true }
    owner_save_modified = $false
    payload_manifest_sha256 = Hash-File (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS')
    source_payload_manifest_sha256 = Hash-File (Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS')
    source_coast_readback_audit_sha256 = Hash-File (Join-Path $sourceEvidence 'wp1309-coast-readback-result.json')
    changed_payloads = @($configRelative,$scriptRelative)
    source_runtime_accepted = $true
    town_runtime_accepted = $false
    all_nearby_categories_validated = $false
    production_baseline_promoted = $false
    physical_ps3_evidence = $false
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'), ($identity | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "WP1310_STAGE_PASS payloads=$($updated.Count) owner_files=$($identity.owned_content_file_identities.Count) eboot_unchanged=1"
exit 0
