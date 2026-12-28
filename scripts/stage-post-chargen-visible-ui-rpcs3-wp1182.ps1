[CmdletBinding()]
param(
    [string] $OutputRoot = '',
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $OutputRoot = Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1182-post-chargen-visible-ui-rpcs3-v4'
}
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1182-post-chargen-visible-ui-nativepack-v4\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1182 post-chargen visible-UI Cell image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$openmwRoot = [IO.Path]::GetFullPath(
    (Join-Path $OutputRoot 'stage\USRDIR\openmw'))
$stageRoot = [IO.Path]::GetFullPath((Join-Path $OutputRoot 'stage'))
if (-not $openmwRoot.StartsWith(
        $stageRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe WP1182 sentinel root: $openmwRoot"
}
Get-ChildItem -LiteralPath $openmwRoot -File -Filter '*.enabled' | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Force
}

$sentinels = [ordered]@{
    'wp800-native-world-readback.enabled' = `
        "WP1182 retains the accepted native-world readback capability.`n"
    'wp894-single-player.enabled' = `
        "WP1182 remains on the accepted single-player-first runtime path.`n"
    'wp954-direct-defaults.enabled' = `
        "WP1182 retains the accepted installed-title defaults route.`n"
    'wp957-graphics-quality.enabled' = `
        "WP1182 retains the accepted PS3 graphics-quality profile.`n"
    'wp968-terrain-base-opaque.enabled' = `
        "WP1182 retains the accepted native terrain-base program.`n"
    'wp970-terrain-blend-native.enabled' = `
        "WP1182 retains the accepted first native terrain-blend layer.`n"
    'wp976-terrain-blend-second-layer.enabled' = `
        "WP1182 retains the accepted second terrain-blend layer.`n"
    'wp977-terrain-blend-deep-census.enabled' = `
        "WP1182 retains the accepted bounded deep-layer classification.`n"
    'wp1053-osk-container-reservation.enabled' = `
        "WP1182 retains the accepted bounded OSK container reservation.`n"
    'wp1060-bounded-resource-cache.enabled' = `
        "WP1182 retains the accepted bounded resource-cache profile.`n"
    'wp1096-ubo-light-bridge.enabled' = `
        "WP1182 retains the accepted UBO light bridge.`n"
    'wp1097-state-stack-ubo-light-bridge.enabled' = `
        "WP1182 retains the accepted state-stack UBO light bridge.`n"
    'wp1098-leaf-ubo-light-binding.enabled' = `
        "WP1182 retains the accepted per-leaf UBO light binding.`n"
    'wp1099-per-object-sun-handoff.enabled' = `
        "WP1182 retains the accepted per-object sun handoff.`n"
    'wp1134-terrain-blend-third-write-normals.enabled' = `
        "WP1182 retains the accepted write-normals third terrain layer.`n"
    'wp1054-canonical-name-commit.enabled' = `
        "WP1182 canonical New Game name commit through SDL controller input.`n"
    'wp1055-canonical-race-traversal.enabled' = `
        "WP1182 canonical ship and dock traversal through SDL controller input.`n"
    'wp1059-canonical-race-selection.enabled' = `
        "WP1182 canonical race confirmation through SDL controller input.`n"
    'wp1061-canonical-class-choice.enabled' = `
        "WP1182 canonical guard, customs door, and class-NPC route.`n"
    'wp1181-canonical-chargen-completion.enabled' = `
        "WP1182 reuses the accepted WP1181 chargen and movement route.`n"
    'wp1182-post-chargen-visible-ui.enabled' = `
        "WP1182 inventory open, close, and final native readback route.`n"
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
    Where-Object {
        -not $_.EndsWith('  ./USRDIR/EBOOT.BIN') -and
        $_ -notmatch '  \./USRDIR/openmw/[^/]+\.enabled$'
    }))
$manifestLines.Add("$expectedEboot  ./USRDIR/EBOOT.BIN")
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
    work_package = 'WP-1182-POST-CHARGEN-VISIBLE-UI'
    purpose = 'combine accepted chargen movement with ordinary inventory open-close and a final native framebuffer'
    source_work_package = 'WP-1181'
    eboot_sha256 = $expectedEboot
    native_menu_action_trace = $true
    authentic_title_menu_required = $true
    canonical_name_commit_required = $true
    canonical_race_traversal_required = $true
    canonical_race_selection_required = $true
    canonical_class_route_required = $true
    canonical_chargen_completion_required = $true
    post_review_input_required = $true
    post_chargen_inventory_open_close_required = $true
    final_native_readback_required = $true
    direct_player_position_write = $false
    direct_teleport = $false
    direct_class_setter = $false
    direct_birthsign_setter = $false
    direct_gui_callback = $false
    engine_console_used = $false
    production_renderer_sentinel_count = 15
    renderer_baseline_preserved = $true
    diagnostic_sentinel_count = $sentinels.Count
    sentinel_sha256 = $sentinelHashes
    payload_manifest_sha256 = $manifestHash
    single_player_first = $true
    tes3mp_session_layer_compiled = $false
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

Write-Output (('WP1182_STAGE_COMPLETE output={0} eboot={1} ' +
    'sentinels={2} manifest={3}') -f
    $OutputRoot, $expectedEboot, $sentinels.Count, $manifestHash)
