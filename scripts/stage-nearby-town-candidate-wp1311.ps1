[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256,
    [string] $OutputRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1311-nearby-town-rpcs3-v2'),
    [string] $NativeRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1311-all-terrain-layers-nativepack-v1'),
    [ValidatePattern('^WP-[0-9]+$')] [string] $WorkPackage = 'WP-1311',
    [string] $Purpose = 'Restore all supported additive terrain layers in the identical populated town fixture',
    [switch] $RetainLegacyThirdLayerSelection
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$sourceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1310-nearby-town-rpcs3-v1'))
$nativeRoot = [IO.Path]::GetFullPath($NativeRoot)
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if (Test-Path -LiteralPath $OutputRoot) { throw 'Candidate stage must be new' }
if ((Hash-File (Join-Path $sourceRoot 'result.json')) -ne 'e7a65fad741aabc296d13cc36720c6984847fca46edc383270c7a85db8d5451d' `
    -or (Hash-File (Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS')) -ne '81411f51afeb0a2d5a69d0cdb29d61f383ca43e2bbb57fde50a1dd4a4561779f') { throw 'Town baseline identity changed' }
if ((Hash-File (Join-Path $nativeRoot 'EBOOT.BIN')) -ne $ExpectedEbootSha256) { throw 'Candidate executable changed' }
$identity = Get-Content -LiteralPath (Join-Path $sourceRoot 'result.json') -Raw | ConvertFrom-Json
$manifest = [IO.File]::ReadAllLines((Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS'))
if ($manifest.Count -ne 410) { throw 'Unexpected town payload count' }
foreach ($row in $manifest) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $sourceRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Town baseline payload changed' }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$ownerLink = Get-Item -LiteralPath (Join-Path $sourceRoot $linkRelative) -Force
if ($ownerLink.LinkType -ne 'Junction' -or @($ownerLink.Target).Count -ne 1) { throw 'Expected owner-content junction' }
foreach ($owner in $identity.owned_content_file_identities) {
    if ((Hash-File (Join-Path $ownerLink.FullName $owner.name)) -ne $owner.sha256) { throw 'Owner content changed' }
}
& robocopy $sourceRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw 'Candidate stage copy failed' }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$ownerLink.Target))
Copy-Item -LiteralPath (Join-Path $nativeRoot 'EBOOT.BIN') -Destination (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN')
$removed = @()
if (-not $RetainLegacyThirdLayerSelection) {
    # The native material contract now handles every additive layer. The old
    # diagnostic selects one exact third-layer permutation and rejects others.
    foreach ($name in @('exact', 'write-normals')) {
        $relative = "USRDIR/openmw/wp1134-terrain-blend-third-$name.enabled"
        $path = Join-Path $OutputRoot "stage/$relative"
        if (Test-Path -LiteralPath $path) {
            Remove-Item -LiteralPath $path
            $removed += $relative
        }
    }
}
$updated = @($manifest | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) { "$ExpectedEbootSha256  ./USRDIR/EBOOT.BIN" }
    elseif ($removed -notcontains $_.Substring(68)) { $_ }
})
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'), $updated, [Text.UTF8Encoding]::new($false))
foreach ($row in $updated) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Candidate payload verification failed' }
}
$updates = [ordered]@{
    work_package = ($WorkPackage + '-NEARBY-TOWN')
    source_work_package = 'WP-1310-NEARBY-TOWN'
    purpose = $Purpose
    nativepack_source = (Split-Path -Leaf $nativeRoot)
    eboot_sha256 = $ExpectedEbootSha256
    eboot_bytes = (Get-Item -LiteralPath (Join-Path $nativeRoot 'EBOOT.BIN')).Length
    eboot_unchanged = $false
    terrain_layer_policy = 'All additive terrain labels use the validated two-map SRC_ALPHA/ONE EQUAL-depth contract'
    payload_manifest_sha256 = Hash-File (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS')
    source_payload_manifest_sha256 = Hash-File (Join-Path $sourceRoot 'PAYLOAD-SHA256SUMS')
    changed_payloads = @('USRDIR/EBOOT.BIN')
    removed_payloads = $removed
    legacy_third_layer_selection_retained = [bool]$RetainLegacyThirdLayerSelection
    source_runtime_accepted = $false
    town_runtime_accepted = $false
    all_nearby_categories_validated = $false
    production_baseline_promoted = $false
    physical_ps3_evidence = $false
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'), ($identity | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "$($WorkPackage.Replace('-', ''))_STAGE_PASS payloads=$($updated.Count) owner_files=$($identity.owned_content_file_identities.Count) changed_payloads=1 removed_payloads=$($removed.Count)"
exit 0
