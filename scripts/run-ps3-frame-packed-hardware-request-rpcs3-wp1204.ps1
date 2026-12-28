[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1204-frame-packed-hardware-request-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-profile-scaled-water-drift-rpcs3-wp1203.ps1'
$expectedEboot = `
    'c8975089071d14ae95c2a227957872830bc55d6d25058ef4cba8cd1553d9c67a'
$expectedStageWorkPackage = 'WP-1204-FRAME-PACKED-HARDWARE-REQUEST-CANDIDATE'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1204 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or -not [bool]$identity.frame_packed_hardware_request `
        -or [int]$identity.frame_packed_display_profile -ne 2 `
        -or [int]$identity.frame_packed_surface_width -ne 1280 `
        -or [int]$identity.frame_packed_surface_height -ne 1470 `
        -or [int]$identity.frame_packed_eye_width -ne 1280 `
        -or [int]$identity.frame_packed_eye_height -ne 720 `
        -or [int]$identity.frame_packed_blanking_y -ne 720 `
        -or [int]$identity.frame_packed_blanking_height -ne 30 `
        -or [int]$identity.frame_packed_target_pairs_per_second -ne 30 `
        -or [int]$identity.frame_packed_default_depth_step -ne 10 `
        -or $identity.frame_packed_unavailable_fallback -ne '720p_mono' `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1204 stage identity drifted'
}

$hostExe = (Get-Process -Id $PID).Path
$startInfo = [Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $hostExe
$startInfo.UseShellExecute = $false
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
foreach ($argument in @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-Preset', 'Balanced',
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
        '-RunnerWorkPackage', 'WP-1204',
        '-ExpectedEbootSha256', $expectedEboot,
        '-ResultWorkPackagePrefix', 'WP-1204')) {
    [void]$startInfo.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$startInfo.ArgumentList.Add('-ShowWindow') }
$baseProcess = [Diagnostics.Process]::Start($startInfo)
$stdoutTask = $baseProcess.StandardOutput.ReadToEndAsync()
$stderrTask = $baseProcess.StandardError.ReadToEndAsync()
$baseProcess.WaitForExit()
$baseExitCode = $baseProcess.ExitCode
$stdout = $stdoutTask.GetAwaiter().GetResult()
$stderr = $stderrTask.GetAwaiter().GetResult()
if ($stdout) { Write-Output $stdout }
if ($stderr) { Write-Error $stderr -ErrorAction Continue }

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$markerPath = Join-Path $EvidenceDirectory 'guest-pregame-session-marker.txt'
foreach ($required in @($resultPath, $ttyPath, $markerPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1204 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$marker = [string](Get-Content -LiteralPath $markerPath -Raw)
$requestObserved = $tty -match (
    'OPENMW_PS3_WP1204_FRAME_PACKED_REQUEST schema=1 ' +
    'sentinel=1 display_profile=2 stereo_depth=10 ' +
    'safe_unavailable_fallback=720p_mono')
$availabilityPattern = (
    'OPENMW_PS3_WP1204_FRAME_PACKED_AVAILABILITY schema=1 ' +
    'requested=1 availability=(?<availability>-?[0-9]+) ' +
    'eligible=0 fallback=1 effective_profile=0 effective_size=1280x720')
$availabilityMatch = [regex]::Match($tty, $availabilityPattern)
$availabilityCode = if ($availabilityMatch.Success) {
    [int]$availabilityMatch.Groups['availability'].Value
} else { 1 }
$fallbackObserved = $availabilityMatch.Success -and $availabilityCode -le 0
$savedSelectionObserved = $tty -match (
    'OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 .*' +
    'display_profile=2 stereo_depth=10')
$handoffSelectionObserved = $marker -match (
    'OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1 .*' +
    'display_profile=2 .*stereo_depth=10')
$monoTransitionObserved = $tty -match (
    'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 .*' +
    'size=1280x720')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.profile_scaled_water_drift_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [bool]$result.distant_terrain_enabled `
    -and [int]$result.total_object_instances_accepted -eq 108 `
    -and $requestObserved -and $savedSelectionObserved `
    -and $handoffSelectionObserved -and $fallbackObserved `
    -and $monoTransitionObserved -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = 'WP-1204-FRAME-PACKED-HARDWARE-REQUEST-RPCS3-FALLBACK'
    frame_packed_request_observed = $requestObserved
    frame_packed_saved_selection_observed = $savedSelectionObserved
    frame_packed_handoff_selection_observed = $handoffSelectionObserved
    frame_packed_availability_code = $availabilityCode
    frame_packed_rpcs3_unavailable_observed = $fallbackObserved
    frame_packed_safe_mono_fallback_observed = $fallbackObserved
    frame_packed_mono_transition_observed = $monoTransitionObserved
    frame_packed_physical_activation_pending = $true
    expected_paged_object_instances = 108
    wp1203_water_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    frame_packed_hardware_request_gate_passed = $gatePassed
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$fields.GetEnumerator() | ForEach-Object {
    '{0}={1}' -f $_.Key, $_.Value
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'frame-packed-hardware-request-result.txt') -Encoding utf8
Write-Output (('WP1204_FRAME_PACKED availability={0} fallback={1} ' +
    'instances={2} minimum_available={3} passed={4}') -f
    $availabilityCode, $fallbackObserved,
    $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
