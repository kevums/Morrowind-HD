[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1186-current-renderer-distant-natural-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot 'stage-current-renderer-exterior-rpcs3-wp1185.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$stageRoot = [IO.Path]::GetFullPath((Join-Path $OutputRoot 'stage'))
$openmwRoot = [IO.Path]::GetFullPath((Join-Path $stageRoot 'USRDIR\openmw'))
if (-not $openmwRoot.StartsWith(
        $stageRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe WP1186 sentinel root: $openmwRoot"
}

# WP1120 retains the historical WP1118 filename for binary compatibility.
# In the current EBOOT this selects structures, doors, Bitter Coast trees,
# and terrain rocks, not the superseded WP1118 structure-only classifier.
$sentinelName = 'wp1118-distant-structure-tier.enabled'
$sentinelPath = Join-Path $openmwRoot $sentinelName
[IO.File]::WriteAllText(
    $sentinelPath,
    "WP1186 current WP1120 distant natural-control A/B.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinelPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object { $_ -notmatch "  \./USRDIR/openmw/$([regex]::Escape($sentinelName))$" }))
$manifestLines.Add("$sentinelHash  ./USRDIR/openmw/$sentinelName")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1186-CURRENT-RENDERER-DISTANT-NATURAL'
    purpose = 'same-EBOOT distant natural-control comparison over the WP1185 exterior baseline'
    source_work_package = 'WP-1185-CURRENT-RENDERER-EXTERIOR'
    distant_mode = 'wp1120_natural_control_via_historical_wp1118_sentinel'
    ordinary_mixed_detail_radius = 2048
    distant_activation_radius = 4096
    distant_retirement_radius = 4608
    distant_resident_target = 152
    distant_memory_floor_bytes = 12582912
    distant_structures = $true
    distant_non_marker_doors = $true
    distant_bitter_coast_trees = $true
    distant_terrain_rocks = $true
    distant_ground_cover = $false
    distant_actors = $false
    distant_furniture = $false
    distant_lights = $false
    distant_small_flora = $false
    production_renderer_sentinel_count = 15
    route_sentinel_count = 1
    comparison_sentinel_count = 1
    diagnostic_sentinel_count = 17
    comparison_sentinel = $sentinelName
    comparison_sentinel_sha256 = $sentinelHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    correct_distant_object_rendering_claimed = $false
    physical_ps3_evidence = $false
    hardware_test_requested = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1186_STAGE_COMPLETE output={0} eboot={1} ' +
    'sentinels={2} manifest={3}') -f
    $OutputRoot, $result.eboot_sha256,
    $result.diagnostic_sentinel_count, $manifestHash)
