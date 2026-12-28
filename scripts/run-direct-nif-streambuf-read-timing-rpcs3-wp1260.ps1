[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1260-direct-nif-streambuf-read-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-nif-buffer-phase-timing-rpcs3-wp1259.ps1'
$expectedEboot = '1a0c472211abba36858326a9231fa5680232d43120093cd736a7294ac6a23287'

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
        '-ExpectedStageWorkPackage', 'WP-1260-DIRECT-NIF-STREAMBUF-READ-TIMING',
        '-RunnerWorkPackage', 'WP-1260',
        '-ResultWorkPackagePrefix', 'WP-1260',
        '-InheritedSharedOutputWorkPackage', 'WP-1260-INHERITED-SHARED-NIF-RPCS3',
        '-InheritedPhaseOutputWorkPackage', 'WP-1260-INHERITED-NIF-PARSE-PHASE-RPCS3',
        '-InheritedRecordClassOutputWorkPackage', 'WP-1260-INHERITED-NIF-RECORD-CLASS-RPCS3',
        '-InheritedNiTriShapeOutputWorkPackage', 'WP-1260-INHERITED-NITRISHAPEDATA-PHASE-RPCS3',
        '-OutputWorkPackage', 'WP-1260-INHERITED-NIF-BUFFER-PHASE-RPCS3')) {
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
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1260 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1260_NIF_DIRECT_READ schema=1 sample=(?<sample>\d+) ' +
    'tag=(?<tag>[a-z_]+) calls=(?<calls>\d+) bytes=(?<bytes>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$expectedByTag = @{}
foreach ($total in $result.nif_buffer_phase_totals) {
    $expectedByTag[[string]$total.tag] = [ordered]@{
        calls = [long]$total.read_calls
        bytes = [long]$total.bytes
    }
}
$observedByTag = @{}
$seen = @{}
$accountingPassed = $true
foreach ($match in $matches) {
    $sample = [int]$match.Groups['sample'].Value
    $tag = [string]$match.Groups['tag'].Value
    $key = "$sample|$tag"
    if (-not $expectedByTag.ContainsKey($tag) -or $seen.ContainsKey($key)) {
        $accountingPassed = $false
        continue
    }
    $seen[$key] = $true
    if (-not $observedByTag.ContainsKey($tag)) {
        $observedByTag[$tag] = [ordered]@{ calls = [long]0; bytes = [long]0 }
    }
    $observedByTag[$tag]['calls'] += [long]$match.Groups['calls'].Value
    $observedByTag[$tag]['bytes'] += [long]$match.Groups['bytes'].Value
}
foreach ($tag in $expectedByTag.Keys) {
    if (-not $observedByTag.ContainsKey($tag) `
            -or [long]$observedByTag[$tag].calls -ne [long]$expectedByTag[$tag].calls `
            -or [long]$observedByTag[$tag].bytes -ne [long]$expectedByTag[$tag].bytes) {
        $accountingPassed = $false
    }
}
$sampleCoverage = $true
foreach ($sample in 1..42) {
    foreach ($tag in $expectedByTag.Keys) {
        if (-not $seen.ContainsKey("$sample|$tag")) { $sampleCoverage = $false }
    }
}
$directCalls = [long]0
$directBytes = [long]0
foreach ($tag in $observedByTag.Keys) {
    $directCalls += [long]$observedByTag[$tag].calls
    $directBytes += [long]$observedByTag[$tag].bytes
}
$routeGate = $matches.Count -eq 210 -and $seen.Count -eq 210 -and $expectedByTag.Count -eq 5 `
    -and $sampleCoverage -and $accountingPassed -and $directCalls -eq 917 -and $directBytes -eq 642094
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.nif_buffer_phase_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$controlStreamUs = [long]9759
$streamUs = [long]$result.nif_buffer_stream_sum_us
$streamReductionPercent = [math]::Round(100.0 * ($controlStreamUs - $streamUs) / $controlStreamUs, 2)
$passed = $correctnessGate -and $routeGate
$fields = [ordered]@{
    work_package = 'WP-1260-DIRECT-NIF-STREAMBUF-READ-TIMING-RPCS3'
    direct_nif_streambuf_markers = $matches.Count
    direct_nif_streambuf_calls = $directCalls
    direct_nif_streambuf_bytes = $directBytes
    direct_nif_streambuf_accounting_passed = $accountingPassed
    direct_nif_streambuf_coverage_passed = $routeGate
    wp1259_paired_median_stream_us = $controlStreamUs
    candidate_stream_us = $streamUs
    candidate_stream_reduction_percent = $streamReductionPercent
    performance_evaluation_pending_replicates = $true
    nif_parser_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_nif_buffer_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1260_DIRECT_NIF_READ markers={0}/210 calls={1}/917 bytes={2}/642094 ' +
    'stream_us={3} control_us={4} reduction={5}% correctness={6} passed={7}') -f
    $matches.Count,$directCalls,$directBytes,$streamUs,$controlStreamUs,$streamReductionPercent,
    $correctnessGate,$passed)
if (-not $passed) { exit 1 }
