[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1175-owned-main-menu-focus-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
& (Join-Path $PSScriptRoot 'stage-controller-save-ready-focus-rpcs3-wp1174.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1175-owned-main-menu-focus-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1175 requires the exact PS3-owned main-menu focus Cell image'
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
    work_package = 'WP-1175-OWNED-MAIN-MENU-FOCUS'
    purpose = 'isolate PS3 controller navigation from stale MyGUI key-focus restoration'
    ps3_owned_menu_focus = $true
    mygui_key_focus_is_navigation_source = $false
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

Write-Output (('WP1175_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEbootSha256, $manifestHash)
