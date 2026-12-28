[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1265-dds-logical-io-trace-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '7b7cf8d1addd119b3bc2b59d344c4438db30b56a65bf22a63401e660976c7d94',
    [string] $ExpectedStageWorkPackage = 'WP-1265-DDS-LOGICAL-IO-TRACE',
    [string] $RunnerWorkPackage = 'WP-1265',
    [string] $OutputWorkPackage = 'WP-1265-DDS-LOGICAL-IO-TRACE-RPCS3',
    [ValidateRange(0, 256)] [int] $ComparisonStreamLimit = 0,
    [ValidateRange(0, 52428800)] [long] $ExpectedComparisonBytes = 0,
    [switch] $AllowSmallDds16K,
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-shared-bsa-read-phase-timing-rpcs3-wp1263.ps1'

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
            '-OutputWorkPackage', "${RunnerWorkPackage}-INHERITED-SHARED-BSA-READ-PHASE-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1265 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$streamPattern = 'OPENMW_PS3_WP1265_DDS_STREAM schema=1 stream=(?<stream>\d+) origin=(?<origin>\d+) ' +
    'length=(?<length>\d+) buffer_bytes=(?<buffer>\d+)'
$readPattern = 'OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1 sequence=(?<sequence>\d+) stream=(?<stream>\d+) ' +
    'operation=(?<operation>\d+) position=(?<position>\d+) requested=(?<requested>\d+) ' +
    'buffered=(?<buffered>\d+) returned=(?<returned>\d+)'
$seekPattern = 'OPENMW_PS3_WP1265_DDS_LOGICAL_SEEK schema=1 sequence=(?<sequence>\d+) stream=(?<stream>\d+) ' +
    'operation=(?<operation>\d+) kind=(?<kind>\d+) position=(?<position>\d+) buffered=(?<buffered>\d+) ' +
    'whence=(?<whence>\d+) offset=(?<offset>-?\d+) target=(?<target>\d+)'
$sharedPattern = 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1 sequence=(?<sequence>\d+) route=(?<route>\d+) ' +
    'kind=(?<kind>\d+) position=(?<position>\d+) requested=(?<requested>\d+) bytes=(?<bytes>\d+) ' +
    'repositioned=(?<repositioned>[01]).*?total_us=(?<total>\d+) stream=(?<stream>\d+)'
$streamMatches = [regex]::Matches($tty,$streamPattern)
$readMatches = [regex]::Matches($tty,$readPattern)
$seekMatches = [regex]::Matches($tty,$seekPattern)
$sharedMatches = [regex]::Matches($tty,$sharedPattern)

$streams = @{}
$coveragePassed = $true
$expectedStream = 0
$smallBufferStreams = 0
$defaultBufferStreams = 0
foreach ($match in $streamMatches) {
    $stream = [int]$match.Groups['stream'].Value
    $origin = [long]$match.Groups['origin'].Value
    $length = [long]$match.Groups['length'].Value
    $buffer = [int]$match.Groups['buffer'].Value
    $expectedBuffer = if ($AllowSmallDds16K -and $length -le 16384) { 16384 } else { 8192 }
    if ($streams.ContainsKey($stream) -or $stream -ne ++$expectedStream -or $length -le 0 -or $length -gt 524288 `
            -or $buffer -ne $expectedBuffer) {
        $coveragePassed = $false
        continue
    }
    if ($buffer -eq 16384) { ++$smallBufferStreams } else { ++$defaultBufferStreams }
    $streams[$stream] = [ordered]@{ origin=$origin; length=$length; calls=0; bytes=[long]0; intervals=@() }
}

$operations = [Collections.Generic.List[object]]::new()
$logicalRequested = [long]0
$logicalReturned = [long]0
$bufferedReadCalls = 0
foreach ($match in $readMatches) {
    $row = [pscustomobject]@{
        sequence = [int]$match.Groups['sequence'].Value
        stream = [int]$match.Groups['stream'].Value
        operation = [int]$match.Groups['operation'].Value
        kind = 'read'
        position = [long]$match.Groups['position'].Value
        buffered = [long]$match.Groups['buffered'].Value
        target = [long]-1
    }
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    if (($row.stream -le 256 -and -not $streams.ContainsKey($row.stream)) `
            -or $returned -lt 0 -or $returned -gt $requested) {
        $coveragePassed = $false
    }
    if ($streams.ContainsKey($row.stream) `
            -and $row.position + $returned -gt [long]$streams[$row.stream].length) {
        $coveragePassed = $false
    }
    if ($row.buffered -gt 0) { ++$bufferedReadCalls }
    $logicalRequested += $requested
    $logicalReturned += $returned
    $operations.Add($row)
}
$seeksWithinBufferedWindow = 0
$seeksToCurrentPosition = 0
foreach ($match in $seekMatches) {
    $row = [pscustomobject]@{
        sequence = [int]$match.Groups['sequence'].Value
        stream = [int]$match.Groups['stream'].Value
        operation = [int]$match.Groups['operation'].Value
        kind = 'seek'
        position = [long]$match.Groups['position'].Value
        buffered = [long]$match.Groups['buffered'].Value
        target = [long]$match.Groups['target'].Value
    }
    if (($row.stream -le 256 -and -not $streams.ContainsKey($row.stream)) `
            -or ($streams.ContainsKey($row.stream) -and $row.target -gt [long]$streams[$row.stream].length)) {
        $coveragePassed = $false
    }
    if ($row.target -eq $row.position) { ++$seeksToCurrentPosition }
    if ($row.buffered -gt 0 -and $row.target -ge $row.position `
            -and $row.target -lt $row.position + $row.buffered) {
        ++$seeksWithinBufferedWindow
    }
    $operations.Add($row)
}
$sortedOperations = @($operations | Sort-Object sequence)
$logicalStreamIds = @($sortedOperations | Select-Object -ExpandProperty stream -Unique)
$logicalMaxStream = [int](($logicalStreamIds | Measure-Object -Maximum).Maximum)
$perStreamOperation = @{}
for ($index = 0; $index -lt $sortedOperations.Count; ++$index) {
    $operation = $sortedOperations[$index]
    if ($operation.sequence -ne $index + 1) { $coveragePassed = $false }
    $previous = if ($perStreamOperation.ContainsKey($operation.stream)) { [int]$perStreamOperation[$operation.stream] } else { 0 }
    if ($operation.operation -ne $previous + 1) { $coveragePassed = $false }
    $perStreamOperation[$operation.stream] = $operation.operation
}

$ddsSharedCalls = 0
$ddsSharedBytes = [long]0
$comparisonCalls = 0
$comparisonBytes = [long]0
$nifSharedCalls = 0
foreach ($match in $sharedMatches) {
    $route = [int]$match.Groups['route'].Value
    $stream = [int]$match.Groups['stream'].Value
    $position = [long]$match.Groups['position'].Value
    $bytes = [long]$match.Groups['bytes'].Value
    if ($route -eq 1) {
        ++$ddsSharedCalls
        $ddsSharedBytes += $bytes
        if ($ComparisonStreamLimit -eq 0 -or $stream -le $ComparisonStreamLimit) {
            ++$comparisonCalls
            $comparisonBytes += $bytes
        }
        if (-not $streams.ContainsKey($stream)) {
            $coveragePassed = $false
            continue
        }
        $entry = $streams[$stream]
        if ($position -lt [long]$entry.origin -or $position + $bytes -gt [long]$entry.origin + [long]$entry.length) {
            $coveragePassed = $false
        }
        ++$entry.calls
        $entry.bytes += $bytes
        $intervalStart = $position - [long]$entry.origin
        $entry.intervals += ,([pscustomobject]@{ start=$intervalStart; end=$intervalStart + $bytes })
    } else {
        ++$nifSharedCalls
        if ($stream -ne 0) { $coveragePassed = $false }
    }
}

$singleCallStreams = 0
$multiCallStreams = 0
$fullCoverageStreams = 0
$repeatedArchiveBytes = [long]0
$uniqueArchiveBytes = [long]0
foreach ($entry in $streams.Values) {
    if ($entry.calls -eq 1) { ++$singleCallStreams }
    if ($entry.calls -gt 1) { ++$multiCallStreams }
    $intervals = @($entry.intervals | Sort-Object start,end)
    $entryUnion = [long]0
    $currentStart = [long]-1
    $currentEnd = [long]-1
    foreach ($interval in $intervals) {
        if ($currentStart -lt 0) {
            $currentStart = $interval.start
            $currentEnd = $interval.end
        } elseif ($interval.start -gt $currentEnd) {
            $entryUnion += $currentEnd - $currentStart
            $currentStart = $interval.start
            $currentEnd = $interval.end
        } elseif ($interval.end -gt $currentEnd) {
            $currentEnd = $interval.end
        }
    }
    if ($currentStart -ge 0) { $entryUnion += $currentEnd - $currentStart }
    $uniqueArchiveBytes += $entryUnion
    $repeatedArchiveBytes += [long]$entry.bytes - $entryUnion
    if ($entryUnion -eq [long]$entry.length) { ++$fullCoverageStreams }
}

$archiveBehaviorPassed = if ($AllowSmallDds16K) {
    $ComparisonStreamLimit -gt 0 -and $ExpectedComparisonBytes -gt 0 -and $comparisonCalls -gt 0 `
        -and $comparisonBytes -eq $ExpectedComparisonBytes `
        -and $smallBufferStreams -gt 0 -and $defaultBufferStreams -gt 0
} else {
    $ddsSharedCalls -eq 229 -and $ddsSharedBytes -eq 1240544 -and $smallBufferStreams -eq 0
}
$coveragePassed = $coveragePassed -and $streamMatches.Count -gt 0 -and $streamMatches.Count -le 256 `
    -and $readMatches.Count -gt 0 -and $sortedOperations.Count -gt 0 -and $sortedOperations.Count -le 1024 `
    -and $sharedMatches.Count -eq 256 -and $archiveBehaviorPassed `
    -and $nifSharedCalls -gt 0 -and $streams.Count -ge 42
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.runtime_boundary_passed -and [bool]$result.dds_read_coverage_passed `
        -and [bool]$result.shared_read_coverage_passed -and [bool]$result.shared_read_accounting_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $coveragePassed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    dds_stream_markers = $streamMatches.Count
    dds_logical_read_markers = $readMatches.Count
    dds_logical_seek_markers = $seekMatches.Count
    dds_logical_operation_markers = $sortedOperations.Count
    dds_logical_distinct_streams = $logicalStreamIds.Count
    dds_logical_max_stream = $logicalMaxStream
    dds_stream_trace_capped = $streamMatches.Count -eq 256
    dds_logical_trace_capped = $sortedOperations.Count -eq 1024
    dds_small_16k_buffer_streams = $smallBufferStreams
    dds_default_8k_buffer_streams = $defaultBufferStreams
    dds_logical_requested_bytes = $logicalRequested
    dds_logical_returned_bytes = $logicalReturned
    dds_logical_reads_starting_buffered = $bufferedReadCalls
    dds_seeks_within_buffered_window = $seeksWithinBufferedWindow
    dds_seeks_to_current_position = $seeksToCurrentPosition
    dds_shared_read_calls = $ddsSharedCalls
    dds_shared_read_bytes = $ddsSharedBytes
    dds_comparison_stream_limit = $ComparisonStreamLimit
    dds_comparison_shared_read_calls = $comparisonCalls
    dds_comparison_shared_read_bytes = $comparisonBytes
    dds_archive_behavior_passed = $archiveBehaviorPassed
    dds_single_archive_call_streams = $singleCallStreams
    dds_multiple_archive_call_streams = $multiCallStreams
    dds_full_archive_coverage_streams = $fullCoverageStreams
    dds_unique_archive_bytes = $uniqueArchiveBytes
    dds_repeated_archive_bytes = $repeatedArchiveBytes
    dds_logical_io_coverage_passed = $coveragePassed
    archive_reader_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_shared_phase_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1265_DDS_LOGICAL streams={0} reads={1} seeks={2} calls={3} bytes={4} unique={5} ' +
    'repeated={6} single={7} multi={8} in_buffer_seeks={9} correctness={10} passed={11}') -f
    $streamMatches.Count,$readMatches.Count,$seekMatches.Count,$ddsSharedCalls,$ddsSharedBytes,
    $uniqueArchiveBytes,$repeatedArchiveBytes,$singleCallStreams,$multiCallStreams,
    $seeksWithinBufferedWindow,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
