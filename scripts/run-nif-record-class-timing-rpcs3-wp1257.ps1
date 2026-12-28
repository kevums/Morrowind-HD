[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1257-nif-record-class-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = 'f5e068a24ceaa5244f2d4c8a1875443999b31479da413f7c581857863fa96f5a',
    [string] $ExpectedStageWorkPackage = 'WP-1257-NIF-RECORD-CLASS-TIMING',
    [string] $RunnerWorkPackage = 'WP-1257',
    [string] $ResultWorkPackagePrefix = 'WP-1257',
    [string] $InheritedSharedOutputWorkPackage = 'WP-1257-INHERITED-SHARED-NIF-RPCS3',
    [string] $InheritedPhaseOutputWorkPackage = 'WP-1257-INHERITED-NIF-PARSE-PHASE-RPCS3',
    [string] $OutputWorkPackage = 'WP-1257-NIF-RECORD-CLASS-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-nif-parse-phase-timing-rpcs3-wp1256.ps1'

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
        '-InheritedOutputWorkPackage', $InheritedSharedOutputWorkPackage,
        '-OutputWorkPackage', $InheritedPhaseOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "$RunnerWorkPackage evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$classPattern = 'OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1 sample=(?<sample>\d+) ' +
    'type=(?<type>\d+) count=(?<count>\d+) read_us=(?<read>\d+)'
$phasePattern = 'OPENMW_PS3_WP1256_NIF_PARSE_PHASE schema=1 sample=(?<sample>\d+) records=(?<records>\d+) ' +
    '[^\r\n]* read_us=(?<read>\d+) '
$classMatches = [regex]::Matches($tty,$classPattern)
$phaseMatches = [regex]::Matches($tty,$phasePattern)
$sampleCounts = @{}
$sampleRead = @{}
$typeCounts = @{}
$typeRead = @{}
[long]$totalCount = 0
[long]$totalRead = 0
$typeRangePassed = $true
foreach ($match in $classMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $type = [int]$match.Groups['type'].Value
    $count = [long]$match.Groups['count'].Value
    $read = [long]$match.Groups['read'].Value
    if ($type -le 0 -or $type -gt 512) { $typeRangePassed = $false }
    if (-not $sampleCounts.ContainsKey($sample)) { $sampleCounts[$sample] = [long]0; $sampleRead[$sample] = [long]0 }
    if (-not $typeCounts.ContainsKey($type)) { $typeCounts[$type] = [long]0; $typeRead[$type] = [long]0 }
    $sampleCounts[$sample] += $count
    $sampleRead[$sample] += $read
    $typeCounts[$type] += $count
    $typeRead[$type] += $read
    $totalCount += $count
    $totalRead += $read
}
$perSampleAccounting = $phaseMatches.Count -eq 42 -and $sampleCounts.Count -eq 42
foreach ($match in $phaseMatches) {
    $sample = [int]$match.Groups['sample'].Value
    if (-not $sampleCounts.ContainsKey($sample) `
            -or $sampleCounts[$sample] -ne [long]$match.Groups['records'].Value `
            -or $sampleRead[$sample] -ne [long]$match.Groups['read'].Value) {
        $perSampleAccounting = $false
    }
}
$typeTotals = @(
    foreach ($type in $typeCounts.Keys) {
        [pscustomobject][ordered]@{
            record_type = [int]$type
            records = [long]$typeCounts[$type]
            read_us = [long]$typeRead[$type]
        }
    }
)
$typeTotals = @($typeTotals | Sort-Object -Property @{ Expression = 'read_us'; Descending = $true },record_type)
$classGate = $classMatches.Count -gt 42 -and $totalCount -eq 980 `
    -and $totalRead -eq [long]$result.nif_parse_read_sum_us `
    -and $perSampleAccounting -and $typeRangePassed
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.correctness_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $classGate
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    nif_record_class_markers = $classMatches.Count
    nif_record_class_distinct_types = $typeTotals.Count
    nif_record_class_records = $totalCount
    nif_record_class_read_sum_us = $totalRead
    nif_record_class_totals = $typeTotals
    nif_record_class_per_sample_accounting_passed = $perSampleAccounting
    nif_record_class_type_range_passed = $typeRangePassed
    nif_record_class_gate_passed = $classGate
    nif_parser_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_nif_parse_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
$dominant = if ($typeTotals.Count -gt 0) { $typeTotals[0] } else { $null }
Write-Output (('WP1257_RECORD_CLASS markers={0} types={1} records={2}/980 read_us={3} ' +
    'dominant={4}/{5}/{6} accounting={7} correctness={8} passed={9}') -f
    $classMatches.Count,$typeTotals.Count,$totalCount,$totalRead,
    $(if ($null -ne $dominant) { $dominant.record_type } else { 0 }),
    $(if ($null -ne $dominant) { $dominant.records } else { 0 }),
    $(if ($null -ne $dominant) { $dominant.read_us } else { 0 }),
    $perSampleAccounting,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
