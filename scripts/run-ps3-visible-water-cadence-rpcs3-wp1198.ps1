[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1198-visible-water-cadence-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateSet('Performance', 'Balanced', 'Quality')]
    [string] $Preset,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^WP-[0-9]+(-[A-Z0-9]+)*$')]
    [string] $ExpectedStageWorkPackage =
        'WP-1198-VISIBLE-WATER-CADENCE-CANDIDATE',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $RunnerWorkPackage = 'WP-1198',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 =
        'a311a99923eedd081ed875a0fdaa66067be3a6605bf1c879b31fd7aace96e590',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1198',
    [ValidateRange(1, 128)]
    [int] $ExpectedCoarseCandidates = 8,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-renderer-preset-rpcs3-wp1197.ps1'
$expectedEboot = $ExpectedEbootSha256
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1198 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or -not [bool]$identity.visible_water_cadence_enabled `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1198 stage identity drifted'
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
        '-Preset', $Preset,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-ExpectedCoarseCandidates', [string]$ExpectedCoarseCandidates)) {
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
        throw "WP1198 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$divisor = @{ Performance = 4; Balanced = 2; Quality = 1 }[$Preset]
$expectedSamples = [int](32 / $divisor)
$appliedObserved = $tty -match (
    'OPENMW_PS3_WP1198_VISIBLE_WATER_CADENCE_APPLIED schema=1 ' +
    "divisor=$divisor world=1 local_map=1 absolute_time=1 " +
    'double_buffer_apply=every_traversal')
$cadenceObserved = $tty -match (
    'OPENMW_PS3_WP1198_VISIBLE_WATER_CADENCE schema=1 surface=world ' +
    "divisor=$divisor traversals=32 samples=$expectedSamples " +
    'texture_applies=32 frames=32 absolute_time=1')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.preset_gate_passed `
    -and $appliedObserved -and $cadenceObserved `
    -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-VISIBLE-WATER-CADENCE"
    visible_water_preset = $Preset
    expected_visible_water_sample_divisor = $divisor
    expected_visible_water_samples_per_32_traversals = $expectedSamples
    visible_water_cadence_applied_observed = $appliedObserved
    visible_water_cadence_runtime_observed = $cadenceObserved
    visible_water_absolute_time_observed = $cadenceObserved
    visible_water_texture_apply_every_traversal_observed = $cadenceObserved
    wp1197_preset_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    visible_water_gate_passed = $gatePassed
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
    'visible-water-result.txt') -Encoding utf8
Write-Output (('WP1198_VISIBLE_WATER preset={0} divisor={1} ' +
    'samples_per_32={2} minimum_available={3} passed={4}') -f
    $Preset, $divisor, $expectedSamples,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
