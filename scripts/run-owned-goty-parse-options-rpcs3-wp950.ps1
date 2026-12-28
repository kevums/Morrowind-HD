[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateSet(951, 952, 953, 954)]
    [int] $Variant,

    [string] $ExpectedEbootSha256 = `
        'b6159b8177d00c9c30c5a00d49838f516a01e6fe4961e234d09363dea6c93d07',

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
    'run-owned-goty-sdl-native-display-rpcs3-wp948.ps1'
$workPackage = "WP-$Variant"
$parseTraceName = "openmw_ps3_wp${Variant}_parse_options_trace.txt"
$exceptionTraceName = "openmw_ps3_wp${Variant}_exception.txt"
$runtimeLogName = if ($Variant -ge 952) {
    "openmw-wp${Variant}.log"
} else { 'openmw.log' }

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestParseTrace = Join-Path $rpcs3Root "dev_hdd0\tmp\$parseTraceName"
$guestExceptionTrace = Join-Path $rpcs3Root "dev_hdd0\tmp\$exceptionTraceName"
$guestRuntimeLog = if ($Variant -ge 952) {
    Join-Path $rpcs3Root "dev_hdd0\tmp\$runtimeLogName"
} else { $null }

if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestParseTrace -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestExceptionTrace -Force -ErrorAction SilentlyContinue
    if ($null -ne $guestRuntimeLog) {
        Remove-Item -LiteralPath $guestRuntimeLog -Force -ErrorAction SilentlyContinue
    }
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedEbootSha256', $ExpectedEbootSha256,
    '-WorkPackage', $workPackage,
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
    throw "$workPackage base evidence is incomplete: $resultPath"
}

$capturedParseTrace = Join-Path $EvidenceDirectory $parseTraceName
$parseTraceCopied = Test-Path -LiteralPath $guestParseTrace -PathType Leaf
if ($parseTraceCopied) {
    Copy-Item -LiteralPath $guestParseTrace -Destination $capturedParseTrace -Force
}
$parseText = if ($parseTraceCopied) {
    Get-Content -LiteralPath $capturedParseTrace -Raw
} else { '' }
$parseStages = @([regex]::Matches($parseText,
    '(?m)^OPENMW_PS3_PARSE_OPTIONS schema=1 variant=(\d+) sequence=(\d+) value=(\d+)\r?$'))
$parseVariants = @($parseStages | ForEach-Object { [int]$_.Groups[1].Value })
$parseSequence = @($parseStages | ForEach-Object { [int]$_.Groups[2].Value })
$expectedSequence = @(1..30)
$sequenceComplete = $parseSequence.Count -eq $expectedSequence.Count -and `
    ($parseSequence -join ',') -eq ($expectedSequence -join ',')
$variantMatched = $parseVariants.Count -eq 30 -and `
    @($parseVariants | Where-Object { $_ -ne $Variant }).Count -eq 0
$parseCompleted = $sequenceComplete -and $variantMatched -and `
    $parseText -match (
        '(?m)^OPENMW_PS3_PARSE_OPTIONS schema=1 variant={0} sequence=30 value=1\r?$' -f $Variant)

$exceptionCopied = $false
if (Test-Path -LiteralPath $guestExceptionTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestExceptionTrace `
        -Destination (Join-Path $EvidenceDirectory $exceptionTraceName) -Force
    $exceptionCopied = $true
}
$runtimeLogCopied = $false
if ($null -ne $guestRuntimeLog -and `
        (Test-Path -LiteralPath $guestRuntimeLog -PathType Leaf)) {
    Copy-Item -LiteralPath $guestRuntimeLog `
        -Destination (Join-Path $EvidenceDirectory $runtimeLogName) -Force
    $runtimeLogCopied = $true
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp948_gate_passed
$gatePassed = $basePassed -and $parseTraceCopied -and $parseCompleted -and `
    -not $exceptionCopied
$result.work_package = $workPackage
$fields = [ordered]@{
    wp948_runner_exit_code = $baseExitCode
    wp948_native_display_gate_passed = $basePassed
    parse_options_batch_variant = $Variant
    parse_options_trace_captured = $parseTraceCopied
    parse_options_trace_record_count = $parseStages.Count
    parse_options_last_stage_sequence = $(if ($parseStages.Count) {
        [int]$parseStages[-1].Groups[2].Value
    } else { 0 })
    parse_options_sequence_complete = $sequenceComplete
    parse_options_variant_matched = $variantMatched
    parse_options_completed = $parseCompleted
    fatal_exception_trace_observed = $exceptionCopied
    runtime_log_captured = $runtimeLogCopied
    wp950_gate_passed = $gatePassed
    wp950_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP950_PARSE_OPTIONS variant={0} base={1} trace={2} records={3} ' +
    'last={4} complete={5} exception={6} log={7} gate={8}') -f
    $Variant,
    [int]$basePassed,
    [int]$parseTraceCopied,
    $parseStages.Count,
    $fields.parse_options_last_stage_sequence,
    [int]$parseCompleted,
    [int]$exceptionCopied,
    [int]$runtimeLogCopied,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
