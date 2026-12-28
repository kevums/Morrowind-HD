[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1174-controller-save-ready-focus-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-controller-menu-focus-rpcs3-wp1173.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1174-controller-save-ready-focus-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    'd506ca7af1f1fd0030b67df22cf1b4e36ae7ad705b78392ebfea1a84f42d59af'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1174 requires the exact controller save-ready focus Cell image'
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
    work_package = 'WP-1174-CONTROLLER-SAVE-READY-FOCUS'
    purpose = 'start in-game menu on Return and save controller-generated filenames without automatic OSK'
    in_game_menu_focus_reset = 'return'
    controller_save_focus = 'ok_button'
    automatic_save_osk_allowed = $false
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

Write-Output (('WP1174_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEbootSha256, $manifestHash)
