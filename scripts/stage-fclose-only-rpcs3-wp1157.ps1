[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Eboot,
    [Parameter(Mandatory = $true)] [string] $BaseStageRoot,
    [Parameter(Mandatory = $true)] [string] $OutputRoot,
    [Parameter(Mandatory = $true)] [string] $DataFilesRoot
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
$sourceContent = Join-Path $sourceStage 'USRDIR\userdata\openmw\owned-goty-v1\content'

$expectedBaseManifestSha256 = '91462ab4aedc5bc68ec3d4cb42a5cb583bc3104f3ae67ba0405153688a4d899a'
$expectedBaseResultSha256 = '6d3bd8b70053d9e87c8f6bfcc7448bc84d2f034846c49a67d7b4a68eac4a53fe'
$expectedEbootSha256 = '7affd8ac61edd631a9685867459ca54e0758950adb74401ab300b2f0c4b5d641'

foreach ($required in @(
        $Eboot,
        (Join-Path $sourceStage 'PARAM.SFO'),
        (Join-Path $sourceStage 'USRDIR\config'),
        (Join-Path $sourceStage 'USRDIR\openmw'),
        (Join-Path $sourceStage 'USRDIR\ps3-lowmem'),
        (Join-Path $sourceStage 'USRDIR\userdata\openmw\saves\player\Autosave.omwsave'),
        $sourceManifest,
        $sourceResult,
        (Join-Path $DataFilesRoot 'Morrowind.esm')
    )) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "WP1157 staging input is missing: $required"
    }
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1157 output already exists: $OutputRoot"
}

$manifestSha256 = (Get-FileHash -LiteralPath $sourceManifest -Algorithm SHA256).Hash.ToLowerInvariant()
$resultSha256 = (Get-FileHash -LiteralPath $sourceResult -Algorithm SHA256).Hash.ToLowerInvariant()
$ebootSha256 = (Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant()
if ($manifestSha256 -ne $expectedBaseManifestSha256 `
        -or $resultSha256 -ne $expectedBaseResultSha256 `
        -or $ebootSha256 -ne $expectedEbootSha256) {
    throw 'WP1157 staging input identity drifted'
}

$sourceContentItem = Get-Item -LiteralPath $sourceContent -Force
$sourceContentTarget = [IO.Path]::GetFullPath([string]@($sourceContentItem.Target)[0])
if ($sourceContentItem.LinkType -ne 'Junction' `
        -or -not $sourceContentTarget.Equals($DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1157 source content junction drifted'
}

$outputStage = Join-Path $OutputRoot 'stage'
$outputUsrdir = Join-Path $outputStage 'USRDIR'
$outputSave = Join-Path $outputUsrdir 'userdata\openmw\saves\player\Autosave.omwsave'
$outputContent = Join-Path $outputUsrdir 'userdata\openmw\owned-goty-v1\content'
New-Item -ItemType Directory -Path $outputUsrdir -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $sourceStage 'PARAM.SFO') -Destination $outputStage
foreach ($directory in @('config', 'openmw', 'ps3-lowmem')) {
    Copy-Item -LiteralPath (Join-Path $sourceStage "USRDIR\$directory") `
        -Destination $outputUsrdir -Recurse
}
New-Item -ItemType Directory -Path (Split-Path -Parent $outputSave) -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $sourceStage 'USRDIR\userdata\openmw\saves\player\Autosave.omwsave') `
    -Destination $outputSave
New-Item -ItemType Directory -Path (Split-Path -Parent $outputContent) -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $outputUsrdir 'userdata\openmw\screenshots') -Force | Out-Null
New-Item -ItemType Junction -Path $outputContent -Target $DataFilesRoot | Out-Null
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
[IO.File]::WriteAllLines((Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'), $manifestLines, [Text.UTF8Encoding]::new($false))

$identity = Get-Content -LiteralPath $sourceResult -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1157-FCLOSE-ONLY-ROOT-TRACE'
    purpose = 'isolate explicit file flushing as the physical PS3 exit trigger'
    parse_options_variant = 1157
    trace_writer = 'root_only_fprintf_fclose'
    trace_line_builder = 'none'
    primary_trace = '/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt'
    rejected_trace = '/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt'
    rejected_trace_compiled = $false
    raw_lv2_trace_writer = $false
    explicit_file_flush = $false
    fclose_flush = $true
    eboot_bytes = 18474112
    eboot_sha256 = $expectedEbootSha256
    raw_openmw_bytes = 94441616
    raw_openmw_sha256 = 'b352aed0377f8bb6f938962e0fd207832fcfbea8ef9e1d8f9cbd3081df1589fa'
    linked_elf_bytes = 55846232
    linked_elf_sha256 = 'aed6232ceb9fc4e88fdcbe590d15541fd96de0f0447b2e44a30a1d427336a307'
    root_only_direct_trace = $true
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $identity | Add-Member -NotePropertyName $update.Key -NotePropertyValue $update.Value -Force
}
$identity | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $OutputRoot 'result.json') -Encoding utf8

$actualEboot = (Get-FileHash -LiteralPath (Join-Path $outputUsrdir 'EBOOT.BIN') -Algorithm SHA256).Hash.ToLowerInvariant()
$outputContentItem = Get-Item -LiteralPath $outputContent -Force
$outputContentTarget = [IO.Path]::GetFullPath([string]@($outputContentItem.Target)[0])
if ($actualEboot -ne $expectedEbootSha256 `
        -or $outputContentItem.LinkType -ne 'Junction' `
        -or -not $outputContentTarget.Equals($DataFilesRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1157 staged output verification failed'
}

Write-Output "WP1157_STAGE_COMPLETE output=$OutputRoot eboot=$expectedEbootSha256"
