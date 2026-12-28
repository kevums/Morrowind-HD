[CmdletBinding()]
param(
    [string] $ControlRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1301-weighted-terrain-base-rpcs3-v1'),
    [string] $OutputRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1302-terrain-a8-surface-rpcs3-v1')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Hash-File([string] $Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
$ControlRoot = [IO.Path]::GetFullPath($ControlRoot)
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$expectedEboot = '030568d046e0ad3a8b5d7d11621cfc4d6a228652edc96d5061569956dc5585dd'
$resultHash = Hash-File (Join-Path $ControlRoot 'result.json')
if ($resultHash -ne '3c78a73a03a80d9e6aa99deb8026033f04cd3f061b55ae4aedfe76424904cd97' -or
    (Hash-File (Join-Path $ControlRoot 'PAYLOAD-SHA256SUMS')) -ne '209e6b192e4c122459e74bd147f28179e723261a9c7dad10baed9e8125d67be1' -or
    (Hash-File (Join-Path $ControlRoot 'stage/USRDIR/EBOOT.BIN')) -ne $expectedEboot) {
    throw 'WP1302 control identities drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw 'WP1302 output must be new' }
$manifest = [IO.File]::ReadAllLines((Join-Path $ControlRoot 'PAYLOAD-SHA256SUMS'))
foreach ($line in $manifest) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$' -or
        (Hash-File (Join-Path $ControlRoot "stage/$($Matches[2])")) -ne $Matches[1]) {
        throw "Control payload changed: $line"
    }
}
if ($manifest.Count -ne 409) { throw 'Expected 409 control payloads' }
$identity = Get-Content -LiteralPath (Join-Path $ControlRoot 'result.json') -Raw | ConvertFrom-Json
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$link = Get-Item -LiteralPath (Join-Path $ControlRoot $linkRelative) -Force
if ($link.LinkType -ne 'Junction' -or @($link.Target).Count -ne 1) { throw 'Expected shared owner content' }
foreach ($file in $identity.owned_content_file_identities) {
    if ((Hash-File (Join-Path $link.FullName $file.name)) -ne $file.sha256) { throw 'Owner content drifted' }
}
& robocopy $ControlRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw 'WP1302 stage copy failed' }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$link.Target))
$selector = 'USRDIR/openmw/wp1025-main-display-a8.enabled'
$selectorPath = Join-Path $OutputRoot "stage/$selector"
[IO.File]::WriteAllText($selectorPath,"WP1302 same-executable main-display A8 surface diagnostic.`n",[Text.UTF8Encoding]::new($false))
$updated = @($manifest) + @("$(Hash-File $selectorPath)  ./$selector")
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'),$updated,[Text.UTF8Encoding]::new($false))
foreach ($line in $updated) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$' -or
        (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'WP1302 copied payload mismatch' }
}
$fields = @{
    work_package = 'WP-1302-NEARBY-RENDER-CENSUS'
    source_work_package = 'WP-1301-NEARBY-RENDER-CENSUS'
    source_stage_result_sha256 = $resultHash
    purpose = 'Test existing A8 main-display selector on the exact dark-terrain executable'
    eboot_unchanged = $true
    changed_payloads = @($selector)
    a8_surface_diagnostic = $true
    surface_scope = 'main_display_only'
    source_shader_or_texture_changes = $false
    verified_payloads = $updated.Count
    payload_manifest_sha256 = Hash-File (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS')
}
foreach ($entry in $fields.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'),($identity | ConvertTo-Json -Depth 20)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1302_A8_STAGE_COMPLETE verified_payloads=$($updated.Count) eboot_unchanged=1 selector_only=1"
