[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1800)]
    [int] $TimeoutSeconds = 600,

    [ValidateRange(0, 16)]
    [int] $MaxPpuCompileThreads = 0,

    [switch] $DisablePpuLlvmPrecompilation,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp470.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$startupTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp530_startup_trace.txt'
$capturedTrace = Join-Path $EvidenceDirectory 'guest-startup-trace.txt'

if (-not (Test-Path -LiteralPath $baseRunner -PathType Leaf)) {
    throw "WP-470 base runner is missing: $baseRunner"
}
Remove-Item -LiteralPath $startupTrace -Force -ErrorAction SilentlyContinue

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostMarkerSeconds', 5,
    '-ContinuePastLoaderBoundary',
    '-EvidenceWorkPackage', 'WP-530'
)
if ($MaxPpuCompileThreads -gt 0) {
    $arguments += @('-MaxPpuCompileThreads', $MaxPpuCompileThreads)
}
if ($DisablePpuLlvmPrecompilation) {
    $arguments += '-DisablePpuLlvmPrecompilation'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$stagePattern = 'OPENMW_PS3_STARTUP_STAGE schema=1 sequence=(\d+)'
$stageNames = @{
    1 = 'main_entered'
    2 = 'game_shell_begin'
    3 = 'pregame_enter'
    4 = 'pregame_return'
    5 = 'pregame_ready'
    6 = 'renderer_handoff'
}
$startupStages = @()
try {
    if (Test-Path -LiteralPath $startupTrace -PathType Leaf) {
        Copy-Item -LiteralPath $startupTrace -Destination $capturedTrace -Force
        $traceText = Get-Content -LiteralPath $startupTrace -Raw
        $startupStages = @([regex]::Matches($traceText, $stagePattern) |
            ForEach-Object {
                $sequence = [int]$_.Groups[1].Value
                if ($stageNames.ContainsKey($sequence)) {
                    $stageNames[$sequence]
                } else {
                    "unknown_$sequence"
                }
            })
    }

    $resultPath = Join-Path $EvidenceDirectory 'result.json'
    $resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
    if (Test-Path -LiteralPath $resultPath -PathType Leaf) {
        $result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
        $result | Add-Member -NotePropertyName startup_trace_observed `
            -NotePropertyValue ($startupStages.Count -gt 0)
        $result | Add-Member -NotePropertyName startup_stage_trace `
            -NotePropertyValue ($startupStages -join ',')
        $result | Add-Member -NotePropertyName application_main_observed `
            -NotePropertyValue ($startupStages -contains 'main_entered')
        $result | Add-Member -NotePropertyName game_shell_begin_observed `
            -NotePropertyValue ($startupStages -contains 'game_shell_begin')
        $result | Add-Member -NotePropertyName pregame_enter_observed `
            -NotePropertyValue ($startupStages -contains 'pregame_enter')
        $result | Add-Member -NotePropertyName pregame_return_observed `
            -NotePropertyValue ($startupStages -contains 'pregame_return')
        $result | Add-Member -NotePropertyName renderer_handoff_observed `
            -NotePropertyValue ($startupStages -contains 'renderer_handoff')
        $result | ConvertTo-Json -Depth 4 | Set-Content `
            -LiteralPath $resultPath -Encoding utf8
        @(
            "startup_trace_observed=$($startupStages.Count -gt 0)",
            "startup_stage_trace=$($startupStages -join ',')",
            "application_main_observed=$($startupStages -contains 'main_entered')",
            "game_shell_begin_observed=$($startupStages -contains 'game_shell_begin')",
            "pregame_enter_observed=$($startupStages -contains 'pregame_enter')",
            "pregame_return_observed=$($startupStages -contains 'pregame_return')",
            "renderer_handoff_observed=$($startupStages -contains 'renderer_handoff')"
        ) | Add-Content -LiteralPath $resultTextPath -Encoding utf8
    }
}
finally {
    Remove-Item -LiteralPath $startupTrace -Force -ErrorAction SilentlyContinue
}

Write-Output "WP530_STARTUP_TRACE stages=$($startupStages -join ',')"
exit $baseExitCode
