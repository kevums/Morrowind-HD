[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1275-dds-header-shared-phase-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1268-unbuffered-shared-bsa-reader-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = 'f52eb657ea7a51d0d2f442f409206d96b6ba0e01438b65f0ab1fcc2375320ee5',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1275-DDS-HEADER-SHARED-PHASE',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $RunnerWorkPackage = 'WP-1275',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $OutputWorkPackage = 'WP-1275-DDS-HEADER-SHARED-PHASE-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-fused-payload-trace-cost-rpcs3-wp1274.ps1'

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
            '-ExpectedEbootSha256', $ExpectedEbootSha256,
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-OutputWorkPackage', "${RunnerWorkPackage}-INHERITED-FUSED-PAYLOAD-TRACE-COST-RPCS3")) {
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
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1275 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$phasePattern = 'OPENMW_PS3_WP1275_DDS_HEADER_SHARED_PHASE schema=1 stream=(?<stream>\d+) calls=(?<calls>\d+) ' +
    'requested=(?<requested>\d+) returned=(?<returned>\d+) repositioned=(?<repositioned>\d+) ' +
    'lock_us=(?<lock>\d+) open_us=(?<open>\d+) seek_us=(?<seek>\d+) read_us=(?<read>\d+) ' +
    'residual_us=(?<residual>\d+) total_us=(?<total>\d+)'
$phaseMatches = [regex]::Matches($tty,$phasePattern)
$phaseByStream = @{}
$allPhaseAccountingPassed = $phaseMatches.Count -eq 256
$allCalls = [long]0
$allRequested = [long]0
$allReturned = [long]0
$allRepositioned = [long]0
$allLockUs = [long]0
$allOpenUs = [long]0
$allSeekUs = [long]0
$allReadUs = [long]0
$allResidualUs = [long]0
$allTotalUs = [long]0
foreach ($match in $phaseMatches) {
    $stream = [int]$match.Groups['stream'].Value
    $calls = [long]$match.Groups['calls'].Value
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    $repositioned = [long]$match.Groups['repositioned'].Value
    $lockUs = [long]$match.Groups['lock'].Value
    $openUs = [long]$match.Groups['open'].Value
    $seekUs = [long]$match.Groups['seek'].Value
    $readUs = [long]$match.Groups['read'].Value
    $residualUs = [long]$match.Groups['residual'].Value
    $totalUs = [long]$match.Groups['total'].Value
    if ($stream -lt 1 -or $stream -gt 256 -or $phaseByStream.ContainsKey($stream) `
            -or $calls -lt 1 -or $requested -le 0 -or $returned -ne $requested `
            -or $repositioned -gt $calls `
            -or $totalUs -ne ($lockUs + $openUs + $seekUs + $readUs + $residualUs)) {
        $allPhaseAccountingPassed = $false
    }
    $phase = [pscustomobject]@{
        calls = $calls; requested = $requested; returned = $returned; repositioned = $repositioned
        lock_us = $lockUs; open_us = $openUs; seek_us = $seekUs; read_us = $readUs
        residual_us = $residualUs; total_us = $totalUs
    }
    $phaseByStream[$stream] = $phase
    $allCalls += $calls
    $allRequested += $requested
    $allReturned += $returned
    $allRepositioned += $repositioned
    $allLockUs += $lockUs
    $allOpenUs += $openUs
    $allSeekUs += $seekUs
    $allReadUs += $readUs
    $allResidualUs += $residualUs
    $allTotalUs += $totalUs
}
for ($stream = 1; $stream -le 256; $stream++) {
    if (-not $phaseByStream.ContainsKey($stream)) { $allPhaseAccountingPassed = $false }
}

$sampleStreams = @([int[]]$result.nested_trace_sample_streams)
$sampleCorrelationPassed = $sampleStreams.Count -eq 42 -and (@($sampleStreams | Sort-Object -Unique).Count -eq 42)
$sampleCalls = [long]0
$sampleRequested = [long]0
$sampleReturned = [long]0
$sampleRepositioned = [long]0
$sampleLockUs = [long]0
$sampleOpenUs = [long]0
$sampleSeekUs = [long]0
$sampleReadUs = [long]0
$sampleResidualUs = [long]0
$sampleTotalUs = [long]0
foreach ($stream in $sampleStreams) {
    if (-not $phaseByStream.ContainsKey($stream)) {
        $sampleCorrelationPassed = $false
        continue
    }
    $phase = $phaseByStream[$stream]
    $sampleCalls += $phase.calls
    $sampleRequested += $phase.requested
    $sampleReturned += $phase.returned
    $sampleRepositioned += $phase.repositioned
    $sampleLockUs += $phase.lock_us
    $sampleOpenUs += $phase.open_us
    $sampleSeekUs += $phase.seek_us
    $sampleReadUs += $phase.read_us
    $sampleResidualUs += $phase.residual_us
    $sampleTotalUs += $phase.total_us
}
$headerCoreAdjustedUs = [long]$result.nested_header_core_adjusted_us
$headerWrapperAdjustedUs = $headerCoreAdjustedUs - $sampleTotalUs
$samplePhaseAccountingPassed = $sampleCorrelationPassed -and $sampleTotalUs -eq (
    $sampleLockUs + $sampleOpenUs + $sampleSeekUs + $sampleReadUs + $sampleResidualUs) `
    -and $sampleRequested -eq $sampleReturned -and $sampleTotalUs -le $headerCoreAdjustedUs `
    -and $headerWrapperAdjustedUs -ge 0
function Get-PhaseShare([long] $value, [long] $total) {
    if ($total -le 0) { return 0.0 }
    return [math]::Round(100.0 * $value / $total,2)
}
$inheritedPassed = [bool]$result.nested_trace_cost_accounting_passed `
    -and [bool]$result.nested_trace_stream_correlation_passed -and [bool]$result.nested_timing_accounting_passed `
    -and [bool]$result.fused_payload_trace_cost_accounting_passed `
    -and [bool]$result.fused_payload_trace_stream_correlation_passed `
    -and [bool]$result.fused_payload_trace_timing_accounting_passed `
    -and [int]$result.candidate_prefix_calls -eq 199 -and [long]$result.candidate_prefix_bytes -eq 1591136 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.visible_water_gate_passed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [bool]$result.stereo_ui_mrt_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $allPhaseAccountingPassed `
    -and $sampleCorrelationPassed -and $samplePhaseAccountingPassed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    dds_header_shared_phase_markers = $phaseMatches.Count
    dds_header_shared_phase_streams = $phaseByStream.Count
    dds_header_shared_phase_all_calls = $allCalls
    dds_header_shared_phase_all_requested_bytes = $allRequested
    dds_header_shared_phase_all_returned_bytes = $allReturned
    dds_header_shared_phase_all_repositioned_calls = $allRepositioned
    dds_header_shared_phase_all_lock_us = $allLockUs
    dds_header_shared_phase_all_open_us = $allOpenUs
    dds_header_shared_phase_all_seek_us = $allSeekUs
    dds_header_shared_phase_all_read_us = $allReadUs
    dds_header_shared_phase_all_residual_us = $allResidualUs
    dds_header_shared_phase_all_total_us = $allTotalUs
    dds_header_shared_phase_all_accounting_passed = $allPhaseAccountingPassed
    dds_header_shared_phase_sample_streams = $sampleStreams
    dds_header_shared_phase_sample_calls = $sampleCalls
    dds_header_shared_phase_sample_requested_bytes = $sampleRequested
    dds_header_shared_phase_sample_returned_bytes = $sampleReturned
    dds_header_shared_phase_sample_repositioned_calls = $sampleRepositioned
    dds_header_shared_phase_sample_lock_us = $sampleLockUs
    dds_header_shared_phase_sample_open_us = $sampleOpenUs
    dds_header_shared_phase_sample_seek_us = $sampleSeekUs
    dds_header_shared_phase_sample_read_us = $sampleReadUs
    dds_header_shared_phase_sample_residual_us = $sampleResidualUs
    dds_header_shared_phase_sample_total_us = $sampleTotalUs
    dds_header_shared_phase_sample_lock_percent = (Get-PhaseShare $sampleLockUs $sampleTotalUs)
    dds_header_shared_phase_sample_open_percent = (Get-PhaseShare $sampleOpenUs $sampleTotalUs)
    dds_header_shared_phase_sample_seek_percent = (Get-PhaseShare $sampleSeekUs $sampleTotalUs)
    dds_header_shared_phase_sample_read_percent = (Get-PhaseShare $sampleReadUs $sampleTotalUs)
    dds_header_shared_phase_sample_residual_percent = (Get-PhaseShare $sampleResidualUs $sampleTotalUs)
    dds_header_shared_phase_sample_stream_correlation_passed = $sampleCorrelationPassed
    dds_header_shared_phase_sample_accounting_passed = $samplePhaseAccountingPassed
    dds_header_shared_phase_header_stream_core_adjusted_us = $headerCoreAdjustedUs
    dds_header_shared_phase_header_stream_wrapper_adjusted_us = $headerWrapperAdjustedUs
    dds_header_shared_phase_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1274_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1275_DDS_HEADER_SHARED_PHASE markers={0} streams={1} sample_calls={2} sample_bytes={3} ' +
    'lock_us={4} open_us={5} seek_us={6} read_us={7} residual_us={8} total_us={9} ' +
    'header_core_us={10} wrapper_us={11} accounting={12} passed={13}') -f
    $phaseMatches.Count,$phaseByStream.Count,$sampleCalls,$sampleRequested,$sampleLockUs,$sampleOpenUs,
    $sampleSeekUs,$sampleReadUs,$sampleResidualUs,$sampleTotalUs,$headerCoreAdjustedUs,
    $headerWrapperAdjustedUs,$samplePhaseAccountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
