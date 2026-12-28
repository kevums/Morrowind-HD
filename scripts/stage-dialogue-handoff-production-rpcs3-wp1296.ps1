[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1296-dialogue-handoff-production-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1295-full-goty-reintegration-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1296-dialogue-handoff-production-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedEboot = '8b5292296f4b84402fae3d20289d4cc6700602e789072c207de410a186b3ea26'
$baseManifestHash = 'a81215adbc26b29a52ad0bc9919b190c548a18e3df0550e196413ec596ebc1b2'
$baseEbootHash = 'b57601a8b0fbaa9428794055ae5772f23852b9a65f8bb9e38344fba8cf14b8e1'
$configHash = '790a5962ffc701c06d496bafb4ab674042053ecda04b5c84acee10e67e558194'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if ((Hash-File $EbootPath) -ne $expectedEboot `
        -or (Hash-File (Join-Path $BaseRoot 'result.json')) -ne 'f0a451d97f71cda790d2636e4ebcf6286e0eb4823e21d762afbfd9cc31d21602' `
        -or (Hash-File (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS')) -ne $baseManifestHash `
        -or (Hash-File (Join-Path $BaseRoot 'stage/USRDIR/EBOOT.BIN')) -ne $baseEbootHash `
        -or (Hash-File (Join-Path $BaseRoot 'stage/USRDIR/openmw/openmw.cfg')) -ne $configHash) {
    throw 'WP1296 input image, manifest or full-GOTY config drifted'
}
$base = Get-Content (Join-Path $BaseRoot 'result.json') -Raw | ConvertFrom-Json
if ($base.fixture_work_package -ne 'WP-1295-FULL-GOTY-REINTEGRATION' -or -not $base.full_goty_fixture) {
    throw 'WP1296 requires the full-GOTY control fixture'
}
if (Test-Path -LiteralPath $OutputRoot) { throw 'WP1296 output already exists' }
$manifest = [IO.File]::ReadAllLines((Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'))
foreach ($line in $manifest) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'WP1296 invalid base manifest row' }
    $expected = $Matches[1]; $relative = $Matches[2]
    if ((Hash-File (Join-Path $BaseRoot "stage/$relative")) -ne $expected) {
        throw "WP1296 base payload drifted: $relative"
    }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$sourceLink = Get-Item -LiteralPath (Join-Path $BaseRoot $linkRelative) -Force
if (-not ($sourceLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($sourceLink.Target).Count -ne 1) {
    throw 'WP1296 expected one owner-content junction'
}
foreach ($identity in $base.owned_content_file_identities) {
    if ((Hash-File (Join-Path $sourceLink.FullName $identity.name)) -ne $identity.sha256) {
        throw "WP1296 owner content changed: $($identity.name)"
    }
}
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1296 stage copy failed: $LASTEXITCODE" }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$sourceLink.Target))
Copy-Item -LiteralPath $EbootPath -Destination (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN') -Force
if ((Hash-File (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN')) -ne $expectedEboot) {
    throw 'WP1296 copied executable identity mismatch'
}
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$updated = $manifest | ForEach-Object {
    if ($_ -match '  \./USRDIR/EBOOT\.BIN$') { "$expectedEboot  ./USRDIR/EBOOT.BIN" } else { $_ }
}
[IO.File]::WriteAllLines($manifestPath,$updated,[Text.UTF8Encoding]::new($false))
$updates = [ordered]@{
    work_package = 'WP-1296-DIALOGUE-HANDOFF-PRODUCTION-CANDIDATE'
    source_work_package = 'WP-1294-DIRECT-VBO-SCAN-PRODUCTION-CANDIDATE'
    purpose = 'full-GOTY regression with finalized dialogue INFO nodes transferred into their runtime list'
    source_fixture = 'WP1295 rejected full-GOTY control'
    source_payload_manifest_sha256 = $baseManifestHash
    payload_manifest_sha256 = Hash-File $manifestPath
    eboot_sha256 = $expectedEboot
    nativepack_source = 'wp1296-dialogue-handoff-production-nativepack-v1'
    dialogue_info_handoff = $true
    dialogue_info_runtime_owner = 'Dialogue::mInfo'
    dialogue_info_construction_list_retained = $false
    fill_journal_uses_runtime_info = $true
    changed_payloads = @('USRDIR/EBOOT.BIN')
    eboot_unchanged = $false
    config_unchanged_from_full_goty_control = $true
    config_sha256 = $configHash
    owned_game_data_copied = $false
    production_baseline_promoted = $false
    full_expansion_gameplay_validated = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $base | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'),($base|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1296_STAGE_COMPLETE config=$configHash eboot=$expectedEboot"
