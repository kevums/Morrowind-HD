[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1274-fused-payload-trace-cost-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '82544f6831116e629cdb178a2c58c297b7022022dbc2e573702d77b4a1058b3c',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1274-FUSED-PAYLOAD-TRACE-COST',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $RunnerWorkPackage = 'WP-1274',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $OutputWorkPackage = 'WP-1274-FUSED-PAYLOAD-TRACE-COST-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-nested-trace-cost-rpcs3-wp1273.ps1'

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
            '-OutputWorkPackage', "${RunnerWorkPackage}-INHERITED-DDS-NESTED-TRACE-COST-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1274 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$fusedPattern = 'OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1 sample=(?<sample>\d+) request=(?<request>\d+) ' +
    'base_bytes=(?<base>\d+) mip_bytes=(?<mip>\d+) requested=(?<requested>\d+) returned=(?<returned>\d+) ' +
    'base_complete=1 complete=1'
$fusedMatches = [regex]::Matches($tty,$fusedPattern)
$fusedByPair = @{}
$correlationPassed = $fusedMatches.Count -eq 42
foreach ($match in $fusedMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    $key = "${sample}:$request"
    if ($sample -lt 1 -or $request -lt 1 -or $fusedByPair.ContainsKey($key) `
            -or $requested -le 0 -or $returned -ne $requested) {
        $correlationPassed = $false
    }
    $fusedByPair[$key] = [pscustomobject]@{
        requested = $requested
        returned = $returned
    }
}
$tracePattern = 'OPENMW_PS3_WP1274_FUSED_PAYLOAD_TRACE_COST schema=1 sample=(?<sample>\d+) ' +
    'request=(?<request>\d+) trace_us=(?<trace>\d+)'
$traceMatches = [regex]::Matches($tty,$tracePattern)
$traceByPair = @{}
$traceSampleSlots = @{}
$traceAccountingPassed = $traceMatches.Count -eq 42
$payloadTraceUs = [long]0
foreach ($match in $traceMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    $traceUs = [long]$match.Groups['trace'].Value
    $key = "${sample}:$request"
    if ($sample -lt 1 -or $request -lt 1 -or $traceByPair.ContainsKey($key) `
            -or -not $fusedByPair.ContainsKey($key)) {
        $traceAccountingPassed = $false
    }
    $traceByPair[$key] = $traceUs
    $traceSampleSlots[$sample] = $true
    $payloadTraceUs += $traceUs
}
foreach ($key in $fusedByPair.Keys) {
    if (-not $traceByPair.ContainsKey($key)) {
        $correlationPassed = $false
    }
}
$nestedPayloadAdjustedUs = [long]$result.nested_payload_adjusted_us
$payloadCoreAdjustedUs = [long]$result.nested_payload_core_adjusted_us
$nestedDdsAdjustedUs = [long]$result.nested_dds_total_adjusted_us
$nestedImageAdjustedUs = [long]$result.nested_image_decode_adjusted_us
$payloadFullyAdjustedUs = $nestedPayloadAdjustedUs - $payloadTraceUs
$payloadOutsideStreamUs = $payloadFullyAdjustedUs - $payloadCoreAdjustedUs
$ddsFullyAdjustedUs = $nestedDdsAdjustedUs - $payloadTraceUs
$imageAdjustedForMeasuredInnerTracesUs = $nestedImageAdjustedUs - $payloadTraceUs
$headerAdjustedUs = [long]$result.nested_header_total_adjusted_us
$timingAccountingPassed = $traceAccountingPassed -and $correlationPassed `
    -and $payloadTraceUs -le $nestedPayloadAdjustedUs -and $payloadFullyAdjustedUs -ge $payloadCoreAdjustedUs `
    -and $payloadOutsideStreamUs -ge 0 -and $ddsFullyAdjustedUs -ge ($headerAdjustedUs + $payloadFullyAdjustedUs) `
    -and $imageAdjustedForMeasuredInnerTracesUs -ge $ddsFullyAdjustedUs
$traceShareOfRawPercent = if ([long]$result.nested_payload_raw_us -gt 0) {
    [math]::Round(100.0 * $payloadTraceUs / [long]$result.nested_payload_raw_us,2)
} else { 0.0 }
$traceShareOfNestedAdjustedPercent = if ($nestedPayloadAdjustedUs -gt 0) {
    [math]::Round(100.0 * $payloadTraceUs / $nestedPayloadAdjustedUs,2)
} else { 0.0 }
$inheritedPassed = [bool]$result.nested_trace_cost_accounting_passed `
    -and [bool]$result.nested_trace_stream_correlation_passed -and [bool]$result.nested_timing_accounting_passed `
    -and [bool]$result.fused_payload_accounting_passed -and [int]$result.candidate_prefix_calls -eq 199 `
    -and [long]$result.candidate_prefix_bytes -eq 1591136 -and [bool]$result.direct_save_read_observed `
    -and [bool]$result.visible_water_gate_passed -and [bool]$result.stereo_fixed_ui_gate_passed `
    -and [bool]$result.stereo_ui_mrt_gate_passed -and [bool]$result.ps3_controller_ui_observed
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $traceAccountingPassed `
    -and $correlationPassed -and $timingAccountingPassed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$result.PSObject.Properties.Remove('fused_payload_image_decode_fully_adjusted_us')
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    fused_payload_trace_cost_markers = $traceMatches.Count
    fused_payload_trace_cost_samples = $traceByPair.Count
    fused_payload_trace_cost_sample_slots = $traceSampleSlots.Count
    fused_payload_trace_cost_us = $payloadTraceUs
    fused_payload_trace_cost_accounting_passed = $traceAccountingPassed
    fused_payload_trace_stream_correlation_passed = $correlationPassed
    fused_payload_trace_share_of_raw_percent = $traceShareOfRawPercent
    fused_payload_trace_share_of_nested_adjusted_percent = $traceShareOfNestedAdjustedPercent
    fused_payload_nested_adjusted_us = $nestedPayloadAdjustedUs
    fused_payload_fully_adjusted_us = $payloadFullyAdjustedUs
    fused_payload_stream_core_adjusted_us = $payloadCoreAdjustedUs
    fused_payload_outside_stream_adjusted_us = $payloadOutsideStreamUs
    fused_payload_dds_total_fully_adjusted_us = $ddsFullyAdjustedUs
    fused_payload_image_decode_adjusted_for_measured_inner_traces_us = $imageAdjustedForMeasuredInnerTracesUs
    fused_payload_trace_timing_accounting_passed = $timingAccountingPassed
    fused_payload_trace_cost_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1273_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1274_FUSED_PAYLOAD_TRACE_COST markers={0} samples={1} trace_us={2} ' +
    'nested_adjusted_us={3} fully_adjusted_us={4} stream_core_us={5} outside_stream_us={6} ' +
    'trace_share={7}% accounting={8} passed={9}') -f
    $traceMatches.Count,$traceByPair.Count,$payloadTraceUs,$nestedPayloadAdjustedUs,$payloadFullyAdjustedUs,
    $payloadCoreAdjustedUs,$payloadOutsideStreamUs,$traceShareOfNestedAdjustedPercent,
    $timingAccountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
