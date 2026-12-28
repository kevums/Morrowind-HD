[CmdletBinding()]
param(
    [string] $SourcePackage = (Join-Path $PSScriptRoot `
        '..\artifacts\updates\wp1166-v1.97-single-content-config-hardware\openmw-ps3-wp1166-v1.97-single-content-config-hardware-update.gnpdrm.pkg'),
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\milestones\wp1166-v1.97-physical-menu-gameplay-baseline')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourcePackage = [IO.Path]::GetFullPath($SourcePackage)
$sourceRoot = Split-Path -Parent $sourcePackage
$outputRoot = [IO.Path]::GetFullPath($OutputRoot)
$allowedRoot = [IO.Path]::GetFullPath(
    (Join-Path $repoRoot 'artifacts\milestones')) +
    [IO.Path]::DirectorySeparatorChar
if (-not $outputRoot.StartsWith(
        $allowedRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "WP1166 milestone output escaped artifacts/milestones: $outputRoot"
}
if (Test-Path -LiteralPath $outputRoot) {
    throw "WP1166 milestone already exists: $outputRoot"
}

$expectedPackageBytes = 26479024
$expectedPackageSha256 = `
    '47467c599b8b5c5255eaf1ed557ffedbce7f9c76c844e1fcc649be333c17b30d'
$sourceIdentity = Get-Item -LiteralPath $sourcePackage
$sourceHash = (Get-FileHash -LiteralPath $sourcePackage `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($sourceIdentity.Length -ne $expectedPackageBytes `
        -or $sourceHash -ne $expectedPackageSha256) {
    throw 'WP1166 source installer identity drifted'
}

$provenance = @(
    'PAYLOAD-SHA256SUMS',
    'PACKAGE-VERIFICATION.json',
    'PACKAGE-CONTENTS.txt'
)
foreach ($name in $provenance) {
    if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot $name) `
            -PathType Leaf)) {
        throw "WP1166 package provenance is incomplete: $name"
    }
}

New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
$installerName = `
    'openmw-ps3-wp1166-v1.97-physical-menu-gameplay-milestone.gnpdrm.pkg'
$installer = Join-Path $outputRoot $installerName
Copy-Item -LiteralPath $sourcePackage -Destination $installer
foreach ($name in $provenance) {
    Copy-Item -LiteralPath (Join-Path $sourceRoot $name) `
        -Destination (Join-Path $outputRoot $name)
}

$milestone = [ordered]@{
    schema_version = 1
    milestone = 'WP1166-v1.97-physical-menu-gameplay-baseline'
    established = '2026-08-30'
    title_id = 'OMWP00010'
    version = '01.97'
    installer = $installerName
    installer_bytes = $expectedPackageBytes
    installer_sha256 = $expectedPackageSha256
    installer_identical_to_wp1166_validated_update = $true
    native_openmw_menu_observed_on_physical_ps3 = $true
    title_audio_observed_on_physical_ps3 = $true
    new_game_reached_imperial_prison_ship_load = $true
    load_route_reached_gameplay_loop = $true
    physical_controller_interaction_before_crash = $true
    correctly_rendered_in_game_geometry_observed = $false
    magenta_rendering_defect_open = $true
    native_ui_backend_rejected_status_9_open = $true
    native_ui_status_9_name = 'BackendRejected'
    single_player_fully_functional = $false
    tes3mp_tested = $false
    new_game_evidence = (
        'reports/runtime/wp1166-v1.97-hardware-new-game-magenta-0001')
    load_crash_evidence = (
        'reports/runtime/wp1166-v1.97-hardware-load-input-crash-0002')
}
$milestonePath = Join-Path $outputRoot 'MILESTONE.json'
[IO.File]::WriteAllText(
    $milestonePath,
    ($milestone | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

$sumFiles = @(
    $installerName,
    'PAYLOAD-SHA256SUMS',
    'PACKAGE-VERIFICATION.json',
    'PACKAGE-CONTENTS.txt',
    'MILESTONE.json'
)
$sumLines = foreach ($name in $sumFiles) {
    $path = Join-Path $outputRoot $name
    $hash = (Get-FileHash -LiteralPath $path `
        -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  ./$name"
}
[IO.File]::WriteAllLines(
    (Join-Path $outputRoot 'SHA256SUMS'),
    $sumLines,
    [Text.UTF8Encoding]::new($false))

$archivedHash = (Get-FileHash -LiteralPath $installer `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ((Get-Item -LiteralPath $installer).Length -ne $expectedPackageBytes `
        -or $archivedHash -ne $expectedPackageSha256) {
    throw 'WP1166 milestone installer copy drifted'
}

Write-Output (('WP1166_MILESTONE_COMPLETE installer={0} bytes={1} ' +
    'sha256={2}') -f $installer, $expectedPackageBytes, $archivedHash)
