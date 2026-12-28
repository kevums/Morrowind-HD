[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1165-single-content-config-rpcs3'),
    [string] $DataFilesRoot = 'F:\DEV\OpenMW PS3\Morrowind\Data Files'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourceRoot = Join-Path $repoRoot `
    'artifacts\diagnostics\wp1163-nonfatal-pregame-video-confirmation-rpcs3'
$baseRoot = Join-Path $repoRoot `
    'artifacts\diagnostics\wp1157-fclose-only-rpcs3-v1'
$eboot = Join-Path $sourceRoot 'stage\USRDIR\EBOOT.BIN'
$outputRoot = [IO.Path]::GetFullPath($OutputRoot)

& (Join-Path $PSScriptRoot 'stage-pregame-gate-rpcs3-wp1159.ps1') `
    -Eboot $eboot `
    -BaseStageRoot $baseRoot `
    -OutputRoot $outputRoot `
    -DataFilesRoot $DataFilesRoot `
    -WorkPackage 'WP-1165-SINGLE-CONTENT-CONFIG' `
    -ParseOptionsVariant 1163 `
    -ExpectedEbootSha256 `
        '5e82d8941c736bce880f9a4ac3f7b60e3298c74550278449371a99913146ab28' `
    -EbootBytes 18475136 `
    -RawOpenmwSha256 `
        'cb87833661667571d28ea8f4c60ca9413dcb2a79ae80fa7003095d4066632e6c' `
    -LinkedElfSha256 `
        'c4d401beccb91a4a735232ad89d4a4b56825f673fb00c8b2ef3d990336d5cb3f'

$managedConfig = Join-Path $outputRoot `
    'stage\USRDIR\config\openmw\openmw.cfg'
[IO.Directory]::CreateDirectory((Split-Path -Parent $managedConfig)) | Out-Null
[IO.File]::WriteAllBytes($managedConfig, [byte[]](0x0a))
$managedHash = (Get-FileHash -LiteralPath $managedConfig `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$expectedManagedHash = `
    '01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b'
if ($managedHash -ne $expectedManagedHash `
        -or (Get-Item -LiteralPath $managedConfig).Length -ne 1) {
    throw 'WP1165 managed user config identity drifted'
}

$mainConfig = Join-Path $outputRoot 'stage\USRDIR\openmw\openmw.cfg'
$mainContentDeclarations = @(
    [IO.File]::ReadAllLines($mainConfig) |
        Where-Object { $_ -match '^content=' }
).Count
$userContentDeclarations = @(
    [IO.File]::ReadAllLines($managedConfig) |
        Where-Object { $_ -match '^content=' }
).Count
if ($mainContentDeclarations -ne 1 -or $userContentDeclarations -ne 0) {
    throw 'WP1165 content ownership is not singular'
}

$manifestPath = Join-Path $outputRoot 'PAYLOAD-SHA256SUMS'
$manifestLines = [Collections.Generic.List[string]]::new()
$inserted = $false
foreach ($line in [IO.File]::ReadAllLines($manifestPath)) {
    $manifestLines.Add($line)
    if ($line.EndsWith('  ./USRDIR/config/openmw/settings.cfg')) {
        $manifestLines.Add(
            "$expectedManagedHash  ./USRDIR/config/openmw/openmw.cfg")
        $inserted = $true
    }
}
if (-not $inserted) {
    throw 'WP1165 could not place the managed config in the payload manifest'
}
[IO.File]::WriteAllLines(
    $manifestPath,
    $manifestLines,
    [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$resultPath = Join-Path $outputRoot 'result.json'
$identity = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    purpose = (
        'overwrite stale persistent user content declarations and keep the ' +
        'installation config authoritative')
    managed_user_config_path = 'USRDIR/config/openmw/openmw.cfg'
    managed_user_config_bytes = 1
    managed_user_config_sha256 = $expectedManagedHash
    installation_content_declarations = 1
    user_content_declarations = 0
    content_file_ownership = 'installation_config_only'
    duplicate_content_abort_repaired = $true
    eboot_unchanged_from_wp1163 = $true
    stage_files = 382
    payload_manifest_sha256 = $manifestHash
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $identity | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($identity | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1165_STAGE_COMPLETE output={0} managed_config={1} ' +
    'manifest={2}') -f $outputRoot, $managedHash, $manifestHash)
