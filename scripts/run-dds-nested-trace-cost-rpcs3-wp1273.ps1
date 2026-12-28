[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1273-dds-nested-trace-cost-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '66d054fd2ddbfd4ffb242520c350b4a32cd57b8424d24202e4b11c9fd57706dd',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1273-DDS-NESTED-TRACE-COST',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1273',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $OutputWorkPackage = 'WP-1273-DDS-NESTED-TRACE-COST-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-logical-trace-cost-rpcs3-wp1272.ps1'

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
            '-OutputWorkPackage', "$RunnerWorkPackage-INHERITED-DDS-LOGICAL-TRACE-COST-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1273 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$costPattern = 'OPENMW_PS3_WP1273_DDS_NESTED_TRACE_COST schema=1 stream=(?<stream>\d+) ' +
    'operation=(?<operation>[12]) requested=(?<requested>\d+) returned=(?<returned>\d+) ' +
    'core_us=(?<core>\d+) shared_trace_us=(?<shared>\d+) logical_trace_us=(?<logical>\d+)'
$costMatches = [regex]::Matches($tty,$costPattern)
$costByKey = @{}
$costStreams = @{}
$costAccountingPassed = $costMatches.Count -eq 512
foreach ($match in $costMatches) {
    $stream = [int]$match.Groups['stream'].Value
    $operation = [int]$match.Groups['operation'].Value
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    $coreUs = [long]$match.Groups['core'].Value
    $sharedTraceUs = [long]$match.Groups['shared'].Value
    $key = "${stream}:$operation"
    if ($stream -lt 1 -or $stream -gt 256 -or $costByKey.ContainsKey($key) `
            -or $requested -le 0 -or $returned -ne $requested -or $sharedTraceUs -gt $coreUs `
            -or ($operation -eq 1 -and ($requested -ne 128 -or $returned -ne 128))) {
        $costAccountingPassed = $false
    }
    $costStreams[$stream] = $true
    $costByKey[$key] = [pscustomobject]@{
        requested = $requested
        returned = $returned
        core_us = $coreUs
        shared_trace_us = $sharedTraceUs
        logical_trace_us = [long]$match.Groups['logical'].Value
    }
}
for ($stream = 1; $stream -le 256; ++$stream) {
    if (-not $costByKey.ContainsKey("${stream}:1") -or -not $costByKey.ContainsKey("${stream}:2")) {
        $costAccountingPassed = $false
    }
}

$expectedSampleStreams = @(192,193,194,195,196,197,198,199,200,201,202,203,205,206,207,208,209,210,211,212,213,214,215,216,217,218,219,220,221,223,224,225,226,227,228,229,230,232,233,234,235,236)
$sampleStreams = @([int[]]$result.fused_header_sample_streams)
$correlationPassed = $sampleStreams.Count -eq $expectedSampleStreams.Count
$headerCoreRawUs = [long]0
$headerSharedTraceUs = [long]0
$headerLogicalTraceUs = [long]0
$payloadCoreRawUs = [long]0
$payloadSharedTraceUs = [long]0
$payloadLogicalTraceUs = [long]0
$payloadRequestedBytes = [long]0
$payloadReturnedBytes = [long]0
for ($index = 0; $index -lt $sampleStreams.Count; ++$index) {
    $stream = $sampleStreams[$index]
    $headerKey = "${stream}:1"
    $payloadKey = "${stream}:2"
    if ($index -ge $expectedSampleStreams.Count -or $stream -ne $expectedSampleStreams[$index] `
            -or -not $costByKey.ContainsKey($headerKey) -or -not $costByKey.ContainsKey($payloadKey)) {
        $correlationPassed = $false
        continue
    }
    $headerCost = $costByKey[$headerKey]
    $payloadCost = $costByKey[$payloadKey]
    $headerCoreRawUs += [long]$headerCost.core_us
    $headerSharedTraceUs += [long]$headerCost.shared_trace_us
    $headerLogicalTraceUs += [long]$headerCost.logical_trace_us
    $payloadCoreRawUs += [long]$payloadCost.core_us
    $payloadSharedTraceUs += [long]$payloadCost.shared_trace_us
    $payloadLogicalTraceUs += [long]$payloadCost.logical_trace_us
    $payloadRequestedBytes += [long]$payloadCost.requested
    $payloadReturnedBytes += [long]$payloadCost.returned
}
$payloadPhases = @($result.dds_read_phase_totals | Where-Object { $_.phase -eq 'payload' })
if ($payloadPhases.Count -ne 1) { $correlationPassed = $false }
$payloadRawUs = if ($payloadPhases.Count -eq 1) { [long]$payloadPhases[0].us } else { [long]0 }
$magicRawUs = [long]$result.header_phase_magic_us
$headerRawUs = [long]$result.header_phase_total_us
$ddsRawUs = [long]$result.dds_read_total_us
$imageRawUs = [long]$result.image_decode_us
$headerTraceUs = $headerSharedTraceUs + $headerLogicalTraceUs
$payloadTraceUs = $payloadSharedTraceUs + $payloadLogicalTraceUs
$headerCoreAdjustedUs = $headerCoreRawUs - $headerSharedTraceUs
$payloadCoreAdjustedUs = $payloadCoreRawUs - $payloadSharedTraceUs
$magicAdjustedUs = $magicRawUs - $headerTraceUs
$headerAdjustedUs = $headerRawUs - $headerTraceUs
$payloadAdjustedUs = $payloadRawUs - $payloadTraceUs
$ddsAdjustedUs = $ddsRawUs - $headerTraceUs - $payloadTraceUs
$imageAdjustedUs = $imageRawUs - $headerTraceUs - $payloadTraceUs
$headerWrapperUs = $magicAdjustedUs - $headerCoreAdjustedUs
$payloadWrapperUs = $payloadAdjustedUs - $payloadCoreAdjustedUs
$expectedPayloadBytes = [long]$result.fused_payload_requested_bytes
$timingAccountingPassed = $correlationPassed -and $headerSharedTraceUs -le $headerCoreRawUs `
    -and $payloadSharedTraceUs -le $payloadCoreRawUs -and $headerTraceUs -le $magicRawUs `
    -and $payloadTraceUs -le $payloadRawUs -and $headerCoreAdjustedUs -ge 0 `
    -and $payloadCoreAdjustedUs -ge 0 -and $headerWrapperUs -ge 0 -and $payloadWrapperUs -ge 0 `
    -and $headerAdjustedUs -ge $magicAdjustedUs -and $ddsAdjustedUs -ge ($headerAdjustedUs + $payloadAdjustedUs) `
    -and $imageAdjustedUs -ge $ddsAdjustedUs -and $payloadRequestedBytes -eq $expectedPayloadBytes `
    -and $payloadReturnedBytes -eq $expectedPayloadBytes
$headerTraceSharePercent = if ($magicRawUs -gt 0) { [math]::Round(100.0 * $headerTraceUs / $magicRawUs,2) } else { 0.0 }
$payloadTraceSharePercent = if ($payloadRawUs -gt 0) { [math]::Round(100.0 * $payloadTraceUs / $payloadRawUs,2) } else { 0.0 }
$inheritedPassed = [bool]$result.correctness_gate_passed -and [bool]$result.logical_trace_cost_accounting_passed `
    -and [bool]$result.fused_header_stream_correlation_passed -and [bool]$result.fused_payload_accounting_passed `
    -and [int]$result.candidate_prefix_calls -eq 199 -and [long]$result.candidate_prefix_bytes -eq 1591136
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $costAccountingPassed `
    -and $correlationPassed -and $timingAccountingPassed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    nested_trace_cost_markers = $costMatches.Count
    nested_trace_cost_streams = $costStreams.Count
    nested_trace_cost_operation_pairs = $costByKey.Count
    nested_trace_cost_accounting_passed = $costAccountingPassed
    nested_trace_sample_streams = [int[]]$sampleStreams
    nested_trace_stream_correlation_passed = $correlationPassed
    nested_header_core_raw_us = $headerCoreRawUs
    nested_header_shared_trace_us = $headerSharedTraceUs
    nested_header_logical_trace_us = $headerLogicalTraceUs
    nested_header_total_trace_us = $headerTraceUs
    nested_header_core_adjusted_us = $headerCoreAdjustedUs
    nested_header_wrapper_us = $headerWrapperUs
    nested_header_magic_raw_us = $magicRawUs
    nested_header_magic_adjusted_us = $magicAdjustedUs
    nested_header_total_raw_us = $headerRawUs
    nested_header_total_adjusted_us = $headerAdjustedUs
    nested_header_trace_share_percent = $headerTraceSharePercent
    nested_payload_core_raw_us = $payloadCoreRawUs
    nested_payload_shared_trace_us = $payloadSharedTraceUs
    nested_payload_logical_trace_us = $payloadLogicalTraceUs
    nested_payload_total_trace_us = $payloadTraceUs
    nested_payload_core_adjusted_us = $payloadCoreAdjustedUs
    nested_payload_wrapper_us = $payloadWrapperUs
    nested_payload_raw_us = $payloadRawUs
    nested_payload_adjusted_us = $payloadAdjustedUs
    nested_payload_trace_share_percent = $payloadTraceSharePercent
    nested_payload_requested_bytes = $payloadRequestedBytes
    nested_payload_returned_bytes = $payloadReturnedBytes
    nested_dds_total_raw_us = $ddsRawUs
    nested_dds_total_adjusted_us = $ddsAdjustedUs
    nested_image_decode_raw_us = $imageRawUs
    nested_image_decode_adjusted_us = $imageAdjustedUs
    nested_timing_accounting_passed = $timingAccountingPassed
    dds_nested_trace_cost_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1272_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1273_DDS_NESTED_TRACE_COST markers={0} streams={1} samples={2} ' +
    'header_shared_us={3} header_logical_us={4} header_adjusted_us={5} payload_shared_us={6} ' +
    'payload_logical_us={7} payload_adjusted_us={8} accounting={9} passed={10}') -f
    $costMatches.Count,$costStreams.Count,$sampleStreams.Count,$headerSharedTraceUs,$headerLogicalTraceUs,
    $magicAdjustedUs,$payloadSharedTraceUs,$payloadLogicalTraceUs,$payloadAdjustedUs,
    $timingAccountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
