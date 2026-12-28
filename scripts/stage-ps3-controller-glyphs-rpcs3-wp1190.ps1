[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1190-ps3-controller-glyphs-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-post-chargen-visible-ui-rpcs3-wp1182.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$expectedEboot = `
    '75ffef12b8f0194bc24c0f856304b595b7197166bea51af2287456e48c4e149d'
$sourceEboot = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1190-ps3-controller-glyphs-nativepack-v1\EBOOT.BIN'
$eboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $sourceEboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1190 PS3 controller-glyph Cell image drifted'
}
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifest = [IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) {
        "$expectedEboot  ./USRDIR/EBOOT.BIN"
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
    work_package = 'WP-1190-PS3-CONTROLLER-GLYPHS'
    purpose = 'show PlayStation Cross, Circle, Square, Triangle and PS3-labeled controller glyphs without changing bindings'
    source_work_package = 'WP-1182-POST-CHARGEN-VISIBLE-UI'
    ps3_controller_presentation_required = $true
    ps3_controller_glyph_marker = 'OPENMW_PS3_WP1190_CONTROLLER_GLYPHS'
    bindings_unchanged = $true
    eboot_sha256 = $expectedEboot
    raw_elf_sha256 = '1f0b296fc00109d27f15f54984e4d5729ec3214a4a211e43fdd1447defbd0429'
    linked_elf_sha256 = 'fbbeb7181c659ee61fcb19f10d330dd2db64310d0d3db8a305c0fdf9214a9413'
    opd_size_hex = '280710'
    parked_wp1183_included = $false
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

Write-Output (('WP1190_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $OutputRoot, $expectedEboot, $manifestHash)
