[CmdletBinding()]
param([Parameter(Mandatory = $true)] [string] $StageRoot)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$artifactRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics')) + [IO.Path]::DirectorySeparatorChar
if (-not $StageRoot.StartsWith($artifactRoot, [StringComparison]::OrdinalIgnoreCase)) { throw 'Expected a local diagnostic stage' }
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$resultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$identity = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1348-NEARBY-TOWN' -or $identity.startup_script_sha256 -ne '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f' -or -not $identity.later_scene_capture_requested -or -not $identity.equipped_weapon_fixture) { throw 'Expected the equipped north-facing WP1348 fixture' }
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Stage manifest changed' }
$rows = [IO.File]::ReadAllLines($manifestPath)
if ($rows.Count -ne 411) { throw 'Expected 411 payloads including startup memory probe' }
$payloadRoot = [IO.Path]::GetFullPath((Join-Path $StageRoot 'stage')) + [IO.Path]::DirectorySeparatorChar
foreach ($row in $rows) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid payload row' }
    $expected = $Matches[1]
    $path = [IO.Path]::GetFullPath((Join-Path $payloadRoot $Matches[2]))
    if (-not $path.StartsWith($payloadRoot, [StringComparison]::OrdinalIgnoreCase) -or (Hash-File $path) -ne $expected) { throw 'Payload changed or escaped stage' }
}
$relative = 'USRDIR/openmw/wp1310-seyda-neen-startup.txt'
$fixtureRelative = 'tests/fixtures/wp1348-seyda-neen-southeast-hands.txt'
$fixture = Join-Path $PSScriptRoot "../$fixtureRelative"
$oldFixture = Join-Path $PSScriptRoot '../tests/fixtures/wp1330-seyda-neen-street-hands.txt'
$text = [IO.File]::ReadAllText($fixture).Replace("`r`n", "`n")
$oldText = [IO.File]::ReadAllText($oldFixture).Replace("`r`n", "`n")
if ($text.Replace("player->SetAngle z 135`n", '') -ne $oldText) { throw 'Only the explicit camera yaw may change' }
Copy-Item -LiteralPath $fixture -Destination (Join-Path $payloadRoot $relative)
$fixtureHash = Hash-File (Join-Path $payloadRoot $relative)
$updated = @($rows | ForEach-Object { if ($_.EndsWith("  ./$relative")) { "$fixtureHash  ./$relative" } else { $_ } })
[IO.File]::WriteAllLines($manifestPath, $updated, [Text.UTF8Encoding]::new($false))
$updates = [ordered]@{
    fixture_variant = 'WP1348 same player position and equipped Iron Dagger, camera yaw 135 degrees southeast'
    fixture_source = $fixtureRelative
    startup_script_sha256 = $fixtureHash
    player_camera_yaw_degrees = 135
    player_position_unchanged = $true
    camera_yaw_only_fixture_change = $true
    yaw_units_source = 'OpenMW mwscript/transformationextensions.cpp OpSetAngle uses osg::DegreesToRadians'
    payload_manifest_sha256 = Hash-File $manifestPath
    street_view_visually_verified = $false
    frame_cost_validated = $false
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText($resultPath, ($identity | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
"WP1348_SOUTHEAST_STAGED yaw_degrees=135 position_unchanged=1 payloads=411 fixture_sha256=$fixtureHash"
