[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 120,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-engine-entry-trace-rpcs3-wp942.ps1'
$expectedEbootSha256 = `
    '8af139c80f1ae181d79ac416ee41d762a60a766bb79f60ed12e83bfda4920d41'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestConstructorTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp944_engine_constructor_trace.txt'
$capturedConstructorTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp944_engine_constructor_trace.txt'

Remove-Item -LiteralPath $guestConstructorTrace -Force `
    -ErrorAction SilentlyContinue
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-WorkPackage', 'WP-944'
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-944 base evidence is incomplete: $resultPath"
}

$constructorTraceCopied = $false
if (Test-Path -LiteralPath $guestConstructorTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestConstructorTrace `
        -Destination $capturedConstructorTrace -Force
    $constructorTraceCopied = $true
}
$constructorText = if ($constructorTraceCopied) {
    Get-Content -LiteralPath $capturedConstructorTrace -Raw
} else { '' }
$constructorStages = @([regex]::Matches($constructorText,
    '(?m)^OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=(\d+) value=(\d+)\r?$'))
$lastConstructorStage = if ($constructorStages.Count -gt 0) {
    [int]$constructorStages[-1].Groups[1].Value
} else { 0 }
$allocationCompleted = $constructorText -match `
    '(?m)^OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=15 value=1\r?$'

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp942_gate_passed
$gatePassed = $basePassed -and $constructorTraceCopied -and $allocationCompleted

$result.work_package = 'WP-944'
$fields = [ordered]@{
    wp942_runner_exit_code = $baseExitCode
    wp942_engine_entry_gate_passed = $basePassed
    constructor_trace_captured = $constructorTraceCopied
    constructor_trace_record_count = $constructorStages.Count
    constructor_last_stage_sequence = $lastConstructorStage
    constructor_allocation_completed = $allocationCompleted
    wp944_gate_passed = $gatePassed
    wp944_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP944_ENGINE_CONSTRUCTOR base={0} trace={1} records={2} ' +
    'last_stage={3} allocation_complete={4} gate={5}') -f
    [int]$basePassed,
    [int]$constructorTraceCopied,
    $constructorStages.Count,
    $lastConstructorStage,
    [int]$allocationCompleted,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
