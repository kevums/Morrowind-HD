[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1277-direct-sysfs-shared-read-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1275-dds-header-shared-phase-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '89316c3e0696f9685b7f2d28bcbb2bd0c6088ca5dbe441679277d4c8e8833514',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1277-DIRECT-SYSFS-SHARED-READ',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1277',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $OutputWorkPackage = 'WP-1277-DIRECT-SYSFS-SHARED-READ-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-header-shared-phase-rpcs3-wp1275.ps1'

$baseExitCode = 0
if (-not $AnalyzeExisting) {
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
            '-ExpectedEbootSha256', $ExpectedEbootSha256,
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-OutputWorkPackage', $OutputWorkPackage)) {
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
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$controlResultPath = Join-Path $ControlEvidenceDirectory 'result.json'
foreach ($required in @($resultPath,$ttyPath,$controlResultPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1277 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$control = Get-Content -LiteralPath $controlResultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$policyMatches = [regex]::Matches(
    $tty,'OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1 seek=sysFsLseek read=sysFsRead')
$policyPassed = $policyMatches.Count -eq 1
$shapePassed = [int]$result.candidate_prefix_calls -eq 199 `
    -and [long]$result.candidate_prefix_bytes -eq 1591136 `
    -and [int]$result.dds_header_shared_phase_markers -eq 256 `
    -and [int]$result.dds_header_shared_phase_streams -eq 256 `
    -and [long]$result.dds_header_shared_phase_sample_calls -eq 42 `
    -and [long]$result.dds_header_shared_phase_sample_requested_bytes -eq 252768 `
    -and [long]$result.dds_header_shared_phase_sample_returned_bytes -eq 252768
$inheritedPassed = [bool]$result.nested_trace_cost_accounting_passed `
    -and [bool]$result.nested_trace_stream_correlation_passed -and [bool]$result.nested_timing_accounting_passed `
    -and [bool]$result.fused_payload_trace_cost_accounting_passed `
    -and [bool]$result.fused_payload_trace_stream_correlation_passed `
    -and [bool]$result.fused_payload_trace_timing_accounting_passed `
    -and [bool]$result.dds_header_shared_phase_all_accounting_passed `
    -and [bool]$result.dds_header_shared_phase_sample_stream_correlation_passed `
    -and [bool]$result.dds_header_shared_phase_sample_accounting_passed `
    -and [bool]$result.fused_header_complete -and [bool]$result.fused_payload_accounting_passed
$runtimePassed = [bool]$result.direct_save_read_observed -and [bool]$result.visible_water_gate_passed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [bool]$result.stereo_ui_mrt_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed -and [int]$result.fatal_lines -eq 0
function Get-Reduction([long] $controlValue, [long] $candidateValue) {
    if ($controlValue -le 0) { return 0.0 }
    return [math]::Round(100.0 * ($controlValue - $candidateValue) / $controlValue,2)
}
$controlPrefixReadUs = [long]$control.candidate_prefix_read_us
$candidatePrefixReadUs = [long]$result.candidate_prefix_read_us
$controlPrefixTotalUs = [long]$control.candidate_prefix_total_us
$candidatePrefixTotalUs = [long]$result.candidate_prefix_total_us
$controlSharedTotalUs = [long]$control.shared_read_total_us
$candidateSharedTotalUs = [long]$result.shared_read_total_us
$controlHeaderSharedUs = [long]$control.dds_header_shared_phase_sample_total_us
$candidateHeaderSharedUs = [long]$result.dds_header_shared_phase_sample_total_us
$controlHeaderCoreUs = [long]$control.dds_header_shared_phase_header_stream_core_adjusted_us
$candidateHeaderCoreUs = [long]$result.dds_header_shared_phase_header_stream_core_adjusted_us
$prefixReadReduction = Get-Reduction $controlPrefixReadUs $candidatePrefixReadUs
$prefixTotalReduction = Get-Reduction $controlPrefixTotalUs $candidatePrefixTotalUs
$sharedTotalReduction = Get-Reduction $controlSharedTotalUs $candidateSharedTotalUs
$headerSharedReduction = Get-Reduction $controlHeaderSharedUs $candidateHeaderSharedUs
$headerCoreReduction = Get-Reduction $controlHeaderCoreUs $candidateHeaderCoreUs
$singleRunImproved = $candidatePrefixReadUs -lt $controlPrefixReadUs `
    -and $candidatePrefixTotalUs -lt $controlPrefixTotalUs `
    -and $candidateSharedTotalUs -lt $controlSharedTotalUs
$correctnessGate = $baseExitCode -eq 0 -and $policyPassed -and $shapePassed -and $inheritedPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    direct_sysfs_shared_read_markers = $policyMatches.Count
    direct_sysfs_shared_read_policy_passed = $policyPassed
    direct_sysfs_shared_read_shape_passed = $shapePassed
    direct_sysfs_shared_read_inherited_accounting_passed = $inheritedPassed
    direct_sysfs_shared_read_runtime_passed = $runtimePassed
    direct_sysfs_control_prefix_read_us = $controlPrefixReadUs
    direct_sysfs_candidate_prefix_read_us = $candidatePrefixReadUs
    direct_sysfs_prefix_read_reduction_percent = $prefixReadReduction
    direct_sysfs_control_prefix_total_us = $controlPrefixTotalUs
    direct_sysfs_candidate_prefix_total_us = $candidatePrefixTotalUs
    direct_sysfs_prefix_total_reduction_percent = $prefixTotalReduction
    direct_sysfs_control_shared_total_us = $controlSharedTotalUs
    direct_sysfs_candidate_shared_total_us = $candidateSharedTotalUs
    direct_sysfs_shared_total_reduction_percent = $sharedTotalReduction
    direct_sysfs_control_header_shared_us = $controlHeaderSharedUs
    direct_sysfs_candidate_header_shared_us = $candidateHeaderSharedUs
    direct_sysfs_header_shared_reduction_percent = $headerSharedReduction
    direct_sysfs_control_header_core_us = $controlHeaderCoreUs
    direct_sysfs_candidate_header_core_us = $candidateHeaderCoreUs
    direct_sysfs_header_core_reduction_percent = $headerCoreReduction
    direct_sysfs_single_run_improved = $singleRunImproved
    direct_sysfs_replication_required = $true
    direct_sysfs_shared_read_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1275_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1277_DIRECT_SYSFS_SHARED_READ markers={0} prefix_read_us={1}/{2} prefix_total_us={3}/{4} ' +
    'shared_total_us={5}/{6} header_shared_us={7}/{8} header_core_us={9}/{10} ' +
    'prefix_reduction={11}% improved={12} passed={13}') -f
    $policyMatches.Count,$candidatePrefixReadUs,$controlPrefixReadUs,$candidatePrefixTotalUs,$controlPrefixTotalUs,
    $candidateSharedTotalUs,$controlSharedTotalUs,$candidateHeaderSharedUs,$controlHeaderSharedUs,
    $candidateHeaderCoreUs,$controlHeaderCoreUs,$prefixTotalReduction,$singleRunImproved,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
