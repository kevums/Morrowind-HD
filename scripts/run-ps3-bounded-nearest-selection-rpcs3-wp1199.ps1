[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1199-bounded-nearest-selection-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateSet('Performance', 'Balanced', 'Quality')]
    [string] $Preset,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        '8e14ce5179e638bf0d2b54e4cb01e4d229e0248a10d81ef9f43f6f22f3f44357',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1199-BOUNDED-NEAREST-SELECTION-CANDIDATE',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1199',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1199',
    [ValidateRange(1, 128)]
    [int] $ExpectedCoarseCandidates = 8,
    [ValidateRange(-1, 10000)]
    [int] $ExpectedPagedObjectInstances = -1,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-visible-water-cadence-rpcs3-wp1198.ps1'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1199 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedStageWorkPackage `
        -or $identity.nearest_selection_method -ne 'bounded_max_heap' `
        -or [bool]$identity.nearest_selection_coverage_reduced `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedEbootSha256) {
    throw "$RunnerWorkPackage stage identity drifted"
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
        '-Preset', $Preset,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ExpectedEbootSha256', $ExpectedEbootSha256,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-ExpectedCoarseCandidates', [string]$ExpectedCoarseCandidates)) {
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
        throw "WP1199 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$globalPolicyObserved = $tty -match (
    'OPENMW_PS3_WP1199_BOUNDED_NEAREST_SELECTION schema=1 ' +
    'method=max_heap workspace=candidate_budget nearest_set=exact ' +
    'coverage_reduced=0 complexity=n_log_k')
$selectionPattern = (
    '(?m)^OPENMW_PS3_WP1199_NEAREST_SELECTION schema=1 sample=[0-9]+ ' +
    'refs_collected=(?<collected>[0-9]+) refs_kept=(?<kept>[0-9]+) ' +
    'candidate_budget=(?<budget>[0-9]+) ' +
    'workspace_capacity=(?<capacity>[0-9]+) workspace_bytes=(?<bytes>[0-9]+) ' +
    'full_sort_workspace_bytes_avoided=(?<avoided>[0-9]+) nearest_set=exact')
$selectionMatches = [regex]::Matches($tty, $selectionPattern)
$totalWorkspaceBytesAvoided = 0L
$maximumWorkspaceBytesAvoided = 0L
$maximumCollectedRefs = 0
$maximumWorkspaceCapacity = 0
$boundedWorkspaceObserved = $selectionMatches.Count -gt 0
foreach ($match in $selectionMatches) {
    $collected = [int]$match.Groups['collected'].Value
    $kept = [int]$match.Groups['kept'].Value
    $budget = [int]$match.Groups['budget'].Value
    $capacity = [int]$match.Groups['capacity'].Value
    $avoided = [long]$match.Groups['avoided'].Value
    $boundedWorkspaceObserved = $boundedWorkspaceObserved `
        -and $kept -eq $budget -and $capacity -le $budget -and $avoided -gt 0
    $totalWorkspaceBytesAvoided += $avoided
    $maximumWorkspaceBytesAvoided = [Math]::Max($maximumWorkspaceBytesAvoided, $avoided)
    $maximumCollectedRefs = [Math]::Max($maximumCollectedRefs, $collected)
    $maximumWorkspaceCapacity = [Math]::Max($maximumWorkspaceCapacity, $capacity)
}
$selectionRequired = $Preset -ne 'Performance'
$selectionExpectationMet = if ($selectionRequired) {
    $boundedWorkspaceObserved
} else {
    $selectionMatches.Count -eq 0
}
$expectedInstances = if ($ExpectedPagedObjectInstances -ge 0) {
    $ExpectedPagedObjectInstances
} else {
    @{ Performance = 0; Balanced = 108; Quality = 140 }[$Preset]
}
$coveragePreserved = [int]$result.total_object_instances_accepted -eq $expectedInstances
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.visible_water_gate_passed `
    -and $globalPolicyObserved -and $selectionExpectationMet `
    -and $coveragePreserved -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-BOUNDED-NEAREST-SELECTION"
    nearest_selection_preset = $Preset
    nearest_selection_policy_observed = $globalPolicyObserved
    nearest_selection_runtime_markers = $selectionMatches.Count
    nearest_selection_runtime_required = $selectionRequired
    nearest_selection_expectation_met = $selectionExpectationMet
    nearest_selection_workspace_bounded = if ($selectionRequired) { $boundedWorkspaceObserved } else { $true }
    nearest_selection_total_workspace_bytes_avoided = $totalWorkspaceBytesAvoided
    nearest_selection_maximum_workspace_bytes_avoided = $maximumWorkspaceBytesAvoided
    nearest_selection_maximum_collected_refs = $maximumCollectedRefs
    nearest_selection_maximum_workspace_capacity = $maximumWorkspaceCapacity
    expected_paged_object_instances = $expectedInstances
    paged_object_coverage_preserved = $coveragePreserved
    wp1198_water_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    bounded_nearest_selection_gate_passed = $gatePassed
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
    'bounded-nearest-selection-result.txt') -Encoding utf8
Write-Output (("${RunnerWorkPackage}_NEAREST preset={0} markers={1} max_refs={2} " +
    'max_capacity={3} avoided={4} instances={5} minimum_available={6} passed={7}') -f
    $Preset, $selectionMatches.Count, $maximumCollectedRefs,
    $maximumWorkspaceCapacity, $totalWorkspaceBytesAvoided,
    $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
