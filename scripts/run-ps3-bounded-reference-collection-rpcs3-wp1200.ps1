[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1200-bounded-reference-collection-rpcs3-v1'),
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
        'b2c5a5e4beffdad64e53a2fc8572ace445d1bf60c42fa7e0f84c03993b7568ec',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1200-BOUNDED-REFERENCE-COLLECTION-CANDIDATE',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1200',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1200',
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
    'run-ps3-bounded-nearest-selection-rpcs3-wp1199.ps1'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1200 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedStageWorkPackage `
        -or $identity.reference_collection_method -ne 'per_cell_bounded_max_heap' `
        -or [bool]$identity.reference_collection_coverage_reduced `
        -or [bool]$identity.reference_collection_global_map_materialized `
        -or -not [bool]$identity.active_grid_collection_unchanged `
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
        '-ExpectedCoarseCandidates', [string]$ExpectedCoarseCandidates,
        '-ExpectedPagedObjectInstances', [string]$ExpectedPagedObjectInstances)) {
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
        throw "WP1200 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$globalPolicyObserved = $tty -match (
    'OPENMW_PS3_WP1200_BOUNDED_REFERENCE_COLLECTION schema=1 ' +
    'scope=distant_chunks resolve=per_cell global_map=elided ' +
    'collector=max_heap coverage_reduced=0 active_grid_unchanged=1')
$collectionPattern = (
    '(?m)^OPENMW_PS3_WP1200_REFERENCE_COLLECTION schema=1 sample=[0-9]+ ' +
    'refs_collected=(?<collected>[0-9]+) refs_kept=(?<kept>[0-9]+) ' +
    'peak_cell_entries=(?<peakcell>[0-9]+) ' +
    'collector_capacity=(?<capacity>[0-9]+) ' +
    'peak_resident_entries=(?<resident>[0-9]+) ' +
    'full_map_entries_avoided=(?<avoided>[0-9]+) ' +
    'global_map_materialized=(?<globalmap>[01])')
$collectionMatches = [regex]::Matches($tty, $collectionPattern)
$totalEntriesAvoided = 0L
$maximumEntriesAvoided = 0L
$maximumCollectedRefs = 0
$maximumPeakCellEntries = 0
$maximumCollectorCapacity = 0
$maximumResidentEntries = 0
$boundedCollectionObserved = $collectionMatches.Count -gt 0
foreach ($match in $collectionMatches) {
    $collected = [int]$match.Groups['collected'].Value
    $kept = [int]$match.Groups['kept'].Value
    $peakCell = [int]$match.Groups['peakcell'].Value
    $capacity = [int]$match.Groups['capacity'].Value
    $resident = [int]$match.Groups['resident'].Value
    $avoided = [long]$match.Groups['avoided'].Value
    $globalMap = [int]$match.Groups['globalmap'].Value
    $boundedCollectionObserved = $boundedCollectionObserved `
        -and $collected -gt $kept -and $kept -gt 0 `
        -and $capacity -eq $kept -and $capacity -le 48 `
        -and $peakCell -gt 0 -and $resident -ge $capacity `
        -and $globalMap -eq 0
    $totalEntriesAvoided += $avoided
    $maximumEntriesAvoided = [Math]::Max($maximumEntriesAvoided, $avoided)
    $maximumCollectedRefs = [Math]::Max($maximumCollectedRefs, $collected)
    $maximumPeakCellEntries = [Math]::Max($maximumPeakCellEntries, $peakCell)
    $maximumCollectorCapacity = [Math]::Max($maximumCollectorCapacity, $capacity)
    $maximumResidentEntries = [Math]::Max($maximumResidentEntries, $resident)
}
$collectionRequired = $Preset -ne 'Performance'
$collectionExpectationMet = if ($collectionRequired) {
    $boundedCollectionObserved -and $totalEntriesAvoided -gt 0
} else {
    $collectionMatches.Count -eq 0
}
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.bounded_nearest_selection_gate_passed `
    -and $globalPolicyObserved -and $collectionExpectationMet `
    -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-BOUNDED-REFERENCE-COLLECTION"
    reference_collection_preset = $Preset
    reference_collection_policy_observed = $globalPolicyObserved
    reference_collection_runtime_markers = $collectionMatches.Count
    reference_collection_runtime_required = $collectionRequired
    reference_collection_expectation_met = $collectionExpectationMet
    reference_collection_globally_bounded = if ($collectionRequired) { $boundedCollectionObserved } else { $true }
    reference_collection_total_full_map_entries_avoided = $totalEntriesAvoided
    reference_collection_maximum_full_map_entries_avoided = $maximumEntriesAvoided
    reference_collection_maximum_collected_refs = $maximumCollectedRefs
    reference_collection_maximum_peak_cell_entries = $maximumPeakCellEntries
    reference_collection_maximum_collector_capacity = $maximumCollectorCapacity
    reference_collection_maximum_resident_entries = $maximumResidentEntries
    wp1199_nearest_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    bounded_reference_collection_gate_passed = $gatePassed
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
    'bounded-reference-collection-result.txt') -Encoding utf8
Write-Output (("${RunnerWorkPackage}_COLLECTION preset={0} markers={1} max_refs={2} " +
    'peak_cell={3} max_capacity={4} max_resident={5} avoided={6} ' +
    'instances={7} minimum_available={8} passed={9}') -f
    $Preset, $collectionMatches.Count, $maximumCollectedRefs,
    $maximumPeakCellEntries, $maximumCollectorCapacity,
    $maximumResidentEntries, $totalEntriesAvoided,
    $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
