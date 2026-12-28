[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1170-native-menu-save-reload-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-valid-lowmem-splash-rpcs3-wp1169.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$ebootSource = Join-Path $PSScriptRoot `
    '..\artifacts\diagnostics\wp1170-native-ui-batch-retirement-nativepack\EBOOT.BIN'
$expectedEbootSha256 = `
    'c6ad09f4b114ed0003e782d968d33f110a7873ca8aab367066b1b0f21a46cc5d'
if (-not (Test-Path -LiteralPath $ebootSource -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $ebootSource `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEbootSha256) {
    throw 'WP1170 requires the exact native UI batch-retirement Cell image'
}
$stagedEboot = Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $ebootSource -Destination $stagedEboot -Force

$configPath = Join-Path $OutputRoot 'stage\USRDIR\openmw\openmw.cfg'
$config = [IO.File]::ReadAllText($configPath)
$config = [regex]::Replace($config, '(?m)^skip-menu=true\r?$', 'skip-menu=false')
$config = [regex]::Replace($config, '(?m)^new-game=true\r?$', 'new-game=false')
$config = [regex]::Replace(
    $config,
    '(?ms)\r?\n# WP-1169 valid low-memory splash new-game gate\.\r?\n?$',
    '')
$config = $config.TrimEnd("`r", "`n") +
    "`n`n# WP-1170 ordinary native-menu Save and Load gate.`n"
if ($config -match '(?m)^start=' `
        -or $config -notmatch '(?m)^skip-menu=false\r?$' `
        -or $config -notmatch '(?m)^new-game=false\r?$') {
    throw 'WP1170 authentic title-menu configuration drifted'
}
[IO.File]::WriteAllText(
    $configPath, $config, [Text.UTF8Encoding]::new($false))

$settingsPath = Join-Path $OutputRoot 'stage\USRDIR\config\openmw\settings.cfg'
$settings = [IO.File]::ReadAllText($settingsPath)
if ($settings -match '(?m)^controller menus\s*=') {
    $settings = [regex]::Replace(
        $settings,
        '(?m)^controller menus\s*=.*$',
        'controller menus = true')
}
else {
    $settings = $settings.TrimEnd("`r", "`n") +
        "`n`n[GUI]`ncontroller menus = true`n"
}
if ($settings -notmatch '(?m)^controller menus = true\r?$') {
    throw 'WP1170 requires controller-menu save naming'
}
[IO.File]::WriteAllText(
    $settingsPath, $settings, [Text.UTF8Encoding]::new($false))

$savePath = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\saves\player\Autosave.omwsave'
$expectedFixtureSha256 = `
    '07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974'
if (-not (Test-Path -LiteralPath $savePath -PathType Leaf) `
        -or (Get-FileHash -LiteralPath $savePath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedFixtureSha256) {
    throw 'WP1170 requires the exact post-chargen WP1142 fixture save'
}

$configHash = (Get-FileHash -LiteralPath $configPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifest = [IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/openmw/openmw.cfg')) {
        "$configHash  ./USRDIR/openmw/openmw.cfg"
    }
    elseif ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) {
        "$expectedEbootSha256  ./USRDIR/EBOOT.BIN"
    }
    elseif ($_.EndsWith('  ./USRDIR/config/openmw/settings.cfg')) {
        "$settingsHash  ./USRDIR/config/openmw/settings.cfg"
    }
    else {
        $_
    }
}
[IO.File]::WriteAllLines(
    $manifestPath, $manifest, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1170-NATIVE-MENU-SAVE-RELOAD'
    purpose = (
        'load the post-chargen fixture, create a distinct save through the ' +
        'ordinary OpenMW game menu, return to the title menu, and reload it')
    route = 'authentic-title-menu-to-ordinary-game-menu-save-and-title-load'
    openmw_skip_menu = $false
    openmw_new_game_automatic = $false
    forced_start_cell_present = $false
    fixture_save_name = 'Autosave'
    fixture_save_sha256 = $expectedFixtureSha256
    fixture_bypasses_character_creation = $true
    fixture_is_not_ordinary_save_evidence = $true
    ordinary_save_description = 'WP1170 Menu Save'
    direct_state_manager_save_call_allowed = $false
    direct_state_manager_load_call_allowed = $false
    controller_or_native_ui_input_required = $true
    controller_menus = $true
    controller_generated_save_name_required = $true
    title_menu_reload_required = $true
    valid_low_memory_splash_inherited = $true
    native_ui_batch_retirement = 'consume_each_collected_batch_once'
    native_ui_stale_replay_allowed = $false
    eboot_sha256 = $expectedEbootSha256
    low_memory_splash_sha256 = `
        'f95abf0f198e9cee2b4385de0f0fdb941fdd1949784bd60abb444c17fd36e1b9'
    config_sha256 = $configHash
    settings_sha256 = $settingsHash
    payload_manifest_sha256 = $manifestHash
    source_physical_result = (
        'WP1166 New Game failed; Load Game reached the ship and later crashed')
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

Write-Output (('WP1170_STAGE_COMPLETE output={0} fixture={1} eboot={2} ' +
    'config={3} settings={4} manifest={5}') -f
    $OutputRoot, $expectedFixtureSha256, $expectedEbootSha256,
    $configHash, $settingsHash, $manifestHash)
