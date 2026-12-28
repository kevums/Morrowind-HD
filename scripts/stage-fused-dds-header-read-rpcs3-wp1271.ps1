[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1271-fused-dds-header-read-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1270-dds-header-phase-breakdown-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1271-fused-dds-header-read-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'f608a131d4a7f29fbf95278fec803d0412286e8726d06f7df340d241ce51b97a'
$expectedBaseEboot = '3dfb4404cf7964da61d7d5ea20cd11ea94a577263d18ad5a90757b4f6b66e747'
$expectedEboot = '9985d754bb67e1b6277fabef1e3afe1c522140f939a7f00cb4cd0453ac248142'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1271 staged input missing: $required" }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1271 staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1270-DDS-HEADER-PHASE-BREAKDOWN' `
        -or -not [bool]$baseResult.dds_header_phase_breakdown `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1271 base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw "WP1271 output already exists: $OutputRoot" }
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1271 stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1271 base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) { throw 'WP1271 stage unexpectedly copied content junction' }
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
    work_package = 'WP-1271-FUSED-DDS-HEADER-READ'
    purpose = 'replace the PS3 DDS magic and surface-header reads with one exact 128-byte logical archive read'
    source_work_package = 'WP-1270-DDS-HEADER-PHASE-BREAKDOWN'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1271-fused-dds-header-read-nativepack-v1'
    fused_dds_header_read = $true
    fused_dds_header_requested_bytes_per_texture = 128
    production_policy_changed = $false
    archive_request_shape_changed = $true
    dds_decoder_read_schedule_changed = $true
    dds_decoder_output_contract_changed = $false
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
Write-Output "WP1271_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
