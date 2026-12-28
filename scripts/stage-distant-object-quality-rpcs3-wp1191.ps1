[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1191-distant-object-quality-direct-save-rpcs3'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1187-loaded-save-distant-natural-rpcs3-v4')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$sourceEboot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1191-distant-object-quality-nativepack-v1\EBOOT.BIN'))
$expectedBaseEboot = `
    '9169aa3f636317dfeb82353ddf98c8dcc5de49f6362767a5b18e2e2a7702d37c'
$expectedEboot = `
    '6650ae404ae2c9e7f7996d7d5953cabf5aca61d1a39be1a1092e64a6c7757802'

foreach ($required in @(
        (Join-Path $BaseRoot 'result.json'),
        (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'),
        (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'),
        $sourceEboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1191 staging input is missing: $required"
    }
}
$baseIdentity = Get-Content -LiteralPath (Join-Path $BaseRoot 'result.json') `
    -Raw | ConvertFrom-Json
if ($baseIdentity.work_package -ne 'WP-1187-LOADED-SAVE-DISTANT-NATURAL' `
        -or (Get-FileHash -LiteralPath `
            (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN') `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $sourceEboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1191 staging inputs drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1191 output must not already exist: $OutputRoot"
}

New-Item -ItemType Directory -Path $OutputRoot | Out-Null
Copy-Item -Path (Join-Path $BaseRoot '*') -Destination $OutputRoot `
    -Recurse -Force
$stage = Join-Path $OutputRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $sourceEboot -Destination $eboot -Force
$configPath = Join-Path $stage 'USRDIR\openmw\openmw.cfg'
$loadSavePath = '/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
$config = Get-Content -LiteralPath $configPath -Raw
$config = [regex]::Replace($config, '(?m)^load-savegame=.*\r?\n?', '')
$config = $config.TrimEnd("`r", "`n") + "`nload-savegame=$loadSavePath`n"
[IO.File]::WriteAllText(
    $configPath, $config, [Text.UTF8Encoding]::new($false))
$configHash = (Get-FileHash -LiteralPath $configPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1191-distant-object-quality.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1191 scalable distant-object quality. Preserves near mixed detail.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch '  \./USRDIR/openmw/openmw\.cfg$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1191-distant-object-quality\.enabled$'
    }))
$manifestLines.Add("$expectedEboot  ./USRDIR/EBOOT.BIN")
$manifestLines.Add("$configHash  ./USRDIR/openmw/openmw.cfg")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1191-distant-object-quality.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1191-DISTANT-OBJECT-QUALITY'
    purpose = 'prove the persisted Balanced quality ceiling drives water, distant terrain, and distant natural-object residency together'
    source_work_package = 'WP-1187-LOADED-SAVE-DISTANT-NATURAL'
    eboot_sha256 = $expectedEboot
    raw_elf_sha256 = '156b0d38d2891336fbd98609d3bfa70c127bf1f75796fa12875c00ae9f1e96df'
    linked_elf_sha256 = '9087450bd1b7d24d7a2be1279b86558c68351aa4182a7751fc23ed635d98a6d0'
    opd_size_hex = '280740'
    graphics_quality_preset = 'Balanced'
    distant_terrain_percent = 75
    distant_object_percent = 75
    distant_activation_radius = 3072
    distant_retirement_radius = 3584
    distant_resident_target = 124
    near_mixed_detail_radius = 2048
    water_ripple_update_divisor = 2
    loaded_save_exterior_settling_required = $true
    load_savegame_configured = $true
    load_savegame_path = $loadSavePath
    native_menu_input_required = $false
    wp1120_natural_control_required = $true
    compact_water_grid_required = $true
    distant_object_quality_marker_required = $true
    parked_wp1183_included = $false
    sentinel_sha256 = $sentinelHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $true
    correct_distant_object_rendering_claimed = $false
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

Write-Output (('WP1191_STAGE_COMPLETE output={0} eboot={1} ' +
    'manifest={2}') -f $OutputRoot, $expectedEboot, $manifestHash)
