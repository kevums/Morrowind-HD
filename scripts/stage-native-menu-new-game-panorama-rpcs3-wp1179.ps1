[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1179-native-menu-new-game-panorama-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '563fc8c6afae7c558ff129e27651a7191bd02768660ebffee88623dd68de592d'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1179-new-game-panorama-nativepack-v3\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1179 canonical dock-departure Cell image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$sentinels = [ordered]@{
    'wp961-door-activation.enabled' = `
        "WP1179 arm the existing native-world frame readback for the panorama.`n"
    'wp1054-canonical-name-commit.enabled' = `
        "WP1179 canonical New Game name commit through SDL controller input.`n"
    'wp1055-canonical-race-traversal.enabled' = `
        "WP1179 canonical New Game ship and dock traversal through SDL controller input.`n"
    'wp1059-canonical-race-selection.enabled' = `
        "WP1179 canonical New Game race selection through SDL controller input.`n"
    'wp1061-canonical-class-choice.enabled' = `
        "WP1179 canonical New Game class route through SDL controller input.`n"
    'wp1090-populated-exterior.enabled' = `
        "WP1179 enable bounded populated Seyda Neen activation.`n"
    'wp1092-seyda-neen-panorama.enabled' = `
        "WP1179 enable controller-aimed Seyda Neen panorama readback.`n"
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

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1179-NATIVE-MENU-NEW-GAME-PANORAMA'
    purpose = (
        'validate the repaired current image from authentic title-menu New Game ' +
        'through controller-driven chargen to a structure-bearing Seyda Neen panorama')
    source_work_package = 'WP-1175-OWNED-MAIN-MENU-FOCUS'
    cell_image_changed = $true
    cell_image_change = (
        'ordinary-controller dock-departure waypoint around the current ship collision; ' +
        'adaptive right-stick magnitude for stable panorama yaw convergence')
    eboot_sha256 = $expectedEboot
    authentic_title_menu_required = $true
    title_menu_new_game_input = 'host ViGEm dpad-up then A from seeded Load focus'
    canonical_route_input = (
        'diagnostic-generated SDL controller axes and buttons through a fixed ' +
        'dock-departure waypoint, then vanilla dock-guard follow')
    controller_recovery_shortcuts_forbidden = @(
        'direct player position write', 'teleport command', 'engine console')
    canonical_name_commit_required = $true
    canonical_race_traversal_required = $true
    canonical_race_selection_required = $true
    canonical_class_route_required = $true
    bounded_populated_exterior_required = $true
    controller_aimed_panorama_required = $true
    expected_panorama_trigger_x = -9260
    expected_panorama_look_target = @(-10453, -71858)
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

Write-Output (('WP1179_STAGE_COMPLETE output={0} eboot={1} ' +
    'sentinels={2} manifest={3}') -f
    $OutputRoot, $expectedEboot, $sentinels.Count, $manifestHash)
