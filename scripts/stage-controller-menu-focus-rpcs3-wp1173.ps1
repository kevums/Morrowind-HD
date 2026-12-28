[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1173-controller-menu-focus-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-deterministic-main-menu-focus-rpcs3-wp1172.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1173-controller-menu-focus-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    '63b9e28375ba31c042647b0a6316ab36167e6c98dfe828ce81bb19d389550c3e'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1173 requires the exact controller menu-focus Cell image'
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
    work_package = 'WP-1173-CONTROLLER-MENU-FOCUS'
    purpose = 'reset main-menu focus after visibility and route controller A to Save/Load dialog OK'
    focus_assignment_after_visibility = $true
    save_dialog_controller_cursor_disabled = $true
    save_dialog_controller_trace = $true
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

Write-Output (('WP1173_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEbootSha256, $manifestHash)
