[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1208-resolved-distant-model-cache-rpcs3-v1'),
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
        '7f0f1469ee2f436c29da473d4cfd39f7f8cb68b6228f485f8186ac80122f37fb',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1208-RESOLVED-DISTANT-MODEL-CACHE-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1208',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1208',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-cached-distant-reference-distance-rpcs3-wp1207.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
foreach ($required in @($Rpcs3Exe, $baseRunner)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1208 input is missing: $required"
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
        throw "WP1208 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$initObserved = $tty -match (
    'OPENMW_PS3_WP1208_RESOLVED_DISTANT_MODEL_CACHE schema=1 ' +
    'key=worldspace_refid_content_file_lod negative_entries=1 ' +
    'candidate_set=unchanged active_grid_unchanged=1')
$cachePattern = (
    'OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK schema=1 sample=[0-9]+ ' +
    'requests=(?<requests>[0-9]+) hits=(?<hits>[0-9]+) ' +
    'misses=(?<misses>[0-9]+) entries=(?<entries>[0-9]+) ' +
    'request_accounting=(?<accounting>[01]) refs_examined=(?<examined>[0-9]+) ' +
    'accepted_instances=(?<accepted>[0-9]+) candidate_set=unchanged')
$cacheMatches = [regex]::Matches($tty, $cachePattern)
$totalRequests = 0L
$totalHits = 0L
$totalMisses = 0L
$totalAccepted = 0L
$maximumEntries = 0L
$accountingPassed = $cacheMatches.Count -gt 0
foreach ($match in $cacheMatches) {
    $requests = [int64]$match.Groups['requests'].Value
    $hits = [int64]$match.Groups['hits'].Value
    $misses = [int64]$match.Groups['misses'].Value
    $totalRequests += $requests
    $totalHits += $hits
    $totalMisses += $misses
    $totalAccepted += [int64]$match.Groups['accepted'].Value
    $maximumEntries = [Math]::Max(
        $maximumEntries, [int64]$match.Groups['entries'].Value)
    $accountingPassed = $accountingPassed `
        -and $match.Groups['accounting'].Value -eq '1' `
        -and $requests -eq $hits + $misses
}
$hitRate = if ($totalRequests -gt 0) {
    [double]$totalHits / [double]$totalRequests
} else { 0.0 }
$coverageUnchanged = $cacheMatches.Count -eq `
        [int]$result.cached_distance_runtime_markers `
    -and $totalAccepted -eq [int64]$result.total_object_instances_accepted
$gatePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $initObserved -and $accountingPassed -and $totalHits -gt 0 `
    -and $coverageUnchanged
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-RESOLVED-DISTANT-MODEL-CACHE-RPCS3"
    resolved_model_cache_init_observed = $initObserved
    resolved_model_cache_runtime_markers = $cacheMatches.Count
    resolved_model_cache_total_requests = $totalRequests
    resolved_model_cache_total_hits = $totalHits
    resolved_model_cache_total_misses = $totalMisses
    resolved_model_cache_hit_rate = $hitRate
    resolved_model_cache_maximum_entries = $maximumEntries
    resolved_model_cache_request_accounting_passed = $accountingPassed
    resolved_model_cache_candidate_coverage_unchanged = $coverageUnchanged
    wp1207_cached_distance_runner_exit_code = $baseExitCode
    resolved_model_cache_gate_passed = $gatePassed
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
    'resolved-model-cache-result.txt') -Encoding utf8
Write-Output (('WP1208_RESOLVED_MODEL_CACHE markers={0} requests={1} ' +
    'hits={2} misses={3} hit_rate={4:F6} entries={5} ' +
    'accounting={6} coverage_unchanged={7} passed={8}') -f
    $cacheMatches.Count, $totalRequests, $totalHits, $totalMisses,
    $hitRate, $maximumEntries, $accountingPassed, $coverageUnchanged,
    $gatePassed)
if (-not $gatePassed) { exit 1 }
