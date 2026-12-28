[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256,
    [string] $OutputRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1309-nearby-readback-rpcs3-v2'),
    [string] $NativeRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1309-readback-transfer-nativepack-v2')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$baseRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1307-texture-pair-lifetime-rpcs3-v1'))
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$NativeRoot = [IO.Path]::GetFullPath($NativeRoot)
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if (Test-Path -LiteralPath $OutputRoot) { throw 'Candidate stage must be new' }
if ((Hash-File (Join-Path $baseRoot 'result.json')) -ne '2f9fe9d39b16a8ff23ae22e3d5ebaad1efc6d4cb489c4a69b15a5d8c98735abc' `
    -or (Hash-File (Join-Path $baseRoot 'PAYLOAD-SHA256SUMS')) -ne 'adba6f3445813a4bc95461a5d031cf1f8ef9bbba445b3ee3fa991db5ca121aea') { throw 'Coast control identity changed' }
$eboot = Join-Path $NativeRoot 'EBOOT.BIN'
if ((Hash-File $eboot) -ne $ExpectedEbootSha256) { throw 'Candidate executable changed' }
$base = Get-Content -LiteralPath (Join-Path $baseRoot 'result.json') -Raw | ConvertFrom-Json
$manifest = [IO.File]::ReadAllLines((Join-Path $baseRoot 'PAYLOAD-SHA256SUMS'))
foreach ($row in $manifest) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $baseRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Coast control payload changed' }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$ownerLink = Get-Item -LiteralPath (Join-Path $baseRoot $linkRelative) -Force
if ($ownerLink.LinkType -ne 'Junction' -or @($ownerLink.Target).Count -ne 1) { throw 'Expected owner-content junction' }
foreach ($identity in $base.owned_content_file_identities) {
    if ((Hash-File (Join-Path $ownerLink.FullName $identity.name)) -ne $identity.sha256) { throw 'Owner-content identity changed' }
}
& robocopy $baseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw 'Candidate copy failed' }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$ownerLink.Target))
Copy-Item -LiteralPath $eboot -Destination (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN') -Force
$updated = @($manifest | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) { "$ExpectedEbootSha256  ./USRDIR/EBOOT.BIN" } else { $_ }
})
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'), $updated, [Text.UTF8Encoding]::new($false))
foreach ($row in $updated) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Candidate payload verification failed' }
}
$updates = [ordered]@{
    work_package = 'WP-1309-NEARBY-RENDER-CENSUS'
    source_work_package = 'WP-1307-NEARBY-RENDER-CENSUS'
    purpose = 'Same coast fixture with raw color readback and original image transfers for depth; world draw state and distance unchanged'
    nativepack_source = Split-Path -Leaf $NativeRoot
    eboot_sha256 = $ExpectedEbootSha256
    eboot_bytes = (Get-Item -LiteralPath $eboot).Length
    payload_manifest_sha256 = Hash-File (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS')
    source_payload_manifest_sha256 = Hash-File (Join-Path $baseRoot 'PAYLOAD-SHA256SUMS')
    changed_payloads = @('USRDIR/EBOOT.BIN')
    raw_readback_transfer = $true
    intended_readback_transfer_mode = 'raw_color_image_depth'
    source_runtime_accepted = $false
    production_baseline_promoted = $false
    physical_ps3_evidence = $false
}
foreach ($entry in $updates.GetEnumerator()) { $base | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'), ($base | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "WP1309_STAGE_PASS payloads=$($updated.Count) owner_files=$($base.owned_content_file_identities.Count) changed=EBOOT.BIN"
exit 0
