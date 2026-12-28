[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1194-current-land-water-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1193-ps3-controller-ui-hardware-save-safe-v2'),
    [string] $OwnerContentRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1192-shared-water-frames-direct-save-rpcs3\stage\USRDIR\userdata\openmw\owned-goty-v1\content'),
    [string] $FixtureSave = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1187-loaded-save-distant-natural-rpcs3-v4\stage\USRDIR\userdata\openmw\saves\player\Autosave.omwsave')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$OwnerContentRoot = [IO.Path]::GetFullPath($OwnerContentRoot)
$FixtureSave = [IO.Path]::GetFullPath($FixtureSave)
$expectedManifest = `
    '5ac98d059ae63a4a4098ae68a1e65d513f42881a21a973afe9b9b74377efcad5'
$expectedEboot = `
    '5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82'
$expectedSave = `
    '07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974'
$loadSavePath = `
    '/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'

foreach ($required in @(
        (Join-Path $BaseRoot 'result.json'),
        (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'),
        (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'),
        (Join-Path $OwnerContentRoot 'Morrowind.esm'),
        (Join-Path $OwnerContentRoot 'Morrowind.bsa'),
        $FixtureSave)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1194 staging input is missing: $required"
    }
}
$baseIdentity = Get-Content -LiteralPath (Join-Path $BaseRoot 'result.json') `
    -Raw | ConvertFrom-Json
if ($baseIdentity.work_package -ne 'WP-1193-PS3-CONTROLLER-UI-HARDWARE' `
        -or (Get-FileHash -LiteralPath `
            (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS') `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedManifest `
        -or (Get-FileHash -LiteralPath `
            (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN') `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot `
        -or (Get-FileHash -LiteralPath $FixtureSave `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedSave) {
    throw 'WP1194 staging inputs drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1194 output must not already exist: $OutputRoot"
}

New-Item -ItemType Directory -Path $OutputRoot | Out-Null
Copy-Item -Path (Join-Path $BaseRoot '*') -Destination $OutputRoot `
    -Recurse -Force
$stage = Join-Path $OutputRoot 'stage'
$contentLink = Join-Path $stage `
    'USRDIR\userdata\openmw\owned-goty-v1\content'
New-Item -ItemType Directory -Path (Split-Path -Parent $contentLink) `
    -Force | Out-Null
$link = New-Item -ItemType Junction -Path $contentLink `
    -Target $OwnerContentRoot
$resolvedTarget = [IO.Path]::GetFullPath([string]@($link.Target)[0])
if ($link.LinkType -ne 'Junction' -or -not $resolvedTarget.Equals(
        $OwnerContentRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1194 owner-content junction drifted'
}

$savePath = Join-Path $stage `
    'USRDIR\userdata\openmw\saves\player\Autosave.omwsave'
New-Item -ItemType Directory -Path (Split-Path -Parent $savePath) `
    -Force | Out-Null
Copy-Item -LiteralPath $FixtureSave -Destination $savePath
if ((Get-FileHash -LiteralPath $savePath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedSave) {
    throw 'WP1194 staged save drifted'
}

$configPath = Join-Path $stage 'USRDIR\openmw\openmw.cfg'
$config = [IO.File]::ReadAllText($configPath)
$config = [regex]::Replace($config, '(?m)^load-savegame=.*\r?\n?', '')
$config = $config.TrimEnd("`r", "`n") + "`nload-savegame=$loadSavePath`n"
[IO.File]::WriteAllText(
    $configPath, $config, [Text.UTF8Encoding]::new($false))
$configHash = (Get-FileHash -LiteralPath $configPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1194-current-land-water-visual.enabled'
[IO.File]::WriteAllText(
    $sentinel,
    "WP1194 exact-current land/water visual checkpoint; local fixture only.`n",
    [Text.UTF8Encoding]::new($false))
$sentinelHash = (Get-FileHash -LiteralPath $sentinel `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/openmw/openmw\.cfg$' `
            -and $_ -notmatch '  \./USRDIR/userdata/openmw/saves/player/Autosave\.omwsave$' `
            -and $_ -notmatch `
                '  \./USRDIR/openmw/wp1194-current-land-water-visual\.enabled$'
    }))
$manifestLines.Add("$configHash  ./USRDIR/openmw/openmw.cfg")
$manifestLines.Add(
    "$expectedSave  ./USRDIR/userdata/openmw/saves/player/Autosave.omwsave")
$manifestLines.Add(
    "$sentinelHash  ./USRDIR/openmw/wp1194-current-land-water-visual.enabled")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1194-CURRENT-LAND-WATER-VISUAL'
    purpose = 'pixel-level current-baseline check for terrain and distant objects behind water'
    source_work_package = 'WP-1193-PS3-CONTROLLER-UI-HARDWARE'
    eboot_sha256 = $expectedEboot
    load_savegame_configured = $true
    load_savegame_path = $loadSavePath
    fixture_save_sha256 = $expectedSave
    fixture_save_included_for_local_rpcs3 = $true
    fixture_save_excluded_from_hardware_update = $true
    owner_content_linked_for_local_rpcs3 = $true
    owner_content_included_in_hardware_update = $false
    expected_start_cell = 'Unknown Shipwreck, Cabin'
    expected_exterior_grid = @(16, 4)
    compact_water_grid_required = $true
    shared_water_frames_required = $true
    scalable_distant_objects_required = $true
    ps3_controller_presentation_required = $true
    native_menu_action_trace = $true
    parked_wp1183_included = $false
    physical_ps3_evidence = $false
    hardware_test_requested = $false
    config_sha256 = $configHash
    payload_manifest_sha256 = $manifestHash
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1194_STAGE_COMPLETE output={0} eboot={1} save={2} ' +
    'manifest={3}') -f $OutputRoot, $expectedEboot, $expectedSave, $manifestHash)
