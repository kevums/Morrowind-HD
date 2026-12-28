[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1276-exact-dds-header-stream-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1268-unbuffered-shared-bsa-reader-rpcs3-0001'),
    [string] $ComparisonEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1275-dds-header-shared-phase-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$ComparisonEvidenceDirectory = [IO.Path]::GetFullPath($ComparisonEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-header-shared-phase-rpcs3-wp1275.ps1'
$expectedEboot = '713b94a424a0ae2d339daafaa1f6b32a68e44c84d90de401e6b9a0669737ce04'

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
            '-ControlEvidenceDirectory', $ControlEvidenceDirectory,
            '-TimeoutSeconds', [string]$TimeoutSeconds,
            '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
            '-PpuDecoder', $PpuDecoder,
            '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
            '-PadProfile', $PadProfile,
            '-ExpectedEbootSha256', $expectedEboot,
            '-ExpectedStageWorkPackage', 'WP-1276-EXACT-DDS-HEADER-STREAM',
            '-RunnerWorkPackage', 'WP-1276',
            '-OutputWorkPackage', 'WP-1276-INHERITED-DDS-HEADER-SHARED-PHASE-RPCS3')) {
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
$controlResultPath = Join-Path $ComparisonEvidenceDirectory 'result.json'
foreach ($required in @($resultPath,$ttyPath,$controlResultPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1276 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$control = Get-Content -LiteralPath $controlResultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$policyMatches = [regex]::Matches(
    $tty,'OPENMW_PS3_WP1276_EXACT_DDS_HEADER_STREAM schema=1 bytes=(?<bytes>\d+)')
$policyPassed = $policyMatches.Count -eq 1 -and [int]$policyMatches[0].Groups['bytes'].Value -eq 128

$expectedAllHeaderBytes = 256 * 128
$expectedSampleHeaderBytes = 42 * 128
$expectedPrefixCalls = 243
$expectedPrefixBytes = 734976
$archiveShapePassed = [int]$result.dds_header_shared_phase_markers -eq 256 `
    -and [int]$result.dds_header_shared_phase_streams -eq 256 `
    -and [long]$result.dds_header_shared_phase_all_calls -eq 256 `
    -and [long]$result.dds_header_shared_phase_all_requested_bytes -eq $expectedAllHeaderBytes `
    -and [long]$result.dds_header_shared_phase_all_returned_bytes -eq $expectedAllHeaderBytes `
    -and [long]$result.dds_header_shared_phase_sample_calls -eq 42 `
    -and [long]$result.dds_header_shared_phase_sample_requested_bytes -eq $expectedSampleHeaderBytes `
    -and [long]$result.dds_header_shared_phase_sample_returned_bytes -eq $expectedSampleHeaderBytes `
    -and [int]$result.candidate_prefix_calls -eq $expectedPrefixCalls `
    -and [long]$result.candidate_prefix_bytes -eq $expectedPrefixBytes
$phaseAccountingPassed = [bool]$result.dds_header_shared_phase_all_accounting_passed `
    -and [bool]$result.dds_header_shared_phase_sample_stream_correlation_passed `
    -and [bool]$result.dds_header_shared_phase_sample_accounting_passed
$decoderContractPassed = [bool]$result.fused_header_complete `
    -and [long]$result.fused_header_requested_bytes -eq $expectedSampleHeaderBytes `
    -and [long]$result.fused_header_returned_bytes -eq $expectedSampleHeaderBytes `
    -and [long]$result.fused_payload_requested_bytes -eq 928800 `
    -and [long]$result.fused_payload_returned_bytes -eq 928800 `
    -and [bool]$result.fused_payload_accounting_passed
$inheritedTimingPassed = [bool]$result.nested_trace_cost_accounting_passed `
    -and [bool]$result.nested_trace_stream_correlation_passed -and [bool]$result.nested_timing_accounting_passed `
    -and [bool]$result.fused_payload_trace_cost_accounting_passed `
    -and [bool]$result.fused_payload_trace_stream_correlation_passed `
    -and [bool]$result.fused_payload_trace_timing_accounting_passed
$visualAndRuntimePassed = [bool]$result.direct_save_read_observed `
    -and [bool]$result.visible_water_gate_passed -and [bool]$result.stereo_fixed_ui_gate_passed `
    -and [bool]$result.stereo_ui_mrt_gate_passed -and [bool]$result.ps3_controller_ui_observed `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed `
    -and [int]$result.fatal_lines -eq 0
$expectedInheritedArchiveGateFailure = ($AnalyzeExisting -or $baseExitCode -eq 1) -and $archiveShapePassed

$controlSampleBytes = [long]$control.dds_header_shared_phase_sample_requested_bytes
$controlSharedUs = [long]$control.dds_header_shared_phase_sample_total_us
$controlReadUs = [long]$control.dds_header_shared_phase_sample_read_us
$controlSeekUs = [long]$control.dds_header_shared_phase_sample_seek_us
$controlCoreUs = [long]$control.dds_header_shared_phase_header_stream_core_adjusted_us
$candidateSampleBytes = [long]$result.dds_header_shared_phase_sample_requested_bytes
$candidateSharedUs = [long]$result.dds_header_shared_phase_sample_total_us
$candidateReadUs = [long]$result.dds_header_shared_phase_sample_read_us
$candidateSeekUs = [long]$result.dds_header_shared_phase_sample_seek_us
$candidateCoreUs = [long]$result.dds_header_shared_phase_header_stream_core_adjusted_us
function Get-Reduction([long] $controlValue, [long] $candidateValue) {
    if ($controlValue -le 0) { return 0.0 }
    return [math]::Round(100.0 * ($controlValue - $candidateValue) / $controlValue,2)
}
$sampleByteReductionPercent = Get-Reduction $controlSampleBytes $candidateSampleBytes
$sharedTimeReductionPercent = Get-Reduction $controlSharedUs $candidateSharedUs
$readTimeReductionPercent = Get-Reduction $controlReadUs $candidateReadUs
$seekTimeReductionPercent = Get-Reduction $controlSeekUs $candidateSeekUs
$coreTimeReductionPercent = Get-Reduction $controlCoreUs $candidateCoreUs
$performanceImproved = $candidateSampleBytes -lt $controlSampleBytes `
    -and $candidateSharedUs -lt $controlSharedUs -and $candidateReadUs -lt $controlReadUs `
    -and $candidateCoreUs -lt $controlCoreUs -and $sampleByteReductionPercent -ge 95.0
$performancePassed = $performanceImproved -and $coreTimeReductionPercent -ge 10.0
$correctnessGate = $policyPassed -and $archiveShapePassed -and $phaseAccountingPassed `
    -and $decoderContractPassed -and $inheritedTimingPassed -and $visualAndRuntimePassed `
    -and $expectedInheritedArchiveGateFailure
$fields = [ordered]@{
    work_package = 'WP-1276-EXACT-DDS-HEADER-STREAM-RPCS3'
    exact_dds_header_policy_markers = $policyMatches.Count
    exact_dds_header_policy_bytes = if ($policyMatches.Count -eq 1) { [int]$policyMatches[0].Groups['bytes'].Value } else { $null }
    exact_dds_header_policy_passed = $policyPassed
    exact_dds_header_archive_shape_passed = $archiveShapePassed
    exact_dds_header_phase_accounting_passed = $phaseAccountingPassed
    exact_dds_header_decoder_contract_passed = $decoderContractPassed
    exact_dds_header_inherited_timing_passed = $inheritedTimingPassed
    exact_dds_header_visual_and_runtime_passed = $visualAndRuntimePassed
    exact_dds_header_expected_inherited_archive_gate_failure = $expectedInheritedArchiveGateFailure
    exact_dds_header_control_sample_bytes = $controlSampleBytes
    exact_dds_header_candidate_sample_bytes = $candidateSampleBytes
    exact_dds_header_sample_byte_reduction_percent = $sampleByteReductionPercent
    exact_dds_header_control_shared_us = $controlSharedUs
    exact_dds_header_candidate_shared_us = $candidateSharedUs
    exact_dds_header_shared_time_reduction_percent = $sharedTimeReductionPercent
    exact_dds_header_control_read_us = $controlReadUs
    exact_dds_header_candidate_read_us = $candidateReadUs
    exact_dds_header_read_time_reduction_percent = $readTimeReductionPercent
    exact_dds_header_control_seek_us = $controlSeekUs
    exact_dds_header_candidate_seek_us = $candidateSeekUs
    exact_dds_header_seek_time_reduction_percent = $seekTimeReductionPercent
    exact_dds_header_control_stream_core_us = $controlCoreUs
    exact_dds_header_candidate_stream_core_us = $candidateCoreUs
    exact_dds_header_stream_core_reduction_percent = $coreTimeReductionPercent
    exact_dds_header_performance_improved = $performanceImproved
    exact_dds_header_performance_passed = $performancePassed
    exact_dds_header_optimization_accepted = $performancePassed
    exact_dds_header_stream_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $true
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
Write-Output (('WP1276_EXACT_DDS_HEADER_STREAM markers={0} bytes={1}/{2} shared_us={3}/{4} ' +
    'read_us={5}/{6} seek_us={7}/{8} core_us={9}/{10} byte_reduction={11}% ' +
    'core_reduction={12}% archive_shape={13} accepted={14} passed={15}') -f
    $policyMatches.Count,$candidateSampleBytes,$controlSampleBytes,$candidateSharedUs,$controlSharedUs,
    $candidateReadUs,$controlReadUs,$candidateSeekUs,$controlSeekUs,$candidateCoreUs,$controlCoreUs,
    $sampleByteReductionPercent,$coreTimeReductionPercent,$archiveShapePassed,$performancePassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
