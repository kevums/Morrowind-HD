[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [string] $ExpectedEbootSha256 = `
        'a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2',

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
    'run-owned-goty-parse-options-rpcs3-wp950.ps1'
$traceName = 'openmw_ps3_wp954_defaults_settings_trace.txt'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestTrace = Join-Path $rpcs3Root "dev_hdd0\tmp\$traceName"
$capturedTrace = Join-Path $EvidenceDirectory $traceName

if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestTrace -Force -ErrorAction SilentlyContinue
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-Variant', 954,
    '-ExpectedEbootSha256', $ExpectedEbootSha256,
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
    throw "WP-954 base evidence is incomplete: $resultPath"
}

$traceCopied = Test-Path -LiteralPath $guestTrace -PathType Leaf
if ($traceCopied) {
    Copy-Item -LiteralPath $guestTrace -Destination $capturedTrace -Force
}
$traceText = if ($traceCopied) {
    Get-Content -LiteralPath $capturedTrace -Raw
} else { '' }
$stages = @([regex]::Matches($traceText,
    '(?m)^OPENMW_PS3_DEFAULTS_SETTINGS schema=1 variant=(\d+) sequence=(\d+) value=(\d+)\r?$'))
$variants = @($stages | ForEach-Object { [int]$_.Groups[1].Value })
$sequences = @($stages | ForEach-Object { [int]$_.Groups[2].Value })
$values = @($stages | ForEach-Object { [int64]$_.Groups[3].Value })
$expectedSequence = @(1..11)
$sequenceComplete = $sequences.Count -eq $expectedSequence.Count -and `
    ($sequences -join ',') -eq ($expectedSequence -join ',')
$variantMatched = $variants.Count -eq 11 -and `
    @($variants | Where-Object { $_ -ne 954 }).Count -eq 0
$metadataExists = $stages.Count -ge 3 -and $values[2] -eq 1
$nativeOpenComplete = $stages.Count -ge 4 -and $values[3] -eq 1
$nativeBytes = if ($stages.Count -ge 5) { $values[4] } else { 0 }
$parserSettings = if ($stages.Count -ge 7) { $values[6] } else { 0 }
$initializedSettings = if ($stages.Count -ge 11) { $values[10] } else { 0 }
$directDefaultsCompleted = $sequenceComplete -and $variantMatched -and `
    $nativeOpenComplete -and $nativeBytes -eq 61004 -and `
    $parserSettings -gt 0 -and $initializedSettings -gt 0

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp950_gate_passed
$gatePassed = $basePassed -and $traceCopied -and $directDefaultsCompleted
$result.work_package = 'WP-954'
$fields = [ordered]@{
    wp950_runner_exit_code = $baseExitCode
    wp950_parse_options_gate_passed = $basePassed
    defaults_settings_trace_captured = $traceCopied
    defaults_settings_trace_record_count = $stages.Count
    defaults_settings_last_stage_sequence = $(if ($stages.Count) {
        [int]$stages[-1].Groups[2].Value
    } else { 0 })
    defaults_settings_sequence_complete = $sequenceComplete
    defaults_settings_variant_matched = $variantMatched
    defaults_metadata_exists = $metadataExists
    defaults_native_open_completed = $nativeOpenComplete
    defaults_native_bytes = $nativeBytes
    defaults_parsed_settings = $parserSettings
    defaults_initialized_settings = $initializedSettings
    direct_default_settings_completed = $directDefaultsCompleted
    wp954_gate_passed = $gatePassed
    wp954_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP954_DIRECT_DEFAULTS base={0} trace={1} records={2} ' +
    'metadata={3} native={4} bytes={5} parsed={6} initialized={7} gate={8}') -f
    [int]$basePassed,
    [int]$traceCopied,
    $stages.Count,
    [int]$metadataExists,
    [int]$nativeOpenComplete,
    $nativeBytes,
    $parserSettings,
    $initializedSettings,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
