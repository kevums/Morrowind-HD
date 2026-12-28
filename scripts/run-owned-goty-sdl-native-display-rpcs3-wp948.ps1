[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [string] $ExpectedEbootSha256 = `
        'a310a8d8d7af4c5f1e9bdb9e2c0bcb554d3863711b87ef39ff0ee761df721128',

    [string] $WorkPackage = 'WP-948',

    [string] $SdlVideoTraceName = `
        'openmw_ps3_wp948_sdl_video_trace.txt',

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 120,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-sdl-subsystem-trace-rpcs3-wp946.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestVideoTrace = Join-Path $rpcs3Root `
    "dev_hdd0\tmp\$SdlVideoTraceName"
$capturedVideoTrace = Join-Path $EvidenceDirectory `
    $SdlVideoTraceName

if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestVideoTrace -Force -ErrorAction SilentlyContinue
}
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedEbootSha256', $ExpectedEbootSha256,
    '-WorkPackage', $WorkPackage,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($ReuseEvidence) {
    $arguments += '-ReuseEvidence'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "$WorkPackage base evidence is incomplete: $resultPath"
}

$videoTraceCopied = $false
if (Test-Path -LiteralPath $guestVideoTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestVideoTrace -Destination $capturedVideoTrace -Force
    $videoTraceCopied = $true
}
$videoText = if ($videoTraceCopied) {
    Get-Content -LiteralPath $capturedVideoTrace -Raw
} else { '' }
$videoStages = @([regex]::Matches($videoText,
    '(?m)^OPENMW_PS3_SDL_VIDEO schema=1 sequence=(\d+) value=(-?\d+)\r?$'))
$videoSequence = @($videoStages | ForEach-Object {
    [int]$_.Groups[1].Value
})
$expectedSequence = @(1..31)
$sequenceComplete = $videoSequence.Count -eq $expectedSequence.Count -and `
    ($videoSequence -join ',') -eq ($expectedSequence -join ',')
$nativeModeAdopted = $videoText -match `
    '(?m)^OPENMW_PS3_SDL_VIDEO schema=1 sequence=19 value=0\r?$' -and `
    $videoText -match `
    '(?m)^OPENMW_PS3_SDL_VIDEO schema=1 sequence=20 value=83886800\r?$'
$videoCompleted = $sequenceComplete -and $nativeModeAdopted -and `
    $videoText -match `
    '(?m)^OPENMW_PS3_SDL_VIDEO schema=1 sequence=31 value=1\r?$'

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp946_gate_passed
$gatePassed = $basePassed -and $videoTraceCopied -and $videoCompleted
$result.work_package = $WorkPackage
$fields = [ordered]@{
    wp946_runner_exit_code = $baseExitCode
    wp946_sdl_subsystem_gate_passed = $basePassed
    sdl_video_trace_captured = $videoTraceCopied
    sdl_video_trace_record_count = $videoStages.Count
    sdl_video_last_stage_sequence = $(if ($videoStages.Count) {
        [int]$videoStages[-1].Groups[1].Value
    } else { 0 })
    sdl_video_sequence_complete = $sequenceComplete
    sdl_native_display_mode_adopted = $nativeModeAdopted
    sdl_video_initialization_completed = $videoCompleted
    wp948_gate_passed = $gatePassed
    wp948_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP948_SDL_NATIVE_DISPLAY base={0} trace={1} records={2} ' +
    'last={3} native_mode={4} complete={5} gate={6}') -f
    [int]$basePassed,
    [int]$videoTraceCopied,
    $videoStages.Count,
    $fields.sdl_video_last_stage_sequence,
    [int]$nativeModeAdopted,
    [int]$videoCompleted,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
