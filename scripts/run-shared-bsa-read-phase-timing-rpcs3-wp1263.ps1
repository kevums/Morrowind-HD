[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1263-shared-bsa-read-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '6c6a5533e5d3ddaa3d6e057d780b2f6ef8316cf9ca8f3953a118bb6eb753c9ae',
    [string] $ExpectedStageWorkPackage = 'WP-1263-SHARED-BSA-READ-PHASE-TIMING',
    [string] $RunnerWorkPackage = 'WP-1263',
    [string] $OutputWorkPackage = 'WP-1263-SHARED-BSA-READ-PHASE-TIMING-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-read-phase-timing-rpcs3-wp1262.ps1'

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
            '-ExpectedEbootSha256', $ExpectedEbootSha256,
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-ResultWorkPackagePrefix', $RunnerWorkPackage,
            '-InheritedSharedOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-SHARED-NIF-RPCS3",
            '-InheritedPhaseOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-NIF-PARSE-PHASE-RPCS3",
            '-InheritedRecordClassOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-NIF-RECORD-CLASS-RPCS3",
            '-InheritedNiTriShapeOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-NITRISHAPEDATA-PHASE-RPCS3",
            '-InheritedBufferOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-NIF-BUFFER-PHASE-RPCS3",
            '-InheritedFusedOutputWorkPackage', "${RunnerWorkPackage}-INHERITED-FUSED-NIF-LITTLE-ENDIAN-READ-RPCS3",
            '-OutputWorkPackage', "${RunnerWorkPackage}-INHERITED-DDS-READ-PHASE-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1263 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1 sequence=(?<sequence>\d+) ' +
    'route=(?<route>\d+) kind=(?<kind>\d+) position=(?<position>\d+) requested=(?<requested>\d+) ' +
    'bytes=(?<bytes>\d+) repositioned=(?<repositioned>[01]) lock_us=(?<lock>\d+) ' +
    'open_us=(?<open>\d+) seek_us=(?<seek>\d+) read_us=(?<read>\d+) ' +
    'residual_us=(?<residual>\d+) total_us=(?<total>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$phaseNames = @('lock','open','seek','read','residual')
$groups = @{}
$seen = @{}
$accountingPassed = $true
$previousSequence = 0
$repositionedCalls = 0
$sequentialCalls = 0
foreach ($match in $matches) {
    $sequence = [int]$match.Groups['sequence'].Value
    $route = [int]$match.Groups['route'].Value
    $kind = [int]$match.Groups['kind'].Value
    $requested = [long]$match.Groups['requested'].Value
    $bytes = [long]$match.Groups['bytes'].Value
    $repositioned = [int]$match.Groups['repositioned'].Value
    $total = [long]$match.Groups['total'].Value
    if ($seen.ContainsKey($sequence) -or $sequence -ne $previousSequence + 1 `
            -or $route -notin @(1,2) -or $kind -notin @(1,2) `
            -or $bytes -le 0 -or $bytes -gt $requested) {
        $accountingPassed = $false
        continue
    }
    $seen[$sequence] = $true
    $previousSequence = $sequence
    if ($repositioned) { ++$repositionedCalls } else { ++$sequentialCalls }
    $key = "$route|$kind|$repositioned"
    if (-not $groups.ContainsKey($key)) {
        $groups[$key] = [ordered]@{
            route = $route
            kind = $kind
            repositioned = [bool]$repositioned
            calls = 0
            requested_bytes = [long]0
            bytes = [long]0
            lock_us = [long]0
            open_us = [long]0
            seek_us = [long]0
            read_us = [long]0
            residual_us = [long]0
            total_us = [long]0
        }
    }
    $group = $groups[$key]
    ++$group.calls
    $group.requested_bytes += $requested
    $group.bytes += $bytes
    $entryAccounted = [long]0
    foreach ($phase in $phaseNames) {
        $value = [long]$match.Groups[$phase].Value
        $group["${phase}_us"] += $value
        $entryAccounted += $value
    }
    $group.total_us += $total
    if ($entryAccounted -ne $total) { $accountingPassed = $false }
}
$groupRows = @($groups.Values | ForEach-Object { [pscustomobject]$_ } |
    Sort-Object route,kind,repositioned)
$ddsRows = @($groupRows | Where-Object route -eq 1)
$nifRows = @($groupRows | Where-Object route -eq 2)
$ddsRefillCalls = [int](($ddsRows | Where-Object kind -eq 1 | Measure-Object calls -Sum).Sum)
$nifRefillCalls = [int](($nifRows | Where-Object kind -eq 1 | Measure-Object calls -Sum).Sum)
$ddsCalls = [int](($ddsRows | Measure-Object calls -Sum).Sum)
$nifCalls = [int](($nifRows | Measure-Object calls -Sum).Sum)
$totalUs = [long](($groupRows | Measure-Object total_us -Sum).Sum)
$lockUs = [long](($groupRows | Measure-Object lock_us -Sum).Sum)
$openUs = [long](($groupRows | Measure-Object open_us -Sum).Sum)
$seekUs = [long](($groupRows | Measure-Object seek_us -Sum).Sum)
$readUs = [long](($groupRows | Measure-Object read_us -Sum).Sum)
$residualUs = [long](($groupRows | Measure-Object residual_us -Sum).Sum)
$bytesTotal = [long](($groupRows | Measure-Object bytes -Sum).Sum)
$coveragePassed = $matches.Count -ge 84 -and $matches.Count -le 256 -and $seen.Count -eq $matches.Count `
    -and $ddsRefillCalls -ge 42 -and $nifRefillCalls -gt 0 -and $ddsCalls -gt 42 -and $nifCalls -gt 0 `
    -and $repositionedCalls -gt 0 -and $sequentialCalls -gt 0 -and $bytesTotal -gt 928800
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.dds_read_coverage_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed `
    -and [bool]$result.dds_read_coverage_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $coveragePassed -and $accountingPassed `
    -and $lockUs + $openUs + $seekUs + $readUs + $residualUs -eq $totalUs
$phaseRows = @(
    [pscustomobject][ordered]@{ phase='lock'; us=$lockUs },
    [pscustomobject][ordered]@{ phase='open'; us=$openUs },
    [pscustomobject][ordered]@{ phase='seek'; us=$seekUs },
    [pscustomobject][ordered]@{ phase='read'; us=$readUs },
    [pscustomobject][ordered]@{ phase='residual'; us=$residualUs }
)
$dominant = @($phaseRows | Sort-Object -Property @{Expression='us';Descending=$true})[0]
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    shared_read_phase_markers = $matches.Count
    shared_read_phase_trace_capped = $matches.Count -eq 256
    shared_read_distinct_sequences = $seen.Count
    shared_read_dds_calls = $ddsCalls
    shared_read_nif_calls = $nifCalls
    shared_read_dds_refill_calls = $ddsRefillCalls
    shared_read_nif_refill_calls = $nifRefillCalls
    shared_read_repositioned_calls = $repositionedCalls
    shared_read_sequential_calls = $sequentialCalls
    shared_read_bytes = $bytesTotal
    shared_read_groups = $groupRows
    shared_read_phase_totals = $phaseRows
    shared_read_total_us = $totalUs
    shared_read_dominant_phase = [string]$dominant.phase
    shared_read_dominant_phase_us = [long]$dominant.us
    shared_read_accounting_passed = $accountingPassed
    shared_read_coverage_passed = $coveragePassed
    performance_candidate_pending = $true
    archive_reader_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_dds_phase_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1263_SHARED_READ markers={0} dds={1} nif={2} refills={3}/{4} repositioned={5} ' +
    'bytes={6} total_us={7} dominant={8}:{9} accounting={10} correctness={11} passed={12}') -f
    $matches.Count,$ddsCalls,$nifCalls,$ddsRefillCalls,$nifRefillCalls,$repositionedCalls,
    $bytesTotal,$totalUs,$dominant.phase,$dominant.us,$accountingPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
