[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1268-unbuffered-shared-bsa-reader-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1266-small-dds-16k-stream-buffer-rpcs3-0001'),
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
$expectedEboot = '368ff8f841030b4cf9df40ba628458a945327b43b5d0ebe67c505e65f1797b82'
$expectedControlTty = '5ede21e1696569d4922183b167f7fb1c835a29aac46b0cceeade09508b5850bf'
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
            '-ExpectedStageWorkPackage', 'WP-1268-UNBUFFERED-SHARED-BSA-READER',
            '-RunnerWorkPackage', 'WP-1268',
            '-OutputWorkPackage', 'WP-1268-INHERITED-DDS-LOGICAL-IO-TRACE-RPCS3',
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1268 evidence missing: $required" }
}
if ((Get-FileHash -LiteralPath $controlTtyPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedControlTty) {
    throw 'WP1268 control TTY identity drifted'
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$controlTty = [string](Get-Content -LiteralPath $controlTtyPath -Raw)
$modeMatches = [regex]::Matches(
    $tty,'OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1 mode=(?<mode>[a-z0-9_]+)')
$modePassed = $modeMatches.Count -eq 1 -and $modeMatches[0].Groups['mode'].Value -eq 'ionbf'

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
    -and $candidatePrefix.calls -eq 219 -and $candidatePrefix.bytes -eq $comparisonBytes `
    -and [int]$result.dds_comparison_shared_read_calls -eq 219 `
    -and [long]$result.dds_comparison_shared_read_bytes -eq $comparisonBytes
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.dds_logical_io_coverage_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $modePassed -and $identityPassed `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $shapePassed
$fields = [ordered]@{
    work_package = 'WP-1268-UNBUFFERED-SHARED-BSA-READER-RPCS3'
    unbuffered_mode_markers = $modeMatches.Count
    unbuffered_mode_passed = $modePassed
    same_177_stream_identity_passed = $identityPassed
    control_prefix_calls = $controlPrefix.calls
    candidate_prefix_calls = $candidatePrefix.calls
    prefix_call_change = $candidatePrefix.calls - $controlPrefix.calls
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
    archive_request_shape_changed = $false
    dds_decoder_behavior_changed = $false
    nif_decoder_behavior_changed = $false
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
Write-Output (('WP1268_UNBUFFERED mode={0} prefix_calls={1}/{2} bytes={3}/{4} read_us={5}/{6} ' +
    'total_us={7}/{8} identity={9} correctness={10} passed={11}') -f
    $modePassed,$candidatePrefix.calls,$controlPrefix.calls,$candidatePrefix.bytes,$controlPrefix.bytes,
    $candidatePrefix.read_us,$controlPrefix.read_us,$candidatePrefix.total_us,$controlPrefix.total_us,
    $identityPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
