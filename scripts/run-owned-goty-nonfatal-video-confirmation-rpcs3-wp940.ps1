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
    'run-owned-goty-adopted-video-handoff-rpcs3-wp938.ps1'
$expectedEbootSha256 = `
    'f86f93753a50e4c86bad57772614d85c3ae38545928d0b1408f66858c63d592b'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$rpcs3Config = Join-Path $rpcs3Root 'config\config.yml'
$guestConfirmationTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp940_video_confirmation_trace.txt'
$capturedConfirmationTrace = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp940_video_confirmation_trace.txt'

Remove-Item -LiteralPath $guestConfirmationTrace -Force `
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
    '-WorkPackage', 'WP-940'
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
    throw "WP-940 base evidence is incomplete: $resultPath"
}

$confirmationTraceCopied = $false
if (Test-Path -LiteralPath $guestConfirmationTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestConfirmationTrace `
        -Destination $capturedConfirmationTrace -Force
    $confirmationTraceCopied = $true
}
$confirmationText = if ($confirmationTraceCopied) {
    Get-Content -LiteralPath $capturedConfirmationTrace -Raw
} else { '' }
$confirmationAccepted = $confirmationText -match `
    '^OPENMW_PS3_VIDEO_CONFIRMATION schema=1 .* accepted=1\r?\n?$'
$resolutionMatched = $confirmationText -like '*resolution_match=1*'
$stateMatched = $confirmationText -like '*state_match=1*'
$confirmationAdvisoryAccepted = $confirmationAccepted `
    -and (-not $resolutionMatched -or -not $stateMatched)

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 `
    -and [bool]$result.adopted_video_handoff_gate_passed
$gatePassed = $basePassed -and $confirmationTraceCopied `
    -and $confirmationAccepted

$result.work_package = 'WP-940'
$fields = [ordered]@{
    wp938_runner_exit_code = $baseExitCode
    wp938_adopted_video_handoff_gate_passed = $basePassed
    video_confirmation_trace_captured = $confirmationTraceCopied
    video_confirmation_accepted = $confirmationAccepted
    video_confirmation_resolution_matched = $resolutionMatched
    video_confirmation_state_matched = $stateMatched
    video_confirmation_advisory_accepted = $confirmationAdvisoryAccepted
    successful_native_transition_is_authoritative = $confirmationAccepted
    forced_initial_1080p = [bool]$ForceInitial1080p
    wp940_gate_passed = $gatePassed
    wp940_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP940_NONFATAL_VIDEO_CONFIRMATION base={0} trace={1} ' +
    'accepted={2} resolution_match={3} state_match={4} advisory={5} gate={6}') -f
    [int]$basePassed,
    [int]$confirmationTraceCopied,
    [int]$confirmationAccepted,
    [int]$resolutionMatched,
    [int]$stateMatched,
    [int]$confirmationAdvisoryAccepted,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
