[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1185-current-renderer-exterior-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot 'stage-post-chargen-visible-ui-rpcs3-wp1182.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$openmwRoot = [IO.Path]::GetFullPath(
    (Join-Path $OutputRoot 'stage\USRDIR\openmw'))
$stageRoot = [IO.Path]::GetFullPath((Join-Path $OutputRoot 'stage'))
if (-not $openmwRoot.StartsWith(
        $stageRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe WP1185 sentinel root: $openmwRoot"
}
Get-ChildItem -LiteralPath $openmwRoot -File -Filter '*.enabled' | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Force
}

$sentinels = [ordered]@{
    'wp800-native-world-readback.enabled' = "WP1185 native exterior readback.`n"
    'wp894-single-player.enabled' = "WP1185 single-player runtime.`n"
    'wp954-direct-defaults.enabled' = "WP1185 installed-title defaults.`n"
    'wp957-graphics-quality.enabled' = "WP1185 accepted graphics profile.`n"
    'wp968-terrain-base-opaque.enabled' = "WP1185 terrain base.`n"
    'wp970-terrain-blend-native.enabled' = "WP1185 first terrain blend.`n"
    'wp976-terrain-blend-second-layer.enabled' = "WP1185 second terrain blend.`n"
    'wp977-terrain-blend-deep-census.enabled' = "WP1185 terrain census.`n"
    'wp1053-osk-container-reservation.enabled' = "WP1185 OSK reservation.`n"
    'wp1060-bounded-resource-cache.enabled' = "WP1185 bounded resource cache.`n"
    'wp1096-ubo-light-bridge.enabled' = "WP1185 UBO light bridge.`n"
    'wp1097-state-stack-ubo-light-bridge.enabled' = "WP1185 state-stack lights.`n"
    'wp1098-leaf-ubo-light-binding.enabled' = "WP1185 per-leaf light binding.`n"
    'wp1099-per-object-sun-handoff.enabled' = "WP1185 per-object sun.`n"
    'wp1134-terrain-blend-third-write-normals.enabled' = "WP1185 third terrain blend.`n"
    'wp961-door-activation.enabled' = "WP1185 load cabin and activate hatch.`n"
}
$sentinelHashes = [ordered]@{}
foreach ($sentinel in $sentinels.GetEnumerator()) {
    $path = Join-Path $openmwRoot $sentinel.Key
    [IO.File]::WriteAllText(
        $path, $sentinel.Value, [Text.UTF8Encoding]::new($false))
    $sentinelHashes[$sentinel.Key] = (Get-FileHash -LiteralPath $path `
        -Algorithm SHA256).Hash.ToLowerInvariant()
}

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object { $_ -notmatch '  \./USRDIR/openmw/[^/]+\.enabled$' }))
foreach ($sentinel in $sentinels.GetEnumerator()) {
    $manifestLines.Add(
        "$($sentinelHashes[$sentinel.Key])  ./USRDIR/openmw/$($sentinel.Key)")
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1185-CURRENT-RENDERER-EXTERIOR'
    purpose = 'capture exact-current water, terrain, and distant objects after ordinary Load and hatch activation'
    source_work_package = 'WP-1182-POST-CHARGEN-VISIBLE-UI'
    eboot_sha256 = '4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f'
    native_menu_action_trace = $true
    authentic_title_menu_required = $true
    controller_load_required = $true
    direct_player_position_write = $false
    direct_teleport = $false
    initial_wp800_readback_retained = $true
    wp961_exterior_readback_required = $true
    renderer_baseline_preserved = $true
    production_renderer_sentinel_count = 15
    route_sentinel_count = 1
    diagnostic_sentinel_count = $sentinels.Count
    sentinel_sha256 = $sentinelHashes
    payload_manifest_sha256 = $manifestHash
    correct_water_rendering_claimed = $false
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

Write-Output (('WP1185_STAGE_COMPLETE output={0} eboot={1} ' +
    'sentinels={2} manifest={3}') -f
    $OutputRoot, $result.eboot_sha256, $sentinels.Count, $manifestHash)
