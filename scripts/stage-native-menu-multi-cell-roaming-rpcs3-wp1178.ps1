[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1178-native-menu-multi-cell-roaming-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot `
    'stage-native-menu-exterior-readback-rpcs3-wp1177.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$sentinelPath = Join-Path $OutputRoot `
    'stage\USRDIR\openmw\wp965-multi-cell-roaming.enabled'
$sentinelText = "WP1178 current-image multi-cell roaming through SDL left-stick axes.`n"
[IO.File]::WriteAllText(
    $sentinelPath, $sentinelText, [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinelPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]][IO.File]::ReadAllLines($manifestPath))
$entry = "$sentinelHash  ./USRDIR/openmw/wp965-multi-cell-roaming.enabled"
$existingIndex = -1
for ($index = 0; $index -lt $manifestLines.Count; ++$index) {
    if ($manifestLines[$index].EndsWith(
            '  ./USRDIR/openmw/wp965-multi-cell-roaming.enabled')) {
        $existingIndex = $index
        break
    }
}
if ($existingIndex -ge 0) {
    $manifestLines[$existingIndex] = $entry
}
else {
    $manifestLines.Add($entry)
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1178-NATIVE-MENU-MULTI-CELL-ROAMING'
    purpose = (
        'run the authentic title-menu Load and hatch route, cross one ' +
        'exterior cell boundary with left-stick input, and return')
    cell_image_changed = $false
    source_work_package = 'WP-1177-NATIVE-MENU-EXTERIOR-READBACK'
    eboot_sha256 = `
        '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22'
    roaming_route = 'SDL controller left-stick X through OpenMW movement'
    outbound_cell = '15,4'
    return_cell = '16,4'
    direct_player_position_write = $false
    direct_teleport = $false
    engine_console_used = $false
    multi_cell_roaming_sentinel_sha256 = $sentinelHash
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

Write-Output (('WP1178_STAGE_COMPLETE output={0} eboot={1} ' +
    'roaming_sentinel={2} manifest={3}') -f
    $OutputRoot, $result.eboot_sha256, $sentinelHash, $manifestHash)
