[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256,
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1298-nearby-render-census-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1297-nearby-fog-baseline-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1298-nearby-render-census-nativepack-v1\EBOOT.BIN'),
    [ValidatePattern('^WP-[0-9]+(-[A-Z0-9]+)*$')] [string] $WorkPackage = 'WP-1298-NEARBY-RENDER-CENSUS',
    [switch] $PrimarySceneCapture
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
if (Test-Path -LiteralPath $OutputRoot) { throw 'WP1298 stage must be new' }
if ((Hash-File $EbootPath) -ne $ExpectedEbootSha256 `
        -or (Hash-File (Join-Path $BaseRoot 'result.json')) -ne '78bed868392427788d3e7280653976892b6290421c96c974590bdc6f7231c423' `
        -or (Hash-File (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS')) -ne '0695f2dd64373cafd22d841bbb4c28eb5430bd4321713cb5c879033d5a678911') {
    throw 'WP1298 input identities drifted'
}
$identity = Get-Content (Join-Path $BaseRoot 'result.json') -Raw | ConvertFrom-Json
$manifest = [IO.File]::ReadAllLines((Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'))
foreach ($line in $manifest) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$' `
            -or (Hash-File (Join-Path $BaseRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw "Base payload changed: $line" }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$link = Get-Item -LiteralPath (Join-Path $BaseRoot $linkRelative) -Force
if ($link.LinkType -ne 'Junction' -or @($link.Target).Count -ne 1) { throw 'Expected shared owner-content junction' }
foreach ($file in $identity.owned_content_file_identities) {
    if ((Hash-File (Join-Path $link.FullName $file.name)) -ne $file.sha256) { throw "Owner content changed: $($file.name)" }
}
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw 'WP1298 stage copy failed' }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$link.Target))
Copy-Item -LiteralPath $EbootPath -Destination (Join-Path $OutputRoot 'stage/USRDIR/EBOOT.BIN') -Force
$sentinelRelative = 'USRDIR/openmw/wp1298-nearby-render-census.enabled'
$sentinel = Join-Path $OutputRoot "stage/$sentinelRelative"
[IO.File]::WriteAllText($sentinel,"WP1298 nearby pass census and main-terrain readback; diagnostic only.`n",[Text.UTF8Encoding]::new($false))
$updated = @($manifest | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) { "$ExpectedEbootSha256  ./USRDIR/EBOOT.BIN" } else { $_ }
}) + @("$(Hash-File $sentinel)  ./$sentinelRelative")
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
[IO.File]::WriteAllLines($manifestPath,$updated,[Text.UTF8Encoding]::new($false))
foreach ($line in $updated) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$' `
            -or (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw "Copied payload failed: $line" }
}
$fields = [ordered]@{
    work_package = $WorkPackage
    source_work_package = 'WP-1297-NEARBY-FOG-BASELINE'
    purpose = 'Identify nearby draw passes and capture the main perspective terrain after readiness'
    eboot_sha256 = $ExpectedEbootSha256
    eboot_unchanged = $false
    changed_payloads = @('USRDIR/EBOOT.BIN',$sentinelRelative)
    payload_manifest_sha256 = Hash-File $manifestPath
    diagnostic_census = $true
    source_runtime_accepted = $true
    config_unchanged_from_nearby_fixture = $true
    main_terrain_frames_before_readback = 8
    maximum_census_passes = 96
    capture_uses_primary_scene_identity = [bool]$PrimarySceneCapture
    observation_callback_limit = if ($PrimarySceneCapture) { 1024 } else { $null }
    production_baseline_promoted = $false
    physical_ps3_evidence = $false
}
foreach ($field in $fields.GetEnumerator()) { $identity | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'),($identity|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "${WorkPackage}_STAGE_COMPLETE verified_payloads=$($updated.Count) eboot=$ExpectedEbootSha256"
