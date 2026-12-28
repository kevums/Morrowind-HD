[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1266-small-dds-16k-stream-buffer-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1265-dds-logical-io-trace-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1266-small-dds-16k-stream-buffer-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'd4c828d456561852cbb061a3f24686c3fbeb8ed40a84f05d06259487bc5a3b79'
$expectedBaseEboot = '7b7cf8d1addd119b3bc2b59d344c4438db30b56a65bf22a63401e660976c7d94'
$expectedEboot = 'bc06f87a7da6f4dcd2ff7164653e5dcdcbc37ab670e2b1504a2c90a35bcad0ae'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1266 staged input missing: $required" }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1266 staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1265-DDS-LOGICAL-IO-TRACE' `
        -or -not [bool]$baseResult.dds_logical_io_trace `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1266 base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw "WP1266 output already exists: $OutputRoot" }
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1266 stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1266 base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) { throw 'WP1266 stage unexpectedly copied content junction' }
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
    work_package = 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER'
    purpose = 'coalesce archive calls only for complete shared DDS entries no larger than 16 KiB'
    source_work_package = 'WP-1265-DDS-LOGICAL-IO-TRACE'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1266-small-dds-16k-stream-buffer-nativepack-v1'
    small_dds_limit_bytes = 16384
    small_dds_stream_buffer_bytes = 16384
    large_dds_and_default_stream_buffer_bytes = 8192
    shared_bsa_read_phase_timing = $true
    dds_logical_io_trace = $true
    archive_reader_behavior_changed = $true
    dds_decoder_behavior_changed = $false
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
Write-Output "WP1266_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
