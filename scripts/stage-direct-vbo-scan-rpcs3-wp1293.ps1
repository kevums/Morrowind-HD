[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1293-direct-vbo-scan-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1289-osg-setter-subphase-profile-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1293-direct-vbo-scan-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'cbb87b8b5765233e63893832d29d6965b4d3abe091d31a8f4a613a04eeb41534'
$expectedBaseEboot = '2bad2d702f828f748ff66d6d522c6855c04a11201a6b33a4b30edaa523147b62'
$expectedEboot = '4676ad6cd3aef01ee859b6d07a159398d76df004a570484d6598329813660afe'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1293 staged input missing: $required" }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1293 staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1289-OSG-SETTER-SUBPHASE-PROFILE' `
        -or -not [bool]$baseResult.osg_setter_subphase_profile_diagnostic `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1293 base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw "WP1293 output already exists: $OutputRoot" }
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1293 stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1293 base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) { throw 'WP1293 stage unexpectedly copied content junction' }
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
    work_package = 'WP-1293-DIRECT-VBO-SCAN'
    purpose = 'validate allocation-free existing-VBO lookup with the unchanged WP1289 setter profile'
    source_work_package = 'WP-1289-OSG-SETTER-SUBPHASE-PROFILE'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1293-direct-vbo-scan-nativepack-v1'
    osg_setter_subphase_profile_diagnostic = $true
    direct_vbo_scan_candidate = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    payload_manifest_sha256 = $manifestHash
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1293_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
