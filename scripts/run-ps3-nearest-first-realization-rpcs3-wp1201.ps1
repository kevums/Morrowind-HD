[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1201-nearest-first-realization-rpcs3-v1'),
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
        '9deb95226fe9c0622a10ea60678cf3ae2901dd35401ebf3c7b2fb660116aac49',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1201-NEAREST-FIRST-REALIZATION-CANDIDATE',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1201',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1201',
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
    'run-ps3-bounded-reference-collection-rpcs3-wp1200.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1201 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or $identity.realization_order -ne 'distance_then_refnum' `
        -or $identity.realization_storage -ne 'contiguous' `
        -or -not [bool]$identity.candidate_set_unchanged `
        -or -not [bool]$identity.map_nodes_released_before_templates `
        -or -not [bool]$identity.instance_budget_early_exit_enabled `
        -or -not [bool]$identity.active_grid_realization_unchanged `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1201 stage identity drifted'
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
        '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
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
        throw "WP1201 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$globalPolicyObserved = $tty -match (
    'OPENMW_PS3_WP1201_NEAREST_FIRST_REALIZATION schema=1 ' +
    'scope=distant_chunks order=distance_then_refnum storage=contiguous ' +
    'map_nodes=released_before_templates early_exit=instance_budget ' +
    'candidate_set=unchanged active_grid_unchanged=1')
$realizationPattern = (
    '(?m)^OPENMW_PS3_WP1201_NEAREST_FIRST_CHUNK schema=1 sample=[0-9]+ ' +
    'refs_selected=(?<selected>[0-9]+) refs_examined=(?<examined>[0-9]+) ' +
    'refs_unvisited=(?<unvisited>[0-9]+) map_nodes_released=(?<released>[0-9]+) ' +
    'accepted_instances=(?<accepted>[0-9]+) instance_budget=(?<budget>[0-9]+) ' +
    'early_exit=(?<early>[01]) order=distance_then_refnum candidate_set=unchanged')
$realizationMatches = [regex]::Matches($tty, $realizationPattern)
$totalSelected = 0L
$totalExamined = 0L
$totalUnvisited = 0L
$totalMapNodesReleased = 0L
$earlyExitMarkers = 0
$maximumSelected = 0
$maximumExamined = 0
$realizationContractObserved = $realizationMatches.Count -gt 0
foreach ($match in $realizationMatches) {
    $selected = [int]$match.Groups['selected'].Value
    $examined = [int]$match.Groups['examined'].Value
    $unvisited = [int]$match.Groups['unvisited'].Value
    $released = [int]$match.Groups['released'].Value
    $accepted = [int]$match.Groups['accepted'].Value
    $budget = [int]$match.Groups['budget'].Value
    $early = [int]$match.Groups['early'].Value
    $entryValid = $selected -eq $released `
        -and $examined + $unvisited -eq $selected `
        -and $accepted -le $budget
    if ($early -eq 1) {
        $entryValid = $entryValid -and $accepted -eq $budget -and $unvisited -gt 0
        ++$earlyExitMarkers
    } else {
        $entryValid = $entryValid -and $unvisited -eq 0 -and $examined -eq $selected
    }
    $realizationContractObserved = $realizationContractObserved -and $entryValid
    $totalSelected += $selected
    $totalExamined += $examined
    $totalUnvisited += $unvisited
    $totalMapNodesReleased += $released
    $maximumSelected = [Math]::Max($maximumSelected, $selected)
    $maximumExamined = [Math]::Max($maximumExamined, $examined)
}
$realizationRequired = $Preset -ne 'Performance'
$realizationExpectationMet = if ($realizationRequired) {
    $realizationContractObserved -and $earlyExitMarkers -gt 0 -and $totalUnvisited -gt 0
} else {
    $realizationMatches.Count -eq 0
}
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.bounded_reference_collection_gate_passed `
    -and $globalPolicyObserved -and $realizationExpectationMet `
    -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-NEAREST-FIRST-REALIZATION"
    nearest_first_preset = $Preset
    nearest_first_policy_observed = $globalPolicyObserved
    nearest_first_runtime_markers = $realizationMatches.Count
    nearest_first_runtime_required = $realizationRequired
    nearest_first_expectation_met = $realizationExpectationMet
    nearest_first_contract_observed = if ($realizationRequired) { $realizationContractObserved } else { $true }
    nearest_first_total_refs_selected = $totalSelected
    nearest_first_total_refs_examined = $totalExamined
    nearest_first_total_refs_unvisited = $totalUnvisited
    nearest_first_total_map_nodes_released = $totalMapNodesReleased
    nearest_first_early_exit_markers = $earlyExitMarkers
    nearest_first_maximum_selected = $maximumSelected
    nearest_first_maximum_examined = $maximumExamined
    wp1200_collection_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    nearest_first_realization_gate_passed = $gatePassed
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
    'nearest-first-realization-result.txt') -Encoding utf8
Write-Output (("${RunnerWorkPackage}_REALIZATION preset={0} markers={1} selected={2} " +
    'examined={3} unvisited={4} early_exits={5} instances={6} ' +
    'minimum_available={7} passed={8}') -f
    $Preset, $realizationMatches.Count, $totalSelected, $totalExamined,
    $totalUnvisited, $earlyExitMarkers, $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
