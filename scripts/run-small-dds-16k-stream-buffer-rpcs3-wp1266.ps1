[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1266-small-dds-16k-stream-buffer-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1265-dds-logical-io-trace-rpcs3-0001'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-dds-logical-io-trace-rpcs3-wp1265.ps1'
$expectedEboot = 'bc06f87a7da6f4dcd2ff7164653e5dcdcbc37ab670e2b1504a2c90a35bcad0ae'
$expectedControlTty = '17f4fe1fc46cd4ccd03b97be8d5f1c5f776e80a11207847a01cf2e1344b70ec4'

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
            '-ExpectedEbootSha256', $expectedEboot,
            '-ExpectedStageWorkPackage', 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER',
            '-RunnerWorkPackage', 'WP-1266',
            '-OutputWorkPackage', 'WP-1266-INHERITED-DDS-LOGICAL-IO-TRACE-RPCS3',
            '-ComparisonStreamLimit', '156',
            '-ExpectedComparisonBytes', '1224032',
            '-AllowSmallDds16K')) {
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
$controlTtyPath = Join-Path $ControlEvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath,$ttyPath,$controlTtyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1266 evidence missing: $required" }
}
if ((Get-FileHash -LiteralPath $controlTtyPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedControlTty) {
    throw 'WP1266 control TTY identity drifted'
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$controlTty = [string](Get-Content -LiteralPath $controlTtyPath -Raw)
$policyMatches = [regex]::Matches($tty,
    'OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1 limit_bytes=(?<limit>\d+) ' +
    'buffer_bytes=(?<buffer>\d+) fallback_bytes=(?<fallback>\d+)')
$policyPassed = $policyMatches.Count -eq 1 `
    -and [int]$policyMatches[0].Groups['limit'].Value -eq 16384 `
    -and [int]$policyMatches[0].Groups['buffer'].Value -eq 16384 `
    -and [int]$policyMatches[0].Groups['fallback'].Value -eq 8192
$streamPattern = 'OPENMW_PS3_WP1265_DDS_STREAM schema=1 stream=(?<stream>\d+) origin=(?<origin>\d+) ' +
    'length=(?<length>\d+) buffer_bytes=(?<buffer>\d+)'
$candidateStreams = [regex]::Matches($tty,$streamPattern)
$controlStreams = [regex]::Matches($controlTty,$streamPattern)
$identityPassed = $candidateStreams.Count -eq 256 -and $controlStreams.Count -eq 256
for ($index = 0; $index -lt [Math]::Min(156,[Math]::Min($candidateStreams.Count,$controlStreams.Count)); ++$index) {
    $candidate = $candidateStreams[$index]
    $control = $controlStreams[$index]
    if ($candidate.Groups['stream'].Value -ne $control.Groups['stream'].Value `
            -or $candidate.Groups['origin'].Value -ne $control.Groups['origin'].Value `
            -or $candidate.Groups['length'].Value -ne $control.Groups['length'].Value) {
        $identityPassed = $false
    }
}
$sharedPattern = 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1 sequence=(?<sequence>\d+) route=(?<route>\d+) ' +
    'kind=(?<kind>\d+) position=(?<position>\d+) requested=(?<requested>\d+) bytes=(?<bytes>\d+) ' +
    'repositioned=(?<repositioned>[01]) lock_us=(?<lock>\d+) open_us=(?<open>\d+) ' +
    'seek_us=(?<seek>\d+) read_us=(?<read>\d+) residual_us=(?<residual>\d+) ' +
    'total_us=(?<total>\d+) stream=(?<stream>\d+)'
function Measure-DdsPrefix([string] $Text) {
    $calls = 0
    $bytes = [long]0
    $readUs = [long]0
    $totalUs = [long]0
    foreach ($match in [regex]::Matches($Text,$sharedPattern)) {
        if ([int]$match.Groups['route'].Value -eq 1 -and [int]$match.Groups['stream'].Value -le 156) {
            ++$calls
            $bytes += [long]$match.Groups['bytes'].Value
            $readUs += [long]$match.Groups['read'].Value
            $totalUs += [long]$match.Groups['total'].Value
        }
    }
    return [pscustomobject]@{ calls=$calls; bytes=$bytes; read_us=$readUs; total_us=$totalUs }
}
$controlPrefix = Measure-DdsPrefix $controlTty
$candidatePrefix = Measure-DdsPrefix $tty
$shapePassed = $controlPrefix.calls -eq 227 -and $controlPrefix.bytes -eq 1224032 `
    -and $candidatePrefix.calls -eq 180 -and $candidatePrefix.bytes -eq 1224032 `
    -and [int]$result.dds_comparison_shared_read_calls -eq 180 `
    -and [long]$result.dds_comparison_shared_read_bytes -eq 1224032
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.dds_logical_io_coverage_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $policyPassed -and $identityPassed `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $shapePassed
$fields = [ordered]@{
    work_package = 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER-RPCS3'
    small_dds_policy_markers = $policyMatches.Count
    small_dds_policy_passed = $policyPassed
    same_156_stream_identity_passed = $identityPassed
    control_prefix_calls = $controlPrefix.calls
    candidate_prefix_calls = $candidatePrefix.calls
    prefix_call_reduction = $controlPrefix.calls - $candidatePrefix.calls
    prefix_call_reduction_percent = [Math]::Round(
        100.0 * ($controlPrefix.calls - $candidatePrefix.calls) / $controlPrefix.calls, 2)
    control_prefix_bytes = $controlPrefix.bytes
    candidate_prefix_bytes = $candidatePrefix.bytes
    prefix_byte_change = $candidatePrefix.bytes - $controlPrefix.bytes
    control_prefix_read_us = $controlPrefix.read_us
    candidate_prefix_read_us = $candidatePrefix.read_us
    control_prefix_total_us = $controlPrefix.total_us
    candidate_prefix_total_us = $candidatePrefix.total_us
    prefix_shape_passed = $shapePassed
    performance_gate_pending_replicates = $true
    archive_reader_behavior_changed = $true
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_logical_trace_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1266_SMALL_DDS prefix_calls={0}/{1} reduction={2} bytes={3}/{4} total_us={5}/{6} ' +
    'identity={7} correctness={8} passed={9}') -f $candidatePrefix.calls,$controlPrefix.calls,
    ($controlPrefix.calls-$candidatePrefix.calls),$candidatePrefix.bytes,$controlPrefix.bytes,
    $candidatePrefix.total_us,$controlPrefix.total_us,$identityPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
