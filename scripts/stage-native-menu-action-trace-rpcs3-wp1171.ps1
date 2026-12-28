[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1171-native-menu-action-trace-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-native-menu-save-reload-rpcs3-wp1170.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1171-native-menu-action-trace-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    'aba133330484e43380125b28b3b40b11e460d6838ab39b8d7bf6f52bb074d33b'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1171 requires the exact native menu action-trace Cell image'
}

$stagedEboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $ebootSource -Destination $stagedEboot -Force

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
    work_package = 'WP-1171-NATIVE-MENU-ACTION-TRACE'
    purpose = 'observe ordinary controller menu routing without guessing focus order'
    native_menu_action_trace = $true
    native_menu_action_trace_schema = 1
    expected_trace_prefix = 'OPENMW_PS3_MENU_ACTION schema=1'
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

Write-Output (('WP1171_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEbootSha256, $manifestHash)
