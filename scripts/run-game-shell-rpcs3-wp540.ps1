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

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp535.ps1'
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', ([IO.Path]::GetFullPath($Rpcs3Exe)),
    '-Eboot', ([IO.Path]::GetFullPath($Eboot)),
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds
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

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$rpcs3LogPath = Join-Path $EvidenceDirectory 'RPCS3.log'
$requiredStageTrace = 'main_entered,game_shell_begin,pregame_enter,' +
    'pregame_return,pregame_ready,renderer_handoff'
$pregamePattern = 'OPENMW_PS3_PREGAME handoff profile=(\d+) saved=(\d+) ' +
    'reference=(\d+) native=(\d+) bytes=(\d+)'
$shellPattern = 'OPENMW_PS3_GAME_SHELL_BEGIN schema=4 ' +
    'boundary_reset=(\d+) file_marker=(\d+) native_rsx_device=(\d+) ' +
    'native_rsx_sink=(\d+) native_marker=(\d+) frame_lifecycle=(\d+) ' +
    'frame_marker=(\d+) pregame=(\d+) pregame_marker=(\d+) ' +
    'profile=(\d+) binding_generation=(\d+) surface=(\d+)x(\d+)'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else {
    ''
}
$rpcs3LogText = if (Test-Path -LiteralPath $rpcs3LogPath -PathType Leaf) {
    Get-Content -LiteralPath $rpcs3LogPath -Raw
} else {
    ''
}
$pregameMatch = [regex]::Match($ttyText, $pregamePattern)
$shellMatch = [regex]::Match($ttyText, $shellPattern)
$guestExitMatch = [regex]::Match(
    $rpcs3LogText, '_sys_process_exit\(status=(\d+)')
$rsxCellEnomemObserved = $rpcs3LogText -match `
    "'sys_rsx_memory_allocate' failed with 0x80010004 : CELL_ENOMEM"
$pregameHandoffObserved = $pregameMatch.Success
$pregameSavedExactRecordObserved = $pregameMatch.Success `
    -and $pregameMatch.Groups[2].Value -eq '1' `
    -and $pregameMatch.Groups[3].Value -eq '1' `
    -and $pregameMatch.Groups[5].Value -eq '16'
$schema4ShellStatusObserved = $shellMatch.Success
$boundaryResetObserved = $shellMatch.Success `
    -and $shellMatch.Groups[1].Value -eq '1'
$legacyEntryMarkerObserved = $shellMatch.Success `
    -and $shellMatch.Groups[2].Value -eq '1'
$nativeRsxDeviceObserved = $shellMatch.Success `
    -and $shellMatch.Groups[3].Value -eq '1'
$nativeRsxSinkObserved = $shellMatch.Success `
    -and $shellMatch.Groups[4].Value -eq '1'
$nativeRsxMarkerObserved = $shellMatch.Success `
    -and $shellMatch.Groups[5].Value -eq '1'
$frameLifecycleObserved = $shellMatch.Success `
    -and $shellMatch.Groups[6].Value -eq '1'
$frameMarkerObserved = $shellMatch.Success `
    -and $shellMatch.Groups[7].Value -eq '1'
$pregameReadyObserved = $shellMatch.Success `
    -and $shellMatch.Groups[8].Value -eq '1' `
    -and $shellMatch.Groups[9].Value -eq '1'
$surfaceWidth = if ($shellMatch.Success) {
    [int]$shellMatch.Groups[12].Value
} else {
    0
}
$surfaceHeight = if ($shellMatch.Success) {
    [int]$shellMatch.Groups[13].Value
} else {
    0
}
$pregameProfile = if ($pregameMatch.Success) {
    [int]$pregameMatch.Groups[1].Value
} else {
    -1
}
$pregameSavedBytes = if ($pregameMatch.Success) {
    [int]$pregameMatch.Groups[5].Value
} else {
    0
}
$guestExitStatus = if ($guestExitMatch.Success) {
    [int]$guestExitMatch.Groups[1].Value
} else {
    -1
}
$stageTraceComplete = $false
$completeGameShellObserved = $false
$baseMarkerFalsePositive = $false
if (Test-Path -LiteralPath $resultPath -PathType Leaf) {
    $result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $stageTraceComplete = $result.startup_stage_trace -eq $requiredStageTrace
    $completeGameShellObserved = $baseExitCode -eq 0 `
        -and $stageTraceComplete `
        -and $pregameSavedExactRecordObserved `
        -and $boundaryResetObserved `
        -and $legacyEntryMarkerObserved `
        -and $nativeRsxDeviceObserved `
        -and $nativeRsxSinkObserved `
        -and $nativeRsxMarkerObserved `
        -and $frameLifecycleObserved `
        -and $frameMarkerObserved `
        -and $pregameReadyObserved `
        -and $surfaceWidth -gt 0 `
        -and $surfaceHeight -gt 0
    $baseMarkerFalsePositive = [bool]$result.marker_observed `
        -and -not $completeGameShellObserved
    $result.work_package = 'WP-540'
    $result.native_rsx_sink_expected = $true
    $result.native_frame_lifecycle_expected = $true
    $result | Add-Member -NotePropertyName diagnostic_pregame_automation `
        -NotePropertyValue $true -Force
    $result | Add-Member -NotePropertyName base_runner_exit_code `
        -NotePropertyValue $baseExitCode -Force
    $result | Add-Member -NotePropertyName stage_trace_complete `
        -NotePropertyValue $stageTraceComplete -Force
    $result | Add-Member -NotePropertyName pregame_handoff_observed `
        -NotePropertyValue $pregameHandoffObserved -Force
    $result | Add-Member `
        -NotePropertyName pregame_saved_exact_record_observed `
        -NotePropertyValue $pregameSavedExactRecordObserved -Force
    $result | Add-Member -NotePropertyName pregame_profile `
        -NotePropertyValue $pregameProfile -Force
    $result | Add-Member -NotePropertyName pregame_saved_bytes `
        -NotePropertyValue $pregameSavedBytes -Force
    $result | Add-Member -NotePropertyName schema4_shell_status_observed `
        -NotePropertyValue $schema4ShellStatusObserved -Force
    $result | Add-Member -NotePropertyName boundary_reset_observed `
        -NotePropertyValue $boundaryResetObserved -Force
    $result | Add-Member -NotePropertyName legacy_entry_marker_observed `
        -NotePropertyValue $legacyEntryMarkerObserved -Force
    $result | Add-Member -NotePropertyName native_rsx_device_observed `
        -NotePropertyValue $nativeRsxDeviceObserved -Force
    $result | Add-Member -NotePropertyName native_rsx_sink_observed `
        -NotePropertyValue $nativeRsxSinkObserved -Force
    $result | Add-Member -NotePropertyName native_rsx_marker_observed `
        -NotePropertyValue $nativeRsxMarkerObserved -Force
    $result | Add-Member -NotePropertyName frame_lifecycle_observed `
        -NotePropertyValue $frameLifecycleObserved -Force
    $result | Add-Member -NotePropertyName frame_marker_observed `
        -NotePropertyValue $frameMarkerObserved -Force
    $result | Add-Member -NotePropertyName pregame_ready_observed `
        -NotePropertyValue $pregameReadyObserved -Force
    $result | Add-Member -NotePropertyName surface_width `
        -NotePropertyValue $surfaceWidth -Force
    $result | Add-Member -NotePropertyName surface_height `
        -NotePropertyValue $surfaceHeight -Force
    $result | Add-Member -NotePropertyName complete_game_shell_observed `
        -NotePropertyValue $completeGameShellObserved -Force
    $result | Add-Member -NotePropertyName strict_shell_gate_passed `
        -NotePropertyValue $completeGameShellObserved -Force
    $result | Add-Member -NotePropertyName base_marker_false_positive `
        -NotePropertyValue $baseMarkerFalsePositive -Force
    $result | Add-Member -NotePropertyName rsx_cell_enomem_observed `
        -NotePropertyValue $rsxCellEnomemObserved -Force
    $result | Add-Member -NotePropertyName guest_exit_status `
        -NotePropertyValue $guestExitStatus -Force
    $result | Add-Member -NotePropertyName strict_shell_gate_exit_code `
        -NotePropertyValue $(if ($completeGameShellObserved) { 0 } else { 1 }) `
        -Force
    $result | ConvertTo-Json -Depth 4 | Set-Content `
        -LiteralPath $resultPath -Encoding utf8
    $result.PSObject.Properties | ForEach-Object {
        '{0}={1}' -f $_.Name, $_.Value
    } | Set-Content -LiteralPath $resultTextPath -Encoding utf8
}

Write-Output (
    'WP540_DIAGNOSTIC_PREGAME_AUTOMATION enabled=1 ' +
    "complete_game_shell=$($completeGameShellObserved ? 1 : 0) " +
    "base_marker_false_positive=$($baseMarkerFalsePositive ? 1 : 0)")
if (-not $completeGameShellObserved) {
    exit 1
}
