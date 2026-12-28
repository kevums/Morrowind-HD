[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1202-coarse-candidate-refill-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1201-nearest-first-realization-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1202-coarse-candidate-refill-nativepack-v1\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    '1327faa1b2367de4de2a506554f58a5fa6f1af642b4a8bf3a469f8544a590a61'
$expectedBaseEboot = `
    '9deb95226fe9c0622a10ea60678cf3ae2901dd35401ebf3c7b2fb660116aac49'
$expectedEboot = `
    '77704533f3f35cc91f51a9d03415eaf4337bb3e667f19f8bd91be4a1b42aead1'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1202 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1202 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1201-NEAREST-FIRST-REALIZATION-CANDIDATE' `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1202 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1202 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1202 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1202 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1202 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1202 stage did not preserve the owner-content junction'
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
    'USRDIR\openmw\wp1202-coarse-candidate-refill-candidate.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1202 bounded coarse distant-object candidate refill; local fixture only.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1202-coarse-candidate-refill-candidate\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1202-coarse-candidate-refill-candidate.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1202-COARSE-CANDIDATE-REFILL-CANDIDATE'
    purpose = 'restore bounded coarse distant-object coverage after nearest-candidate eligibility filters'
    source_work_package = 'WP-1201-NEAREST-FIRST-REALIZATION-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1202-coarse-candidate-refill-nativepack-v1'
    candidate_refill_scope = 'coarse_chunks_only'
    previous_coarse_candidate_pool = 8
    coarse_candidate_pool = 32
    coarse_instance_budget = 2
    coarse_template_budget = 4
    coarse_vertex_budget = 8192
    candidate_refill_coverage_reduced = $false
    active_grid_candidate_pool_unchanged = $true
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

Write-Output (('WP1202_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} coarse_candidates=32') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
