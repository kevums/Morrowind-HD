[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1212-resource-front-cache-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1211-world-phase-timing-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1212-resource-front-cache-nativepack-v1\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    '146930c3ffdf6e818fd7c122f236ab92b833f46c4f2c7559183e97cb9074a182'
$expectedBaseEboot = `
    'aa7daa83aaee2d45bf3fab5ac200bff983ac17d93d49c4a420f9f863b1d84c7e'
$expectedEboot = `
    '14713be247c6eafbef4759d3e6b93feaccbb95914d69bb52cbee39d59cbc9e01'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1212 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1212 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1211-WORLD-PHASE-TIMING-CANDIDATE' `
        -or -not [bool]$baseResult.world_phase_timing `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1212 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1212 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1212 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1212 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1212 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))

$stage = Join-Path $OutputRoot 'stage'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$timingSentinel = Join-Path $stage `
    'USRDIR\openmw\wp1211-world-phase-timing.enabled'
[IO.File]::WriteAllText(
    $timingSentinel, "enabled`n", [Text.UTF8Encoding]::new($false))
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ebootHash -ne $expectedEboot) {
    throw 'WP1212 copied payload identity drifted'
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
    work_package = 'WP-1212-RESOURCE-FRONT-CACHE-CANDIDATE'
    purpose = 'replace repeated linear resident scans with validated constant-time front-cache hits without changing draw coverage'
    source_work_package = 'WP-1211-WORLD-PHASE-TIMING-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1212-resource-front-cache-nativepack-v1'
    geometry_front_slots = 8192
    texture_front_slots = 4096
    front_cache_strong_validation = $true
    front_cache_authoritative_fallback = $true
    world_phase_timing = $true
    world_phase_timing_sentinel = `
        'USRDIR/openmw/wp1211-world-phase-timing.enabled'
    world_phase_timing_trace_limit = 32
    visual_policy_changed = $false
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

Write-Output (('WP1212_STAGE_COMPLETE output={0} manifest={1} eboot={2}') -f
    $OutputRoot, $manifestHash, $ebootHash)
