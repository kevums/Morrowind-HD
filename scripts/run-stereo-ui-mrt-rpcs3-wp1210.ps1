[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1210-stereo-ui-mrt-rpcs3-v1'),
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
        'ac6bfcc99c934307c62b33ac2ad78dfab1566493ebc18fe5c6ce733999f06271',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1210-STEREO-UI-MRT-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1210',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1210',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-display-settings-ui-rpcs3-wp1209.ps1'
$expectedEboot = $ExpectedEbootSha256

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
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1210 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = (
    'left_ui=(?<left>[0-9]+) right_ui=(?<right>[0-9]+) ' +
    'fixed_ui_authoritative_duplications=(?<authoritative>[0-9]+) ' +
    'fixed_ui_redundant_suppressions=(?<suppressed>[0-9]+) ' +
    'stereo_ui_mrt_draws=(?<mrt>[0-9]+) ' +
    'stereo_ui_draws_saved=(?<saved>[0-9]+) ' +
    'ui_eye_duplications=(?<duplicated>[0-9]+)')
$matches = [regex]::Matches($tty, $pattern)
$left = 0L
$right = 0L
$mrt = 0L
$saved = 0L
$duplicated = 0L
foreach ($match in $matches) {
    $left = [Math]::Max($left, [int64]$match.Groups['left'].Value)
    $right = [Math]::Max($right, [int64]$match.Groups['right'].Value)
    $mrt = [Math]::Max($mrt, [int64]$match.Groups['mrt'].Value)
    $saved = [Math]::Max($saved, [int64]$match.Groups['saved'].Value)
    $duplicated = [Math]::Max(
        $duplicated, [int64]$match.Groups['duplicated'].Value)
}
$legacyEquivalent = $mrt + $saved
$reduction = if ($legacyEquivalent -gt 0) {
    [double]$saved / [double]$legacyEquivalent
} else { 0.0 }
$mrtGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $matches.Count -gt 0 -and $left -gt 0 -and $left -eq $right `
    -and $mrt -eq $left -and $saved -eq $mrt `
    -and $duplicated -eq $mrt -and [Math]::Abs($reduction - 0.5) -lt 0.000001
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-STEREO-UI-MRT-RPCS3"
    stereo_ui_mrt_trace_markers = $matches.Count
    stereo_ui_logical_left_draws = $left
    stereo_ui_logical_right_draws = $right
    stereo_ui_mrt_physical_draws = $mrt
    stereo_ui_draws_saved = $saved
    stereo_ui_legacy_equivalent_physical_draws = $legacyEquivalent
    stereo_ui_submission_reduction_fraction = $reduction
    independent_world_eye_rendering_retained = `
        ([int]$result.side_by_side_1080p_left_world_draws -gt 0 `
        -and [int]$result.side_by_side_1080p_right_world_draws -gt 0)
    fixed_ui_overlap_retained = `
        ([double]$result.stereo_fixed_ui_overlap_fraction -ge 0.99)
    inherited_display_settings_runner_exit_code = $baseExitCode
    stereo_ui_mrt_gate_passed = $mrtGate
    passed = $mrtGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('{0}_STEREO_UI_MRT logical={1}+{2} physical={3} ' +
    'saved={4} reduction={5:P1} passed={6}') -f
    $RunnerWorkPackage, $left, $right, $mrt, $saved, $reduction, $mrtGate)
if (-not $mrtGate) { exit 1 }
