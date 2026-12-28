[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1205-1080p-sbs-stereo-rpcs3-v12'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1204-frame-packed-hardware-request-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1205-1080p-sbs-stereo-nativepack-v14\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    '6d457e8eff3cffdd4c41e56b0b72fdc626d9b9ce96db203804fc93aa262daed8'
$expectedBaseEboot = `
    'c8975089071d14ae95c2a227957872830bc55d6d25058ef4cba8cd1553d9c67a'
$expectedEboot = `
    'ac246c5097d421e805a42799a4be2e6fd07df96539b43f129a2fb586bf72d8b7'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1205 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1205 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne `
        'WP-1204-FRAME-PACKED-HARDWARE-REQUEST-CANDIDATE' `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1205 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1205 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1205 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1205 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1205 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1205 stage did not preserve the owner-content junction'
}

$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1205-1080p-side-by-side-request.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1205 request native 1920x1080 side-by-side stereo with two 960x1080 packed eyes.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1205-1080p-side-by-side-request\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1205-1080P-SBS-STEREO-CANDIDATE'
    purpose = 'correct side-by-side output to native 1920x1080 while bounding eye-target memory'
    source_work_package = 'WP-1204-FRAME-PACKED-HARDWARE-REQUEST-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1205-1080p-sbs-stereo-nativepack-v14'
    side_by_side_1080p_request = $true
    side_by_side_display_profile = 4
    side_by_side_surface_width = 1920
    side_by_side_surface_height = 1080
    side_by_side_eye_width = 960
    side_by_side_eye_height = 1080
    side_by_side_target_pairs_per_second = 30
    side_by_side_default_depth_step = 10
    side_by_side_eye_target_bytes = 16588800
    side_by_side_full_eye_target_bytes_avoided = 33177600
    retained_wp1204_sentinel_superseded = $true
    settings_sha256 = $settingsHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_side_by_side_evidence = $false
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

Write-Output (('WP1205_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} sbs_1080p_request=1') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
