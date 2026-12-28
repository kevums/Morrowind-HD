[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1177-native-menu-exterior-readback-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$sentinelPath = Join-Path $OutputRoot `
    'stage\USRDIR\openmw\wp961-door-activation.enabled'
$sentinelText = "WP1177 retained native-menu exterior readback through controller Activate.`n"
[IO.File]::WriteAllText(
    $sentinelPath, $sentinelText, [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinelPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]][IO.File]::ReadAllLines($manifestPath))
$sentinelEntry = "$sentinelHash  ./USRDIR/openmw/wp961-door-activation.enabled"
$insertIndex = $manifestLines.Count
for ($index = 0; $index -lt $manifestLines.Count; ++$index) {
    if ($manifestLines[$index].EndsWith(
            '  ./USRDIR/openmw/wp961-door-activation.enabled')) {
        $insertIndex = $index
        $manifestLines.RemoveAt($index)
        break
    }
}
$manifestLines.Insert($insertIndex, $sentinelEntry)
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1177-NATIVE-MENU-EXTERIOR-READBACK'
    purpose = (
        'retain native readback memory across the loaded cabin and capture ' +
        'the first settled exterior frame after controller Activate')
    cell_image_changed = $false
    source_work_package = 'WP-1175-OWNED-MAIN-MENU-FOCUS'
    source_wp1176_cabin_gate = `
        'reports/renderer/wp1176-delayed-native-menu-load-readback.json'
    eboot_sha256 = `
        '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22'
    authentic_title_menu_required = $true
    controller_load_required = $true
    door_activation_route = 'SDL controller button through OpenMW input action 9'
    direct_player_position_write = $false
    direct_teleport = $false
    initial_wp800_readback_retained = $true
    wp961_exterior_readback_required = $true
    door_activation_sentinel_sha256 = $sentinelHash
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

Write-Output (('WP1177_STAGE_COMPLETE output={0} eboot={1} ' +
    'door_sentinel={2} manifest={3}') -f
    $OutputRoot, $result.eboot_sha256, $sentinelHash, $manifestHash)
