[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1203-profile-scaled-water-drift-rpcs3-v1'),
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
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'd8016b0c193022b423d688e2530fde033b816ba81cfff3f9f49f552459ee01e3',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1203-PROFILE-SCALED-WATER-DRIFT-CANDIDATE',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1203',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1203',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-coarse-candidate-refill-rpcs3-wp1202.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
$expectedDivisor = @{ Performance = 4; Balanced = 2; Quality = 1 }[$Preset]
$expectedSamples = @{ Performance = 8; Balanced = 16; Quality = 32 }[$Preset]
$expectedInstances = @{ Performance = 0; Balanced = 108; Quality = 144 }[$Preset]
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1203 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or -not [bool]$identity.water_uv_drift_enabled `
        -or $identity.water_uv_drift_source -ne 'absolute_time' `
        -or [double]$identity.water_uv_drift_u_speed -ne 0.01171875 `
        -or [double]$identity.water_uv_drift_v_speed -ne 0.0078125 `
        -or [int]$identity.water_uv_drift_quality_divisor -ne 1 `
        -or [int]$identity.water_uv_drift_balanced_divisor -ne 2 `
        -or [int]$identity.water_uv_drift_performance_divisor -ne 4 `
        -or -not [bool]$identity.water_uv_drift_double_buffer_apply_every_traversal `
        -or -not [bool]$identity.water_uv_drift_native_packet_required `
        -or [int]$identity.water_uv_drift_extra_textures -ne 0 `
        -or [int]$identity.water_uv_drift_extra_geometry -ne 0 `
        -or [int]$identity.water_uv_drift_extra_draws -ne 0 `
        -or [int]$identity.water_uv_drift_rtt_targets -ne 0 `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1203 stage identity drifted'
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1203 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$policyObserved = $tty -match (
    'OPENMW_PS3_WP1203_WATER_UV_DRIFT_POLICY schema=1 ' +
    'source=absolute_time quality_divisor=1 balanced_divisor=2 performance_divisor=4 ' +
    'double_buffer_apply=every_traversal extra_textures=0 extra_geometry=0 ' +
    'extra_draws=0 rtt=0')
$controllerPattern = (
    '(?m)^OPENMW_PS3_WP1203_PROFILE_SCALED_WATER_DRIFT schema=1 ' +
    'surface=world divisor=(?<divisor>[0-9]+) traversals=(?<traversals>[0-9]+) ' +
    'samples=(?<samples>[0-9]+) texture_matrix_applies=(?<applies>[0-9]+) ' +
    'absolute_time=1 u_speed=(?<uspeed>[0-9.]+) v_speed=(?<vspeed>[0-9.]+) ' +
    'extra_textures=0 extra_geometry=0 extra_draws=0 rtt=0')
$controllerMatches = [regex]::Matches($tty, $controllerPattern)
$controllerObserved = $controllerMatches.Count -eq 1
$observedDivisor = 0
$observedSamples = 0
$observedTraversals = 0
$observedMatrixApplies = 0
if ($controllerObserved) {
    $match = $controllerMatches[0]
    $observedDivisor = [int]$match.Groups['divisor'].Value
    $observedTraversals = [int]$match.Groups['traversals'].Value
    $observedSamples = [int]$match.Groups['samples'].Value
    $observedMatrixApplies = [int]$match.Groups['applies'].Value
    $controllerObserved = $observedDivisor -eq $expectedDivisor `
        -and $observedTraversals -eq 32 `
        -and $observedSamples -eq $expectedSamples `
        -and $observedMatrixApplies -eq $observedTraversals `
        -and [double]$match.Groups['uspeed'].Value -eq 0.01171875 `
        -and [double]$match.Groups['vspeed'].Value -eq 0.0078125
}
$nativePattern = (
    '(?m)^OPENMW_PS3_WP1203_WATER_UV_DRIFT_NATIVE schema=1 ' +
    'matrix_nonidentity=1 u_offset=(?<u>[0-9.-]+) v_offset=(?<v>[0-9.-]+) ' +
    'packet_path=native_world extra_draws=0 extra_textures=0 rtt=0')
$nativeMatches = [regex]::Matches($tty, $nativePattern)
$nativeObserved = $nativeMatches.Count -eq 1
$nativeUOffset = 0.0
$nativeVOffset = 0.0
if ($nativeObserved) {
    $nativeUOffset = [double]$nativeMatches[0].Groups['u'].Value
    $nativeVOffset = [double]$nativeMatches[0].Groups['v'].Value
    $nativeObserved = $nativeUOffset -gt 0.0 -and $nativeUOffset -lt 1.0 `
        -and $nativeVOffset -gt 0.0 -and $nativeVOffset -lt 1.0
}
$coveragePreserved = [int]$result.total_object_instances_accepted -eq $expectedInstances
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.coarse_candidate_refill_gate_passed `
    -and [bool]$result.visible_water_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [bool]$result.distant_terrain_enabled `
    -and $policyObserved -and $controllerObserved -and $nativeObserved `
    -and $coveragePreserved -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-PROFILE-SCALED-WATER-DRIFT"
    water_uv_drift_preset = $Preset
    water_uv_drift_policy_observed = $policyObserved
    water_uv_drift_controller_observed = $controllerObserved
    water_uv_drift_native_packet_observed = $nativeObserved
    water_uv_drift_expected_divisor = $expectedDivisor
    water_uv_drift_observed_divisor = $observedDivisor
    water_uv_drift_expected_samples_per_32_traversals = $expectedSamples
    water_uv_drift_observed_samples = $observedSamples
    water_uv_drift_observed_traversals = $observedTraversals
    water_uv_drift_texture_matrix_applies = $observedMatrixApplies
    water_uv_drift_native_u_offset = $nativeUOffset
    water_uv_drift_native_v_offset = $nativeVOffset
    water_uv_drift_extra_textures = 0
    water_uv_drift_extra_geometry = 0
    water_uv_drift_extra_draws = 0
    water_uv_drift_rtt_targets = 0
    expected_paged_object_instances = $expectedInstances
    water_uv_drift_coverage_preserved = $coveragePreserved
    wp1202_refill_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    profile_scaled_water_drift_gate_passed = $gatePassed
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
    'profile-scaled-water-drift-result.txt') -Encoding utf8
Write-Output (("${RunnerWorkPackage}_WATER preset={0} divisor={1} samples={2} " +
    'matrix_applies={3} native_u={4:F8} native_v={5:F8} instances={6} ' +
    'minimum_available={7} passed={8}') -f
    $Preset, $observedDivisor, $observedSamples, $observedMatrixApplies,
    $nativeUOffset, $nativeVOffset, $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
