[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [string] $ExpectedEbootSha256 = `
        '93dfdee6c6aaa1d86fd79c03bfa063dfbac16644f859963b0c7851cd00835604',

    [string] $WorkPackage = 'WP-946',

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
    'run-owned-goty-engine-entry-trace-rpcs3-wp942.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestConstructorTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp944_engine_constructor_trace.txt'
$capturedConstructorTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp944_engine_constructor_trace.txt'
$guestSdlTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp946_sdl_initialization_trace.txt'
$capturedSdlTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp946_sdl_initialization_trace.txt'

if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestConstructorTrace, $guestSdlTrace -Force `
        -ErrorAction SilentlyContinue
}
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-ExpectedEbootSha256', $ExpectedEbootSha256,
    '-WorkPackage', $WorkPackage
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
if ($ReuseEvidence) {
    $reuseResultPath = Join-Path $EvidenceDirectory 'result.json'
    if (-not (Test-Path -LiteralPath $reuseResultPath -PathType Leaf)) {
        throw "$WorkPackage reusable base evidence is incomplete: $reuseResultPath"
    }
    $reuseResult = Get-Content -LiteralPath $reuseResultPath -Raw | ConvertFrom-Json
    $expectedHash = $ExpectedEbootSha256.ToLowerInvariant()
    $actualHash = (Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant()
    $resultHash = [string]$reuseResult.eboot_sha256
    $baseExitCode = if (
        [bool]$reuseResult.wp942_gate_passed -and
        $actualHash -eq $expectedHash -and
        $resultHash -eq $expectedHash
    ) { 0 } else { 1 }
} else {
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "$WorkPackage base evidence is incomplete: $resultPath"
}

$constructorTraceCopied = $false
if (Test-Path -LiteralPath $guestConstructorTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestConstructorTrace `
        -Destination $capturedConstructorTrace -Force
    $constructorTraceCopied = $true
}
$sdlTraceCopied = $false
if (Test-Path -LiteralPath $guestSdlTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestSdlTrace -Destination $capturedSdlTrace -Force
    $sdlTraceCopied = $true
}
$constructorText = if ($constructorTraceCopied) {
    Get-Content -LiteralPath $capturedConstructorTrace -Raw
} else { '' }
$sdlText = if ($sdlTraceCopied) {
    Get-Content -LiteralPath $capturedSdlTrace -Raw
} else { '' }
$constructorStages = @([regex]::Matches($constructorText,
    '(?m)^OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=(\d+) value=(\d+)\r?$'))
$sdlStages = @([regex]::Matches($sdlText,
    '(?m)^OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=(\d+) value=(\d+)\r?$'))
$lastConstructorStage = if ($constructorStages.Count -gt 0) {
    [int]$constructorStages[-1].Groups[1].Value
} else { 0 }
$lastSdlStage = if ($sdlStages.Count -gt 0) {
    [int]$sdlStages[-1].Groups[1].Value
} else { 0 }
$allocationCompleted = $constructorText -match `
    '(?m)^OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 sequence=15 value=1\r?$'
$sdlCompleted = $sdlText -match `
    '(?m)^OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=10 value=1090080\r?$'

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp942_gate_passed
$gatePassed = $basePassed -and $constructorTraceCopied -and `
    $allocationCompleted -and $sdlTraceCopied -and $sdlCompleted

$result.work_package = $WorkPackage
$fields = [ordered]@{
    wp942_runner_exit_code = $baseExitCode
    wp942_engine_entry_gate_passed = $basePassed
    constructor_trace_captured = $constructorTraceCopied
    constructor_trace_record_count = $constructorStages.Count
    constructor_last_stage_sequence = $lastConstructorStage
    constructor_allocation_completed = $allocationCompleted
    sdl_initialization_trace_captured = $sdlTraceCopied
    sdl_initialization_trace_record_count = $sdlStages.Count
    sdl_initialization_last_stage_sequence = $lastSdlStage
    sdl_all_subsystems_initialized = $sdlCompleted
    wp946_gate_passed = $gatePassed
    wp946_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP946_SDL_SUBSYSTEMS base={0} constructor={1} sdl={2} ' +
    'sdl_records={3} sdl_last={4} allocation_complete={5} gate={6}') -f
    [int]$basePassed,
    [int]$constructorTraceCopied,
    [int]$sdlTraceCopied,
    $sdlStages.Count,
    $lastSdlStage,
    [int]$allocationCompleted,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
