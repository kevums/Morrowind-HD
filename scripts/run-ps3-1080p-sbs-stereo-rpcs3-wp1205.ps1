[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1205-1080p-sbs-stereo-rpcs3-v12'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'ac246c5097d421e805a42799a4be2e6fd07df96539b43f129a2fb586bf72d8b7',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1205-1080P-SBS-STEREO-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1205',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1205',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-profile-scaled-water-drift-rpcs3-wp1203.ps1'
$stereoImageAnalyzer = Join-Path $PSScriptRoot `
    '..\tools\analyze_ps3_stereo_ppm.py'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @(
        $Rpcs3Exe, $baseRunner, $stereoImageAnalyzer, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1205 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or -not [bool]$identity.side_by_side_1080p_request `
        -or [int]$identity.side_by_side_display_profile -ne 4 `
        -or [int]$identity.side_by_side_surface_width -ne 1920 `
        -or [int]$identity.side_by_side_surface_height -ne 1080 `
        -or [int]$identity.side_by_side_eye_width -ne 960 `
        -or [int]$identity.side_by_side_eye_height -ne 1080 `
        -or [int]$identity.side_by_side_target_pairs_per_second -ne 30 `
        -or [int]$identity.side_by_side_default_depth_step -ne 10 `
        -or [int]$identity.side_by_side_eye_target_bytes -ne 16588800 `
        -or -not [bool]$identity.retained_wp1204_sentinel_superseded `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1205 stage identity drifted'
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
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix)) {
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
$framePath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp800_native_world_frame.ppm'
foreach ($required in @($resultPath, $ttyPath, $markerPath, $framePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1205 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$marker = [string](Get-Content -LiteralPath $markerPath -Raw)
$requestObserved = $tty -match (
    'OPENMW_PS3_WP1205_1080P_SBS_REQUEST schema=1 ' +
    'sentinel=1 display_profile=4 stereo_depth=10 ' +
    'surface=1920x1080 eye=960x1080 supersedes_wp1204=1')
$savedSelectionAuthoritative = `
    $identity.PSObject.Properties.Name `
        -contains 'saved_selection_precedes_legacy_request_sentinels' `
    -and [bool]$identity.saved_selection_precedes_legacy_request_sentinels
$savedSelectionObserved = $tty -match (
    'OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 .*' +
    'display_profile=4 stereo_depth=10')
$handoffSelectionObserved = $marker -match (
    'OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1 .*' +
    'display_profile=4 .*stereo_depth=10')
$transitionObserved = $tty -match (
    'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 .*' +
    'size=1920x1080')
$targetsPattern = (
    'OPENMW_PS3_STEREO_TARGETS schema=1 profile=4 mode=3 ' +
    'surface=1920x1080 logical=1920x1080 eye=960x1080 ' +
    'targets=2 bytes=(?<bytes>[0-9]+) depth_step=10')
$targetsMatch = [regex]::Match($tty, $targetsPattern)
$targetBytes = if ($targetsMatch.Success) {
    [int64]$targetsMatch.Groups['bytes'].Value
} else { 0 }
$targetsObserved = $targetsMatch.Success -and $targetBytes -eq 16588800
$stereoInitObserved = $tty -match (
    'OPENMW_PS3_RSX_INIT_STAGE schema=1 .*stage=initialize ' +
    'phase=complete value=1 display_profile=4 stereo_mode=3')
$cadenceObserved = $tty -match (
    'OPENMW_PS3_PRESENTATION_CADENCE_CONFIG schema=1 ' +
    'target_fps=30 .*display_profile=4')
$presentPattern = (
    'OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=2 stage=1 .*' +
    'left_world=(?<leftWorld>[0-9]+) right_world=(?<rightWorld>[0-9]+) ' +
    'left_ui=(?<leftUi>[0-9]+) right_ui=(?<rightUi>[0-9]+)')
$presentMatch = [regex]::Match($tty, $presentPattern)
$leftWorldDraws = if ($presentMatch.Success) {
    [int]$presentMatch.Groups['leftWorld'].Value
} else { 0 }
$rightWorldDraws = if ($presentMatch.Success) {
    [int]$presentMatch.Groups['rightWorld'].Value
} else { 0 }
$leftUiDraws = if ($presentMatch.Success) {
    [int]$presentMatch.Groups['leftUi'].Value
} else { 0 }
$rightUiDraws = if ($presentMatch.Success) {
    [int]$presentMatch.Groups['rightUi'].Value
} else { 0 }
$balancedEyeDrawsObserved = $presentMatch.Success `
    -and $leftWorldDraws -gt 0 -and $leftWorldDraws -eq $rightWorldDraws `
    -and $leftUiDraws -gt 0 -and $leftUiDraws -eq $rightUiDraws
$stereoImagePath = Join-Path $EvidenceDirectory `
    '1080p-sbs-stereo-image-analysis.json'
$null = & py -3 $stereoImageAnalyzer $framePath --output $stereoImagePath `
    --expected-width 1920 --expected-height 1080 `
    --minimum-unique-colors 256 --maximum-dominant-fraction 0.95 `
    --minimum-eye-difference 0.001
$stereoImageAnalyzerExitCode = $LASTEXITCODE
if (-not (Test-Path -LiteralPath $stereoImagePath -PathType Leaf)) {
    throw 'WP1205 stereo image analyzer did not produce evidence'
}
$stereoImage = Get-Content -LiteralPath $stereoImagePath -Raw `
    | ConvertFrom-Json
$stereoImagePassed = $stereoImageAnalyzerExitCode -eq 0 `
    -and [bool]$stereoImage.passed
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.profile_scaled_water_drift_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [bool]$result.distant_terrain_enabled `
    -and [bool]$result.native_world_active_observed `
    -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [int64]$result.minimum_available_bytes -gt 0 `
    -and ($requestObserved -or $savedSelectionAuthoritative) `
    -and $savedSelectionObserved `
    -and $handoffSelectionObserved -and $transitionObserved `
    -and $targetsObserved -and $stereoInitObserved -and $cadenceObserved `
    -and $balancedEyeDrawsObserved -and $stereoImagePassed `
    -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-1080P-SBS-STEREO-RPCS3"
    side_by_side_1080p_request_observed = $requestObserved
    side_by_side_saved_selection_authoritative = $savedSelectionAuthoritative
    side_by_side_1080p_saved_selection_observed = $savedSelectionObserved
    side_by_side_1080p_handoff_selection_observed = $handoffSelectionObserved
    side_by_side_1080p_video_transition_observed = $transitionObserved
    side_by_side_1080p_stereo_init_observed = $stereoInitObserved
    side_by_side_1080p_cadence_observed = $cadenceObserved
    side_by_side_1080p_targets_observed = $targetsObserved
    side_by_side_1080p_balanced_eye_draws_observed = $balancedEyeDrawsObserved
    side_by_side_1080p_left_world_draws = $leftWorldDraws
    side_by_side_1080p_right_world_draws = $rightWorldDraws
    side_by_side_1080p_left_ui_draws = $leftUiDraws
    side_by_side_1080p_right_ui_draws = $rightUiDraws
    side_by_side_1080p_left_eye_image_passed = `
        [bool]$stereoImage.left_eye_image_passed
    side_by_side_1080p_right_eye_image_passed = `
        [bool]$stereoImage.right_eye_image_passed
    side_by_side_1080p_stereo_disparity_passed = `
        [bool]$stereoImage.stereo_disparity_passed
    side_by_side_1080p_eye_difference_fraction = `
        [double]$stereoImage.eye_difference_fraction
    side_by_side_1080p_left_unique_colors = `
        [int]$stereoImage.left.unique_colors
    side_by_side_1080p_right_unique_colors = `
        [int]$stereoImage.right.unique_colors
    side_by_side_1080p_stereo_image_gate_passed = $stereoImagePassed
    side_by_side_1080p_surface = @(1920, 1080)
    side_by_side_1080p_eye_surface = @(960, 1080)
    side_by_side_1080p_eye_target_bytes = $targetBytes
    side_by_side_1080p_target_pairs_per_second = 30
    side_by_side_1080p_physical_display_interpretation_pending = $true
    expected_paged_object_instances = 108
    wp1203_water_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    side_by_side_1080p_gate_passed = $gatePassed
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
    '1080p-sbs-stereo-result.txt') -Encoding utf8
Write-Output (('WP1205_1080P_SBS targets={0} bytes={1} ' +
    'eye_draws={2}/{3} image={4} instances={5} ' +
    'minimum_available={6} passed={7}') -f
    $targetsObserved, $targetBytes, $leftWorldDraws, $rightWorldDraws,
    $stereoImagePassed,
    $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
