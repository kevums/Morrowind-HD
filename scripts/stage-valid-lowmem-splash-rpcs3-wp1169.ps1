[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1169-valid-lowmem-splash-rpcs3-v2'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-ui-resource-reservation-rpcs3-wp1168.ps1') `
    -OutputRoot $OutputRoot -DataFilesRoot $DataFilesRoot

$splashRoot = Join-Path $OutputRoot 'stage\USRDIR\ps3-lowmem\Splash'
$splashes = @(Get-ChildItem -LiteralPath $splashRoot -Filter '*.tga' -File)
if ($splashes.Count -ne 11) {
    throw "WP1169 expected 11 low-memory splash overrides, got $($splashes.Count)"
}
$expectedFooter = [Text.Encoding]::ASCII.GetBytes("TRUEVISION-XFILE.`0")
$fixtureHeaderAndPixel = [byte[]]@(
    0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    1, 0, 1, 0, 24, 0, 16, 16, 16,
    0, 0, 0, 0, 0, 0, 0, 0
)
$fixture = [byte[]]($fixtureHeaderAndPixel + $expectedFooter)
foreach ($splash in $splashes) {
    [IO.File]::WriteAllBytes($splash.FullName, $fixture)
}
$splashHash = $null
foreach ($splash in $splashes) {
    $bytes = [IO.File]::ReadAllBytes($splash.FullName)
    if ($bytes.Length -ne 47 `
            -or $bytes[2] -ne 2 `
            -or $bytes[12] -ne 1 `
            -or $bytes[13] -ne 0 `
            -or $bytes[14] -ne 1 `
            -or $bytes[15] -ne 0) {
        throw "WP1169 invalid low-memory TGA header: $($splash.Name)"
    }
    $footer = $bytes[29..46]
    if ([Convert]::ToHexString($footer) -ne `
            [Convert]::ToHexString($expectedFooter)) {
        throw "WP1169 invalid low-memory TGA 2.0 footer: $($splash.Name)"
    }
    $hash = (Get-FileHash -LiteralPath $splash.FullName `
        -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($null -eq $splashHash) {
        $splashHash = $hash
    }
    elseif ($hash -ne $splashHash) {
        throw 'WP1169 low-memory splash identities diverged'
    }
}

$configPath = Join-Path $OutputRoot 'stage\USRDIR\openmw\openmw.cfg'
$config = [IO.File]::ReadAllText($configPath)
$config = [regex]::Replace($config, '(?m)^skip-menu=false\r?$', 'skip-menu=true')
$config = [regex]::Replace($config, '(?m)^new-game=false\r?$', 'new-game=true')
if ($config -match '(?m)^start=' `
        -or $config -notmatch '(?m)^skip-menu=true\r?$' `
        -or $config -notmatch '(?m)^new-game=true\r?$') {
    throw 'WP1169 canonical new-game route drifted'
}
$config = $config.TrimEnd("`r", "`n") +
    "`n`n# WP-1169 valid low-memory splash new-game gate.`n"
[IO.File]::WriteAllText(
    $configPath, $config, [Text.UTF8Encoding]::new($false))
$configHash = (Get-FileHash -LiteralPath $configPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$manifest = [IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_.EndsWith('  ./USRDIR/openmw/openmw.cfg')) {
        "$configHash  ./USRDIR/openmw/openmw.cfg"
    }
    elseif ($_ -match '  \./USRDIR/ps3-lowmem/Splash/[^/]+\.tga$') {
        "$splashHash  " + $_.Substring($_.IndexOf('./USRDIR/'))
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
    work_package = 'WP-1169-VALID-LOWMEM-SPLASH'
    purpose = 'replace invalid 21-byte low-memory TGA placeholders with OSG-readable TGA 2.0 files'
    route = 'canonical-base-morrowind-new-game'
    openmw_skip_menu = $true
    openmw_new_game_automatic = $true
    forced_start_cell_present = $false
    low_memory_splash_count = 11
    low_memory_splash_bytes_each = 47
    low_memory_splash_sha256 = $splashHash
    low_memory_splash_tga2_footer = $true
    config_sha256 = $configHash
    payload_manifest_sha256 = $manifestHash
    source_physical_result = 'WP1166 exact-magenta loading background with TGA decode errors'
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

Write-Output (('WP1169_STAGE_COMPLETE output={0} splashes={1} bytes=47 ' +
    'splash_sha256={2} config={3} manifest={4}') -f
    $OutputRoot, $splashes.Count, $splashHash, $configHash, $manifestHash)
