[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Eboot,
    [Parameter(Mandatory = $true)] [string] $BaseStageRoot,
    [Parameter(Mandatory = $true)] [string] $OutputRoot,
    [Parameter(Mandatory = $true)] [string] $DataFilesRoot,
    [string] $WorkPackage = 'WP-1159-PREGAME-GATE-SNAPSHOT',
    [int] $ParseOptionsVariant = 1159,
    [string] $ExpectedEbootSha256 =
        '75dfaf9b370a1dbba4b6635bb84c0f4dd4816125c4ae57a40a061ee6988f0e30',
    [long] $EbootBytes = 18474992,
    [string] $RawOpenmwSha256 =
        '3905fb886064645b0b4b61171cf05e79d3c6be9f32bd5d53d8e351995d894d36',
    [string] $LinkedElfSha256 =
        '864b594612629b0ef1b1e2feea0b3e19e04212451e7c6b640be93976d0eef773'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Eboot = [IO.Path]::GetFullPath($Eboot)
$BaseStageRoot = [IO.Path]::GetFullPath($BaseStageRoot)
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$DataFilesRoot = [IO.Path]::GetFullPath($DataFilesRoot)
$sourceStage = Join-Path $BaseStageRoot 'stage'
$sourceManifest = Join-Path $BaseStageRoot 'PAYLOAD-SHA256SUMS'
$sourceResult = Join-Path $BaseStageRoot 'result.json'
$sourceContent = Join-Path $sourceStage `
    'USRDIR\userdata\openmw\owned-goty-v1\content'

$expectedBaseManifestSha256 = `
    'a1dfad2a72969a86e7e0dc03c988b29038194af227f4931a9d15d2907e699c75'
$expectedBaseResultSha256 = `
    '40662d34a13a390c6869ed89656de74631a5d08c2f4c1e8a937fc1a255db6899'

foreach ($required in @(
        $Eboot,
        (Join-Path $sourceStage 'PARAM.SFO'),
        (Join-Path $sourceStage 'USRDIR\config'),
        (Join-Path $sourceStage 'USRDIR\openmw'),
        (Join-Path $sourceStage 'USRDIR\ps3-lowmem'),
        (Join-Path $sourceStage `
            'USRDIR\userdata\openmw\saves\player\Autosave.omwsave'),
        $sourceManifest,
        $sourceResult,
        (Join-Path $DataFilesRoot 'Morrowind.esm')
    )) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "WP1159 staging input is missing: $required"
    }
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1159 output already exists: $OutputRoot"
}
$manifestSha256 = (Get-FileHash -LiteralPath $sourceManifest `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$resultSha256 = (Get-FileHash -LiteralPath $sourceResult `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$ebootSha256 = (Get-FileHash -LiteralPath $Eboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($manifestSha256 -ne $expectedBaseManifestSha256 `
        -or $resultSha256 -ne $expectedBaseResultSha256 `
        -or $ebootSha256 -ne $expectedEbootSha256) {
    throw 'WP1159 staging input identity drifted'
}
$sourceContentItem = Get-Item -LiteralPath $sourceContent -Force
$sourceContentTarget = [IO.Path]::GetFullPath(
    [string]@($sourceContentItem.Target)[0])
if ($sourceContentItem.LinkType -ne 'Junction' `
        -or -not $sourceContentTarget.Equals(
            $DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1159 source content junction drifted'
}

$outputStage = Join-Path $OutputRoot 'stage'
$outputUsrdir = Join-Path $outputStage 'USRDIR'
$outputSave = Join-Path $outputUsrdir `
    'userdata\openmw\saves\player\Autosave.omwsave'
$outputContent = Join-Path $outputUsrdir `
    'userdata\openmw\owned-goty-v1\content'
New-Item -ItemType Directory -Path $outputUsrdir -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $sourceStage 'PARAM.SFO') `
    -Destination $outputStage
foreach ($directory in @('config', 'openmw', 'ps3-lowmem')) {
    Copy-Item -LiteralPath (Join-Path $sourceStage "USRDIR\$directory") `
        -Destination $outputUsrdir -Recurse
}
New-Item -ItemType Directory -Path (Split-Path -Parent $outputSave) `
    -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $sourceStage `
        'USRDIR\userdata\openmw\saves\player\Autosave.omwsave') `
    -Destination $outputSave
New-Item -ItemType Directory -Path (Split-Path -Parent $outputContent) `
    -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $outputUsrdir `
        'userdata\openmw\screenshots') -Force | Out-Null
New-Item -ItemType Junction -Path $outputContent `
    -Target $DataFilesRoot | Out-Null
Copy-Item -LiteralPath $Eboot -Destination (Join-Path $outputUsrdir 'EBOOT.BIN')

$manifestLines = [Collections.Generic.List[string]]::new()
foreach ($line in [IO.File]::ReadAllLines($sourceManifest)) {
    if ($line.EndsWith('  ./USRDIR/EBOOT.BIN')) {
        $manifestLines.Add("$expectedEbootSha256  ./USRDIR/EBOOT.BIN")
    }
    else {
        $manifestLines.Add($line)
    }
}
[IO.File]::WriteAllLines(
    (Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'),
    $manifestLines,
    [Text.UTF8Encoding]::new($false))

$identity = Get-Content -LiteralPath $sourceResult -Raw | ConvertFrom-Json
$purpose = if ($WorkPackage -eq 'WP-1159-PREGAME-GATE-SNAPSHOT') {
    'localize and remove optional pregame side-effect exit gate'
}
else {
    'validate the physical RSX boot profile and exact display failure telemetry'
}
$updates = [ordered]@{
    work_package = $WorkPackage
    purpose = $purpose
    parse_options_variant = $ParseOptionsVariant
    trace_writer = 'overwrite_pregame_snapshot_then_append_engine'
    explicit_file_flush = $false
    fclose_flush = $true
    pregame_gate_snapshot = $true
    optional_performance_and_marker_nonfatal = $true
    eboot_bytes = $EbootBytes
    eboot_sha256 = $expectedEbootSha256
    raw_openmw_bytes = 94441800
    raw_openmw_sha256 = $RawOpenmwSha256
    linked_elf_bytes = 55846232
    linked_elf_sha256 = $LinkedElfSha256
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $identity | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
$identity | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath (Join-Path $OutputRoot 'result.json') -Encoding utf8

$actualEboot = (Get-FileHash -LiteralPath `
    (Join-Path $outputUsrdir 'EBOOT.BIN') -Algorithm SHA256).Hash.ToLowerInvariant()
$outputContentItem = Get-Item -LiteralPath $outputContent -Force
$outputContentTarget = [IO.Path]::GetFullPath(
    [string]@($outputContentItem.Target)[0])
if ($actualEboot -ne $expectedEbootSha256 `
        -or $outputContentItem.LinkType -ne 'Junction' `
        -or -not $outputContentTarget.Equals(
            $DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1159 staged output verification failed'
}

Write-Output "WP1159_STAGE_COMPLETE output=$OutputRoot eboot=$expectedEbootSha256"
