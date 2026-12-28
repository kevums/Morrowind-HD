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
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$markerFiles = @(
    @{
        Guest = Join-Path $rpcs3Root `
            'dev_hdd0\tmp\openmw_ps3_wp475_rsx_sink.txt'
        Evidence = 'guest-native-rsx-marker.txt'
        Token = 'OPENMW_PS3_NATIVE_RSX_SINK_READY schema=1 installed=1'
    },
    @{
        Guest = Join-Path $rpcs3Root `
            'dev_hdd0\tmp\openmw_ps3_wp480_frame_lifecycle.txt'
        Evidence = 'guest-native-frame-marker.txt'
        Token = 'OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_READY schema=1 installed=1'
    },
    @{
        Guest = Join-Path $rpcs3Root `
            'dev_hdd0\tmp\openmw_ps3_wp495_pregame_handoff.txt'
        Evidence = 'guest-native-pregame-marker.txt'
        Token = 'OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1'
    }
)

foreach ($markerFile in $markerFiles) {
    Remove-Item -LiteralPath $markerFile.Guest -Force `
        -ErrorAction SilentlyContinue
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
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
$shellPattern = 'OPENMW_PS3_GAME_SHELL_BEGIN schema=5 ' +
    'boundary_reset=(\d+) file_marker=(\d+) rsx_context_handoff=(\d+) ' +
    'native_rsx_device=(\d+) native_rsx_sink=(\d+) native_marker=(\d+) ' +
    'frame_lifecycle=(\d+) frame_marker=(\d+) pregame=(\d+) ' +
    'pregame_marker=(\d+) profile=(\d+) binding_generation=(\d+) ' +
    'surface=(\d+)x(\d+)'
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
$nativeMarkerFilesObserved = $true

try {
    foreach ($markerFile in $markerFiles) {
        $observed = Test-Path -LiteralPath $markerFile.Guest -PathType Leaf
        if ($observed) {
            $markerText = Get-Content -LiteralPath $markerFile.Guest -Raw
            $observed = $markerText.Contains($markerFile.Token)
            Copy-Item -LiteralPath $markerFile.Guest `
                -Destination (Join-Path $EvidenceDirectory `
                    $markerFile.Evidence) -Force
        }
        $nativeMarkerFilesObserved = $nativeMarkerFilesObserved -and $observed
    }

    $pregameSavedExactRecordObserved = $pregameMatch.Success `
        -and $pregameMatch.Groups[2].Value -eq '1' `
        -and $pregameMatch.Groups[3].Value -eq '1' `
        -and $pregameMatch.Groups[5].Value -eq '16'
    $schema5ShellStatusObserved = $shellMatch.Success
    $boundaryResetObserved = $shellMatch.Success `
        -and $shellMatch.Groups[1].Value -eq '1'
    $completeEntryMarkerObserved = $shellMatch.Success `
        -and $shellMatch.Groups[2].Value -eq '1'
    $rsxContextHandoffObserved = $shellMatch.Success `
        -and $shellMatch.Groups[3].Value -eq '1'
    $nativeRsxDeviceObserved = $shellMatch.Success `
        -and $shellMatch.Groups[4].Value -eq '1'
    $nativeRsxSinkObserved = $shellMatch.Success `
        -and $shellMatch.Groups[5].Value -eq '1'
    $nativeRsxMarkerObserved = $shellMatch.Success `
        -and $shellMatch.Groups[6].Value -eq '1'
    $frameLifecycleObserved = $shellMatch.Success `
        -and $shellMatch.Groups[7].Value -eq '1'
    $frameMarkerObserved = $shellMatch.Success `
        -and $shellMatch.Groups[8].Value -eq '1'
    $pregameReadyObserved = $shellMatch.Success `
        -and $shellMatch.Groups[9].Value -eq '1' `
        -and $shellMatch.Groups[10].Value -eq '1'
    $surfaceWidth = if ($shellMatch.Success) {
        [int]$shellMatch.Groups[13].Value
    } else { 0 }
    $surfaceHeight = if ($shellMatch.Success) {
        [int]$shellMatch.Groups[14].Value
    } else { 0 }
    $guestExitStatus = if ($guestExitMatch.Success) {
        [int]$guestExitMatch.Groups[1].Value
    } else { -1 }
    $completeGameShellObserved = $false
    $postShellStabilityObserved = $false

    if (Test-Path -LiteralPath $resultPath -PathType Leaf) {
        $result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
        $stageTraceComplete = $result.startup_stage_trace `
            -eq $requiredStageTrace
        $completeGameShellObserved = $baseExitCode -eq 0 `
            -and $stageTraceComplete `
            -and $pregameSavedExactRecordObserved `
            -and $schema5ShellStatusObserved `
            -and $boundaryResetObserved `
            -and $completeEntryMarkerObserved `
            -and $rsxContextHandoffObserved `
            -and $nativeRsxDeviceObserved `
            -and $nativeRsxSinkObserved `
            -and $nativeRsxMarkerObserved `
            -and $frameLifecycleObserved `
            -and $frameMarkerObserved `
            -and $pregameReadyObserved `
            -and $nativeMarkerFilesObserved `
            -and $surfaceWidth -gt 0 `
            -and $surfaceHeight -gt 0 `
            -and -not $rsxCellEnomemObserved
        $postShellStabilityObserved = $completeGameShellObserved `
            -and $result.fatal_lines -eq 0
        $result.work_package = 'WP-545'
        $result.native_rsx_sink_expected = $true
        $result.native_frame_lifecycle_expected = $true
        $fields = [ordered]@{
            diagnostic_pregame_automation = $true
            base_runner_exit_code = $baseExitCode
            stage_trace_complete = $stageTraceComplete
            pregame_handoff_observed = $pregameMatch.Success
            pregame_saved_exact_record_observed = `
                $pregameSavedExactRecordObserved
            schema5_shell_status_observed = $schema5ShellStatusObserved
            boundary_reset_observed = $boundaryResetObserved
            complete_entry_marker_observed = $completeEntryMarkerObserved
            rsx_context_handoff_observed = $rsxContextHandoffObserved
            native_rsx_device_observed = $nativeRsxDeviceObserved
            native_rsx_sink_observed = $nativeRsxSinkObserved
            native_rsx_marker_observed = $nativeRsxMarkerObserved
            frame_lifecycle_observed = $frameLifecycleObserved
            frame_marker_observed = $frameMarkerObserved
            pregame_ready_observed = $pregameReadyObserved
            native_marker_files_observed = $nativeMarkerFilesObserved
            surface_width = $surfaceWidth
            surface_height = $surfaceHeight
            rsx_cell_enomem_observed = $rsxCellEnomemObserved
            guest_exit_status = $guestExitStatus
            complete_game_shell_observed = $completeGameShellObserved
            post_shell_stability_observed = $postShellStabilityObserved
            strict_shell_gate_passed = $postShellStabilityObserved
            strict_shell_gate_exit_code = $(
                if ($postShellStabilityObserved) { 0 } else { 1 })
        }
        foreach ($field in $fields.GetEnumerator()) {
            $result | Add-Member -NotePropertyName $field.Key `
                -NotePropertyValue $field.Value -Force
        }
        $result | ConvertTo-Json -Depth 4 | Set-Content `
            -LiteralPath $resultPath -Encoding utf8
        $result.PSObject.Properties | ForEach-Object {
            '{0}={1}' -f $_.Name, $_.Value
        } | Set-Content -LiteralPath $resultTextPath -Encoding utf8
    }
}
finally {
    foreach ($markerFile in $markerFiles) {
        Remove-Item -LiteralPath $markerFile.Guest -Force `
            -ErrorAction SilentlyContinue
    }
}

Write-Output (
    'WP545_SINGLE_RSX_CONTEXT ' +
    "complete_game_shell=$($completeGameShellObserved ? 1 : 0) " +
    "post_shell_stable=$($postShellStabilityObserved ? 1 : 0) " +
    "rsx_cell_enomem=$($rsxCellEnomemObserved ? 1 : 0)")
if (-not $postShellStabilityObserved) {
    exit 1
}
