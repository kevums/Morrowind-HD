[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $BaseStageRoot,

    [Parameter(Mandatory = $true)]
    [string] $OutputRoot,

    [Parameter(Mandatory = $true)]
    [string] $DataFilesRoot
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
    'c9d35544771f44c4f7cf44c166d1ce1485d1c07592f10896551b9e7f186727ce'
$expectedBaseResultSha256 = `
    '57bd5153ca3811350bd18c18b0f81a7b722434fe2e3299786c7c75dc19d60e77'
$expectedEbootSha256 = `
    '8f9ad6f0ba72560dc5d3311a8850515f7654d6c50cc623a2b9d2342151f093d4'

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
        throw "WP1155 staging input is missing: $required"
    }
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1155 output already exists: $OutputRoot"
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
    throw 'WP1155 staging input identity drifted'
}

$sourceContentItem = Get-Item -LiteralPath $sourceContent -Force
$sourceContentTarget = [IO.Path]::GetFullPath(
    [string]@($sourceContentItem.Target)[0])
if ($sourceContentItem.LinkType -ne 'Junction' `
        -or -not $sourceContentTarget.Equals(
            $DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1155 source content junction drifted'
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
$updates = [ordered]@{
    work_package = 'WP-1155-ROOT-ONLY-DIRECT-TRACE'
    parse_options_variant = 1155
    trace_writer = 'root_only_direct_fprintf_fflush_fclose'
    trace_line_builder = 'none'
    primary_trace = `
        '/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt'
    rejected_trace = '/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt'
    rejected_trace_compiled = $false
    raw_lv2_trace_writer = $false
    eboot_bytes = (Get-Item -LiteralPath $Eboot).Length
    eboot_sha256 = $expectedEbootSha256
    raw_openmw_bytes = 94441616
    raw_openmw_sha256 = `
        '39c373fa76bda461a728baf22542a735377b4897e07bc6d3e5fbe70bcbfbc139'
    linked_elf_bytes = 55846232
    linked_elf_sha256 = `
        '20bc52dc01fe30b3057763eb35c69abfbbffbd3ca6b2471c81902099ccb3223a'
    root_only_direct_trace = $true
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $identity | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
$identity | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath (Join-Path $OutputRoot 'result.json') -Encoding utf8

$actualOutputEbootSha256 = (Get-FileHash -LiteralPath `
    (Join-Path $outputUsrdir 'EBOOT.BIN') -Algorithm SHA256).Hash.ToLowerInvariant()
$outputContentItem = Get-Item -LiteralPath $outputContent -Force
$outputContentTarget = [IO.Path]::GetFullPath(
    [string]@($outputContentItem.Target)[0])
if ($actualOutputEbootSha256 -ne $expectedEbootSha256 `
        -or $outputContentItem.LinkType -ne 'Junction' `
        -or -not $outputContentTarget.Equals(
            $DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1155 staged output verification failed'
}

Write-Output "WP1155_STAGE_COMPLETE output=$OutputRoot eboot=$expectedEbootSha256"
