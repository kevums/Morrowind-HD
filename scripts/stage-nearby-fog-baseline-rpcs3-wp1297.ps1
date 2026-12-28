[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1297-nearby-fog-baseline-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1296-dialogue-handoff-production-rpcs3-v1')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$expectedEboot = '8b5292296f4b84402fae3d20289d4cc6700602e789072c207de410a186b3ea26'
$baseManifestHash = '537be8d3f42678f7a356d9f7e11227ffb8d93550436a028c1f0a4d2b4e654672'
if ((Hash-File (Join-Path $BaseRoot 'result.json')) -ne '08cceb7ff3b6790f4272deb12c47fb66bad31eaf9612d12aeae0744165eb1a1e' `
        -or (Hash-File (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS')) -ne $baseManifestHash `
        -or (Hash-File (Join-Path $BaseRoot 'stage/USRDIR/EBOOT.BIN')) -ne $expectedEboot) {
    throw 'WP1297 full-GOTY candidate identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw 'WP1297 output must be new' }
$base = Get-Content (Join-Path $BaseRoot 'result.json') -Raw | ConvertFrom-Json
$manifest = [IO.File]::ReadAllLines((Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'))
foreach ($line in $manifest) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid base manifest row' }
    if ((Hash-File (Join-Path $BaseRoot "stage/$($Matches[2])")) -ne $Matches[1]) {
        throw "WP1297 base payload drifted: $line"
    }
}
$linkRelative = 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$sourceLink = Get-Item -LiteralPath (Join-Path $BaseRoot $linkRelative) -Force
if ($sourceLink.LinkType -ne 'Junction' -or @($sourceLink.Target).Count -ne 1) {
    throw 'WP1297 requires the existing owner-content junction'
}
foreach ($identity in $base.owned_content_file_identities) {
    if ((Hash-File (Join-Path $sourceLink.FullName $identity.name)) -ne $identity.sha256) {
        throw "Owner content changed: $($identity.name)"
    }
}
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1297 copy failed: $LASTEXITCODE" }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$sourceLink.Target))
$relativeSettings = 'USRDIR/config/openmw/settings.cfg'
$settingsPath = Join-Path $OutputRoot "stage/$relativeSettings"
$settings = [IO.File]::ReadAllText($settingsPath)
foreach ($pair in @(@('viewing distance','16384','4096'), @('distant terrain','true','false'), @('object paging','true','false'))) {
    $pattern = '(?m)^' + [regex]::Escape($pair[0]) + ' = ' + $pair[1] + '\r?$'
    if ([regex]::Matches($settings,$pattern).Count -ne 1) { throw "Unexpected settings: $($pair[0])" }
    $settings = [regex]::Replace($settings,$pattern,($pair[0] + ' = ' + $pair[2]))
}
if ($settings -match '(?m)^\[(Fog|Groundcover)\]') { throw 'Unexpected existing fog/groundcover override' }
# Standard weather-dependent fog ends at the camera far plane. Fog is shading;
# the far-plane frustum and disabled paging provide the visibility/work limit.
$settings = $settings.TrimEnd() + "`n`n[Fog]`nuse distant fog = false`nradial fog = false`nexponential fog = false`n`n[Groundcover]`nenabled = false`n"
[IO.File]::WriteAllText($settingsPath,$settings,[Text.UTF8Encoding]::new($false))
$settingsHash = Hash-File $settingsPath
$updatedManifest = foreach ($line in $manifest) {
    if ($line.EndsWith("  ./$relativeSettings")) { "$settingsHash  ./$relativeSettings" } else { $line }
}
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
[IO.File]::WriteAllLines($manifestPath,$updatedManifest,[Text.UTF8Encoding]::new($false))
foreach ($line in $updatedManifest) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$' `
            -or (Hash-File (Join-Path $OutputRoot "stage/$($Matches[2])")) -ne $Matches[1]) {
        throw "WP1297 copied payload failed verification: $line"
    }
}
$updates = [ordered]@{
    work_package = 'WP-1297-NEARBY-FOG-BASELINE'
    purpose = 'Nearby scene diagnostic: full GOTY, 4096 camera distance, standard fog, distant terrain/object paging off'
    source_work_package = 'WP-1296-DIALOGUE-HANDOFF-PRODUCTION-CANDIDATE'
    source_runtime_accepted = $false
    source_payload_manifest_sha256 = $baseManifestHash
    payload_manifest_sha256 = Hash-File $manifestPath
    settings_sha256 = $settingsHash
    eboot_unchanged = $true
    changed_payloads = @($relativeSettings)
    candidate_viewing_distance = 4096
    distant_terrain_enabled = $false
    object_paging_enabled = $false
    groundcover_enabled = $false
    standard_view_distance_fog = $true
    nearby_baseline_fixture = $true
    required_display_profile = '720p60'
    required_graphics_quality = 'Balanced'
    owned_game_data_copied = $false
    production_baseline_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    all_nearby_render_categories_validated = $false
    frame_cost_validated = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $base | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'),($base|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1297_STAGE_COMPLETE verified_payloads=$($updatedManifest.Count) settings=$settingsHash eboot=$expectedEboot"
