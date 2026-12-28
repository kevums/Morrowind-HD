[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1269-fused-dds-unbuffered-interaction-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1268-unbuffered-shared-bsa-reader-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [string] $ExpectedEbootSha256 = '433f3364d7be2710762a3785d3be44e198e82821b98c2338fc439fad3d214bf5',
    [string] $ExpectedStageWorkPackage = 'WP-1269-FUSED-DDS-UNBUFFERED-INTERACTION',
    [string] $RunnerWorkPackage = 'WP-1269',
    [string] $OutputWorkPackage = 'WP-1269-FUSED-DDS-UNBUFFERED-INTERACTION-RPCS3',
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
$expectedEboot = $ExpectedEbootSha256
$expectedControlTty = '9182f2a554529729aca4fbeeec9f122a3adf58da6981bdc2a396ab055d01ac25'
$comparisonStreamLimit = 177
$comparisonBytes = 1591136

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
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-OutputWorkPackage', "$RunnerWorkPackage-INHERITED-DDS-LOGICAL-IO-TRACE-RPCS3",
            '-ComparisonStreamLimit', [string]$comparisonStreamLimit,
            '-ExpectedComparisonBytes', [string]$comparisonBytes,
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1269 evidence missing: $required" }
}
if ((Get-FileHash -LiteralPath $controlTtyPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedControlTty) {
    throw 'WP1269 control TTY identity drifted'
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$controlTty = [string](Get-Content -LiteralPath $controlTtyPath -Raw)

$modeMatches = [regex]::Matches(
    $tty,'OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1 mode=(?<mode>[a-z0-9_]+)')
$modePassed = $modeMatches.Count -eq 1 -and $modeMatches[0].Groups['mode'].Value -eq 'ionbf'

$fusedPattern = 'OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1 sample=(?<sample>\d+) request=(?<request>\d+) ' +
    'base_bytes=(?<base>\d+) mip_bytes=(?<mip>\d+) requested=(?<requested>\d+) returned=(?<returned>\d+) ' +
    'base_complete=(?<base_complete>[01]) complete=(?<complete>[01])'
$fusedMatches = [regex]::Matches($tty,$fusedPattern)
$fusedRequested = [long]0
$fusedReturned = [long]0
$fusedBase = [long]0
$fusedMip = [long]0
$fusedComplete = 0
$fusedBaseComplete = 0
$fusedPairs = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$fusedAccounting = $fusedMatches.Count -eq 42
for ($index = 0; $index -lt $fusedMatches.Count; ++$index) {
    $match = $fusedMatches[$index]
    $base = [long]$match.Groups['base'].Value
    $mip = [long]$match.Groups['mip'].Value
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    $fusedBase += $base
    $fusedMip += $mip
    $fusedRequested += $requested
    $fusedReturned += $returned
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    if ($requested -ne $base + $mip -or $sample -lt 1 -or $sample -gt 42 `
            -or $request -lt 1 -or -not $fusedPairs.Add("$sample/$request")) {
        $fusedAccounting = $false
    }
    if ([int]$match.Groups['base_complete'].Value -eq 1) { ++$fusedBaseComplete }
    if ([int]$match.Groups['complete'].Value -eq 1) { ++$fusedComplete }
}
$fusedGate = $fusedAccounting -and $fusedRequested -eq 928800 -and $fusedReturned -eq 928800 `
    -and $fusedBaseComplete -eq 42 -and $fusedComplete -eq 42

$streamPattern = 'OPENMW_PS3_WP1265_DDS_STREAM schema=1 stream=(?<stream>\d+) origin=(?<origin>\d+) ' +
    'length=(?<length>\d+) buffer_bytes=(?<buffer>\d+)'
$candidateStreams = [regex]::Matches($tty,$streamPattern)
$controlStreams = [regex]::Matches($controlTty,$streamPattern)
$identityPassed = $candidateStreams.Count -eq 256 -and $controlStreams.Count -eq 256
for ($index = 0; $index -lt [Math]::Min($comparisonStreamLimit,[Math]::Min($candidateStreams.Count,$controlStreams.Count)); ++$index) {
    $candidate = $candidateStreams[$index]
    $control = $controlStreams[$index]
    if ($candidate.Groups['stream'].Value -ne $control.Groups['stream'].Value `
            -or $candidate.Groups['origin'].Value -ne $control.Groups['origin'].Value `
            -or $candidate.Groups['length'].Value -ne $control.Groups['length'].Value `
            -or $candidate.Groups['buffer'].Value -ne $control.Groups['buffer'].Value) {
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
        if ([int]$match.Groups['route'].Value -eq 1 `
                -and [int]$match.Groups['stream'].Value -le $comparisonStreamLimit) {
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
$shapePassed = $controlPrefix.calls -eq 219 -and $controlPrefix.bytes -eq $comparisonBytes `
    -and $candidatePrefix.calls -eq 199 -and $candidatePrefix.bytes -eq $comparisonBytes `
    -and [int]$result.dds_comparison_shared_read_calls -eq 199 `
    -and [long]$result.dds_comparison_shared_read_bytes -eq $comparisonBytes
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.dds_logical_io_coverage_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $modePassed -and $fusedGate -and $identityPassed `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $shapePassed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    unbuffered_mode_markers = $modeMatches.Count
    unbuffered_mode_passed = $modePassed
    fused_payload_markers = $fusedMatches.Count
    fused_payload_base_bytes = $fusedBase
    fused_payload_mip_bytes = $fusedMip
    fused_payload_requested_bytes = $fusedRequested
    fused_payload_returned_bytes = $fusedReturned
    fused_payload_base_complete = $fusedBaseComplete
    fused_payload_complete = $fusedComplete
    fused_payload_accounting_passed = $fusedGate
    same_177_stream_identity_passed = $identityPassed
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
    shared_bsa_stdio_mode = 'unbuffered'
    archive_request_shape_changed = $true
    dds_decoder_read_schedule_changed = $true
    dds_decoder_output_contract_changed = $false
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
Write-Output (('WP1269_FUSED_UNBUFFERED mode={0} fused={1} bytes={2}/{3} prefix_calls={4}/{5} reduction={6} ' +
    'prefix_bytes={7}/{8} read_us={9}/{10} total_us={11}/{12} identity={13} correctness={14} passed={15}') -f
    $modePassed,$fusedMatches.Count,$fusedReturned,$fusedRequested,$candidatePrefix.calls,$controlPrefix.calls,
    ($controlPrefix.calls-$candidatePrefix.calls),$candidatePrefix.bytes,$controlPrefix.bytes,
    $candidatePrefix.read_us,$controlPrefix.read_us,$candidatePrefix.total_us,$controlPrefix.total_us,
    $identityPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
