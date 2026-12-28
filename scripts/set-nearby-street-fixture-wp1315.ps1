[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [ValidatePattern('^WP-[0-9]+$')] [string] $WorkPackage = 'WP-1315',
    [switch] $IncludeRawGlass,
    [switch] $FreezeAI,
    [switch] $CaptureLaterScene,
    [switch] $EquipIronDagger
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($IncludeRawGlass -and $FreezeAI) { throw 'Select only one additional street diagnostic variant' }
if ($CaptureLaterScene -and ($IncludeRawGlass -or $FreezeAI)) { throw 'Later scene capture requires the unchanged street fixture' }
if ($EquipIronDagger -and ($IncludeRawGlass -or $FreezeAI)) { throw 'Equipped hands require the ordinary street scene' }
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$artifactRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics/'))
if (-not $StageRoot.StartsWith($artifactRoot, [StringComparison]::OrdinalIgnoreCase)) { throw 'Expected a local diagnostic stage' }
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$resultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$identity = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne ($WorkPackage + '-NEARBY-TOWN') -or $identity.startup_script_sha256 -ne '24c15b4c4282227a147601ba5f4c01c69e7ef57798f53b003ca505708aa5802e') { throw 'Expected a fresh candidate stage with the original town fixture' }
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Stage manifest changed' }
$rows = [IO.File]::ReadAllLines($manifestPath)
foreach ($row in $rows) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid manifest row' }
    if ((Hash-File (Join-Path $StageRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Stage payload changed' }
}
$relative = 'USRDIR/openmw/wp1310-seyda-neen-startup.txt'
$fixtureRelative = if ($EquipIronDagger) { 'tests/fixtures/wp1330-seyda-neen-street-hands.txt' } elseif ($FreezeAI) { 'tests/fixtures/wp1316-seyda-neen-street-static-ai.txt' } elseif ($IncludeRawGlass) { 'tests/fixtures/wp1315-seyda-neen-alpha.txt' } else { 'tests/fixtures/wp1315-seyda-neen-street.txt' }
$fixture = Join-Path $PSScriptRoot "../$fixtureRelative"
$destination = Join-Path $StageRoot "stage/$relative"
Copy-Item -LiteralPath $fixture -Destination $destination
$fixtureSha = Hash-File $destination
$rows = @($rows | ForEach-Object { if ($_.EndsWith("  ./$relative")) { "$fixtureSha  ./$relative" } else { $_ } })
$laterRelative = 'USRDIR/openmw/wp1324-later-scene-capture.enabled'
if ($CaptureLaterScene) {
    $laterPath = Join-Path $StageRoot "stage/$laterRelative"
    if (Test-Path -LiteralPath $laterPath) { throw 'Later-capture sentinel already exists' }
    [IO.File]::WriteAllBytes($laterPath, [Text.Encoding]::ASCII.GetBytes("WP1324`n"))
    $rows += "$(Hash-File $laterPath)  ./$laterRelative"
}
[IO.File]::WriteAllLines($manifestPath, $rows, [Text.UTF8Encoding]::new($false))
$updates = [ordered]@{
    fixture_variant = if ($EquipIronDagger) { 'WP1330 Seyda Neen street with an equipped original Iron Dagger; controller draw required' } elseif ($FreezeAI) { 'WP1316 Seyda Neen street; startup ToggleAI requested to isolate actor-retirement effects' } elseif ($IncludeRawGlass) { 'WP1315 Seyda Neen street with one enlarged original Raw Glass reference for alpha-path coverage' } else { 'WP1315 Seyda Neen street; north-facing, outside the barrel tutorial trigger' }
    fixture_source = $fixtureRelative
    startup_script_sha256 = $fixtureSha
    player_start = @(-11300, -70950, 350, 0)
    actor_fixture = [ordered]@{ id='fargoth'; enabled=$true; rotation_minutes=10800; position=@(-11300, -70400, 300) }
    changed_payloads = @($identity.changed_payloads) + @($relative) + $(if ($CaptureLaterScene) { @($laterRelative) } else { @() })
    payload_manifest_sha256 = Hash-File $manifestPath
    original_wp1310_view_unchanged = $false
    street_view_visually_verified = $false
    frame_cost_validated = $false
    raw_glass_alpha_fixture = [bool]$IncludeRawGlass
    ai_freeze_requested = [bool]$FreezeAI
    ai_freeze_runtime_verified = $false
    later_scene_capture_requested = [bool]$CaptureLaterScene
    equipped_weapon_fixture = [bool]$EquipIronDagger
}
if ($IncludeRawGlass) {
    $updates.raw_glass_reference = [ordered]@{ id='ingred_raw_glass_01'; position=@(-11380,-70650,430); scale=6; archive_mesh_sha256='8707c2401259bf45e2971ea369d9ce1a5881025ab9bdf077543ccdb75e9c947b'; visibility_verified=$false }
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText($resultPath, ($identity | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "WP1315_STREET_FIXTURE_STAGED sha256=$fixtureSha payloads=$($rows.Count)"
