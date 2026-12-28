[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1261-fused-nif-little-endian-read-timing-rpcs3-v3'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = 'a53ea29baa2b87ada0c6fc536b26a7a9026010c1e39acd55f359649e5a19d44c',
    [string] $ExpectedStageWorkPackage = 'WP-1261-FUSED-NIF-LITTLE-ENDIAN-READ-TIMING',
    [string] $RunnerWorkPackage = 'WP-1261',
    [string] $ResultWorkPackagePrefix = 'WP-1261',
    [string] $InheritedSharedOutputWorkPackage = 'WP-1261-INHERITED-SHARED-NIF-RPCS3',
    [string] $InheritedPhaseOutputWorkPackage = 'WP-1261-INHERITED-NIF-PARSE-PHASE-RPCS3',
    [string] $InheritedRecordClassOutputWorkPackage = 'WP-1261-INHERITED-NIF-RECORD-CLASS-RPCS3',
    [string] $InheritedNiTriShapeOutputWorkPackage = 'WP-1261-INHERITED-NITRISHAPEDATA-PHASE-RPCS3',
    [string] $InheritedBufferOutputWorkPackage = 'WP-1261-INHERITED-NIF-BUFFER-PHASE-RPCS3',
    [string] $OutputWorkPackage = 'WP-1261-FUSED-NIF-LITTLE-ENDIAN-READ-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-nif-buffer-phase-timing-rpcs3-wp1259.ps1'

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
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-InheritedSharedOutputWorkPackage', $InheritedSharedOutputWorkPackage,
        '-InheritedPhaseOutputWorkPackage', $InheritedPhaseOutputWorkPackage,
        '-InheritedRecordClassOutputWorkPackage', $InheritedRecordClassOutputWorkPackage,
        '-InheritedNiTriShapeOutputWorkPackage', $InheritedNiTriShapeOutputWorkPackage,
        '-OutputWorkPackage', $InheritedBufferOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1261 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1261_NIF_FUSED_LE_READ schema=1 sample=(?<sample>\d+) ' +
    'tag=(?<tag>[a-z_]+) calls=(?<calls>\d+) elements=(?<elements>\d+) bytes=(?<bytes>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$expectedByTag = @{}
foreach ($total in $result.nif_buffer_phase_totals) {
    $expectedByTag[[string]$total.tag] = [ordered]@{
        calls = [long]$total.read_calls
        elements = [long]$total.primitive_elements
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
        $observedByTag[$tag] = [ordered]@{ calls = [long]0; elements = [long]0; bytes = [long]0 }
    }
    $observedByTag[$tag]['calls'] += [long]$match.Groups['calls'].Value
    $observedByTag[$tag]['elements'] += [long]$match.Groups['elements'].Value
    $observedByTag[$tag]['bytes'] += [long]$match.Groups['bytes'].Value
}
foreach ($tag in $expectedByTag.Keys) {
    if (-not $observedByTag.ContainsKey($tag) `
            -or [long]$observedByTag[$tag].calls -ne [long]$expectedByTag[$tag].calls `
            -or [long]$observedByTag[$tag].elements -ne [long]$expectedByTag[$tag].elements `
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
$fusedCalls = [long]0
$fusedElements = [long]0
$fusedBytes = [long]0
foreach ($tag in $observedByTag.Keys) {
    $fusedCalls += [long]$observedByTag[$tag].calls
    $fusedElements += [long]$observedByTag[$tag].elements
    $fusedBytes += [long]$observedByTag[$tag].bytes
}
$routeGate = $matches.Count -eq 210 -and $seen.Count -eq 210 -and $expectedByTag.Count -eq 5 `
    -and $sampleCoverage -and $accountingPassed -and $fusedCalls -eq 917 `
    -and $fusedElements -eq 180391 -and $fusedBytes -eq 642094
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.nif_buffer_phase_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$controlCombinedUs = [long]16809
$candidateCombinedUs = [long]$result.nif_buffer_stream_sum_us + [long]$result.nif_buffer_endian_sum_us
$combinedReductionPercent = [math]::Round(
    100.0 * ($controlCombinedUs - $candidateCombinedUs) / $controlCombinedUs, 2)
$passed = $correctnessGate -and $routeGate
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    fused_nif_read_markers = $matches.Count
    fused_nif_read_calls = $fusedCalls
    fused_nif_read_elements = $fusedElements
    fused_nif_read_bytes = $fusedBytes
    fused_nif_read_accounting_passed = $accountingPassed
    fused_nif_read_coverage_passed = $routeGate
    wp1259_paired_combined_stream_endian_us = $controlCombinedUs
    candidate_combined_stream_endian_us = $candidateCombinedUs
    candidate_combined_reduction_percent = $combinedReductionPercent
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
$summaryPrefix = $RunnerWorkPackage.Replace('-','')
Write-Output (('{0}_FUSED_NIF_READ markers={1}/210 calls={2}/917 elements={3}/180391 ' +
    'bytes={4}/642094 combined_us={5} control_us={6} reduction={7}% correctness={8} passed={9}') -f
    $summaryPrefix,$matches.Count,$fusedCalls,$fusedElements,$fusedBytes,$candidateCombinedUs,$controlCombinedUs,
    $combinedReductionPercent,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
