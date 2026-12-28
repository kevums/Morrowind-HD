[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1188-compact-water-grid-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files',
    [switch] $UseExistingAcceptedStage
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
if (-not $UseExistingAcceptedStage) {
    & (Join-Path $PSScriptRoot `
        'stage-current-renderer-distant-natural-rpcs3-wp1186.ps1') `
        -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot
} elseif (-not (Test-Path -LiteralPath `
        (Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN') -PathType Leaf)) {
    throw 'WP1188 accepted base stage clone is incomplete'
}

$expectedEboot = `
    'a4013814d04481ad172dff6b50fa1fa78cdbfc205d3959d7f1c10fb60d4d81fa'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1188-compact-water-grid-nativepack-v1\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1188 compact-water image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object { $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' }))
$manifestLines.Add("$expectedEboot  ./USRDIR/EBOOT.BIN")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1188-COMPACT-WATER-GRID'
    purpose = 'compare an exact shared-vertex water grid on the accepted loaded-save distant-natural route'
    source_work_package = 'WP-1187-LOADED-SAVE-DISTANT-NATURAL'
    eboot_sha256 = $expectedEboot
    loaded_save_exterior_settling_required = $true
    loaded_save_settling_marker = 'OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING'
    load_lifecycle_arm_required = $true
    new_game_arm_allowed = $false
    ordinary_load_route_required = $true
    wp1120_natural_control_required = $true
    compact_water_grid_required = $true
    compact_water_marker = 'OPENMW_PS3_WP1188_COMPACT_WATER_GRID'
    source_water_vertices = 6400
    compact_water_vertices = 1681
    water_indices = 9600
    source_water_attribute_bytes = 204800
    compact_water_attribute_bytes = 53792
    exact_wp1182_control_raw_sha256 = '5cdf5c256dd38fd6e7ddea412d4a6f6c62880fc7458a4df47735b37f9e54d49a'
    raw_elf_sha256 = 'd5e9290b68318e65131b5377aa6c5e48f5a4efe6c475ccb9bc030aacd7355a5d'
    linked_elf_sha256 = '44cf97f659eebdb98959b4e6dffa6cefefb26e2b8c35a4fc14669e660810dfb1'
    opd_size_hex = '280728'
    parked_wp1183_included = $false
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

Write-Output (('WP1188_STAGE_COMPLETE output={0} eboot={1} ' +
    'manifest={2}') -f $OutputRoot, $expectedEboot, $manifestHash)
