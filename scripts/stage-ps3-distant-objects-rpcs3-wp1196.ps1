[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1196-ps3-distant-objects-rpcs3-v2'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1196-bounded-object-paging-nativepack-v2\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedEboot = `
    '29451258397cb08e18214af34aab9ae1df14bd81f98f91f58fe19079835ee8d2'
if (-not (Test-Path -LiteralPath $EbootPath -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw "WP1196 bounded-object EBOOT is missing or drifted: $EbootPath"
}
$baseStager = Join-Path $PSScriptRoot `
    'stage-current-land-water-rpcs3-wp1194.ps1'
& $baseStager -OutputRoot $OutputRoot

$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
foreach ($required in @($settingsPath, $manifestPath, $resultPath, $stagedEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1196 staged input is missing: $required"
    }
}
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$settings = [IO.File]::ReadAllText($settingsPath)
if ([regex]::Matches($settings, '(?m)^viewing distance = 4096\r?$').Count -ne 1) {
    throw 'WP1196 expected exactly one 4096-unit viewing-distance setting'
}
$terrainControlPattern = '(?m)^\[Terrain\]\r?\n' +
    'distant terrain = false\r?\n' +
    'object paging = false\r?\n' +
    'object paging active grid = false\r?$'
if ([regex]::Matches($settings, $terrainControlPattern).Count -ne 1) {
    throw 'WP1196 expected exactly one bounded Terrain control block'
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
object paging = true
object paging active grid = false
object paging merge factor = 250
object paging min size = 0.02
object paging min size merge factor = 1.0
object paging min size cost multiplier = 25
water culling = true
'@
$settings = $settings.Replace('viewing distance = 4096',
    'viewing distance = 16384')
$settings = [regex]::Replace(
    $settings, $terrainControlPattern, $terrainCandidate, 1)
[IO.File]::WriteAllText(
    $settingsPath, $settings, [Text.UTF8Encoding]::new($false))
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1196-ps3-distant-objects-candidate.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1196 bounded PS3 distant-object paging candidate; local fixture only.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch '  \./USRDIR/config/openmw/settings\.cfg$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1196-ps3-distant-objects-candidate\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add("$settingsHash  ./USRDIR/config/openmw/settings.cfg")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1196-ps3-distant-objects-candidate.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1196-PS3-DISTANT-OBJECTS-CANDIDATE'
    purpose = 'test real non-active-grid object paging with PS3 per-chunk budgets'
    source_work_package = 'WP-1195-PS3-DISTANT-TERRAIN-HARDWARE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1196-bounded-object-paging-nativepack-v2'
    distant_terrain_enabled = $true
    object_paging_enabled = $true
    object_paging_active_grid_enabled = $false
    base_viewing_distance = 16384
    preset_viewing_distances = [ordered]@{
        performance = 8192
        balanced = 12288
        quality = 16384
    }
    lod_factor = 0.5
    vertex_lod_mod = -1
    composite_maps_enabled = $false
    object_paging_merge_factor = 250
    object_paging_min_size = 0.02
    object_paging_min_size_merge_factor = 1.0
    object_paging_min_size_cost_multiplier = 25
    maximum_candidate_refs_per_chunk = 256
    maximum_instances_per_chunk = 64
    maximum_templates_per_chunk = 32
    maximum_vertex_instances_per_chunk = 131072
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

Write-Output (('WP1196_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} distant_terrain=1 object_paging=1 ' +
    'active_grid_paging=0 base_view=16384') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
