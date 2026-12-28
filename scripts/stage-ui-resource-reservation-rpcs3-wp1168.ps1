[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1168-ui-resource-reservation-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$outputRoot = [IO.Path]::GetFullPath($OutputRoot)
$nativePack = Join-Path $repoRoot `
    'artifacts\diagnostics\wp1168-ui-resource-reservation-nativepack'
$newEboot = Join-Path $nativePack 'EBOOT.BIN'
$expectedEbootSha256 = `
    '4514f5f7e4c7ecddb72c9d5fb5a3403d03ee1372f292f599cdae86fe52a8ca56'

& (Join-Path $PSScriptRoot 'stage-single-content-config-rpcs3-wp1165.ps1') `
    -OutputRoot $outputRoot `
    -DataFilesRoot $DataFilesRoot

$stagedEboot = Join-Path $outputRoot 'stage\USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $newEboot -Destination $stagedEboot -Force
$actualEbootSha256 = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualEbootSha256 -ne $expectedEbootSha256 `
        -or (Get-Item -LiteralPath $stagedEboot).Length -ne 18475808) {
    throw 'WP1168 staged EBOOT identity drifted'
}

$manifestPath = Join-Path $outputRoot 'PAYLOAD-SHA256SUMS'
$manifest = [IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) {
        "$expectedEbootSha256  ./USRDIR/EBOOT.BIN"
    }
    else {
        $_
    }
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifest, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $outputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1168-UI-RESOURCE-RESERVATION'
    purpose = (
        'reserve native RSX resources for fixed UI and rotate bounded world ' +
        'residents on backend slot pressure')
    eboot_bytes = 18475808
    eboot_sha256 = $expectedEbootSha256
    raw_openmw_sha256 = `
        'b6ac5c70a123363ba34e465626cb109985e77c0144eadf3a21889db7eb83be4a'
    linked_elf_sha256 = `
        'c043a0fe97217df394e5e087869f7dd9c0bde4ab3118234bef0f52283ee0b7f9'
    ui_geometry_reserved_slots = 64
    ui_texture_reserved_slots = 129
    world_geometry_slot_limit = 448
    world_texture_slot_limit = 127
    exact_ui_failure_stage_reported = $true
    exact_backend_reject_reason_reported = $true
    payload_manifest_sha256 = $manifestHash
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

Write-Output (('WP1168_STAGE_COMPLETE output={0} eboot={1} manifest={2}') -f
    $outputRoot, $actualEbootSha256, $manifestHash)
