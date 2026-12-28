[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1197-adaptive-object-paging-rpcs3-v3'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1196-ps3-distant-objects-rpcs3-v2'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1197-adaptive-object-paging-nativepack-v3\EBOOT.BIN')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    'f346e80d91439c2695c1b6f5b69b5e55fc9bc1317a62d34c4f48a095be77f2cd'
$expectedBaseEboot = `
    '29451258397cb08e18214af34aab9ae1df14bd81f98f91f58fe19079835ee8d2'
$expectedEboot = `
    '1a319e265a23c9cd6063adb5103e12b18884af0031857209ee7404043160a6d5'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath, $EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1197 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1197 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1196-PS3-DISTANT-OBJECTS-CANDIDATE' `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1197 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1197 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1197 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1197 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1197 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1197 stage did not preserve the owner-content junction'
}

$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
foreach ($required in @($settingsPath, $manifestPath, $resultPath, $stagedEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1197 copied stage is incomplete: $required"
    }
}
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1197-adaptive-object-paging-candidate.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1197 adaptive PS3 object-paging budgets; local fixture only.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1197-adaptive-object-paging-candidate\.enabled$'
    }))
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1197-adaptive-object-paging-candidate.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1197-ADAPTIVE-OBJECT-PAGING-CANDIDATE'
    purpose = 'validate adaptive PS3 object-paging budgets across all renderer presets'
    source_work_package = 'WP-1196-PS3-DISTANT-OBJECTS-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1197-adaptive-object-paging-nativepack-v3'
    cell1_candidate_refs_per_chunk = 48
    cell1_instances_per_chunk = 16
    cell1_templates_per_chunk = 10
    cell1_vertex_instances_per_chunk = 32768
    cell2_candidate_refs_per_chunk = 32
    cell2_instances_per_chunk = 8
    cell2_templates_per_chunk = 8
    cell2_vertex_instances_per_chunk = 16384
    coarse_candidate_refs_per_chunk = 8
    coarse_instances_per_chunk = 2
    coarse_templates_per_chunk = 4
    coarse_vertex_instances_per_chunk = 8192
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

Write-Output (('WP1197_STAGE_COMPLETE output={0} settings={1} ' +
    'manifest={2} eboot={3} cell1_instances=16 cell2_instances=8 ' +
    'coarse_instances=2') -f
    $OutputRoot, $settingsHash, $manifestHash, $ebootHash)
