[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1206-stereo-fixed-ui-rpcs3-v4'),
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
        'a13b9ff9f3d458cb26198c46a3dcc3de172910f783913469a7071393b8daef13',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1206-STEREO-FIXED-UI-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1206',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1206',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-1080p-sbs-stereo-rpcs3-wp1205.ps1'
$stereoImageAnalyzer = Join-Path $PSScriptRoot `
    '..\tools\analyze_ps3_stereo_ppm.py'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
foreach ($required in @($Rpcs3Exe, $baseRunner, $stereoImageAnalyzer)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1206 input is missing: $required"
    }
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
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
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
$framePath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp800_native_world_frame.ppm'
foreach ($required in @($resultPath, $ttyPath, $framePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1206 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$routePattern = (
    'OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=2 stage=2 .*' +
    'left_ui=(?<leftUi>[0-9]+) right_ui=(?<rightUi>[0-9]+) ' +
    'fixed_ui_authoritative_duplications=(?<authoritative>[0-9]+) ' +
    'fixed_ui_redundant_suppressions=(?<redundant>[0-9]+) ' +
    '(?:stereo_ui_mrt_draws=(?<mrt>[0-9]+) ' +
    'stereo_ui_draws_saved=(?<saved>[0-9]+) )?' +
    'ui_eye_duplications=(?<eyeDuplications>[0-9]+) ' +
    'stereo_ui_deferred=(?<deferred>[0-9]+) ' +
    'stereo_ui_flushed=(?<flushed>[0-9]+) ' +
    'stereo_ui_flushes=(?<flushes>[0-9]+) ' +
    'stereo_ui_queue_overflows=(?<overflows>[0-9]+)')
$routeMatch = [regex]::Match($tty, $routePattern)
$leftUiDraws = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['leftUi'].Value
} else { 0 }
$rightUiDraws = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['rightUi'].Value
} else { 0 }
$eyeDuplications = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['eyeDuplications'].Value
} else { 0 }
$deferredUiPackets = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['deferred'].Value
} else { 0 }
$flushedUiPackets = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['flushed'].Value
} else { 0 }
$uiFlushes = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['flushes'].Value
} else { 0 }
$uiQueueOverflows = if ($routeMatch.Success) {
    [int]$routeMatch.Groups['overflows'].Value
} else { 0 }
$singleSourceRouteObserved = $routeMatch.Success `
    -and $leftUiDraws -gt 0 -and $leftUiDraws -eq $rightUiDraws `
    -and $eyeDuplications -gt 0 `
    -and $deferredUiPackets -gt 0 `
    -and $deferredUiPackets -eq $flushedUiPackets `
    -and $uiFlushes -gt 0 -and $uiQueueOverflows -eq 0

$fixedUiImagePath = Join-Path $EvidenceDirectory `
    'stereo-fixed-ui-image-analysis.json'
$null = & py -3 $stereoImageAnalyzer $framePath `
    --output $fixedUiImagePath `
    --expected-width 1920 --expected-height 1080 `
    --minimum-unique-colors 256 --maximum-dominant-fraction 0.95 `
    --minimum-eye-difference 0.001 `
    --minimum-fixed-ui-candidate-pixels 128 `
    --minimum-fixed-ui-overlap 0.5
$imageAnalyzerExitCode = $LASTEXITCODE
if (-not (Test-Path -LiteralPath $fixedUiImagePath -PathType Leaf)) {
    throw 'WP1206 fixed-UI image analyzer did not produce evidence'
}
$fixedUiImage = Get-Content -LiteralPath $fixedUiImagePath -Raw `
    | ConvertFrom-Json
$fixedUiImagePassed = $imageAnalyzerExitCode -eq 0 `
    -and [bool]$fixedUiImage.fixed_ui_correspondence_passed `
    -and [bool]$fixedUiImage.passed
$gatePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $singleSourceRouteObserved -and $fixedUiImagePassed
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-STEREO-FIXED-UI-RPCS3"
    stereo_fixed_ui_single_source_route_observed = $singleSourceRouteObserved
    stereo_fixed_ui_eye_duplications = $eyeDuplications
    stereo_fixed_ui_deferred_packets = $deferredUiPackets
    stereo_fixed_ui_flushed_packets = $flushedUiPackets
    stereo_fixed_ui_flushes = $uiFlushes
    stereo_fixed_ui_queue_overflows = $uiQueueOverflows
    stereo_fixed_ui_left_draws = $leftUiDraws
    stereo_fixed_ui_right_draws = $rightUiDraws
    stereo_fixed_ui_left_candidate_pixels = `
        [int]$fixedUiImage.left_fixed_ui_candidate_pixels
    stereo_fixed_ui_right_candidate_pixels = `
        [int]$fixedUiImage.right_fixed_ui_candidate_pixels
    stereo_fixed_ui_matching_candidate_pixels = `
        [int]$fixedUiImage.matching_fixed_ui_candidate_pixels
    stereo_fixed_ui_overlap_fraction = `
        [double]$fixedUiImage.fixed_ui_overlap_fraction
    stereo_fixed_ui_image_correspondence_passed = $fixedUiImagePassed
    wp1205_stereo_runner_exit_code = $baseExitCode
    stereo_fixed_ui_gate_passed = $gatePassed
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
    'stereo-fixed-ui-result.txt') -Encoding utf8
Write-Output (('WP1206_STEREO_FIXED_UI route={0} eye_duplications={1} ' +
    'deferred={2} flushed={3} flushes={4} overflows={5} ' +
    'eye_draws={6}/{7} candidates={8}/{9} overlap={10} passed={11}') -f
    $singleSourceRouteObserved, $eyeDuplications,
    $deferredUiPackets, $flushedUiPackets, $uiFlushes, $uiQueueOverflows,
    $leftUiDraws, $rightUiDraws,
    $fixedUiImage.left_fixed_ui_candidate_pixels,
    $fixedUiImage.right_fixed_ui_candidate_pixels,
    $fixedUiImage.fixed_ui_overlap_fraction, $gatePassed)
if (-not $gatePassed) { exit 1 }
