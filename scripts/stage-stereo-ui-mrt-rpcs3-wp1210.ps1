[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1210-stereo-ui-mrt-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1209-ps3-display-settings-ui-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1210-stereo-ui-mrt-nativepack-v1\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    'bde38e33e84f80581d3bd26a3e46376c36ec916c0ae40b8a2b18082670fbab7f'
$expectedBaseEboot = `
    'ab9c18435a0c6888831a422c94a852d2fd26999c82486602df7780d4a89363d0'
$expectedEboot = `
    'ac6bfcc99c934307c62b33ac2ad78dfab1566493ebc18fe5c6ce733999f06271'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1210 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1210 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package `
        -ne 'WP-1209-PS3-DISPLAY-SETTINGS-UI-CANDIDATE' `
        -or -not [bool]$baseResult.ps3_display_settings_ui `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1210 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1210 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1210 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1210 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1210 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))

$stage = Join-Path $OutputRoot 'stage'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ebootHash -ne $expectedEboot) {
    throw 'WP1210 copied payload identity drifted'
}
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object { $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1210-STEREO-UI-MRT-CANDIDATE'
    purpose = 'submit identical fixed UI to both stereo eye buffers with one RSX MRT draw'
    source_work_package = 'WP-1209-PS3-DISPLAY-SETTINGS-UI-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1210-stereo-ui-mrt-nativepack-v1'
    stereo_ui_mrt = $true
    stereo_ui_world_eye_independence_preserved = $true
    stereo_ui_expected_submission_reduction_fraction = 0.5
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1210_STAGE_COMPLETE output={0} manifest={1} eboot={2}') -f
    $OutputRoot, $manifestHash, $ebootHash)
