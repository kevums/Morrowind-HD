[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1295-full-goty-reintegration-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1294-direct-vbo-scan-production-rpcs3-v1')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$ebootHash = 'b57601a8b0fbaa9428794055ae5772f23852b9a65f8bb9e38344fba8cf14b8e1'
$manifestHash = 'c5f47ee5226d15fb21221f7491afbcad148eac7300f4e1409864ea9c4979bc3c'
$configHash = '71251809e6c35b682a0caed2bdb96f4fe4a42ed59fa0cb9f8161f2bff6953288'
$configRelative = 'stage\USRDIR\openmw\openmw.cfg'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if ((Hash-File (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS')) -ne $manifestHash `
        -or (Hash-File (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN')) -ne $ebootHash `
        -or (Hash-File (Join-Path $BaseRoot $configRelative)) -ne $configHash) {
    throw 'WP1295 source stage identity drifted'
}
$base = Get-Content (Join-Path $BaseRoot 'result.json') -Raw | ConvertFrom-Json
if ($base.work_package -ne 'WP-1294-DIRECT-VBO-SCAN-PRODUCTION-CANDIDATE' -or -not $base.direct_vbo_scan) {
    throw 'WP1295 requires the accepted WP1294 production candidate'
}
if (Test-Path -LiteralPath $OutputRoot) { throw 'WP1295 output already exists' }
$masters = @('Morrowind.esm','Tribunal.esm','Bloodmoon.esm')
$archives = @('Morrowind.bsa','Tribunal.bsa','Bloodmoon.bsa')
$linkRelative = 'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$sourceLink = Get-Item -LiteralPath (Join-Path $BaseRoot $linkRelative) -Force
if (-not ($sourceLink.Attributes -band [IO.FileAttributes]::ReparsePoint) -or @($sourceLink.Target).Count -ne 1) {
    throw 'WP1295 expected one owned-content junction'
}
$contentIdentities = foreach ($name in @($masters) + @($archives)) {
    $path = Join-Path $sourceLink.FullName $name
    $file = Get-Item -LiteralPath $path
    [ordered]@{ name=$name; bytes=$file.Length; sha256=(Hash-File $path) }
}
# Verify the whole declared payload before deriving a configuration-only stage.
$manifestLines = [IO.File]::ReadAllLines((Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'))
foreach ($line in $manifestLines) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'WP1295 invalid source manifest row' }
    $expected = $Matches[1]; $relative = $Matches[2]
    if ((Hash-File (Join-Path $BaseRoot "stage/$relative")) -ne $expected) {
        throw "WP1295 source payload drifted: $relative"
    }
}
& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -gt 7) { throw "WP1295 stage copy failed: $LASTEXITCODE" }
[void](New-Item -ItemType Junction -Path (Join-Path $OutputRoot $linkRelative) -Target ([string]$sourceLink.Target))
$configPath = Join-Path $OutputRoot $configRelative
$lines = [IO.File]::ReadAllLines($configPath)
if (@($lines | Where-Object { $_ -match '^content=' }).Count -ne 1 `
        -or @($lines | Where-Object { $_ -match '^fallback-archive=' }).Count -ne 1) {
    throw 'WP1295 source content registration drifted'
}
$updated = foreach ($line in $lines) {
    if ($line -eq 'content=Morrowind.esm') { $masters | ForEach-Object { "content=$_" } }
    elseif ($line -eq 'fallback-archive=Morrowind.bsa') { $archives | ForEach-Object { "fallback-archive=$_" } }
    elseif ($line -eq 'tes3mp-data-file=Morrowind.esm|7B6AF5B9') {
        $line
        'tes3mp-data-file=Tribunal.esm|F481F334'
        'tes3mp-data-file=Bloodmoon.esm|43DD2132'
    }
    elseif ($line -eq '# WP-1088 base-Morrowind memory-headroom diagnostic.') {
        '# WP-1295 full-GOTY reintegration and memory check.'
    }
    elseif ($line -eq '# Tribunal and Bloodmoon remain present in owner storage but are not registered.') {
        '# Morrowind, Tribunal, and Bloodmoon are all registered.'
    }
    else { $line }
}
[IO.File]::WriteAllLines($configPath,$updated,[Text.UTF8Encoding]::new($false))
$newConfigHash = Hash-File $configPath
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$newLines = $manifestLines | ForEach-Object {
    if ($_ -match '  \./USRDIR/openmw/openmw\.cfg$') { "$newConfigHash  ./USRDIR/openmw/openmw.cfg" } else { $_ }
}
[IO.File]::WriteAllLines($manifestPath,$newLines,[Text.UTF8Encoding]::new($false))
# Keep the image work-package identity for its existing production runner;
# the separate fixture identity describes the changed content registration.
$updates = [ordered]@{
    fixture_work_package = 'WP-1295-FULL-GOTY-REINTEGRATION'
    source_fixture = 'WP1294 base-only production regression'
    source_payload_manifest_sha256 = $manifestHash
    payload_manifest_sha256 = Hash-File $manifestPath
    purpose = 'register all three GOTY masters and archives with the same WP1294 executable and observe actual memory/loading behavior'
    full_goty_fixture = $true
    registered_content = $masters
    registered_archives = $archives
    owned_content_file_identities = @($contentIdentities)
    config_sha256 = $newConfigHash
    changed_payloads = @('USRDIR/openmw/openmw.cfg')
    eboot_unchanged = $true
    owned_game_data_copied = $false
    full_expansion_gameplay_validated = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $base | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText((Join-Path $OutputRoot 'result.json'),($base|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1295_STAGE_COMPLETE config=$newConfigHash eboot=$ebootHash masters=3 archives=3"
