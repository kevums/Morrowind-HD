[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1192-shared-water-frames-direct-save-rpcs3'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1191-distant-object-quality-direct-save-rpcs3')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$sourceEboot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1192-shared-water-frames-nativepack-v1\EBOOT.BIN'))
$expectedBaseEboot = `
    '6650ae404ae2c9e7f7996d7d5953cabf5aca61d1a39be1a1092e64a6c7757802'
$expectedEboot = `
    '947a7287632597bb85ecbac0da7280032fc44375b3f4452cee7efa3cc64cde5d'

foreach ($required in @(
        (Join-Path $BaseRoot 'result.json'),
        (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'),
        (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'),
        $sourceEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1192 staging input is missing: $required"
    }
}
$baseIdentity = Get-Content -LiteralPath (Join-Path $BaseRoot 'result.json') `
    -Raw | ConvertFrom-Json
if ($baseIdentity.work_package -ne 'WP-1191-DISTANT-OBJECT-QUALITY' `
        -or (Get-FileHash -LiteralPath `
            (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN') `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $sourceEboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1192 staging inputs drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1192 output must not already exist: $OutputRoot"
}

New-Item -ItemType Directory -Path $OutputRoot | Out-Null
Copy-Item -Path (Join-Path $BaseRoot '*') -Destination $OutputRoot `
    -Recurse -Force
$stage = Join-Path $OutputRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force
$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1192-shared-water-frames.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1192 shares immutable world and local-map water frame objects.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1192-shared-water-frames\.enabled$'
    }))
$manifestLines.Add("$expectedEboot  ./USRDIR/EBOOT.BIN")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1192-shared-water-frames.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1192-SHARED-WATER-FRAMES'
    purpose = 'prove world and local-map water share immutable Texture2D frames without merging alpha states or controllers'
    source_work_package = 'WP-1191-DISTANT-OBJECT-QUALITY'
    eboot_sha256 = $expectedEboot
    raw_elf_sha256 = '8c94fd327b64e695daaab0f25f75a3d5a4431f77f292c5634e203a64739c63e4'
    linked_elf_sha256 = '117f7d233eadbcd231aa8115638cd18e874ff90265c231375ac290d96569c604'
    opd_size_hex = '280740'
    shared_water_frames_required = $true
    separate_world_local_states_required = $true
    separate_world_local_controllers_required = $true
    loaded_save_exterior_settling_required = $true
    load_savegame_configured = $true
    native_menu_input_required = $false
    compact_water_grid_required = $true
    distant_object_quality_marker_required = $true
    parked_wp1183_included = $false
    sentinel_sha256 = $sentinelHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $true
    correct_water_rendering_claimed = $false
    physical_ps3_evidence = $false
    hardware_test_requested = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1192_STAGE_COMPLETE output={0} eboot={1} ' +
    'manifest={2}') -f $OutputRoot, $expectedEboot, $manifestHash)
