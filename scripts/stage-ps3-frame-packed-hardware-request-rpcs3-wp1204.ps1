[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1204-frame-packed-hardware-request-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1203-profile-scaled-water-drift-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1204-frame-packed-hardware-request-nativepack-v2\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    'f244691dec3ffd4d86e7a6370aaa1639a387fc5c30f99b700e0430c9db14aeff'
$expectedBaseEboot = `
    'd8016b0c193022b423d688e2530fde033b816ba81cfff3f9f49f552459ee01e3'
$expectedEboot = `
    'c8975089071d14ae95c2a227957872830bc55d6d25058ef4cba8cd1553d9c67a'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1204 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1204 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1203-PROFILE-SCALED-WATER-DRIFT-CANDIDATE' `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1204 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1204 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1204 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1204 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1204 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1204 stage did not preserve the owner-content junction'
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
    'USRDIR\openmw\wp1204-frame-packed-hardware-request.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1204 request true HDMI 720p frame-packed stereo; fall back safely if unavailable.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1204-frame-packed-hardware-request\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1204-FRAME-PACKED-HARDWARE-REQUEST-CANDIDATE'
    purpose = 'request true HDMI 720p frame-packed stereo with safe unavailable fallback'
    source_work_package = 'WP-1203-PROFILE-SCALED-WATER-DRIFT-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1204-frame-packed-hardware-request-nativepack-v2'
    frame_packed_hardware_request = $true
    frame_packed_display_profile = 2
    frame_packed_surface_width = 1280
    frame_packed_surface_height = 1470
    frame_packed_eye_width = 1280
    frame_packed_eye_height = 720
    frame_packed_blanking_y = 720
    frame_packed_blanking_height = 30
    frame_packed_target_pairs_per_second = 30
    frame_packed_default_depth_step = 10
    frame_packed_unavailable_fallback = '720p_mono'
    settings_sha256 = $settingsHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_frame_packed_evidence = $false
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

Write-Output (('WP1204_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} frame_packed_request=1') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
