[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [ValidatePattern('^WP-[0-9]+$')] [string] $WorkPackage = 'WP-1345',
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256 = '44719b49f9d71ac5ee2fe24e2b8d5f5e4a8c673ce8333224d27be84c33dbd8a1'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$baseline = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1342-rgba-copy-rpcs3-v1'))
$resultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$identity = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne ($WorkPackage + '-NEARBY-TOWN') -or $identity.eboot_sha256 -ne $ExpectedEbootSha256) { throw 'Unexpected candidate identity' }
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Stage manifest changed' }
$rows = [IO.File]::ReadAllLines($manifestPath)
$before = [IO.File]::ReadAllLines((Join-Path $baseline 'PAYLOAD-SHA256SUMS'))
$expectedRows = @($before | ForEach-Object { if ($_.EndsWith('  ./USRDIR/EBOOT.BIN')) { "$ExpectedEbootSha256  ./USRDIR/EBOOT.BIN" } else { $_ } })
if ($rows.Count -ne 410 -or $before.Count -ne 410 -or @(Compare-Object ($rows | Sort-Object) ($expectedRows | Sort-Object)).Count -ne 0) { throw 'Only the explicitly selected executable may differ from the baseline' }
$ebootUnchanged = $ExpectedEbootSha256 -eq '44719b49f9d71ac5ee2fe24e2b8d5f5e4a8c673ce8333224d27be84c33dbd8a1'
$stagePrefix = [IO.Path]::GetFullPath((Join-Path $StageRoot 'stage')) + [IO.Path]::DirectorySeparatorChar
foreach ($row in $rows) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Malformed payload row' }
    $expected = $Matches[1]
    $path = [IO.Path]::GetFullPath((Join-Path $stagePrefix $Matches[2]))
    if (-not $path.StartsWith($stagePrefix, [StringComparison]::OrdinalIgnoreCase) -or (Hash-File $path) -ne $expected) { throw 'Payload changed or escaped stage' }
}
$relative = 'USRDIR/openmw/wp810-content-memory.enabled'
$probe = Join-Path $stagePrefix $relative
if (Test-Path -LiteralPath $probe) { throw 'Probe already exists' }
$bytes = [Text.Encoding]::ASCII.GetBytes("WP1345`n")
[IO.File]::WriteAllBytes($probe, $bytes)
$probeHash = Hash-File $probe
[IO.File]::WriteAllLines($manifestPath, @($rows) + "$probeHash  ./$relative", [Text.UTF8Encoding]::new($false))
$updates = [ordered]@{
    startup_memory_probe_enabled = $true
    startup_memory_probe_payload = $relative
    startup_memory_probe_sha256 = $probeHash
    payload_manifest_sha256 = Hash-File $manifestPath
    unchanged_baseline_payloads = $(if ($ebootUnchanged) { 410 } else { 409 })
    production_eboot_unchanged = $ebootUnchanged
    diagnostic_added_payloads = @($relative)
    fixture_source_baseline = 'WP-1342'
}
foreach ($entry in $updates.GetEnumerator()) { $identity | Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force }
[IO.File]::WriteAllText($resultPath, ($identity | ConvertTo-Json -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
"WP1345_PROBE_STAGED work_package=$WorkPackage unchanged_payloads=$($updates.unchanged_baseline_payloads) added_payloads=1 probe_sha256=$probeHash"
