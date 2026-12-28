[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1168-ui-resource-stress-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-ui-resource-reservation-rpcs3-wp1168.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$configPath = Join-Path $OutputRoot 'stage\USRDIR\openmw\openmw.cfg'
$config = [IO.File]::ReadAllText($configPath)
$config = [regex]::Replace($config, '(?m)^skip-menu=false\r?$', 'skip-menu=true')
$config = [regex]::Replace($config, '(?m)^new-game=false\r?$', 'new-game=false')
if ($config -notmatch '(?m)^start=Unknown Shipwreck, Cabin\r?$') {
    $config = $config.TrimEnd("`r", "`n") +
        "`n`n# WP-1168 deterministic UI-after-world stress route.`n" +
        "start=Unknown Shipwreck, Cabin`n"
}
[IO.File]::WriteAllText(
    $configPath, $config, [Text.UTF8Encoding]::new($false))

$sentinelPath = Join-Path $OutputRoot `
    'stage\USRDIR\openmw\wp889-sdl-gamepad-actions.enabled'
[IO.File]::WriteAllBytes($sentinelPath, [byte[]](0x31, 0x0a))

$configHash = (Get-FileHash -LiteralPath $configPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$sentinelHash = (Get-FileHash -LiteralPath $sentinelPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$lines = [Collections.Generic.List[string]]::new()
$sentinelInserted = $false
foreach ($line in [IO.File]::ReadAllLines($manifestPath)) {
    if ($line.EndsWith('  ./USRDIR/openmw/openmw.cfg')) {
        $lines.Add("$configHash  ./USRDIR/openmw/openmw.cfg")
        $lines.Add(
            "$sentinelHash  ./USRDIR/openmw/wp889-sdl-gamepad-actions.enabled")
        $sentinelInserted = $true
    }
    else {
        $lines.Add($line)
    }
}
if (-not $sentinelInserted) {
    throw 'WP1168 stress stage could not update its payload manifest'
}
[IO.File]::WriteAllLines(
    $manifestPath, $lines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1168-UI-RESOURCE-STRESS'
    stage_mode = 'world-ui-stress'
    openmw_skip_menu = $true
    openmw_new_game_automatic = $false
    fixture_forced_start_cell = 'Unknown Shipwreck, Cabin'
    sdl_gamepad_actions_enabled = $true
    expected_actions = @('move-forward', 'inventory-toggle')
    config_sha256 = $configHash
    sdl_gamepad_sentinel_sha256 = $sentinelHash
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

Write-Output (('WP1168_STRESS_STAGE_COMPLETE output={0} config={1} ' +
    'sentinel={2} manifest={3}') -f
    $OutputRoot, $configHash, $sentinelHash, $manifestHash)
