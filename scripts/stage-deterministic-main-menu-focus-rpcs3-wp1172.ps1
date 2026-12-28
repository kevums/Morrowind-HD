[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1172-deterministic-main-menu-focus-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-native-menu-action-trace-rpcs3-wp1171.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1172-deterministic-main-menu-focus-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    'e0c7f24d6803e444fbb04445a116ca3cfbd7f56ab9efad5ed5f373e3531e6f6f'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1172 requires the exact deterministic main-menu focus Cell image'
}

Copy-Item -LiteralPath $ebootSource `
    -Destination (Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN') -Force
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifest = [IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) {
        "$expectedEbootSha256  ./USRDIR/EBOOT.BIN"
    }
    else {
        $_
    }
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifest, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1172-DETERMINISTIC-MAIN-MENU-FOCUS'
    purpose = 'make every PS3 D-pad menu edge select exactly one visible native menu item'
    deterministic_main_menu_focus = $true
    synthetic_tab_navigation_on_ps3 = $false
    eboot_sha256 = $expectedEbootSha256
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

Write-Output (('WP1172_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEbootSha256, $manifestHash)
