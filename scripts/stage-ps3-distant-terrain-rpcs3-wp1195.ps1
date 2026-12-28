[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1195-ps3-distant-terrain-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1195-bounded-distant-terrain-nativepack-v2\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedEboot = `
    'a0dc5a703af6a1c94f09af866a452484a83b73f1c3fabe60d4d01f210afffa10'
if (-not (Test-Path -LiteralPath $EbootPath -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() `
            -ne $expectedEboot) {
    throw "WP1195 bounded-terrain EBOOT is missing or drifted: $EbootPath"
}
$baseStager = Join-Path $PSScriptRoot `
    'stage-current-land-water-rpcs3-wp1194.ps1'
if (-not (Test-Path -LiteralPath $baseStager -PathType Leaf)) {
    throw "WP1195 base stager is missing: $baseStager"
}

& $baseStager -OutputRoot $OutputRoot
$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
foreach ($required in @($settingsPath, $manifestPath, $resultPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1195 staged input is missing: $required"
    }
}
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$settings = [IO.File]::ReadAllText($settingsPath)
if ([regex]::Matches($settings, '(?m)^viewing distance = 4096\r?$').Count -ne 1) {
    throw 'WP1195 expected exactly one 4096-unit viewing-distance setting'
}
$terrainControlPattern = '(?m)^\[Terrain\]\r?\n' +
    'distant terrain = false\r?\n' +
    'object paging = false\r?\n' +
    'object paging active grid = false\r?$'
if ([regex]::Matches($settings, $terrainControlPattern).Count -ne 1) {
    throw 'WP1195 expected exactly one bounded Terrain control block'
}
$terrainCandidate = @'
[Terrain]
distant terrain = true
lod factor = 0.5
vertex lod mod = -1
composite map level = 8
composite map resolution = 128
max composite geometry size = 8.0
debug chunks = false
object paging = false
object paging active grid = false
water culling = true
'@
$settings = $settings.Replace('viewing distance = 4096',
    'viewing distance = 12288')
$settings = [regex]::Replace(
    $settings, $terrainControlPattern, $terrainCandidate, 1)
[IO.File]::WriteAllText(
    $settingsPath, $settings, [Text.UTF8Encoding]::new($false))
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1195-ps3-distant-terrain-candidate.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1195 terrain-only PS3 quadtree candidate; object paging remains off.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch '  \./USRDIR/config/openmw/settings\.cfg$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1195-ps3-distant-terrain-candidate\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add("$settingsHash  ./USRDIR/config/openmw/settings.cfg")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1195-ps3-distant-terrain-candidate.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1195-PS3-DISTANT-TERRAIN-CANDIDATE'
    purpose = 'test real terrain-only quadtree paging beyond the fixed 3x3 gameplay grid'
    source_work_package = 'WP-1194-CURRENT-LAND-WATER-VISUAL'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1195-bounded-distant-terrain-nativepack-v2'
    bounded_quadtree_minimum_chunk_cells = 1.0
    distant_terrain_enabled = $true
    object_paging_enabled = $false
    object_paging_active_grid_enabled = $false
    base_viewing_distance = 12288
    preset_viewing_distances = [ordered]@{
        performance = 6144
        balanced = 9216
        quality = 12288
    }
    lod_factor = 0.5
    vertex_lod_mod = -1
    composite_map_level = 8
    composite_map_threshold_cells = 256.0
    composite_maps_in_test_view_disabled = $true
    composite_map_resolution = 128
    max_composite_geometry_size = 8.0
    water_culling_enabled = $true
    settings_sha256 = $settingsHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1195_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} distant_terrain=1 object_paging=0 base_view=12288') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
