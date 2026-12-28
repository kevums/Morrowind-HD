[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 120,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [string] $ExpectedEbootSha256 = `
        '401426ffe943a369b120ce32bf80713fb1cf723335f42ffca71dea66f39d3cdd',

    [string] $WorkPackage = 'WP-942'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-adopted-video-handoff-rpcs3-wp938.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$rpcs3Config = Join-Path $rpcs3Root 'config\config.yml'
$guestConfirmationTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp940_video_confirmation_trace.txt'
$guestEngineTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp942_engine_trace.txt'
$capturedConfirmationTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp940_video_confirmation_trace.txt'
$capturedEngineTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp942_engine_trace.txt'

Remove-Item -LiteralPath $guestConfirmationTrace, $guestEngineTrace -Force `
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
    '-ExpectedEbootSha256', $ExpectedEbootSha256,
    '-WorkPackage', $WorkPackage
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
$baseExitCode = 1
$originalConfig = $null
try {
    if ($ForceInitial1080p) {
        if (-not (Test-Path -LiteralPath $rpcs3Config -PathType Leaf)) {
            throw "RPCS3 config is missing: $rpcs3Config"
        }
        $originalConfig = [IO.File]::ReadAllBytes($rpcs3Config)
        $configText = [Text.Encoding]::UTF8.GetString($originalConfig)
        $configText = [regex]::Replace($configText,
            '(?m)^([ \t]{2}Resolution:[ \t]*).+$', '${1}1920x1080', 1)
        if ($configText -notmatch `
                '(?m)^[ \t]{2}Resolution:[ \t]*1920x1080\s*$') {
            throw 'Could not force RPCS3 initial resolution to 1920x1080.'
        }
        [IO.File]::WriteAllText($rpcs3Config, $configText,
            [Text.UTF8Encoding]::new($false))
    }
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}
finally {
    if ($null -ne $originalConfig) {
        [IO.File]::WriteAllBytes($rpcs3Config, $originalConfig)
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-942 base evidence is incomplete: $resultPath"
}

$confirmationTraceCopied = $false
if (Test-Path -LiteralPath $guestConfirmationTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestConfirmationTrace `
        -Destination $capturedConfirmationTrace -Force
    $confirmationTraceCopied = $true
}
$engineTraceCopied = $false
if (Test-Path -LiteralPath $guestEngineTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestEngineTrace `
        -Destination $capturedEngineTrace -Force
    $engineTraceCopied = $true
}
$confirmationText = if ($confirmationTraceCopied) {
    Get-Content -LiteralPath $capturedConfirmationTrace -Raw
} else { '' }
$confirmationAccepted = $confirmationText -match `
    '^OPENMW_PS3_VIDEO_CONFIRMATION schema=1 .* accepted=1\r?\n?$'
$engineText = if ($engineTraceCopied) {
    Get-Content -LiteralPath $capturedEngineTrace -Raw
} else { '' }
$engineStages = @([regex]::Matches($engineText,
    '(?m)^OPENMW_PS3_ENGINE_STAGE schema=1 sequence=(\d+) value=(\d+)\r?$'))
$lastEngineStage = if ($engineStages.Count -gt 0) {
    [int]$engineStages[-1].Groups[1].Value
} else { 0 }
$engineGoReached = $lastEngineStage -ge 13

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 `
    -and [bool]$result.adopted_video_handoff_gate_passed
$gatePassed = $basePassed -and $confirmationTraceCopied `
    -and $confirmationAccepted -and $engineTraceCopied -and $engineGoReached

$result.work_package = $WorkPackage
$fields = [ordered]@{
    wp938_runner_exit_code = $baseExitCode
    wp938_adopted_video_handoff_gate_passed = $basePassed
    video_confirmation_trace_captured = $confirmationTraceCopied
    video_confirmation_accepted = $confirmationAccepted
    engine_trace_captured = $engineTraceCopied
    engine_trace_record_count = $engineStages.Count
    engine_last_stage_sequence = $lastEngineStage
    engine_go_begin_reached = $engineGoReached
    forced_initial_1080p = [bool]$ForceInitial1080p
    wp942_gate_passed = $gatePassed
    wp942_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP942_ENGINE_ENTRY base={0} confirmation={1} trace={2} ' +
    'last_stage={3} engine_go={4} gate={5}') -f
    [int]$basePassed,
    [int]$confirmationAccepted,
    [int]$engineTraceCopied,
    $lastEngineStage,
    [int]$engineGoReached,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
