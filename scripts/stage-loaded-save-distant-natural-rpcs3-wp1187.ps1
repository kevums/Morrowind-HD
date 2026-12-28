[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1187-loaded-save-distant-natural-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot `
    'stage-current-renderer-distant-natural-rpcs3-wp1186.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '9169aa3f636317dfeb82353ddf98c8dcc5de49f6362767a5b18e2e2a7702d37c'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1187-loaded-save-exterior-settling-nativepack-v2\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1187 loaded-save settling Cell image drifted'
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
    work_package = 'WP-1187-LOADED-SAVE-DISTANT-NATURAL'
    purpose = 'prove load-lifecycle exterior settling and current WP1120 natural-control residency'
    source_work_package = 'WP-1186-CURRENT-RENDERER-DISTANT-NATURAL'
    eboot_sha256 = $expectedEboot
    loaded_save_exterior_settling_required = $true
    loaded_save_settling_marker = 'OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING'
    load_lifecycle_arm_required = $true
    new_game_arm_allowed = $false
    ordinary_load_route_required = $true
    wp1120_natural_control_required = $true
    exact_wp1182_control_raw_sha256 = '5cdf5c256dd38fd6e7ddea412d4a6f6c62880fc7458a4df47735b37f9e54d49a'
    raw_elf_sha256 = 'fb204879b350f2ba45c71b86781beee260895c07d41cce169c230dca0388acac'
    linked_elf_sha256 = '7516196387d7e849c628354b16df1a390002b226f34576d6541cdd503faf7624'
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

Write-Output (('WP1187_STAGE_COMPLETE output={0} eboot={1} ' +
    'manifest={2}') -f $OutputRoot, $expectedEboot, $manifestHash)
