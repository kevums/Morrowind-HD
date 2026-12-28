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
    '835146de6872e8325d21444537942598291fd1546b8b2ace7df9724a4534bb91'
$expectedBaseResultSha256 = `
    '4d81183747bcd17a0dfef0697a7058ae805fcf9f595f1ce19437b26e35a26de3'
$expectedEbootSha256 = `
    '97bb634e3793e0a68e3cef17a2284a34a0de9489138e10def9403c1c199fe3b9'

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
        throw "WP1153 staging input is missing: $required"
    }
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1153 output already exists: $OutputRoot"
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
    throw 'WP1153 staging input identity drifted'
}

$sourceContentItem = Get-Item -LiteralPath $sourceContent -Force
$sourceContentTarget = [IO.Path]::GetFullPath(
    [string]@($sourceContentItem.Target)[0])
if ($sourceContentItem.LinkType -ne 'Junction' `
        -or -not $sourceContentTarget.Equals(
            $DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1153 source content junction drifted'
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
Copy-Item -LiteralPath (Join-Path $sourceStage 'USRDIR\config') `
    -Destination $outputUsrdir -Recurse
Copy-Item -LiteralPath (Join-Path $sourceStage 'USRDIR\openmw') `
    -Destination $outputUsrdir -Recurse
Copy-Item -LiteralPath (Join-Path $sourceStage 'USRDIR\ps3-lowmem') `
    -Destination $outputUsrdir -Recurse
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
    work_package = 'WP-1153-DIRECT-FPRINTF-TRACE'
    parse_options_variant = 1153
    trace_writer = 'direct_fprintf_fflush_fclose'
    trace_line_builder = 'none'
    raw_lv2_trace_writer = $false
    eboot_bytes = (Get-Item -LiteralPath $Eboot).Length
    eboot_sha256 = $expectedEbootSha256
    raw_openmw_bytes = 94441616
    raw_openmw_sha256 = `
        '82cdea51301e7b79d6fc3bee52332e048ae9ceaab4e46bada76dd94341399a77'
    linked_elf_bytes = 55846232
    linked_elf_sha256 = `
        '3a8a5f570ce9da3b6380613d69b9024f9a8edac8e26907ff7ff1d0524f50da23'
    direct_fprintf_trace = $true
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
    throw 'WP1153 staged output verification failed'
}

Write-Output "WP1153_STAGE_COMPLETE output=$OutputRoot eboot=$expectedEbootSha256"
