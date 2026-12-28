[CmdletBinding()]
param([Parameter(Mandatory=$true)] [string] $StageRoot)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$allowed = [IO.Path]::GetFullPath((Join-Path $repo 'artifacts/diagnostics')) + [IO.Path]::DirectorySeparatorChar
if (-not $StageRoot.StartsWith($allowed, [StringComparison]::OrdinalIgnoreCase)) { throw 'Expected a local diagnostic stage' }
function Hash-File([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$identityPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1332-NEARBY-TOWN' -or -not $identity.equipped_weapon_fixture `
    -or -not $identity.later_scene_capture_requested `
    -or $identity.eboot_sha256 -ne 'fcdb48e98d858cb5a6f7a9fc77087efe65643b9a95e1d53d76ebc8762727a071') { throw 'Expected the unchanged WP1331 game in the WP1332 equipped fixture' }
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Stage manifest changed' }
$rows = [IO.File]::ReadAllLines($manifestPath)
foreach ($row in $rows) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $StageRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Stage payload changed' }
}
$relative = 'USRDIR/config/openmw/settings.cfg'
$path = Join-Path $StageRoot "stage/$relative"
$before = Hash-File $path
$text = [IO.File]::ReadAllText($path)
if ($text -match '(?im)^\s*\[Video\]|^\s*resolution [xy]\s*=') { throw 'Expected the baseline without resolution overrides' }
$text += "`n[Video]`nresolution x = 1280`nresolution y = 720`n"
[IO.File]::WriteAllText($path,$text,[Text.UTF8Encoding]::new($false))
$after = Hash-File $path
$rows = @($rows | ForEach-Object { if ($_.EndsWith("  ./$relative")) { "$after  ./$relative" } else { $_ } })
[IO.File]::WriteAllLines($manifestPath,$rows,[Text.UTF8Encoding]::new($false))
$identity.payload_manifest_sha256 = Hash-File $manifestPath
$identity.changed_payloads = @($identity.changed_payloads) + @($relative)
$identity | Add-Member -NotePropertyName projection_resolution_diagnostic -NotePropertyValue ([ordered]@{
    schema=1; input_settings_sha256=$before; settings_sha256=$after; width=1280; height=720;
    executable_unchanged=$true; production_fix=$false; requires_mono_720p_runner=$true })
[IO.File]::WriteAllText($identityPath,($identity | ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1332_PROJECTION_FIXTURE_STAGED width=1280 height=720 settings=$after payloads=$($rows.Count)"
