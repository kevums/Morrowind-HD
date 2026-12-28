[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1227-nif-factory-lookup-timing-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1225-distant-resource-chain-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1227-nif-factory-lookup-timing-nativepack-v1\EBOOT.BIN')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = 'e24b27ff9f01ff2a9e04db8d2ea8be4777cc42f9cc05304c984789986fd8ed0e'
$expectedBaseEboot = '11389dd97c366776a28649a95d801b874ec846c73170b6a4a7ffa6c2cf43a19d'
$expectedEboot = 'd9b518fd96c64e483b1a2524bb429950cef74f657e79cea5f43540095df7a0fe'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @($baseManifestPath,$baseEbootPath,$baseResultPath,$EbootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1227 staged input missing: $required" }
}
if ((Get-FileHash $baseManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash $baseEbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash $EbootPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1227 staged input identity drifted'
}
$baseResult = Get-Content $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package -ne 'WP-1225-DISTANT-RESOURCE-CHAIN-DIAGNOSTIC' `
        -or -not [bool]$baseResult.distant_resource_chain_timing `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1227 base-stage identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) { throw "WP1227 output already exists: $OutputRoot" }
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1227 stage copy failed: robocopy $LASTEXITCODE" }
$baseLinkPath = Join-Path $BaseRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$newLinkPath = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseLinkPath -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1227 base content junction drifted'
}
if (Test-Path -LiteralPath $newLinkPath) { throw 'WP1227 stage unexpectedly copied content junction' }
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
    work_package = 'WP-1227-NIF-FACTORY-LOOKUP-TIMING-DIAGNOSTIC'
    purpose = 'measure PS3 record-constructor factory lookup inside cold distant NIF parsing'
    source_work_package = 'WP-1225-DISTANT-RESOURCE-CHAIN-DIAGNOSTIC'
    eboot_sha256 = $ebootHash
    nativepack_source = 'wp1227-nif-factory-lookup-timing-nativepack-v1'
    nif_factory_lookup_timing = $true
    candidate_set_changed = $false
    visual_policy_changed = $false
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1227_STAGE_COMPLETE output=$OutputRoot manifest=$manifestHash eboot=$ebootHash"
