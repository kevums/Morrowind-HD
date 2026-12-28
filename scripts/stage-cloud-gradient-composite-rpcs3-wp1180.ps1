[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('control', 'candidate')] [string] $Variant,
    [string] $OutputRoot = '',
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $OutputRoot = Join-Path $PSScriptRoot `
        "..\artifacts\diagnostics\wp1180-cloud-gradient-composite-$Variant-rpcs3"
}
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1180-cloud-gradient-composite-nativepack-v1\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1180 cloud-composition Cell image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$sentinels = [ordered]@{
    'wp961-door-activation.enabled' = `
        "WP1180 arm the existing native-world frame readback for the panorama.`n"
    'wp1054-canonical-name-commit.enabled' = `
        "WP1180 canonical New Game name commit through SDL controller input.`n"
    'wp1055-canonical-race-traversal.enabled' = `
        "WP1180 canonical New Game ship and dock traversal through SDL controller input.`n"
    'wp1059-canonical-race-selection.enabled' = `
        "WP1180 canonical New Game race selection through SDL controller input.`n"
    'wp1061-canonical-class-choice.enabled' = `
        "WP1180 canonical New Game class route through SDL controller input.`n"
    'wp1090-populated-exterior.enabled' = `
        "WP1180 enable bounded populated Seyda Neen activation.`n"
    'wp1092-seyda-neen-panorama.enabled' = `
        "WP1180 enable controller-aimed Seyda Neen panorama readback.`n"
}
if ($Variant -eq 'candidate') {
    $sentinels['wp1180-cloud-gradient-composite.enabled'] = (
        "WP1180 release-disabled per-fragment atmosphere/background " +
        "cloud-composition candidate.`n")
}
$openmwRoot = Join-Path $OutputRoot 'stage\USRDIR\openmw'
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
$manifestLines.AddRange([string[]][IO.File]::ReadAllLines($manifestPath))
$ebootSuffix = '  ./USRDIR/EBOOT.BIN'
for ($index = $manifestLines.Count - 1; $index -ge 0; --$index) {
    if ($manifestLines[$index].EndsWith($ebootSuffix)) {
        $manifestLines.RemoveAt($index)
    }
}
$manifestLines.Add("$expectedEboot$ebootSuffix")
foreach ($sentinel in $sentinels.GetEnumerator()) {
    $suffix = "  ./USRDIR/openmw/$($sentinel.Key)"
    for ($index = $manifestLines.Count - 1; $index -ge 0; --$index) {
        if ($manifestLines[$index].EndsWith($suffix)) {
            $manifestLines.RemoveAt($index)
        }
    }
    $manifestLines.Add("$($sentinelHashes[$sentinel.Key])$suffix")
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$variantUpper = $Variant.ToUpperInvariant()
$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = "WP-1180-CLOUD-GRADIENT-COMPOSITE-$variantUpper"
    purpose = (
        'compare the current X8 source-alpha cloud path with a release-disabled ' +
        'per-fragment reconstruction of the promoted WP1141 atmosphere background')
    source_work_package = 'WP-1179-NATIVE-MENU-NEW-GAME-PANORAMA'
    variant = $Variant
    cell_image_changed = $true
    cell_image_change = (
        'mode-3 cloud shader and RSX sentinel route; identical Cell image in ' +
        'control and candidate stages')
    eboot_sha256 = $expectedEboot
    cloud_gradient_composite_sentinel = ($Variant -eq 'candidate')
    release_default = $false
    comparison_only_sentinel_delta = $true
    authentic_title_menu_required = $true
    title_menu_new_game_input = 'host ViGEm dpad-up then A from seeded Load focus'
    canonical_route_input = (
        'diagnostic-generated SDL controller axes and buttons through the ' +
        'WP1179 dock-departure waypoint, then vanilla dock-guard follow')
    controller_recovery_shortcuts_forbidden = @(
        'direct player position write', 'teleport command', 'engine console')
    canonical_name_commit_required = $true
    canonical_race_traversal_required = $true
    canonical_race_selection_required = $true
    canonical_class_route_required = $true
    bounded_populated_exterior_required = $true
    controller_aimed_panorama_required = $true
    direct_player_position_write = $false
    direct_teleport = $false
    engine_console_used = $false
    sentinel_sha256 = $sentinelHashes
    payload_manifest_sha256 = $manifestHash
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

Write-Output (('WP1180_STAGE_COMPLETE variant={0} output={1} eboot={2} ' +
    'sentinels={3} manifest={4}') -f
    $Variant, $OutputRoot, $expectedEboot, $sentinels.Count, $manifestHash)
