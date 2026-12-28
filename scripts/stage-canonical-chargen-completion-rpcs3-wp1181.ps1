[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1181-canonical-chargen-completion-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '9f3a24c564f2ba1ef8cc4fa8bfa52383b61f14b02b0aac2d7ce818804de74df6'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1181-canonical-chargen-completion-nativepack-v2\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1181 canonical chargen Cell image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$openmwRoot = [IO.Path]::GetFullPath(
    (Join-Path $OutputRoot 'stage\USRDIR\openmw'))
$stageRoot = [IO.Path]::GetFullPath((Join-Path $OutputRoot 'stage'))
if (-not $openmwRoot.StartsWith(
        $stageRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe WP1181 sentinel root: $openmwRoot"
}
Get-ChildItem -LiteralPath $openmwRoot -File -Filter '*.enabled' | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Force
}

$sentinels = [ordered]@{
    'wp1054-canonical-name-commit.enabled' = `
        "WP1181 canonical New Game name commit through SDL controller input.`n"
    'wp1055-canonical-race-traversal.enabled' = `
        "WP1181 canonical ship and dock traversal through SDL controller input.`n"
    'wp1059-canonical-race-selection.enabled' = `
        "WP1181 canonical race confirmation through SDL controller input.`n"
    'wp1061-canonical-class-choice.enabled' = `
        "WP1181 canonical guard, customs door, and class-NPC route.`n"
    'wp1181-canonical-chargen-completion.enabled' = `
        "WP1181 class, birthsign, review, and post-review input route.`n"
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
    work_package = 'WP-1181-CANONICAL-CHARGEN-COMPLETION'
    purpose = 'prove ordinary controller-driven class, birthsign, review, and bounded post-review input'
    source_work_package = 'WP-1180'
    eboot_sha256 = $expectedEboot
    native_menu_action_trace = $true
    authentic_title_menu_required = $true
    canonical_name_commit_required = $true
    canonical_race_traversal_required = $true
    canonical_race_selection_required = $true
    canonical_class_route_required = $true
    canonical_chargen_completion_required = $true
    post_review_input_required = $true
    direct_player_position_write = $false
    direct_teleport = $false
    direct_class_setter = $false
    direct_birthsign_setter = $false
    direct_gui_callback = $false
    engine_console_used = $false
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

Write-Output (('WP1181_STAGE_COMPLETE output={0} eboot={1} ' +
    'sentinels={2} manifest={3}') -f
    $OutputRoot, $expectedEboot, $sentinels.Count, $manifestHash)
