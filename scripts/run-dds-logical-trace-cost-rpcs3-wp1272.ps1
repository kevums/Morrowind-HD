[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1272-dds-logical-trace-cost-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '6e2b69b1e5bbbc330659fb74bb8c5e461c56679b94de47f88bd6a81f884c7b69',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1272-DDS-LOGICAL-TRACE-COST',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1272',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $OutputWorkPackage = 'WP-1272-DDS-LOGICAL-TRACE-COST-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-fused-dds-header-read-rpcs3-wp1271.ps1'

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
            '-OutputWorkPackage', "$RunnerWorkPackage-INHERITED-FUSED-DDS-HEADER-READ-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1272 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$costPattern = 'OPENMW_PS3_WP1272_DDS_LOGICAL_TRACE_COST schema=1 stream=(?<stream>\d+) operation=1 ' +
    'requested=(?<requested>\d+) returned=(?<returned>\d+) core_us=(?<core>\d+) trace_us=(?<trace>\d+)'
$costMatches = [regex]::Matches($tty,$costPattern)
$costByStream = @{}
$costAccountingPassed = $costMatches.Count -eq 256
foreach ($match in $costMatches) {
    $stream = [int]$match.Groups['stream'].Value
    $requested = [int]$match.Groups['requested'].Value
    $returned = [int]$match.Groups['returned'].Value
    if ($stream -lt 1 -or $stream -gt 256 -or $costByStream.ContainsKey($stream) `
            -or $requested -le 0 -or $returned -ne $requested) {
        $costAccountingPassed = $false
    }
    $costByStream[$stream] = [pscustomobject]@{
        core_us = [long]$match.Groups['core'].Value
        trace_us = [long]$match.Groups['trace'].Value
    }
}
for ($stream = 1; $stream -le 256; ++$stream) {
    if (-not $costByStream.ContainsKey($stream)) { $costAccountingPassed = $false }
}

$logicalHeaderPattern = 'OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1 sequence=\d+ stream=(?<stream>\d+) ' +
    'operation=1 position=\d+ requested=128 buffered=\d+ returned=128'
$fusedHeaderPattern = 'OPENMW_PS3_WP1271_FUSED_DDS_HEADER schema=1 sample=(?<sample>\d+) request=\d+ ' +
    'requested=128 returned=128 complete=1'
$sampleStreams = [Collections.Generic.List[int]]::new()
$lastHeaderStream = $null
foreach ($line in ($tty -split '\r?\n')) {
    $logical = [regex]::Match($line,$logicalHeaderPattern)
    if ($logical.Success) {
        $lastHeaderStream = [int]$logical.Groups['stream'].Value
        continue
    }
    $fused = [regex]::Match($line,$fusedHeaderPattern)
    if ($fused.Success) {
        if ($null -eq $lastHeaderStream) {
            $sampleStreams.Add(0)
        } else {
            $sampleStreams.Add([int]$lastHeaderStream)
        }
        $lastHeaderStream = $null
    }
}
$expectedSampleStreams = @(192,193,194,195,196,197,198,199,200,201,202,203,205,206,207,208,209,210,211,212,213,214,215,216,217,218,219,220,221,223,224,225,226,227,228,229,230,232,233,234,235,236)
$correlationPassed = $sampleStreams.Count -eq $expectedSampleStreams.Count
$sampleCoreUs = [long]0
$sampleTraceUs = [long]0
for ($index = 0; $index -lt $sampleStreams.Count; ++$index) {
    $stream = $sampleStreams[$index]
    if ($index -ge $expectedSampleStreams.Count -or $stream -ne $expectedSampleStreams[$index] `
            -or -not $costByStream.ContainsKey($stream)) {
        $correlationPassed = $false
        continue
    }
    $sampleCoreUs += [long]$costByStream[$stream].core_us
    $sampleTraceUs += [long]$costByStream[$stream].trace_us
}
$magicUs = [long]$result.header_phase_magic_us
$headerUs = [long]$result.header_phase_total_us
$adjustedMagicUs = $magicUs - $sampleTraceUs
$adjustedHeaderUs = $headerUs - $sampleTraceUs
$wrapperUs = $adjustedMagicUs - $sampleCoreUs
$timingAccountingPassed = $correlationPassed -and $sampleTraceUs -le $magicUs `
    -and $sampleCoreUs -le $adjustedMagicUs -and $wrapperUs -ge 0 -and $adjustedHeaderUs -ge $adjustedMagicUs
$traceSharePercent = if ($magicUs -gt 0) { [math]::Round(100.0 * $sampleTraceUs / $magicUs,2) } else { 0.0 }
$inheritedPassed = [bool]$result.fused_header_accounting_passed `
    -and [bool]$result.header_phase_accounting_passed -and [bool]$result.same_177_stream_identity_passed `
    -and [bool]$result.unbuffered_mode_passed -and [int]$result.candidate_prefix_calls -eq 199 `
    -and [long]$result.candidate_prefix_bytes -eq 1591136
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $costAccountingPassed `
    -and $correlationPassed -and $timingAccountingPassed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    logical_trace_cost_markers = $costMatches.Count
    logical_trace_cost_streams = $costByStream.Count
    logical_trace_cost_accounting_passed = $costAccountingPassed
    fused_header_sample_streams = [int[]]$sampleStreams.ToArray()
    fused_header_stream_correlation_passed = $correlationPassed
    fused_header_core_us = $sampleCoreUs
    fused_header_trace_us = $sampleTraceUs
    fused_header_wrapper_us = $wrapperUs
    fused_header_magic_raw_us = $magicUs
    fused_header_magic_adjusted_us = $adjustedMagicUs
    fused_header_total_raw_us = $headerUs
    fused_header_total_adjusted_us = $adjustedHeaderUs
    fused_header_trace_share_percent = $traceSharePercent
    timing_accounting_passed = $timingAccountingPassed
    dds_logical_trace_cost_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1271_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1272_DDS_LOGICAL_TRACE_COST markers={0} streams={1} samples={2} core_us={3} ' +
    'trace_us={4} adjusted_magic_us={5} trace_share={6}% accounting={7} passed={8}') -f
    $costMatches.Count,$costByStream.Count,$sampleStreams.Count,$sampleCoreUs,$sampleTraceUs,
    $adjustedMagicUs,$traceSharePercent,$timingAccountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
