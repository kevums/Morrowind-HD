[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1261-fused-nif-little-endian-read-production-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1259-nif-buffer-phase-timing-rpcs3-v5'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1261-fused-nif-little-endian-read-production-nativepack-v1\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'c87fca480155391518ce5689bffb9a7dc4616551b6c77c15643e5a51e24d6112'
$expectedBaseEboot = '46d37c876c726e1e529147dc41e595233815af932c828830388d733a5eca0220'
$expectedEboot = '9279b0e9aea7314ac067ed15ea729ecbbd76153e81a85a6d7be4a2433bdcfc23'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1261 production staged input missing: $required"
    }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1261 production staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1259-NIF-BUFFER-PHASE-TIMING' `
        -or -not [bool]$baseResult.nif_buffer_phase_timing `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1261 production base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1261 production output already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1261 production stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1261 production base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) {
    throw 'WP1261 production stage unexpectedly copied content junction'
}
[void](New-Item -ItemType Junction -Path $newLinkPath -Target ([string]$baseLink.Target))

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash $stagedEboot -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object { $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
[IO.File]::WriteAllLines($manifestPath,$manifestLines,[Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1261-FUSED-NIF-LITTLE-ENDIAN-READ-PRODUCTION-CANDIDATE'
    purpose = 'validate the stripped cumulative WP1253-WP1255 plus WP1261 production image before any hardware package'
    source_work_package = 'WP-1248-CURRENT-PRODUCTION-HARDWARE plus queued WP1253-WP1255'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1261-fused-nif-little-endian-read-production-nativepack-v1'
    fused_nif_little_endian_read = $true
    diagnostics_stripped = $true
    nif_buffer_phase_timing = $false
    nitrishapedata_phase_timing = $false
    nif_record_class_timing = $false
    nif_parse_phase_timing = $false
    direct_prebuffer_hash = $true
    shared_constrained_bsa_nif = $true
    nif_parser_read_route_changed = $true
    nif_parser_output_contract_changed = $false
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
Write-Output "WP1261_PRODUCTION_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
