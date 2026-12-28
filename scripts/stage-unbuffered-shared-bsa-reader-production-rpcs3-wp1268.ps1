[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1268-unbuffered-shared-bsa-reader-production-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1266-small-dds-16k-stream-buffer-production-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1268-unbuffered-shared-bsa-reader-production-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'e59c589b0c38f8e191b33c517c69efd50f84fbf78ee208e9fec4fe3e542926ae'
$expectedBaseEboot = '324c8c7182e6169e8f7dcb0c72a7affa36280568bda0c6b4382b12fb8e87a994'
$expectedEboot = '0d18b9136420e4efea2e5b360575b5bcb3fcbf316b3e58eeae64861efeefd6bd'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1268 production input missing: $required" }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1268 production staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER-PRODUCTION-CANDIDATE' `
        -or -not [bool]$baseResult.small_dds_16k_stream_buffer `
        -or -not [bool]$baseResult.diagnostics_stripped `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1268 production base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw "WP1268 production output already exists: $OutputRoot" }
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1268 production stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1268 production base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) { throw 'WP1268 production stage unexpectedly copied content junction' }
[void](New-Item -ItemType Junction -Path $newLinkPath -Target ([string]$baseLink.Target))
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash $stagedEboot -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) | Where-Object { $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
[IO.File]::WriteAllLines($manifestPath,$manifestLines,[Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
$result = Get-Content $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1268-UNBUFFERED-SHARED-BSA-READER-PRODUCTION-CANDIDATE'
    purpose = 'validate the stripped cumulative WP1253-WP1255 plus WP1261, WP1266, and WP1268 image before any hardware package'
    source_work_package = 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER-PRODUCTION-CANDIDATE'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1268-unbuffered-shared-bsa-reader-production-nativepack-v1'
    shared_bsa_stdio_mode = 'unbuffered'
    shared_bsa_stdio_buffer_bytes = 0
    diagnostics_stripped = $true
    dds_logical_io_trace = $false
    shared_bsa_read_phase_timing = $false
    archive_request_shape_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    payload_manifest_sha256 = $manifestHash
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1268_PRODUCTION_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
