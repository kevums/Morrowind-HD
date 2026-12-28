[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1198-visible-water-cadence-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1197-adaptive-object-paging-rpcs3-v3'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1198-visible-water-cadence-nativepack-v1\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    '5f88da590dce7d8c5a83dd1bd5bbec9ea8651c3b5e10cad9a0c7428d122f1ed2'
$expectedBaseEboot = `
    '1a319e265a23c9cd6063adb5103e12b18884af0031857209ee7404043160a6d5'
$expectedEboot = `
    'a311a99923eedd081ed875a0fdaa66067be3a6605bf1c879b31fd7aace96e590'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1198 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1198 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1197-ADAPTIVE-OBJECT-PAGING-CANDIDATE' `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1198 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1198 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1198 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1198 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1198 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1198 stage did not preserve the owner-content junction'
}

$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
foreach ($required in @($settingsPath, $manifestPath, $resultPath, $stagedEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1198 copied stage is incomplete: $required"
    }
}
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1198-visible-water-cadence-candidate.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1198 visible simple-water cadence; local fixture only.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1198-visible-water-cadence-candidate\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1198-visible-water-cadence-candidate.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1198-VISIBLE-WATER-CADENCE-CANDIDATE'
    purpose = 'validate visible simple-water cadence across all PS3 renderer presets'
    source_work_package = 'WP-1197-ADAPTIVE-OBJECT-PAGING-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1198-visible-water-cadence-nativepack-v1'
    visible_water_cadence_enabled = $true
    visible_water_absolute_time = $true
    visible_water_texture_apply_every_traversal = $true
    performance_water_sample_divisor = 4
    balanced_water_sample_divisor = 2
    quality_water_sample_divisor = 1
    settings_sha256 = $settingsHash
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

Write-Output (('WP1198_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} water_divisors=4,2,1') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
