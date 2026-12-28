[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $OutputRoot,
    [Parameter(Mandatory=$true)][string] $OwnerContent,
    [ValidateSet('1291','1292')][string] $ImageVersion = '1291'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$OwnerContent = [IO.Path]::GetFullPath($OwnerContent)
$allowedRoot = Join-Path $root 'artifacts\diagnostics'
if (-not $OutputRoot.StartsWith($allowedRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Runtime stage must stay within artifacts/diagnostics'
}
if (Test-Path -LiteralPath $OutputRoot) { throw 'Runtime stage already exists' }
if (-not (Test-Path -LiteralPath (Join-Path $OwnerContent 'Morrowind.esm') -PathType Leaf)) {
    throw 'Owner content directory is missing Morrowind.esm'
}
$source = Join-Path $allowedRoot 'wp1291-main-menu-log-isolation-save-safe'
if ((Get-FileHash -LiteralPath (Join-Path $source 'PAYLOAD-SHA256SUMS') -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne 'ad1f2cdaff63df424c20f9b39b25a03bc18e2254c9b47e4e2c32fccbc45cf24e') { throw 'WP1291 source manifest drifted' }
Copy-Item -LiteralPath $source -Destination $OutputRoot -Recurse
$openmw = Join-Path $OutputRoot 'stage\USRDIR\openmw'
foreach ($name in @(
    'wp1052-canonical-new-game.enabled', 'wp1054-canonical-name-commit.enabled',
    'wp1055-canonical-race-traversal.enabled', 'wp1059-canonical-race-selection.enabled',
    'wp1061-canonical-class-choice.enabled', 'wp1181-canonical-chargen-completion.enabled',
    'wp1182-post-chargen-visible-ui.enabled', 'wp1204-frame-packed-hardware-request.enabled',
    'wp1205-1080p-side-by-side-request.enabled')) {
    [IO.File]::WriteAllText((Join-Path $openmw $name), "WP1292 legacy installation fixture`n")
}
$content = Join-Path $OutputRoot 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
[void](New-Item -ItemType Directory -Path (Split-Path -Parent $content) -Force)
[void](New-Item -ItemType Junction -Path $content -Target $OwnerContent)
if ($ImageVersion -eq '1292') {
    Copy-Item -LiteralPath (Join-Path $allowedRoot 'wp1292-menu-upgrade-isolation-nativepack-v1\EBOOT.BIN') `
        -Destination (Join-Path $OutputRoot 'stage\USRDIR\EBOOT.BIN') -Force
}
# These inherited metadata files describe the hardware payload, not this
# deliberately contaminated runtime fixture. Do not leave misleading hashes.
Remove-Item -LiteralPath (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS')
Remove-Item -LiteralPath (Join-Path $OutputRoot 'result.json')
[IO.File]::WriteAllText((Join-Path $OutputRoot 'runtime-fixture.json'), (@{
    work_package='WP-1292-MENU-UPGRADE-FIXTURE'; image_version=$ImageVersion;
    legacy_trigger_count=9; owner_content_copied=$false; distributable=$false
} | ConvertTo-Json))
Write-Output "WP1292_CONTAMINATED_STAGE_READY output=$OutputRoot"
