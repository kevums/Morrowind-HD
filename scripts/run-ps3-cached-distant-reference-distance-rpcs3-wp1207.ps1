[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1207-cached-distant-reference-distance-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        '3ba51f9f99f668dd0d93b3865d34c67adc649ba445c3fc4bbe22ccfe345f8814',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1207-CACHED-DISTANT-REFERENCE-DISTANCE-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1207',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1207',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-stereo-fixed-ui-rpcs3-wp1206.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
foreach ($required in @($Rpcs3Exe, $baseRunner)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1207 input is missing: $required"
    }
}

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
        '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix)) {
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1207 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$initObserved = $tty -match (
    'OPENMW_PS3_WP1207_CACHED_DISTANT_REFERENCE_DISTANCE schema=1 ' +
    'scope=distant_chunks evaluations=one_per_collected_ref ' +
    'reuse=heap_sort_filters_merge candidate_set=unchanged active_grid_unchanged=1')
$cachePattern = (
    'OPENMW_PS3_WP1207_DISTANCE_CACHE_CHUNK schema=1 sample=[0-9]+ ' +
    'refs_collected=(?<collected>[0-9]+) ' +
    'distance_evaluations=(?<evaluations>[0-9]+) ' +
    'refs_selected=(?<selected>[0-9]+) ' +
    'refs_examined=(?<examined>[0-9]+) ' +
    'accepted_instances=(?<accepted>[0-9]+) ' +
    'one_per_collected=(?<onePerCollected>[01]) candidate_set=unchanged')
$cacheMatches = [regex]::Matches($tty, $cachePattern)
$totalCollected = 0L
$totalEvaluations = 0L
$totalSelected = 0L
$totalExamined = 0L
$totalAccepted = 0L
$maximumCollected = 0L
$onePerCollected = $cacheMatches.Count -gt 0
foreach ($match in $cacheMatches) {
    $collected = [int64]$match.Groups['collected'].Value
    $evaluations = [int64]$match.Groups['evaluations'].Value
    $totalCollected += $collected
    $totalEvaluations += $evaluations
    $totalSelected += [int64]$match.Groups['selected'].Value
    $totalExamined += [int64]$match.Groups['examined'].Value
    $totalAccepted += [int64]$match.Groups['accepted'].Value
    $maximumCollected = [Math]::Max($maximumCollected, $collected)
    $onePerCollected = $onePerCollected `
        -and $match.Groups['onePerCollected'].Value -eq '1' `
        -and $evaluations -eq $collected
}
$coverageUnchanged = $cacheMatches.Count -eq `
        [int]$result.nearest_first_runtime_markers `
    -and $totalSelected -eq [int64]$result.nearest_first_total_refs_selected `
    -and $totalExamined -eq [int64]$result.nearest_first_total_refs_examined `
    -and $totalAccepted -eq [int64]$result.total_object_instances_accepted `
    -and $maximumCollected -eq `
        [int64]$result.reference_collection_maximum_collected_refs
$gatePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $initObserved -and $onePerCollected -and $coverageUnchanged
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-CACHED-DISTANT-REFERENCE-DISTANCE-RPCS3"
    cached_distance_init_observed = $initObserved
    cached_distance_runtime_markers = $cacheMatches.Count
    cached_distance_total_refs_collected = $totalCollected
    cached_distance_total_evaluations = $totalEvaluations
    cached_distance_maximum_refs_collected = $maximumCollected
    cached_distance_total_refs_selected = $totalSelected
    cached_distance_total_refs_examined = $totalExamined
    cached_distance_total_instances_accepted = $totalAccepted
    cached_distance_one_evaluation_per_collected_ref = $onePerCollected
    cached_distance_candidate_coverage_unchanged = $coverageUnchanged
    wp1206_stereo_fixed_ui_runner_exit_code = $baseExitCode
    cached_distance_gate_passed = $gatePassed
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$fields.GetEnumerator() | ForEach-Object {
    '{0}={1}' -f $_.Key, $_.Value
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'cached-distance-result.txt') -Encoding utf8
Write-Output (('WP1207_CACHED_DISTANCE markers={0} collected={1} ' +
    'evaluations={2} selected={3} examined={4} accepted={5} ' +
    'one_per_collected={6} coverage_unchanged={7} passed={8}') -f
    $cacheMatches.Count, $totalCollected, $totalEvaluations, $totalSelected,
    $totalExamined, $totalAccepted, $onePerCollected, $coverageUnchanged,
    $gatePassed)
if (-not $gatePassed) { exit 1 }
