[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1176-delayed-native-menu-load-readback-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-owned-main-menu-focus-rpcs3-wp1175.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$sentinelPath = Join-Path $OutputRoot `
    'stage\USRDIR\openmw\wp1052-canonical-new-game.enabled'
$sentinelText = "WP1176 delayed native-menu Load readback after 120 presented frames.`n"
[IO.File]::WriteAllText(
    $sentinelPath, $sentinelText, [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinelPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]][IO.File]::ReadAllLines($manifestPath))
$sentinelEntry = "$sentinelHash  ./USRDIR/openmw/wp1052-canonical-new-game.enabled"
$existingIndex = -1
for ($index = 0; $index -lt $manifestLines.Count; ++$index) {
    if ($manifestLines[$index].EndsWith(
            '  ./USRDIR/openmw/wp1052-canonical-new-game.enabled')) {
        $existingIndex = $index
        break
    }
}
if ($existingIndex -ge 0) {
    $manifestLines[$existingIndex] = $sentinelEntry
}
else {
    $insertIndex = $manifestLines.Count
    for ($index = 0; $index -lt $manifestLines.Count; ++$index) {
        if ($manifestLines[$index] -match `
                '  \./USRDIR/openmw/wp800-native-world-readback\.enabled$') {
            $insertIndex = $index
            break
        }
    }
    $manifestLines.Insert($insertIndex, $sentinelEntry)
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1176-DELAYED-NATIVE-MENU-LOAD-READBACK'
    purpose = (
        'separate the first loaded-frame fade from persistent world-output ' +
        'failure on the exact WP1175 image')
    source_work_package = 'WP-1175-OWNED-MAIN-MENU-FOCUS'
    eboot_sha256 = `
        '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22'
    authentic_title_menu_required = $true
    controller_load_required = $true
    canonical_readback_delay_frames = 120
    early_readback_is_acceptance_evidence = $false
    delayed_readback_sentinel_sha256 = $sentinelHash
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

Write-Output (('WP1176_STAGE_COMPLETE output={0} eboot={1} delay={2} ' +
    'sentinel={3} manifest={4}') -f
    $OutputRoot, $result.eboot_sha256,
    $result.canonical_readback_delay_frames, $sentinelHash, $manifestHash)
